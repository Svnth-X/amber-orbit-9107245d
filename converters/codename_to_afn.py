"""Offline, standard-library-only Codename/Psych -> Project: Afternight importer.

    python converters/codename_to_afn.py convert PACK --output build/ImportedMod --id fnfmodtest

The pfn-mod/1 manifest uses paths relative to the output directory. Audio is
copied byte for byte; scripts, stages, and full character rigs are never
executed or installed. Song healthbar icons and the countdown-gf atlas/sounds
are copied as local assets. A chart has no Codename/Psych format markers. All original events
are data in top-level pfnEvents; only BPM Change also becomes native bpmChanges.
Camera and other event ports belong to the local runtime consuming the manifest.

Public APIs: convert_chart(data, metadata, ...) -> (chart, report), and
convert_pack(source, output, mod_id, ...) -> manifest. Both raise
ImportValidationError for invalid or unsupported input. No third-party packages
or network access are required.
"""

from __future__ import annotations

import argparse
import bisect
import configparser
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import sys
import tempfile
import unicodedata
import zlib
from collections import Counter, defaultdict
from typing import Any


SCHEMA = "pfn-mod/1"
CONVERTER = "codename_to_afn.py"
CONVERTER_VERSION = "1.1.0"
OWNERSHIP_FILE = ".pfn-codename-import.json"
SCRIPT_EXTENSIONS = {".hx", ".hxs", ".hscript", ".lua"}
RUNTIME_EVENTS = {
    "Camera Movement": "Camera focus; source target 2 is the additional/GF strumline.",
    "Camera Modulo Change": "Camera bop interval/intensity; preserve the Codename event spelling.",
    "Play Animation": "Character animation requires the local runtime and compatible character assets.",
    "Scroll Speed Change": "Scroll tween parameters and step duration require the local runtime.",
}
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
}


class ImportValidationError(ValueError):
    """The source cannot be faithfully converted, or an output is not owned."""


def _fail(where: str, message: str) -> None:
    raise ImportValidationError(f"{where}: {message}")


def _number(value: Any, where: str, *, positive: bool = False, minimum: int | None = None) -> Any:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(where, "expected a finite number")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        _fail(where, "expected a finite number")
    if positive and value <= 0:
        _fail(where, "must be greater than zero")
    if minimum is not None and value < minimum:
        _fail(where, f"must be at least {minimum}")
    return value


def _integer(value: Any, where: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        _fail(where, f"expected an integer in {minimum}..{maximum}")
    return value


def _text(value: Any, where: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        _fail(where, "expected a nonempty string" if not empty else "expected a string")
    return value


def _object(value: Any, where: str) -> dict:
    if not isinstance(value, dict):
        _fail(where, "expected a JSON object")
    return value


def _array(value: Any, where: str) -> list:
    if not isinstance(value, list):
        _fail(where, "expected a JSON array")
    return value


def _validate_tree(value: Any, where: str) -> None:
    """Check even ignored fields/unknown event params for non-JSON/nonfinite values."""
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeError:
            _fail(where, "string contains invalid Unicode")
        return
    if isinstance(value, (int, float)):
        _number(value, where)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _validate_tree(child, f"{where}[{index}]")
    elif isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                _fail(where, "object keys must be strings")
            _validate_tree(key, where)
            _validate_tree(child, f"{where}.{key}")
    else:
        _fail(where, "expected JSON data")


def _unique_keys(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("JSON", f"duplicate object key {key!r}")
        result[key] = value
    return result


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def _read_json(path: Path) -> dict | list:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
        _validate_tree(data, str(path))
        return data
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ImportValidationError(f"{path}: invalid JSON: {exc}") from exc


def slugify(value: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    if not slug or slug in WINDOWS_RESERVED:
        _fail(value, "cannot form a portable song/difficulty id")
    return slug


def _bpm_parameter(params: list, where: str) -> int | float:
    if not params:
        _fail(where, "BPM Change requires params[0]")
    bpm = params[0]
    if isinstance(bpm, str):
        try:
            bpm = float(bpm)
        except ValueError:
            _fail(where, "BPM Change params[0] must be a positive finite number")
    return _number(bpm, f"{where}.params[0]", positive=True)


def _event_report(events: list[dict]) -> list[dict]:
    groups: dict[str, list] = defaultdict(list)
    for event in events:
        groups[event["name"]].append(event)
    report = []
    for name, items in sorted(groups.items()):
        row: dict[str, Any] = {"name": name, "count": len(items), "preserved": True}
        if name == "BPM Change":
            row.update(status="native", delivery="bpmChanges + pfnEvents",
                       reason="Absolute millisecond timestamps are translated to the native BPM map.")
        elif name in RUNTIME_EVENTS:
            row.update(status="supported-port", delivery="pfnEvents", portTarget="local-runtime",
                       reason=RUNTIME_EVENTS[name])
        elif name == "HScript Call":
            callbacks = defaultdict(list)
            for item in items:
                call = str(item["params"][0]) if item["params"] else "<missing>"
                callbacks[call].append(item)
            calls = []
            supported_total = 0
            for call, callback_items in sorted(callbacks.items()):
                supported = sum(_supported_script_call(item["params"]) for item in callback_items)
                supported_total += supported
                calls.append({"name": call, "count": len(callback_items), "supportedCount": supported,
                              "unsupportedCount": len(callback_items) - supported,
                              "status": ("supported-port" if supported == len(callback_items) else
                                         "partial-port" if supported else "unsupported")})
            row.update(status=("supported-port" if supported_total == len(items) else
                               "partial-port" if supported_total else "unsupported"),
                       delivery="pfnEvents", portTarget="local-runtime",
                       reason="Only beatSwitch('0'..'4') and tankShoot('') have explicit local ports; arbitrary Haxe/HScript is not executed.",
                       calls=calls)
        else:
            row.update(status="unsupported", delivery="pfnEvents",
                       reason="No offline translation or runtime behavior is asserted for this event.")
        report.append(row)
    return report


def _supported_script_call(params: list) -> bool:
    return len(params) == 2 and isinstance(params[0], str) and isinstance(params[1], str) and (
        (params[0] == "beatSwitch" and params[1] in {"0", "1", "2", "3", "4"})
        or (params[0] == "tankShoot" and params[1] == "")
    )


def _duplicate_report(notes: list[list], events: list[dict]) -> dict:
    note_times: dict[Any, list] = defaultdict(list)
    note_lanes: dict[tuple, list] = defaultdict(list)
    event_times: dict[Any, list] = defaultdict(list)
    exact_events: dict[str, list] = defaultdict(list)
    for index, note in enumerate(notes):
        note_times[note[0]].append(note[1])
        note_lanes[(note[0], note[1])].append(index)
    for index, event in enumerate(events):
        event_times[event["time"]].append(event["name"])
        key = json.dumps(event, sort_keys=True, ensure_ascii=False, allow_nan=False)
        exact_events[key].append(index)
    return {
        "policy": "preserve-all; simultaneous chords and stacked notes are reported separately",
        "noteTimestamps": [{"time": time, "count": len(lanes), "lanes": lanes}
                           for time, lanes in sorted(note_times.items()) if len(lanes) > 1],
        "noteLanes": [{"time": key[0], "lane": key[1], "count": len(indices), "indices": indices}
                      for key, indices in sorted(note_lanes.items()) if len(indices) > 1],
        "eventTimestamps": [{"time": time, "count": len(names), "names": names}
                            for time, names in sorted(event_times.items()) if len(names) > 1],
        "exactEvents": [{"event": json.loads(key), "count": len(indices), "indices": indices}
                        for key, indices in sorted(exact_events.items()) if len(indices) > 1],
    }


def _sections(notes: list[list], events: list[dict], bpm: Any, measure: Any,
              changes: list[dict]) -> tuple[list[dict], float]:
    # Derived sections use the last tempo at a shared timestamp. Every original
    # event and every BPM-map entry is still retained in the chart and report.
    tempos: dict[Any, Any] = {0: bpm}
    for change in changes:
        tempos[change["startTime"]] = change["bpm"]
    points = sorted(tempos.items())
    starts = [point[0] for point in points]
    end_ms = max([0] + [note[0] + note[2] for note in notes] + [event["time"] for event in events])
    _number(end_ms, "chart end time", minimum=0)
    result = []
    for index, (start, tempo) in enumerate(points):
        if index + 1 < len(points):
            duration = points[index + 1][0] - start
            beats = duration * (tempo / 60000)
        else:
            needed_beats = (end_ms - start) * (tempo / 60000)
            _number(needed_beats, "section duration", minimum=0)
            measures = needed_beats / measure
            _number(measures, "section measure count", minimum=0)
            beats = (math.floor(measures) + 1) * measure
            duration = beats * (60000 / tempo)
        _number(beats, "sectionBeats", positive=True)
        _number(duration, "section duration in milliseconds", positive=True)
        section = {"mustHitSection": False, "sectionBeats": beats, "sectionNotes": [],
                   "changeBPM": tempo != (bpm if index == 0 else points[index - 1][1]), "bpm": tempo}
        result.append(section)
    for note in notes:
        result[bisect.bisect_right(starts, note[0]) - 1]["sectionNotes"].append(note)
    duration_ms = points[-1][0] + duration
    _number(duration_ms, "total section duration in milliseconds", positive=True)
    return result, duration_ms


def convert_chart(data: dict, metadata: dict, *, song_id: str | None = None,
                  title: str | None = None, source: str = "<chart>",
                  extra_events: list | None = None) -> tuple[dict, dict]:
    """Convert one chart without I/O. metadata is the required sibling meta.json.

    Only the first two strumlines are playable (one type 0 and one type 1,
    either order). Additional lines must be empty. Normal type-0 notes map to
    native "" note types. Other note types fail explicitly rather than losing
    their gameplay semantics. Notes at equal times are ordered by lane; ties
    within a lane and events at equal times keep their original order.
    """
    _object(data, source)
    _object(metadata, f"{source} metadata")
    _validate_tree(data, source)
    _validate_tree(metadata, f"{source} metadata")
    if data.get("codenameChart") is not True:
        _fail(source, "expected codenameChart=true")
    if "bpm" not in metadata:
        _fail(f"{source} meta.json", "missing required bpm; the chart root is not a BPM fallback")
    source_bpm = _number(metadata["bpm"], f"{source} meta.json.bpm", positive=True)
    measure = _number(metadata.get("beatsPerMeasure", 4), f"{source} beatsPerMeasure", positive=True)
    if _integer(metadata.get("stepsPerBeat", 4), f"{source} stepsPerBeat", 1, 64) != 4:
        _fail(source, "only stepsPerBeat=4 is supported")
    speed = _number(data.get("scrollSpeed", 1), f"{source} scrollSpeed", positive=True)
    song_id = song_id or slugify(str(metadata.get("name", "song")))
    title = _text(title if title is not None else metadata.get("displayName", song_id), f"{source} title")
    lines = _array(data.get("strumLines"), f"{source} strumLines")
    if len(lines) < 2:
        _fail(source, "requires two playable 4-key strumlines")
    note_types = _array(data.get("noteTypes", []), f"{source} noteTypes")
    for index, name in enumerate(note_types):
        _text(name, f"{source} noteTypes[{index}]")
    notes = []
    summaries = []
    primary_types = []
    warnings = []
    for index, line in enumerate(lines):
        where = f"{source} strumLines[{index}]"
        _object(line, where)
        kind = _integer(line.get("type"), f"{where}.type", 0, 2)
        if _integer(line.get("keyCount", 4), f"{where}.keyCount", 1, 64) != 4:
            _fail(where, "only a two-side 4-key layout is supported")
        source_notes = _array(line.get("notes"), f"{where}.notes")
        characters = _array(line.get("characters", []), f"{where}.characters")
        for character in characters:
            _text(character, f"{where}.characters")
        suffix = _text(line.get("vocalsSuffix", ""), f"{where}.vocalsSuffix", empty=True)
        if index < 2:
            if kind not in (0, 1):
                _fail(where, "the first two strumlines must be opponent (0) and player (1)")
            primary_types.append(kind)
        elif source_notes:
            _fail(where, "extra nonempty strumlines are unsupported; no notes were discarded")
        summaries.append({"index": index, "type": kind, "keyCount": 4,
                          "role": ("opponent" if kind == 0 else "player") if index < 2 else "extra-empty",
                          "characters": characters, "vocalsSuffix": suffix, "noteCount": len(source_notes)})
        for note_index, note in enumerate(source_notes):
            location = f"{where}.notes[{note_index}]"
            _object(note, location)
            time = _number(note.get("time"), f"{location}.time", minimum=0)
            lane = _integer(note.get("id"), f"{location}.id (lane)", 0, 3)
            sustain = _number(note.get("sLen"), f"{location}.sLen", minimum=0)
            if _integer(note.get("type"), f"{location}.type", 0, 2**31 - 1) != 0:
                _fail(location, "custom note types require an explicit gameplay port; only type 0 is supported")
            _number(time + sustain, f"{location} sustain end", minimum=0)
            notes.append([time, lane + (4 if kind == 1 else 0), sustain, ""])
        if line.get("scrollSpeed") is not None:
            _number(line["scrollSpeed"], f"{where}.scrollSpeed", positive=True)
        if index < 2 and line.get("scrollSpeed") is not None and line["scrollSpeed"] != speed:
            warnings.append({"code": "per-strum-scroll-speed", "strumLine": index,
                             "message": "Native chart uses the chart-wide scrollSpeed; per-strum speed is not ported.",
                             "value": line["scrollSpeed"]})
    if sorted(primary_types) != [0, 1]:
        _fail(source, "requires exactly one opponent and one player in the first two strumlines")
    notes.sort(key=lambda note: (note[0], note[1]))
    events = []
    source_events = _array(data.get("events", []), f"{source} events")
    if extra_events is not None:
        _array(extra_events, f"{source} external events")
        _validate_tree(extra_events, f"{source} external events")
        source_events = source_events + extra_events
    for index, event in enumerate(source_events):
        where = f"{source} events[{index}]"
        _object(event, where)
        events.append({"time": _number(event.get("time"), f"{where}.time", minimum=0),
                       "name": _text(event.get("name"), f"{where}.name"),
                       "params": _array(event.get("params"), f"{where}.params")})
    events.sort(key=lambda event: event["time"])
    changes = [{"startTime": event["time"], "bpm": _bpm_parameter(event["params"], source)}
               for event in events if event["name"] == "BPM Change"]
    bpm = source_bpm
    for change in changes:
        if change["startTime"] == 0:
            bpm = change["bpm"]
    sections, duration = _sections(notes, events, bpm, measure, changes)
    chart = {
        "song": {"song": song_id, "title": title, "bpm": bpm, "speed": speed,
                 "keyCount": 4, "playerKeyCount": 4, "players": 2,
                 "notes": sections, "events": [], "camEvents": []},
        "sliderVelocities": [{"startTime": 0, "multiplier": 1}],
        "pfnEvents": events,
    }
    if measure != 4:
        chart["song"]["timeSignature"] = f"{measure:g}/4"
    if changes:
        chart["bpmChanges"] = changes
    duplicates = _duplicate_report(notes, events)
    if duplicates["noteLanes"]:
        warnings.append({"code": "stacked-notes", "message": "Same-lane simultaneous notes were preserved; native Afternight may coalesce them."})
    if duplicates["exactEvents"]:
        warnings.append({"code": "duplicate-events", "message": "Exact duplicate events were preserved in source order."})
    if any(count > 1 for count in Counter(change["startTime"] for change in changes).values()):
        warnings.append({"code": "simultaneous-bpm-changes", "message": "All BPM events are preserved; the last event at a timestamp sets the following section tempo."})
    if "bpm" in data and data["bpm"] != source_bpm:
        warnings.append({"code": "root-bpm-ignored", "message": "Sibling meta.json supplies the initial BPM; chart-root bpm differs."})
    if data.get("meta"):
        warnings.append({"code": "embedded-meta", "message": "Sibling meta.json is authoritative; embedded chart metadata is not applied."})
    if note_types:
        warnings.append({"code": "unused-note-types", "message": "Declared custom note type definitions are not ported; all charted notes are type 0.", "names": note_types})
    report = {
        "source": source, "sourceBpm": source_bpm, "effectiveBpm": bpm,
        "stats": {"opponentNotes": sum(note[1] < 4 for note in notes),
                  "playerNotes": sum(note[1] >= 4 for note in notes),
                  "holds": sum(note[2] > 0 for note in notes),
                  "lastNoteMs": max((note[0] for note in notes), default=0),
                  "lastSustainEndMs": max((note[0] + note[2] for note in notes), default=0),
                  "durationMs": duration, "events": len(events),
                  "duplicateTimestampGroups": len(duplicates["noteTimestamps"]),
                  "stackedNoteGroups": len(duplicates["noteLanes"])},
        "eventReport": _event_report(events), "duplicates": duplicates,
        "sourceStrumLines": summaries, "warnings": warnings,
    }
    return chart, report


def _is_link(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _Sources:
    def __init__(self, root: Path):
        self.root = root
        self.files: dict[str, dict] = {}

    def add(self, path: Path) -> dict:
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root) or _is_link(path):
            _fail(str(path), "source files must be ordinary files inside the pack")
        if not path.is_file():
            _fail(str(path), "required source file is missing")
        name = path.relative_to(self.root).as_posix()
        if name not in self.files:
            self.files[name] = {"path": name, "bytes": path.stat().st_size, "sha256": _sha256(path)}
        return self.files[name]

    def json(self, path: Path) -> dict | list:
        entry = self.add(path)
        data = _read_json(path)
        if _sha256(path) != entry["sha256"]:
            _fail(str(path), "source changed while being read; retry from a stable pack")
        return data


def _pack_metadata(source: Path, sources: _Sources) -> dict:
    result = {"title": source.name, "version": "1", "author": "Unknown artist"}
    ini_path = source / "data" / "config" / "modpack.ini"
    if ini_path.is_file():
        sources.add(ini_path)
        parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
        try:
            parser.read_string(ini_path.read_text(encoding="utf-8-sig"))
        except (configparser.Error, UnicodeError) as exc:
            raise ImportValidationError(f"{ini_path}: invalid mod metadata: {exc}") from exc
        if parser.has_section("Common"):
            for key, dest in (("NAME", "title"), ("VERSION", "version"), ("AUTHOR", "author"),
                              ("DESCRIPTION", "description"), ("ICON", "icon")):
                value = parser.get("Common", key, fallback="").strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                if value:
                    result[dest] = value
    return result


def _audio_for_song(song_dir: Path, metadata: dict, lines: list[dict], song_id: str,
                    difficulty_id: str, sources: _Sources, artifacts: dict,
                    warnings: list) -> list[dict]:
    audio_dir = song_dir / "song"
    if not audio_dir.is_dir():
        _fail(str(audio_dir), "required audio directory is missing")
    candidates = {}
    for path in sorted(audio_dir.iterdir(), key=lambda entry: entry.name.casefold()):
        if path.is_file() and path.suffix.casefold() == ".ogg":
            key = path.name.casefold()
            if key in candidates:
                _fail(str(audio_dir), "audio filenames collide when compared without case")
            candidates[key] = path
    inst_suffix = _text(metadata.get("instSuffix", ""), f"{song_dir.name} instSuffix", empty=True)
    inst_key = f"Inst{inst_suffix}.ogg".casefold()
    if inst_key not in candidates:
        _fail(str(audio_dir), f"missing required instrumental Inst{inst_suffix}.ogg")
    selected: dict[str, str] = {inst_key: "instrumental"}
    voices = {name: path for name, path in candidates.items() if name.startswith("voices")}
    needs_voices = metadata.get("needsVoices", True)
    if type(needs_voices) is not bool:
        _fail(str(song_dir), "needsVoices must be a boolean")
    global_suffix = _text(metadata.get("vocalsSuffix", ""), f"{song_dir.name} vocalsSuffix", empty=True)
    explicit = [(line, line.get("vocalsSuffix", "")) for line in lines[:2]]
    nonempty_suffixes = [(line, suffix) for line, suffix in explicit if suffix]
    if not needs_voices:
        pass
    elif nonempty_suffixes:
        for line, suffix in explicit:
            key = f"Voices{suffix}{global_suffix}.ogg".casefold()
            if key not in candidates:
                if needs_voices:
                    _fail(str(audio_dir), f"missing explicitly referenced vocal stem Voices{suffix}{global_suffix}.ogg")
                continue
            role = "player-vocals" if line["type"] == 1 else "opponent-vocals"
            selected[key] = "vocals" if key in selected else role
    elif f"Voices{global_suffix}.ogg".casefold() in voices:
        selected[f"Voices{global_suffix}.ogg".casefold()] = "vocals"
    else:
        for key, path in voices.items():
            suffix = path.stem[6:].lstrip("-_").casefold()
            roles = set()
            for line in lines[:2]:
                aliases = {str(character).casefold() for character in line.get("characters", [])}
                aliases |= {"bf", "boyfriend", "player"} if line["type"] == 1 else {"opp", "opponent", "dad"}
                if suffix in aliases:
                    roles.add("player-vocals" if line["type"] == 1 else "opponent-vocals")
            selected[key] = next(iter(roles)) if len(roles) == 1 else "vocals"
            if len(roles) != 1:
                warnings.append({"code": "unassigned-vocal-stem", "message": f"{path.name} is retained as shared vocals; no unique side binding was found."})
    if needs_voices and len(selected) == 1:
        _fail(str(audio_dir), "meta.json requires voices but no vocal stems were found")
    volume = _number(metadata.get("volume", 1), f"{song_dir.name} audio volume", minimum=0)
    result = []
    for key, role in sorted(selected.items(), key=lambda item: (item[1] != "instrumental", item[0])):
        path = candidates[key]
        entry = sources.add(path)
        destination = f"Audio/{song_id}/{path.name}"
        existing = artifacts.get(destination)
        if existing is not None and existing[1]["sha256"] != entry["sha256"]:
            destination = f"Audio/{song_id}/{difficulty_id}/{path.name}"
            if destination in artifacts and artifacts[destination][1]["sha256"] != entry["sha256"]:
                _fail(str(path), "difficulty audio path collides with different source bytes")
        artifacts[destination] = (path, entry)
        result.append({"name": path.stem, "path": destination, "role": role, "volume": volume,
                       "sha256": entry["sha256"], "bytes": entry["bytes"]})
    ignored = sorted(path.name for key, path in candidates.items() if key not in selected)
    if ignored:
        warnings.append({"code": "unselected-audio", "message": "Audio not referenced by these chart/metadata bindings was not installed.", "files": ignored})
    return result


def _safe_output_name(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts and "\\" not in name and ":" not in name and path.as_posix() == name


def _png_size_from_bytes(data: bytes) -> tuple[int, int] | None:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return (width, height) if width > 0 and height > 0 else None


def _png_size(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as handle:
            header = handle.read(24)
    except OSError:
        return None
    return _png_size_from_bytes(header)


def _read_png_rgba(data: bytes) -> tuple[int, int, bytearray] | None:
    # Minimal non-interlaced 8-bit RGB/RGBA PNG decoder (stdlib zlib only).
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos = 8
    width = height = 0
    color_type = -1
    bit_depth = 0
    interlace = 0
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR" and len(chunk) >= 13:
            width, height = struct.unpack(">II", chunk[:8])
            bit_depth, color_type, _comp, _filt, interlace = chunk[8:13]
        elif kind == b"IDAT":
            idat.extend(chunk)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if width <= 0 or height <= 0 or bit_depth != 8 or interlace != 0 or color_type not in (2, 6):
        return None
    channels = 4 if color_type == 6 else 3
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error:
        return None
    stride = width * channels
    if len(raw) < (stride + 1) * height:
        return None
    out = bytearray(width * height * 4)
    prev = bytearray(stride)
    src = 0
    for y in range(height):
        filt = raw[src]
        src += 1
        row = bytearray(raw[src:src + stride])
        src += stride
        if filt == 1:
            for x in range(channels, stride):
                row[x] = (row[x] + row[x - channels]) & 0xFF
        elif filt == 2:
            for x in range(stride):
                row[x] = (row[x] + prev[x]) & 0xFF
        elif filt == 3:
            for x in range(stride):
                left = row[x - channels] if x >= channels else 0
                row[x] = (row[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif filt == 4:
            for x in range(stride):
                a = row[x - channels] if x >= channels else 0
                b = prev[x]
                c = prev[x - channels] if x >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[x] = (row[x] + pred) & 0xFF
        elif filt != 0:
            return None
        prev = row
        if channels == 4:
            out[y * stride:(y + 1) * stride] = row
        else:
            for x in range(width):
                s = x * 3
                d = (y * width + x) * 4
                out[d:d + 3] = row[s:s + 3]
                out[d + 3] = 255
    return width, height, out


def _write_png_rgba(width: int, height: int, pixels: bytes) -> bytes:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def _crop_icon_frames(atlas_png: bytes, atlas_xml_text: str) -> dict[str, bytes]:
    decoded = _read_png_rgba(atlas_png)
    if decoded is None:
        return {}
    atlas_w, atlas_h, pixels = decoded
    frames: dict[str, bytes] = {}
    for match in re.finditer(r'<SubTexture\s+[^>]*name="(?P<name>[^"]+)"[^>]*>', atlas_xml_text):
        tag = match.group(0)
        name = match.group("name")
        if not name.endswith("0001"):
            continue
        prefix = name[:-4]
        if prefix in frames:
            continue
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        try:
            x, y, w, h = (int(attrs[k]) for k in ("x", "y", "width", "height"))
            frame_w = int(attrs.get("frameWidth", w))
            frame_h = int(attrs.get("frameHeight", h))
            frame_x = int(attrs.get("frameX", 0))
            frame_y = int(attrs.get("frameY", 0))
        except (KeyError, ValueError):
            continue
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > atlas_w or y + h > atlas_h or frame_w <= 0 or frame_h <= 0:
            continue
        canvas = bytearray(frame_w * frame_h * 4)
        rotated = "rotated=\"true\"" in tag
        for row in range(h):
            for col in range(w):
                if rotated:
                    # Sparrow packs rotated frames rotated 90 degrees in the
                    # atlas; map stored pixels back to logical orientation.
                    lx, ly = row, (w - 1 - col)
                else:
                    lx, ly = col, row
                # frameX/frameY are usually <= 0 (trim offsets): logical pixel
                # (lx,ly) lands at (lx-frameX, ly-frameY) on the canvas.
                dst_x = lx - frame_x
                dst_y = ly - frame_y
                if 0 <= dst_x < frame_w and 0 <= dst_y < frame_h:
                    s = ((y + row) * atlas_w + (x + col)) * 4
                    d = (dst_y * frame_w + dst_x) * 4
                    canvas[d:d + 4] = pixels[s:s + 4]
        frames[prefix] = _write_png_rgba(frame_w, frame_h, bytes(canvas))
    return frames


def _afternight_countdown_xml(text: str) -> str:
    # Afternight's countdown sprite selects frames by the prefixes
    # "3"/"2"/"1"/"Go"; the pack's countdown-gf atlas uses
    # "three"/"two"/"one"/"go". Rename the SubTexture prefixes only.
    replacements = (("three", "3"), ("two", "2"), ("one", "1"), ("go", "Go"))
    for old, new in replacements:
        text = text.replace(f'name="{old}', f'name="{new}')
    return text


def _validate_owned_output(output: Path, mod_id: str) -> None:
    if not output.is_dir() or _is_link(output):
        _fail(str(output), "replace requires an ordinary importer-owned directory")
    for path in output.rglob("*"):
        if _is_link(path):
            _fail(str(path), "refusing to replace output containing links")
    marker = output / OWNERSHIP_FILE
    if not marker.is_file():
        _fail(str(output), f"not importer-owned: missing {OWNERSHIP_FILE}")
    ownership = _object(_read_json(marker), str(marker))
    if (ownership.get("schema") != "pfn-import-output/1" or ownership.get("generator") != CONVERTER
            or ownership.get("modId") != mod_id):
        _fail(str(output), "ownership record does not match this converter and mod id")
    expected = {}
    for entry in _array(ownership.get("files"), str(marker)):
        _object(entry, str(marker))
        name = entry.get("path")
        if not isinstance(name, str) or not _safe_output_name(name) or name == OWNERSHIP_FILE or name in expected:
            _fail(str(marker), "invalid owned file path")
        expected[name] = entry
    if not {"manifest.json", "import-report.json"} <= expected.keys():
        _fail(str(marker), "incomplete ownership record")
    actual = {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()}
    if actual != set(expected) | {OWNERSHIP_FILE}:
        _fail(str(output), "generated files were added or removed; refusing to replace user changes")
    directories = set()
    for name in expected:
        directories.update(parent.as_posix() for parent in PurePosixPath(name).parents if parent.as_posix() != ".")
    actual_dirs = {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_dir()}
    if actual_dirs != directories:
        _fail(str(output), "output contains unowned directories")
    for name, entry in expected.items():
        path = output / name
        if path.stat().st_size != entry.get("bytes") or _sha256(path) != entry.get("sha256"):
            _fail(str(path), "generated file was modified; refusing to replace user changes")


def _write_output(output: Path, artifacts: dict, mod_id: str, *, replace: bool) -> None:
    if output.exists():
        if not replace:
            _fail(str(output), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output, mod_id)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.import-", dir=output.parent))
    backup = None
    try:
        owned = []
        for name, content in sorted(artifacts.items()):
            if not _safe_output_name(name):
                _fail(name, "invalid output path")
            destination = staging / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                with destination.open("xb") as handle:
                    handle.write(content)
            else:
                source, provenance = content
                shutil.copyfile(source, destination)
                if _sha256(destination) != provenance["sha256"]:
                    _fail(str(source), "source changed during copying; the previous output was preserved")
            owned.append({"path": name, "sha256": _sha256(destination), "bytes": destination.stat().st_size})
        (staging / OWNERSHIP_FILE).write_bytes(_json_bytes({"schema": "pfn-import-output/1", "generator": CONVERTER,
                                                          "modId": mod_id, "files": owned}))
        if output.exists():
            if not replace:
                _fail(str(output), "output appeared during import; refusing to overwrite it")
            _validate_owned_output(output, mod_id)
            backup = Path(tempfile.mkdtemp(prefix=f".{output.name}.previous-", dir=output.parent))
            backup.rmdir()
            output.rename(backup)
        staging.rename(output)
    except BaseException:
        if backup is not None and backup.exists() and not output.exists():
            backup.rename(output)
        raise
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    if backup is not None:
        shutil.rmtree(backup)


def _psych_events(raw_events: Any, where: str) -> list[dict]:
    events: list[dict] = []
    for index, item in enumerate(_array(raw_events, where)):
        location = f"{where}[{index}]"
        if isinstance(item, dict) and "name" in item:
            events.append({"time": _number(item.get("time"), f"{location}.time", minimum=0),
                           "name": _text(item.get("name"), f"{location}.name", empty=True),
                           "params": _array(item.get("params", []), f"{location}.params")})
            continue
        pair = _array(item, location)
        if len(pair) < 2:
            _fail(location, "Psych event entries must be [time, [[name, v1, v2], ...]]")
        time = _number(pair[0], f"{location}[0]", minimum=0)
        for inner_index, inner in enumerate(_array(pair[1], f"{location}[1]")):
            values = _array(inner, f"{location}[1][{inner_index}]")
            if not values:
                _fail(f"{location}[1][{inner_index}]", "Psych event requires a name")
            events.append({"time": time,
                           "name": _text(values[0], f"{location}[1][{inner_index}][0]", empty=True),
                           "params": list(values[1:])})
    events.sort(key=lambda event: event["time"])
    return events


def convert_psych_chart(data: dict, events_data: Any = None, *, song_id: str | None = None,
                        title: str | None = None, source: str = "<psych-chart>") -> tuple[dict, dict]:
    """Convert one Psych Engine chart (data/<song>/<song>.json) without I/O.

    Psych sections are already Afternight-shaped rows; this preserves them,
    normalizes section durations (sectionBeats/lengthInSteps), translates
    changeBPM sections into the native bpmChanges map, and flattens Psych
    events (chart-embedded plus the sibling events.json) into pfnEvents.
    """
    _object(data, source)
    _validate_tree(data, source)
    song_obj = _object(data.get("song"), f"{source} song")
    bpm = _number(song_obj.get("bpm"), f"{source} song.bpm", positive=True)
    speed = _number(song_obj.get("speed", 2.5), f"{source} song.speed", positive=True)
    song_id = song_id or slugify(str(song_obj.get("song", "song")))
    title = _text(title if title is not None else song_obj.get("song", song_id), f"{source} title")
    player1 = _text(song_obj.get("player1", ""), f"{source} song.player1", empty=True)
    player2 = _text(song_obj.get("player2", ""), f"{source} song.player2", empty=True)

    raw_events: list = []
    chart_events = song_obj.get("events")
    if chart_events:
        raw_events.extend(_array(chart_events, f"{source} song.events"))
    if events_data is not None:
        _validate_tree(events_data, f"{source} events")
        external = events_data
        if isinstance(external, dict):
            external_song = external.get("song")
            external = external_song.get("events") if isinstance(external_song, dict) else external.get("events")
        raw_events.extend(_array(external, f"{source} events"))
    events = _psych_events(raw_events, f"{source} events")

    sections_in = _array(song_obj.get("notes"), f"{source} song.notes")
    if not sections_in:
        _fail(source, "Psych chart has no sections")
    out_sections: list[dict] = []
    changes: list[dict] = []
    all_rows: list[list] = []
    warnings: list[dict] = []
    current_bpm = bpm
    effective_bpm = bpm
    start_ms = 0.0
    opponent_notes = 0
    player_notes = 0
    holds = 0
    last_note_ms: Any = 0
    last_sustain_end: Any = 0
    for index, section in enumerate(sections_in):
        where = f"{source} song.notes[{index}]"
        _object(section, where)
        if section.get("sectionBeats") is not None:
            beats = _number(section.get("sectionBeats"), f"{where}.sectionBeats", positive=True)
        elif section.get("lengthInSteps") is not None:
            beats = _number(section.get("lengthInSteps"), f"{where}.lengthInSteps", positive=True) / 4
            _number(beats, f"{where}.sectionBeats", positive=True)
        else:
            beats = 4
        change_flag = section.get("changeBPM") is True
        if change_flag:
            new_bpm = _number(section.get("bpm"), f"{where}.bpm", positive=True)
            if new_bpm != current_bpm:
                changes.append({"startTime": round(start_ms, 3), "bpm": new_bpm})
                if start_ms == 0:
                    effective_bpm = new_bpm
                current_bpm = new_bpm
        must_hit = section.get("mustHitSection") is True
        rows: list[list] = []
        for row_index, row in enumerate(_array(section.get("sectionNotes", []), f"{where}.sectionNotes")):
            row_where = f"{where}.sectionNotes[{row_index}]"
            values = _array(row, row_where)
            if len(values) < 3:
                _fail(row_where, "Psych note rows must be [time, lane, sustainMs, optionalType]")
            time = _number(values[0], f"{row_where}[0]", minimum=0)
            lane = _integer(values[1], f"{row_where}[1] (lane)", 0, 7)
            sustain = _number(values[2], f"{row_where}[2]", minimum=0)
            _number(time + sustain, f"{row_where} sustain end", minimum=0)
            out_row: list = [time, lane, sustain]
            if len(values) > 3 and values[3] is not None:
                out_row.append(_text(values[3], f"{row_where}[3]", empty=True) if isinstance(values[3], str)
                               else str(values[3]))
            rows.append(out_row)
            all_rows.append(out_row)
            is_opponent = (not must_hit and lane < 4) or (must_hit and lane >= 4)
            if is_opponent:
                opponent_notes += 1
            else:
                player_notes += 1
            if sustain > 0:
                holds += 1
            last_note_ms = max(last_note_ms, time)
            last_sustain_end = max(last_sustain_end, time + sustain)
        out_section: dict[str, Any] = {"mustHitSection": must_hit, "sectionBeats": beats,
                                       "sectionNotes": rows, "changeBPM": change_flag, "bpm": current_bpm}
        if isinstance(section.get("altAnim"), bool):
            out_section["altAnim"] = section["altAnim"]
        if isinstance(section.get("gfSection"), bool):
            out_section["gfSection"] = section["gfSection"]
        if type(section.get("typeOfSection")) is int:
            out_section["typeOfSection"] = section["typeOfSection"]
        out_sections.append(out_section)
        start_ms += beats * (60000 / current_bpm)
    duration_ms = start_ms
    _number(duration_ms, "total section duration in milliseconds", positive=True)
    chart: dict[str, Any] = {
        "song": {"song": song_id, "title": title, "bpm": effective_bpm, "speed": speed,
                 "keyCount": 4, "playerKeyCount": 4, "players": 2,
                 "notes": out_sections, "events": [], "camEvents": []},
        "sliderVelocities": [{"startTime": 0, "multiplier": 1}],
        "pfnEvents": events,
    }
    if changes:
        chart["bpmChanges"] = changes
    duplicates = _duplicate_report(all_rows, events)
    if duplicates["noteLanes"]:
        warnings.append({"code": "stacked-notes", "message": "Same-lane simultaneous notes were preserved; native Afternight may coalesce them."})
    if duplicates["exactEvents"]:
        warnings.append({"code": "duplicate-events", "message": "Exact duplicate events were preserved in source order."})
    if any(count > 1 for count in Counter(change["startTime"] for change in changes).values()):
        warnings.append({"code": "simultaneous-bpm-changes", "message": "All BPM changes are preserved; the last at a timestamp sets the following tempo."})
    summaries = [
        {"index": 0, "type": 0, "keyCount": 4, "role": "opponent",
         "characters": [player2] if player2 else [], "vocalsSuffix": "", "noteCount": opponent_notes},
        {"index": 1, "type": 1, "keyCount": 4, "role": "player",
         "characters": [player1] if player1 else [], "vocalsSuffix": "", "noteCount": player_notes},
    ]
    report = {
        "source": source, "sourceBpm": bpm, "effectiveBpm": effective_bpm,
        "stats": {"opponentNotes": opponent_notes, "playerNotes": player_notes, "holds": holds,
                  "lastNoteMs": last_note_ms, "lastSustainEndMs": last_sustain_end,
                  "durationMs": duration_ms, "events": len(events),
                  "duplicateTimestampGroups": len(duplicates["noteTimestamps"]),
                  "stackedNoteGroups": len(duplicates["noteLanes"])},
        "eventReport": _event_report(events), "duplicates": duplicates,
        "sourceStrumLines": summaries, "warnings": warnings,
    }
    return chart, report


def _is_psych_pack(source_path: Path) -> bool:
    data_dir = source_path / "data"
    if not data_dir.is_dir():
        return False
    for chart_path in sorted(data_dir.glob("*/*.json")):
        if chart_path.name.casefold() == "events.json":
            continue
        try:
            data = _read_json(chart_path)
        except Exception:
            continue
        song = data.get("song") if isinstance(data, dict) else None
        if isinstance(song, dict) and isinstance(song.get("notes"), list):
            return True
    return False


def _psych_audio_for_song(audio_dir: Path, song_obj: dict, song_id: str, difficulty_id: str,
                          sources: _Sources, artifacts: dict, warnings: list) -> list[dict]:
    if not audio_dir.is_dir():
        _fail(str(audio_dir), "required Psych audio directory is missing")
    ext_priority = {".ogg": 0, ".mp3": 1, ".wav": 2, ".flac": 3}
    by_stem: dict[str, Path] = {}
    for path in sorted(audio_dir.iterdir(), key=lambda entry: entry.name.casefold()):
        if not path.is_file() or path.suffix.casefold() not in ext_priority:
            continue
        stem = path.stem.casefold()
        current = by_stem.get(stem)
        if current is None or ext_priority[path.suffix.casefold()] < ext_priority[current.suffix.casefold()]:
            if current is not None and current != path:
                warnings.append({"code": "unselected-audio", "message": f"Duplicate audio stem {path.stem!r}; kept {path.name}, ignored {current.name}."})
            by_stem[stem] = path
        else:
            warnings.append({"code": "unselected-audio", "message": f"Duplicate audio stem {path.stem!r}; kept {current.name}, ignored {path.name}."})
    inst_path = next((by_stem[s] for s in sorted(by_stem) if s.startswith("inst")), None)
    if inst_path is None:
        _fail(str(audio_dir), "missing required instrumental (Inst.*) audio")
    selected: dict[str, str] = {inst_path.stem.casefold(): "instrumental"}
    player1 = str(song_obj.get("player1", "")).casefold()
    player2 = str(song_obj.get("player2", "")).casefold()
    player_aliases = {player1, "bf", "boyfriend", "player"} - {""}
    opponent_aliases = {player2, "opponent", "opp", "enemy", "dad"} - {""}
    for stem, path in sorted(by_stem.items()):
        if not stem.startswith("voices"):
            continue
        suffix = stem[len("voices"):].strip("-_")
        if stem == "voices":
            role = "vocals"
        elif suffix in player_aliases or "player" in suffix:
            role = "player-vocals"
        elif suffix in opponent_aliases or "opponent" in suffix or suffix == "opp":
            role = "opponent-vocals"
        else:
            role = "vocals"
            warnings.append({"code": "unassigned-vocal-stem", "message": f"{path.name} is retained as shared vocals; no unique side binding was found."})
        selected[stem] = role
    needs_voices = song_obj.get("needsVoices", True) is not False
    if needs_voices and len(selected) == 1:
        _fail(str(audio_dir), "chart needs voices but no vocal stems were found")
    result: list[dict] = []
    for stem, role in sorted(selected.items(), key=lambda item: (item[1] != "instrumental", item[0])):
        path = by_stem[stem]
        entry = sources.add(path)
        destination = f"Audio/{song_id}/{path.name}"
        existing = artifacts.get(destination)
        if existing is not None and existing[1]["sha256"] != entry["sha256"]:
            destination = f"Audio/{song_id}/{difficulty_id}/{path.name}"
            if destination in artifacts and artifacts[destination][1]["sha256"] != entry["sha256"]:
                _fail(str(path), "difficulty audio path collides with different source bytes")
        artifacts[destination] = (path, entry)
        result.append({"name": path.stem, "path": destination, "role": role, "volume": 1,
                       "sha256": entry["sha256"], "bytes": entry["bytes"]})
    return result


def _psych_healthicon(source_path: Path, sources: _Sources, character: str) -> str:
    if not character:
        return ""
    chars_dir = source_path / "characters"
    if not chars_dir.is_dir():
        return ""
    wanted = f"{character}.json".casefold()
    for path in chars_dir.iterdir():
        if path.is_file() and path.name.casefold() == wanted:
            try:
                data = _object(sources.json(path), str(path))
            except Exception:
                return ""
            value = data.get("healthicon")
            return _text(value, f"{path} healthicon", empty=True) if isinstance(value, str) else ""
    return ""


def _convert_psych_pack(source_path: Path, output_path: Path, mod_id: str, *, replace: bool = False,
                        title: str | None = None, version: str | None = None) -> dict:
    if output_path.exists():
        if not replace:
            _fail(str(output_path), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output_path, mod_id)
    sources = _Sources(source_path)
    pack_title = source_path.name
    pack_version = "1"
    pack_author = "Unknown artist"
    pack_description: str | None = None
    pack_json = source_path / "pack.json"
    if pack_json.is_file():
        pack_data = _object(sources.json(pack_json), str(pack_json))
        if isinstance(pack_data.get("name"), str) and pack_data["name"]:
            pack_title = pack_data["name"]
        if isinstance(pack_data.get("version"), str) and pack_data["version"]:
            pack_version = pack_data["version"]
        if isinstance(pack_data.get("author"), str) and pack_data["author"]:
            pack_author = pack_data["author"]
        if isinstance(pack_data.get("description"), str) and pack_data["description"]:
            pack_description = pack_data["description"]
    artifacts: dict[str, Any] = {}
    reports: list[dict] = []
    catalog: list[dict] = []
    warnings: list[dict] = [
        {"code": "scripts-not-executed", "message": "Scripts are inventoried and hashed only. Arbitrary Lua/HScript behavior is not imported or executed."},
        {"code": "psych-format", "message": "Psych Engine data charts were converted to marker-free Afternight charts; custom Lua events are preserved as pfnEvents data only."},
        {"code": "visual-assets-not-imported", "message": "Stages, full character rigs, dialogue, shaders, custom events, and countdown presentation are not installed; stage/character names are provenance only. Song healthbar icons are imported as local assets."},
        {"code": "local-only", "message": "Paths refer to local files; this import performs no uploads, publishing, network calls, or score submission."},
    ]
    songs_path = source_path / "songs"
    audio_dirs = {p.name.casefold(): p for p in songs_path.iterdir() if p.is_dir()} if songs_path.is_dir() else {}
    # Psych health icons: images/icons/icon-<name>.png (or <name>.png).
    icons_map: dict[str, str] = {}
    icon_sizes: dict[str, tuple[int, int]] = {}
    icons_dir = source_path / "images" / "icons"
    if icons_dir.is_dir():
        for icon_file in sorted((p for p in icons_dir.iterdir() if p.is_file() and p.suffix.casefold() == ".png"),
                                key=lambda p: p.name.casefold()):
            key = icon_file.stem
            for prefix in ("icon-", "icon_"):
                if key.casefold().startswith(prefix):
                    key = key[len(prefix):]
                    break
            destination = f"Assets/Icons/{key}.png"
            artifacts[destination] = (icon_file, sources.add(icon_file))
            icons_map[key] = destination
            size = _png_size(icon_file)
            if size is not None:
                icon_sizes[destination] = size
    lower_icons = {name.casefold(): dest for name, dest in icons_map.items()}
    data_dir = source_path / "data"
    song_ids: set[str] = set()
    for song_data_dir in sorted((p for p in data_dir.iterdir() if p.is_dir()), key=lambda p: p.name.casefold()):
        chart_files: list[Path] = []
        # Base chart first so song title/icon/audio come from the normal chart,
        # not a variant sitting next to it.
        ordered_paths = sorted(song_data_dir.glob("*.json"),
                               key=lambda p: (0 if p.stem.casefold() == song_data_dir.name.casefold() else 1,
                                              p.name.casefold()))
        for path in ordered_paths:
            if path.name.casefold() == "events.json":
                continue
            parsed = sources.json(path)
            parsed_song = parsed.get("song") if isinstance(parsed, dict) else None
            if isinstance(parsed_song, dict) and isinstance(parsed_song.get("notes"), list):
                chart_files.append(path)
        if not chart_files:
            warnings.append({"code": "directory-without-charts", "song": song_data_dir.name,
                             "message": "No Psych chart JSON was found; this directory was not treated as a song."})
            continue
        audio_dir = audio_dirs.get(song_data_dir.name.casefold())
        if audio_dir is None:
            warnings.append({"code": "psych-no-audio", "song": song_data_dir.name,
                             "message": "No matching songs/ audio folder; chart cannot be played locally and was skipped."})
            continue
        song_id = slugify(song_data_dir.name)
        if song_id in song_ids:
            _fail(str(song_data_dir), f"song id collision after slug normalization: {song_id}")
        song_ids.add(song_id)
        events_path = song_data_dir / "events.json"
        events_data = sources.json(events_path) if events_path.is_file() else None
        difficulties: list[dict] = []
        difficulty_ids: set[str] = set()
        song_title: str | None = None
        song_bpm: Any = None
        song_stage = ""
        song_icon_name = ""
        song_icon_dest: str | None = None
        for chart_path in chart_files:
            stem = chart_path.stem
            base = song_data_dir.name.casefold()
            if stem.casefold() == base:
                difficulty_id = "normal"
            elif stem.casefold().startswith(base + "-"):
                difficulty_id = slugify(stem[len(base) + 1:]) or "normal"
            else:
                difficulty_id = slugify(stem)
            if difficulty_id in difficulty_ids:
                _fail(str(chart_path), f"difficulty id collision: {difficulty_id}")
            difficulty_ids.add(difficulty_id)
            chart_json = sources.json(chart_path)
            song_obj = _object(chart_json.get("song"), f"{chart_path} song")
            relative_chart = chart_path.relative_to(source_path).as_posix()
            chart, report = convert_psych_chart(chart_json, events_data, song_id=song_id, source=relative_chart)
            audio = _psych_audio_for_song(audio_dir, song_obj, song_id, difficulty_id, sources, artifacts, report["warnings"])
            chart_name = f"Charts/{song_id}.{difficulty_id}.json"
            chart_bytes = _json_bytes(chart)
            artifacts[chart_name] = chart_bytes
            player1 = _text(song_obj.get("player1", ""), f"{chart_path} player1", empty=True)
            player2 = _text(song_obj.get("player2", ""), f"{chart_path} player2", empty=True)
            healthicon = _psych_healthicon(source_path, sources, player2)
            icon_name_used = healthicon or player2
            icon_candidates: list[str] = []
            for candidate in (healthicon, player2):
                if candidate:
                    icon_candidates.append(candidate)
                    for prefix in ("icon-", "icon_"):
                        if candidate.casefold().startswith(prefix):
                            icon_candidates.append(candidate[len(prefix):])
            icon_dest = next((lower_icons[c.casefold()] for c in icon_candidates if c.casefold() in lower_icons), None)
            difficulty: dict[str, Any] = {
                "id": difficulty_id, "name": difficulty_id, "chart": chart_name, "audio": audio,
                "stats": report["stats"], "stage": str(song_obj.get("stage", "")) if isinstance(song_obj.get("stage", ""), str) else "",
                "bpm": chart["song"]["bpm"], "sourceBpm": report["sourceBpm"],
                "eventReport": report["eventReport"], "sourceStrumLines": report["sourceStrumLines"],
                "sourceChars": [{"side": "L", "characters": [player2] if player2 else []},
                                {"side": "R", "characters": [player1] if player1 else []}],
                "source": relative_chart, "sha256": hashlib.sha256(chart_bytes).hexdigest(),
                "sourceSha256": sources.files[relative_chart]["sha256"], "warnings": report["warnings"],
            }
            if icon_name_used:
                difficulty["icon"] = icon_name_used
            if icon_dest is not None:
                difficulty["iconPath"] = icon_dest
                if icon_dest in icon_sizes:
                    difficulty["iconWidth"], difficulty["iconHeight"] = icon_sizes[icon_dest]
            if not difficulties:
                song_title = chart["song"]["title"]
                song_bpm = chart["song"]["bpm"]
                song_stage = difficulty["stage"]
                song_icon_name = icon_name_used
                song_icon_dest = icon_dest
            difficulties.append(difficulty)
            report.update(song=song_id, difficulty=difficulty_id, chart=chart_name)
            reports.append(report)
        if not difficulties:
            continue
        song: dict[str, Any] = {"id": song_id, "title": song_title or song_data_dir.name, "artist": pack_author,
                                "bpm": song_bpm, "sourceBpm": song_bpm, "stage": song_stage, "stageImported": False,
                                "sourceName": song_data_dir.name, "sourceMetadata": difficulties[0]["source"],
                                "difficulties": difficulties, "audio": difficulties[0]["audio"]}
        if song_icon_name:
            song["icon"] = song_icon_name
        if song_icon_dest is not None:
            song["iconPath"] = song_icon_dest
            if song_icon_dest in icon_sizes:
                song["iconWidth"], song["iconHeight"] = icon_sizes[song_icon_dest]
        catalog.append(song)
    if not catalog:
        _fail(str(source_path), "no importable Psych songs (chart plus matching audio) were found")
    scripts = []
    for path in sorted((path for path in source_path.rglob("*") if path.is_file() and path.suffix.casefold() in SCRIPT_EXTENSIONS), key=lambda path: path.relative_to(source_path).as_posix()):
        scripts.append({**sources.add(path), "status": "not-executed", "imported": False})
    manifest: dict[str, Any] = {"schema": SCHEMA, "id": mod_id,
                                "title": _text(title if title is not None else pack_title, "mod title"),
                                "version": _text(version if version is not None else pack_version, "mod version"),
                                "artist": pack_author, "songs": catalog, "scripts": scripts,
                                "report": "import-report.json", "warnings": warnings,
                                "offsetPolicy": {"chartTimes": "milliseconds", "audioStartMs": 0, "afnOffset": "absent"},
                                "eventPolicy": {"native": ["BPM Change (via sections)"],
                                                "supportedPorts": ["Add Camera Zoom", "Set Camera Zoom",
                                                                   "Change Scroll Speed", "Screen Shake",
                                                                   "Play Animation", "Blammed Lights (Philly Glow)",
                                                                   "Frenemy Song Credit", "minecraftChat", "clearChat",
                                                                   "Image Flash", "Bluescreen", "creditsMC",
                                                                   "Duet Cam", "Change Character (icon swap)"],
                                                "supportedScriptCalls": {}, "portedByConverter": [],
                                                "unknown": "preserved and reported unsupported"},
                                "provenance": {"sourceFormat": "PsychEngine", "sourcePack": source_path.name,
                                               "converter": CONVERTER, "converterVersion": CONVERTER_VERSION}}
    if pack_description:
        manifest["description"] = pack_description
    if icons_map:
        manifest["icons"] = icons_map
    # Character name -> healthicon key, for runtime Change Character icon swaps.
    character_icons: dict[str, str] = {}
    chars_dir = source_path / "characters"
    if chars_dir.is_dir():
        for char_file in sorted(chars_dir.glob("*.json"), key=lambda p: p.name.casefold()):
            try:
                char_data = sources.json(char_file)
            except Exception:
                continue
            if isinstance(char_data, dict) and isinstance(char_data.get("healthicon"), str) and char_data["healthicon"]:
                character_icons[char_file.stem.casefold()] = char_data["healthicon"]
    if character_icons:
        manifest["characterIcons"] = character_icons
    pack_icon = source_path / "pack.png"
    if pack_icon.is_file():
        artifacts["Assets/icon.png"] = (pack_icon, sources.add(pack_icon))
        manifest["icon"] = "Assets/icon.png"
    provenance_files = [sources.files[name] for name in sorted(sources.files)]
    manifest["provenance"]["files"] = provenance_files
    manifest["provenance"]["sha256"] = hashlib.sha256(_json_bytes(provenance_files)).hexdigest()
    artifacts["manifest.json"] = _json_bytes(manifest)
    artifacts["import-report.json"] = _json_bytes({"schema": "pfn-import-report/1", "modId": mod_id,
                                                   "charts": reports, "warnings": warnings,
                                                   "summary": {"songs": len(catalog), "charts": len(reports), "scriptsNotExecuted": len(scripts),
                                                               "opponentNotes": sum(row["stats"]["opponentNotes"] for row in reports),
                                                               "playerNotes": sum(row["stats"]["playerNotes"] for row in reports)}})
    _write_output(output_path, artifacts, mod_id, replace=replace)
    return manifest


def convert_pack(source: str | Path, output: str | Path, mod_id: str, *, replace: bool = False,
                 title: str | None = None, version: str | None = None) -> dict:
    """Build an import transactionally; --replace accepts only verified own output."""
    if not isinstance(mod_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", mod_id) or mod_id in WINDOWS_RESERVED:
        _fail("mod id", "use a portable lowercase id containing letters, digits, '-' or '_'")
    source_path = Path(source).expanduser()
    output_path = Path(output).expanduser()
    if _is_link(source_path) or _is_link(output_path):
        _fail("paths", "source and output must not be links")
    source_path = source_path.resolve()
    output_path = output_path.resolve()
    if source_path == output_path or source_path.is_relative_to(output_path) or output_path.is_relative_to(source_path):
        _fail("paths", "source and output must not overlap; input files are never overwritten")
    if _is_psych_pack(source_path):
        return _convert_psych_pack(source_path, output_path, mod_id, replace=replace, title=title, version=version)
    songs_path = source_path / "songs"
    if not songs_path.is_dir():
        _fail(str(source_path), "expected a Codename pack root containing songs/")
    for path in source_path.rglob("*"):
        if _is_link(path):
            _fail(str(path), "linked source files/directories are unsupported")
    if output_path.exists():
        if not replace:
            _fail(str(output_path), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output_path, mod_id)
    sources = _Sources(source_path)
    pack_meta = _pack_metadata(source_path, sources)
    artifacts: dict[str, Any] = {}
    reports = []
    catalog = []
    warnings = [
        {"code": "scripts-not-executed", "message": "Scripts are inventoried and hashed only. Arbitrary Haxe/HScript/Lua behavior is not imported or executed."},
        {"code": "visual-assets-not-imported", "message": "Stages, full character rigs, dialogue, and shaders are not installed; stage/character names are provenance only. Song healthbar icons and the countdown-gf atlas/sounds are imported as local assets."},
        {"code": "runtime-events-required", "message": "pfnEvents delivers supported-port events and the known beatSwitch/tankShoot callbacks to the local runtime. This converter does not itself implement their visuals or run any scripts."},
        {"code": "local-only", "message": "Paths refer to local files; this import performs no uploads, publishing, network calls, or score submission."},
    ]
    song_ids = set()
    for song_dir in sorted((path for path in songs_path.iterdir() if path.is_dir()), key=lambda path: path.name.casefold()):
        charts_dir = song_dir / "charts"
        if not charts_dir.is_dir():
            warnings.append({"code": "directory-without-charts", "song": song_dir.name, "message": "No charts/ directory; this directory was not treated as a song."})
            continue
        chart_paths = sorted((path for path in charts_dir.iterdir() if path.is_file() and path.suffix.casefold() == ".json"), key=lambda path: path.name.casefold())
        if not chart_paths:
            _fail(str(charts_dir), "no difficulty JSON charts were found")
        metadata_path = song_dir / "meta.json"
        metadata = _object(sources.json(metadata_path), str(metadata_path))
        if "bpm" not in metadata:
            _fail(str(metadata_path), "missing required bpm")
        bpm = _number(metadata["bpm"], f"{metadata_path}.bpm", positive=True)
        song_id = slugify(song_dir.name)
        if song_id in song_ids:
            _fail(str(song_dir), f"song id collision after slug normalization: {song_id}")
        song_ids.add(song_id)
        song_title = _text(metadata.get("displayName", metadata.get("name", song_dir.name)), f"{song_dir.name} title")
        artist = _text(metadata.get("artist", pack_meta["author"]), f"{song_dir.name} artist")
        song = {"id": song_id, "title": song_title, "artist": artist, "bpm": bpm, "sourceBpm": bpm,
                "stage": "", "stageImported": False, "sourceName": song_dir.name,
                "sourceMetadata": metadata_path.relative_to(source_path).as_posix(),
                "difficulties": [], "audio": []}
        external_events = None
        events_path = song_dir / "events.json"
        if events_path.is_file():
            external_data = sources.json(events_path)
            external_events = _array(external_data.get("events") if isinstance(external_data, dict) else external_data, str(events_path))
        difficulty_ids = set()
        for chart_path in chart_paths:
            difficulty_id = slugify(chart_path.stem)
            if difficulty_id in difficulty_ids:
                _fail(str(chart_path), f"difficulty id collision: {difficulty_id}")
            difficulty_ids.add(difficulty_id)
            source_chart = _object(sources.json(chart_path), str(chart_path))
            relative_chart = chart_path.relative_to(source_path).as_posix()
            chart, report = convert_chart(source_chart, metadata, song_id=song_id, title=song_title,
                                          source=relative_chart, extra_events=external_events)
            stage = _text(source_chart.get("stage", ""), f"{relative_chart} stage", empty=True)
            if not song["difficulties"]:
                song["stage"] = stage
                song["bpm"] = chart["song"]["bpm"]
            audio = _audio_for_song(song_dir, metadata, source_chart["strumLines"], song_id,
                                    difficulty_id,
                                    sources, artifacts, report["warnings"])
            chart_name = f"Charts/{song_id}.{difficulty_id}.json"
            chart_bytes = _json_bytes(chart)
            artifacts[chart_name] = chart_bytes
            difficulty = {"id": difficulty_id, "name": chart_path.stem, "chart": chart_name,
                          "audio": audio, "stats": report["stats"], "stage": stage,
                          "bpm": chart["song"]["bpm"], "sourceBpm": bpm,
                          "eventReport": report["eventReport"], "sourceStrumLines": report["sourceStrumLines"],
                          "sourceChars": [{"side": ("L" if line["type"] == 0 else "R") if index < 2 else "GF",
                                           "characters": line.get("characters", [])}
                                          for index, line in enumerate(source_chart["strumLines"])],
                          "source": relative_chart, "sha256": hashlib.sha256(chart_bytes).hexdigest(),
                          "sourceSha256": sources.files[relative_chart]["sha256"], "warnings": report["warnings"]}
            song["difficulties"].append(difficulty)
            if "icon" in metadata:
                song["icon"] = difficulty["icon"] = _text(metadata["icon"], f"{metadata_path} icon")
            if not song["audio"]:
                song["audio"] = audio
            report.update(song=song_id, difficulty=difficulty_id, chart=chart_name)
            reports.append(report)
        declared = metadata.get("difficulties")
        if declared is not None:
            declared_ids = {slugify(_text(item, str(metadata_path))) for item in _array(declared, str(metadata_path))}
            if declared_ids != difficulty_ids:
                warnings.append({"code": "difficulty-metadata-mismatch", "song": song_id,
                                 "message": "Catalog uses actual chart files; metadata difficulty declarations differ.",
                                 "declared": sorted(declared_ids), "found": sorted(difficulty_ids)})
        catalog.append(song)
    if not catalog:
        _fail(str(songs_path), "no importable songs were found")
    scripts = []
    for path in sorted((path for path in source_path.rglob("*") if path.is_file() and path.suffix.casefold() in SCRIPT_EXTENSIONS), key=lambda path: path.relative_to(source_path).as_posix()):
        scripts.append({**sources.add(path), "status": "not-executed", "imported": False})
    manifest = {"schema": SCHEMA, "id": mod_id,
                "title": _text(title if title is not None else pack_meta["title"], "mod title"),
                "version": _text(version if version is not None else pack_meta["version"], "mod version"),
                "artist": pack_meta["author"], "songs": catalog, "scripts": scripts,
                "report": "import-report.json", "warnings": warnings,
                "offsetPolicy": {"chartTimes": "milliseconds", "audioStartMs": 0, "afnOffset": "absent"},
                "eventPolicy": {"native": ["BPM Change"], "supportedPorts": sorted(RUNTIME_EVENTS),
                                "supportedScriptCalls": {"beatSwitch": ["0", "1", "2", "3", "4"], "tankShoot": [""]},
                                "portedByConverter": [], "unknown": "preserved and reported unsupported"},
                "provenance": {"sourceFormat": "Codename", "sourcePack": source_path.name,
                               "converter": CONVERTER, "converterVersion": CONVERTER_VERSION}}
    if pack_meta.get("description"):
        manifest["description"] = pack_meta["description"]
    icon_name = pack_meta.get("icon", "icon.png").replace("\\", "/")
    if not _safe_output_name(icon_name):
        _fail("pack icon", "expected a relative path inside the source pack")
    icon_path = source_path / icon_name
    if icon_path.is_file():
        destination = f"Assets/icon{icon_path.suffix.lower()}"
        artifacts[destination] = (icon_path, sources.add(icon_path))
        manifest["icon"] = destination
    # Character head icons from the UI/icons atlas (the images/UI/healthbars
    # PNGs are bar frames, not heads). Crop each character's first frame to a
    # standalone PNG; the loader picks per song by metadata icon, then by
    # opponent character name.
    icons_atlas_png = source_path / "images" / "UI" / "icons.png"
    icons_atlas_xml = source_path / "images" / "UI" / "icons.xml"
    icon_sizes: dict[str, tuple[int, int]] = {}
    if icons_atlas_png.is_file() and icons_atlas_xml.is_file():
        atlas_entry = sources.add(icons_atlas_png)
        sources.add(icons_atlas_xml)
        try:
            atlas_xml_text = icons_atlas_xml.read_text(encoding="utf-8", errors="strict")
            cropped_icons = _crop_icon_frames(icons_atlas_png.read_bytes(), atlas_xml_text)
        except (OSError, UnicodeDecodeError):
            cropped_icons = {}
        icons_map: dict[str, str] = {}
        for stem in sorted(cropped_icons, key=str.casefold):
            destination = f"Assets/Icons/{stem}.png"
            artifacts[destination] = cropped_icons[stem]
            icons_map[stem] = destination
            icon_sizes[destination] = _png_size_from_bytes(cropped_icons[stem]) or (150, 150)
        _ = atlas_entry
        if icons_map:
            manifest["icons"] = icons_map
            lower_icons = {name.casefold(): dest for name, dest in icons_map.items()}
            for song in catalog:
                candidates: list[str] = []
                if isinstance(song.get("icon"), str):
                    candidates.append(song["icon"])
                for difficulty in song.get("difficulties", []):
                    for side_entry in difficulty.get("sourceChars", []):
                        if side_entry.get("side") == "L":
                            characters = side_entry.get("characters", [])
                            if characters:
                                candidates.append(str(characters[0]))
                    break
                resolved = next((lower_icons[c.casefold()] for c in candidates if c.casefold() in lower_icons), None)
                if resolved is not None:
                    song["iconPath"] = resolved
                    if resolved in icon_sizes:
                        song["iconWidth"], song["iconHeight"] = icon_sizes[resolved]
                    for difficulty in song.get("difficulties", []):
                        difficulty["iconPath"] = resolved
                        if resolved in icon_sizes:
                            difficulty["iconWidth"], difficulty["iconHeight"] = icon_sizes[resolved]
    # Countdown-gf presentation (atlas + sounds). The pack's HScript is not
    # executed; only its already-authored atlas frames and sounds are copied,
    # with SubTexture prefixes remapped for Afternight's countdown sprite.
    countdown_png = source_path / "images" / "characters" / "countdown" / "gf.png"
    countdown_xml = source_path / "images" / "characters" / "countdown" / "gf.xml"
    countdown_sounds = source_path / "sounds" / "countdon"
    sound_files = {label: countdown_sounds / filename for label, filename in
                   (("three", "3.ogg"), ("two", "2.ogg"), ("one", "1.ogg"), ("go", "go.ogg"))}
    if countdown_png.is_file() and countdown_xml.is_file() and all(p.is_file() for p in sound_files.values()):
        artifacts["Assets/Countdown/gf.png"] = (countdown_png, sources.add(countdown_png))
        artifacts["Assets/Countdown/gf.xml"] = (countdown_xml, sources.add(countdown_xml))
        xml_text = countdown_xml.read_text(encoding="utf-8", errors="strict")
        artifacts["Assets/Countdown/gf-afternight.xml"] = _afternight_countdown_xml(xml_text).encode("utf-8")
        cropped_steps = _crop_icon_frames(countdown_png.read_bytes(), xml_text)
        # The go animation starts still holding the "1" sign (go0001); use a
        # later frame where the GO! sign is actually up for the static step.
        go_match = re.search(r'<SubTexture\s+[^>]*name="go0005"[^>]*/>', xml_text)
        if go_match:
            go_tag = go_match.group(0).replace('name="go0005"', 'name="go0001"')
            go_cropped = _crop_icon_frames(countdown_png.read_bytes(), go_tag)
            if "go" in go_cropped:
                cropped_steps["go"] = go_cropped["go"]
        countdown_manifest: dict[str, Any] = {
            "atlas": "Assets/Countdown/gf.png",
            "xml": "Assets/Countdown/gf.xml",
            "afternightXml": "Assets/Countdown/gf-afternight.xml",
            "sounds": {},
            "note": "countdownStuff.hx was not executed; its gf atlas/sounds are presented through Afternight's countdown steps.",
        }
        for label, sound_path in sound_files.items():
            destination = f"Assets/Countdown/sounds/{sound_path.name}"
            artifacts[destination] = (sound_path, sources.add(sound_path))
            countdown_manifest["sounds"][label] = destination
        # Capture every step into one bigger same-size box without moving
        # the characters: pad each full frame by a uniform margin into a
        # common canvas larger than the biggest frame. Every step PNG ends
        # up identical in dimensions, and each frame's pixels stay exactly
        # where they were in the source frame relative to one another.
        decoded_steps: dict[str, tuple[int, int, bytearray]] = {}
        for label, data in cropped_steps.items():
            dec = _read_png_rgba(data)
            if dec is not None:
                decoded_steps[label] = dec
        if decoded_steps:
            pad = 96
            common_w = max(w for w, _h, _p in decoded_steps.values()) + pad * 2
            common_h = max(h for _w, h, _p in decoded_steps.values()) + pad * 2
            for label, (w, h, pixels) in decoded_steps.items():
                canvas = bytearray(common_w * common_h * 4)
                for row in range(h):
                    src = row * w * 4
                    dst = ((row + pad) * common_w + pad) * 4
                    canvas[dst:dst + w * 4] = pixels[src:src + w * 4]
                cropped_steps[label] = _write_png_rgba(common_w, common_h, bytes(canvas))
        steps_map: dict[str, str] = {}
        for label in ("three", "two", "one", "go"):
            if label in cropped_steps:
                destination = f"Assets/Countdown/steps/{label}.png"
                artifacts[destination] = cropped_steps[label]
                steps_map[label] = destination
        if steps_map:
            countdown_manifest["steps"] = steps_map
        manifest["countdown"] = countdown_manifest
    provenance_files = [sources.files[name] for name in sorted(sources.files)]
    manifest["provenance"]["files"] = provenance_files
    manifest["provenance"]["sha256"] = hashlib.sha256(_json_bytes(provenance_files)).hexdigest()
    artifacts["manifest.json"] = _json_bytes(manifest)
    artifacts["import-report.json"] = _json_bytes({"schema": "pfn-import-report/1", "modId": mod_id,
                                                  "charts": reports, "warnings": warnings,
                                                  "summary": {"songs": len(catalog), "charts": len(reports), "scriptsNotExecuted": len(scripts),
                                                              "opponentNotes": sum(row["stats"]["opponentNotes"] for row in reports),
                                                              "playerNotes": sum(row["stats"]["playerNotes"] for row in reports)}})
    _write_output(output_path, artifacts, mod_id, replace=replace)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    convert = commands.add_parser("convert", help="convert a Codename pack without running its scripts")
    convert.add_argument("pack", type=Path)
    convert.add_argument("--output", type=Path, required=True)
    convert.add_argument("--id", dest="mod_id", required=True)
    convert.add_argument("--title")
    convert.add_argument("--version")
    convert.add_argument("--replace", action="store_true", help="replace only verified, unchanged output owned by this importer")
    args = parser.parse_args(argv)
    try:
        manifest = convert_pack(args.pack, args.output, args.mod_id, replace=args.replace,
                                title=args.title, version=args.version)
    except (ImportValidationError, OSError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 2
    chart_count = sum(len(song["difficulties"]) for song in manifest["songs"])
    print(f"Imported {len(manifest['songs'])} songs / {chart_count} charts to {args.output}")
    print(f"Manifest: {args.output / 'manifest.json'} ({SCHEMA}); review {args.output / 'import-report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
