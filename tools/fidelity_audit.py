#!/usr/bin/env python3
"""Build a source-fidelity inventory from rehearsal manifests and import evidence.

This deliberately reads source text as inert data. It never imports or runs a
source script. Outputs are the fidelity audit JSON and Markdown documents.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCES = Path(
    r"C:\Users\Administrator\Desktop\Referencesandmods\(Zipped) Mods\extracted"
)
CALLBACKS = (
    "onCreate",
    "onCreatePost",
    "onUpdate",
    "onUpdatePost",
    "onStepHit",
    "onBeatHit",
    "onEvent",
    "goodNoteHit",
    "opponentNoteHit",
    "noteMiss",
    "onTimerCompleted",
    "onTweenCompleted",
    "onMoveCamera",
    "onGameOver",
    "onEndSong",
)
SCRIPT_INTEREST = re.compile(
    r"(?:custom_events|custom_notetypes|stages|/data/|\\data\\|\.stahen$)", re.I
)
COMMON_EVENTS = {
    "add camera zoom",
    "set camera zoom",
    "set cam zoom",
    "change scroll speed",
    "screen shake",
    "hey!",
    "play animation",
    "alt idle animation",
    "change character",
    "philly glow",
    "blammed lights",
    "bpm change",
    "camera movement",
    "camera follow pos",
    "camera set target",
    "camera switch",
    "camera zoom tween",
}
RUNTIME_GAMEPLAY_KEYS = {"drain", "resetHealth", "gainLimit", "custard", "spaceHeal"}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


class SourceIndex:
    def __init__(self, roots: list[Path]):
        self.roots = [path.resolve() for path in roots if path.is_dir()]
        self.by_name: dict[str, list[Path]] = defaultdict(list)
        for root in self.roots:
            for path in root.rglob("*"):
                if path.is_file():
                    self.by_name[path.name.casefold()].append(path)

    def resolve(self, relative: str | None, expected_hash: str | None = None) -> Path | None:
        if not relative:
            return None
        clean = relative.replace("\\", "/").lstrip("/")
        parts = [part for part in clean.split("/") if part and part != "."]
        candidates: list[Path] = []
        for root in self.roots:
            direct = root.joinpath(*parts)
            if direct.is_file():
                candidates.append(direct)
        if parts:
            suffix = "/".join(parts).casefold()
            for path in self.by_name.get(parts[-1].casefold(), []):
                rels = [path.as_posix().casefold()]
                for root in self.roots:
                    try:
                        rels.append(path.relative_to(root).as_posix().casefold())
                    except ValueError:
                        pass
                if any(item == suffix or item.endswith("/" + suffix) for item in rels):
                    candidates.append(path)
        candidates = list(dict.fromkeys(candidates))
        if expected_hash:
            for path in candidates:
                try:
                    if sha256(path) == expected_hash:
                        return path
                except OSError:
                    continue
        return candidates[0] if candidates else None


def walk_note_types(value: Any) -> tuple[list[str], Counter[str]]:
    declared: list[str] = []
    used: Counter[str] = Counter()

    def visit(node: Any, key: str = "") -> None:
        if isinstance(node, dict):
            for child_key, child in node.items():
                if child_key.casefold() == "notetypes" and isinstance(child, list):
                    for item in child:
                        if isinstance(item, str):
                            declared.append(item)
                        elif isinstance(item, dict):
                            name = item.get("name") or item.get("id") or item.get("type")
                            if name is not None:
                                declared.append(str(name))
                if child_key.casefold() in {"notetype", "note_type"} and child not in (None, "", 0, "0"):
                    used[str(child)] += 1
                if child_key.casefold() == "sectionnotes" and isinstance(child, list):
                    for note in child:
                        if isinstance(note, list) and len(note) > 3:
                            note_type = note[3]
                            if note_type not in (None, "", 0, "0", "Normal", "normal"):
                                used[str(note_type)] += 1
                        elif isinstance(note, dict):
                            note_type = note.get("noteType", note.get("note_type"))
                            if note_type not in (None, "", 0, "0", "Normal", "normal"):
                                used[str(note_type)] += 1
                if child_key.casefold() == "strumlines" and isinstance(child, list):
                    for line in child:
                        if not isinstance(line, dict):
                            continue
                        for note in line.get("notes", []) if isinstance(line.get("notes", []), list) else []:
                            if not isinstance(note, dict):
                                continue
                            note_type = note.get("type", 0)
                            if note_type not in (None, 0, "0", ""):
                                try:
                                    type_index = int(note_type)
                                except (ValueError, TypeError):
                                    used[str(note_type)] += 1
                                else:
                                    used[f"type-index:{type_index}"] += 1
                visit(child, child_key)
        elif isinstance(node, list):
            for child in node:
                visit(child, key)

    visit(value)
    return sorted(set(declared), key=str.casefold), used


def chart_note_type_histogram(chart: Any) -> Counter[str]:
    histogram: Counter[str] = Counter()
    if not isinstance(chart, dict):
        return histogram
    song = chart.get("song")
    if not isinstance(song, dict):
        return histogram
    for section in song.get("notes", []) if isinstance(song.get("notes", []), list) else []:
        if not isinstance(section, dict):
            continue
        for note in section.get("sectionNotes", []) if isinstance(section.get("sectionNotes", []), list) else []:
            if isinstance(note, list) and len(note) > 3 and note[3] not in (None, "", 0, "0", "Normal", "normal"):
                histogram[str(note[3])] += 1
    return histogram


def source_event_samples(report_chart: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in report_chart.get("sourceEvents", []):
        name = str(event.get("name") or "")
        sample = {key: event.get(key) for key in ("time", "params") if key in event}
        samples[name].append(sample)
    return samples


def static_script_info(script: dict[str, Any], index: SourceIndex) -> dict[str, Any]:
    path = index.resolve(script.get("path"), script.get("sha256"))
    callbacks: list[str] = []
    source_hash_match: bool | None = None
    if path is not None:
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            callbacks = [name for name in CALLBACKS if re.search(rf"\b{re.escape(name)}\b", text)]
            source_hash_match = sha256(path) == script.get("sha256")
        except OSError:
            pass
    return {
        "path": script.get("path"),
        "sha256": script.get("sha256"),
        "sourceResolved": path is not None,
        "sourceHashMatchesManifest": source_hash_match,
        "status": script.get("status", "not-executed"),
        "imported": bool(script.get("imported", False)),
        "staticCallbackMarkers": callbacks,
        "callbackMarkerMethod": "literal-name scan only; not parsed or executed",
        "reviewCandidate": bool(callbacks) or bool(SCRIPT_INTEREST.search(str(script.get("path", "")))),
    }


def media_ref(path: str | None, pack_dir: Path) -> dict[str, Any]:
    if not path:
        return {"path": path, "present": False}
    disk_path = pack_dir / path
    return {"path": path, "present": disk_path.is_file(), "bytes": disk_path.stat().st_size if disk_path.is_file() else None}


def scene_summary(difficulty: dict[str, Any], pack_dir: Path) -> dict[str, Any]:
    scene = difficulty.get("scene") or {}
    cues = scene.get("cues") or []
    media_cues = difficulty.get("mediaCues") or []
    return {
        "stage": difficulty.get("stage"),
        "sceneLayerCount": len(scene.get("layers") or []),
        "sceneLayers": [media_ref(layer.get("path"), pack_dir) for layer in scene.get("layers") or []],
        "sceneCueCount": len(cues),
        "sceneCues": [
            {
                **{key: cue.get(key) for key in ("time", "end", "kind", "preRoll", "titleCard", "audio", "text") if key in cue},
                "media": media_ref(cue.get("path"), pack_dir),
            }
            for cue in cues
        ],
        "mediaCueCount": len(media_cues),
        "mediaCues": [
            {
                **{key: cue.get(key) for key in ("time", "end", "kind", "type", "preRoll", "event", "name", "text", "subtitle") if key in cue},
                "media": media_ref(cue.get("path") or cue.get("asset"), pack_dir),
            }
            for cue in media_cues
        ],
    }


def route_scripts(event_name: str, song_id: str, scripts: list[dict[str, Any]]) -> list[str]:
    event_key = norm(event_name)
    song_key = norm(song_id)
    matches = []
    for script in scripts:
        path = str(script.get("path", ""))
        stem_key = norm(Path(path).stem)
        song_match = song_key and song_key in norm(path)
        event_match = event_key and (stem_key == event_key or event_key in stem_key or stem_key in event_key)
        if event_match or (song_match and script.get("staticCallbackMarkers")):
            matches.append(path)
    return matches[:12]


def event_inventory(
    difficulty: dict[str, Any], report_chart: dict[str, Any], song_id: str, scripts: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    samples = source_event_samples(report_chart)
    output = []
    for event in difficulty.get("eventReport", []):
        name = str(event.get("name") or "")
        status = str(event.get("status") or "unclassified")
        sample_limit = 999 if name.casefold() == "set property" else 8
        samples_for_event = samples.get(name, [])[:sample_limit] if status != "native" else []
        output.append(
            {
                "name": name,
                "count": event.get("count", 0),
                "status": status,
                "delivery": event.get("delivery"),
                "deliveries": event.get("deliveries", {}),
                "portTarget": event.get("portTarget"),
                "reason": event.get("reason"),
                "customEvent": name.casefold() not in COMMON_EVENTS and name != "",
                "sourceSamples": samples_for_event,
                "sourceScriptCandidates": route_scripts(name, song_id, scripts),
            }
        )
    return output


def build_audit(packs_dir: Path, source_roots: list[Path], runtime_path: Path) -> dict[str, Any]:
    source_index = SourceIndex(source_roots)
    runtime_text = runtime_path.read_text(encoding="utf-8-sig", errors="replace") if runtime_path.is_file() else ""
    packs: list[dict[str, Any]] = []
    report_difficulties: list[dict[str, Any]] = []

    for manifest_path in sorted(packs_dir.glob("*/manifest.json"), key=lambda item: item.parent.name.casefold()):
        manifest = read_json(manifest_path)
        pack_dir = manifest_path.parent
        import_report_path = pack_dir / "import-report.json"
        import_report = read_json(import_report_path) if import_report_path.is_file() else {}
        report_by_source = {str(item.get("source")): item for item in import_report.get("charts", [])}
        scripts = [static_script_info(script, source_index) for script in manifest.get("scripts", [])]
        source_format = (manifest.get("provenance") or {}).get("sourceFormat")
        songs_out = []

        for song in manifest.get("songs", []):
            song_id = str(song.get("id") or song.get("title") or "")
            difficulties_out = []
            presentation = song.get("presentation") or {}
            credits = song.get("credits")
            for difficulty in song.get("difficulties", []):
                source_chart = str(difficulty.get("source") or "")
                imported_chart = str(difficulty.get("chart") or "")
                report_chart = report_by_source.get(source_chart, {})
                original_path = source_index.resolve(source_chart, difficulty.get("sourceSha256"))
                declared_note_types: list[str] = []
                used_note_types: Counter[str] = Counter()
                source_chart_error = None
                if original_path is not None:
                    try:
                        declared_note_types, used_note_types = walk_note_types(read_json(original_path))
                    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                        source_chart_error = type(exc).__name__
                else:
                    source_chart_error = "source-chart-not-resolved"

                event_rows = event_inventory(difficulty, report_chart, song_id, scripts)
                status_counts = Counter(row["status"] for row in event_rows)
                custom_rows = [row for row in event_rows if row["customEvent"]]
                gameplay = difficulty.get("gameplay") or {}
                gameplay_rows = []
                for key, value in sorted(gameplay.items()):
                    code_reference = bool(re.search(rf"\b(?:ctx\.gameplay|rules)\.{re.escape(key)}\b", runtime_text))
                    gameplay_rows.append(
                        {
                            "key": key,
                            "value": value,
                            "currentLoaderCodeReference": code_reference,
                            "implementationEvidence": "source-reference" if code_reference else "no-direct-key-reference-found",
                            "liveVerified": False,
                        }
                    )
                audio = [
                    {
                        **{key: item.get(key) for key in ("name", "role", "volume", "sha256", "bytes") if key in item},
                        **media_ref(item.get("path"), pack_dir),
                    }
                    for item in difficulty.get("audio", [])
                ]
                subtitle_related = [
                    row["name"] or "<blank>"
                    for row in event_rows
                    if re.search(r"lyric|subtitle|caption|chat|text|credit|intro", row["name"], re.I)
                ]
                scene = scene_summary(difficulty, pack_dir)
                scene["stage"] = difficulty.get("stage") or song.get("stage")
                imported_chart_path = pack_dir / imported_chart
                imported_chart_hash_matches = None
                imported_note_types: Counter[str] = Counter()
                if imported_chart_path.is_file() and difficulty.get("sha256"):
                    imported_chart_hash_matches = sha256(imported_chart_path) == difficulty.get("sha256")
                if imported_chart_path.is_file():
                    try:
                        imported_note_types = chart_note_type_histogram(read_json(imported_chart_path))
                    except (OSError, UnicodeError, json.JSONDecodeError):
                        pass
                source_script_paths = [
                    script["path"]
                    for script in scripts
                    if norm(song_id) and norm(song_id) in norm(str(script.get("path", ""))) and script["staticCallbackMarkers"]
                ]
                pack_countdown = manifest.get("countdown")
                countdown_assets = []
                if isinstance(pack_countdown, dict):
                    for group in ("steps", "sounds"):
                        for label, path in (pack_countdown.get(group) or {}).items():
                            if path:
                                countdown_assets.append({"group": group, "label": label, **media_ref(path, pack_dir)})
                    for field in ("atlas", "xml", "afternightXml"):
                        path = pack_countdown.get(field)
                        if path:
                            countdown_assets.append({"group": field, **media_ref(path, pack_dir)})
                sprite_refs = [media_ref(item.get("path"), pack_dir) for item in presentation.get("sprites", [])]
                unsupported = [row for row in event_rows if row["status"] in {"unsupported", "ignored", "preview-only", "counted-noop"}]
                partial = [row for row in event_rows if row["status"] == "partial-port"]
                record = {
                    "pack": pack_dir.name,
                    "modId": manifest.get("id"),
                    "songId": song_id,
                    "songTitle": song.get("title"),
                    "difficultyId": difficulty.get("id"),
                    "difficultyName": difficulty.get("name"),
                    "stage": difficulty.get("stage") or song.get("stage"),
                    "stageImported": difficulty.get("stageImported", song.get("stageImported")),
                    "sourceFormat": source_format,
                    "sourceChart": source_chart,
                    "sourceChartResolved": original_path is not None,
                    "sourceChartHashMatchesManifest": sha256(original_path) == difficulty.get("sourceSha256") if original_path and difficulty.get("sourceSha256") else None,
                    "sourceChartReadIssue": source_chart_error,
                    "importedChart": imported_chart,
                    "importedChartHashMatchesManifest": imported_chart_hash_matches,
                    "noteTypes": {
                        "declaredInSource": declared_note_types,
                        "observedNonDefaultInSource": dict(sorted(used_note_types.items())),
                        "observedNonDefaultInImportedChart": dict(sorted(imported_note_types.items())),
                        "converterWarning": next(
                            (warning for warning in difficulty.get("warnings", []) if warning.get("code") == "unused-note-types"),
                            None,
                        ),
                    },
                    "notes": {
                        "opponent": (difficulty.get("stats") or {}).get("opponentNotes"),
                        "player": (difficulty.get("stats") or {}).get("playerNotes"),
                        "holds": (difficulty.get("stats") or {}).get("holds"),
                        "sourceStrumLines": difficulty.get("sourceStrumLines", []),
                    },
                    "events": event_rows,
                    "customEvents": custom_rows,
                    "eventRouteCounts": dict(sorted(status_counts.items())),
                    "nativeEffects": (difficulty.get("stats") or {}).get("nativeEffects"),
                    "scriptedEffects": report_chart.get("scriptedEffects"),
                    "cameraCues": (difficulty.get("stats") or {}).get("cameraCues"),
                    "scheduledEventCount": (difficulty.get("stats") or {}).get("events"),
                    "sourceEventRecordCount": len(report_chart.get("sourceEvents", [])),
                    "gameplayRules": gameplay_rows,
                    "audio": audio,
                    "credits": {
                        "songMetadataPresent": bool(credits),
                        "songMetadata": credits,
                        "creditEventCount": sum(row["count"] or 0 for row in event_rows if "credit" in row["name"].casefold()),
                    },
                    "countdown": {
                        "packCountdownDefined": isinstance(pack_countdown, dict),
                        "metadata": pack_countdown,
                        "songOverride": song.get("countdown"),
                        "referencedAssets": countdown_assets,
                    },
                    "presentation": {
                        "mode": presentation.get("mode"),
                        "background": presentation.get("background"),
                        "hideCharacters": presentation.get("hideCharacters"),
                        "sprites": sprite_refs,
                        "spriteAssetCount": len(sprite_refs),
                    },
                    "sceneAndMedia": scene,
                    "subtitleOrTextEventNames": sorted(set(subtitle_related), key=str.casefold),
                    "songSpecificCallbackScriptCandidates": sorted(set(source_script_paths), key=str.casefold),
                    "converterWarnings": difficulty.get("warnings", []),
                    "fidelityGaps": {
                        "unsupportedIgnoredPreviewOrNoop": unsupported,
                        "partialPorts": partial,
                    },
                    "liveVerification": "not-inferred-from-manifest-or-converter",
                }
                difficulties_out.append(record)
                report_difficulties.append(record)

            songs_out.append(
                {
                    "id": song_id,
                    "title": song.get("title"),
                    "stage": song.get("stage"),
                    "credits": credits,
                    "presentation": presentation,
                    "difficulties": difficulties_out,
                }
            )

        script_callback_candidates = [script for script in scripts if script["reviewCandidate"]]
        packs.append(
            {
                "pack": pack_dir.name,
                "modId": manifest.get("id"),
                "title": manifest.get("title"),
                "sourcePack": (manifest.get("provenance") or {}).get("sourcePack"),
                "sourceFormat": source_format,
                "converter": (manifest.get("provenance") or {}).get("converter"),
                "converterVersion": (manifest.get("provenance") or {}).get("converterVersion"),
                "difficultyCount": sum(len(song["difficulties"]) for song in songs_out),
                "countdown": manifest.get("countdown"),
                "creditsMetadata": manifest.get("credits"),
                "sourceScripts": {
                    "total": len(scripts),
                    "allMarkedNotExecutedOrNotImported": all(not item["imported"] for item in scripts),
                    "callbackOrStageReviewCandidates": len(script_callback_candidates),
                    "sourceResolutionCount": sum(bool(item["sourceResolved"]) for item in scripts),
                    "hashMatchCount": sum(item["sourceHashMatchesManifest"] is True for item in scripts),
                    "callbackOrStageReviewCandidatePaths": script_callback_candidates,
                    "all": scripts,
                },
                "songs": songs_out,
            }
        )

    route_totals: Counter[str] = Counter()
    event_name_counts: Counter[str] = Counter()
    custom_event_counts: Counter[str] = Counter()
    unsupported_difficulties = 0
    partial_difficulties = 0
    for diff in report_difficulties:
        route_totals.update(diff["eventRouteCounts"])
        event_name_counts.update({row["name"]: row["count"] or 0 for row in diff["events"]})
        custom_event_counts.update({row["name"]: row["count"] or 0 for row in diff["customEvents"]})
        unsupported_difficulties += bool(diff["fidelityGaps"]["unsupportedIgnoredPreviewOrNoop"])
        partial_difficulties += bool(diff["fidelityGaps"]["partialPorts"])

    all_difficulties = [
        difficulty
        for pack in packs
        for song in pack["songs"]
        for difficulty in song["difficulties"]
    ]
    all_scripts = [script for pack in packs for script in pack["sourceScripts"]["all"]]
    runtime_version = re.search(r'\bVERSION\s*=\s*"([^"]+)"', runtime_text)

    return {
        "schema": "pfn-fidelity-audit/1",
        "scope": {
            "packsDirectory": str(packs_dir),
            "sourceRoots": [str(path) for path in source_roots if path.is_dir()],
            "runtimeSource": str(runtime_path),
            "runtimeVersion": runtime_version.group(1) if runtime_version else None,
            "runtimeSourceSha256": sha256(runtime_path),
            "manifestCount": len(packs),
            "difficultyCount": len(report_difficulties),
            "sourceScriptsNeverExecuted": True,
            "sourceScriptExecutionScope": "Importer, audit generator and Afternight loader. Separately running a supplied original release is behavior-reference work, not imported script execution.",
            "liveVerificationPolicy": "Only named, versioned playback observations in HANDOFF.md and their referenced evidence records count as live evidence. Presence, converter status, source hash, Studio chart starts, and static code references are not live behavior proof.",
        },
        "summary": {
            "packs": len(packs),
            "songs": sum(len(pack["songs"]) for pack in packs),
            "difficulties": len(report_difficulties),
            "sourceChartsResolved": sum(diff["sourceChartResolved"] for diff in all_difficulties),
            "sourceChartHashesVerified": sum(diff["sourceChartHashMatchesManifest"] is True for diff in all_difficulties),
            "importedChartHashesVerified": sum(diff["importedChartHashMatchesManifest"] is True for diff in all_difficulties),
            "sourceScripts": len(all_scripts),
            "sourceScriptsResolved": sum(script["sourceResolved"] for script in all_scripts),
            "sourceScriptHashesVerified": sum(script["sourceHashMatchesManifest"] is True for script in all_scripts),
            "chartsWithDeclaredCustomNoteTypes": sum(bool(diff["noteTypes"]["declaredInSource"]) for diff in all_difficulties),
            "chartsWithObservedNonDefaultNoteTypes": sum(bool(diff["noteTypes"]["observedNonDefaultInSource"]) for diff in all_difficulties),
            "chartsWithObservedNonDefaultNoteTypesInBuiltChart": sum(bool(diff["noteTypes"]["observedNonDefaultInImportedChart"]) for diff in all_difficulties),
            "eventRouteCountsAcrossDifficultyEventTypes": dict(sorted(route_totals.items())),
            "difficultiesWithUnsupportedIgnoredPreviewOrNoopRoutes": unsupported_difficulties,
            "difficultiesWithPartialPorts": partial_difficulties,
            "customEventOccurrenceCountsByName": dict(sorted(custom_event_counts.items(), key=lambda item: item[0].casefold())),
        },
        "packs": packs,
    }


def md_cell(value: Any) -> str:
    text = str(value if value is not None else "-")
    return text.replace("|", "\\|").replace("\n", " ")


def event_label(row: dict[str, Any]) -> str:
    name = row["name"] or "<blank>"
    count = row.get("count", 0)
    status = row.get("status", "unclassified")
    route = row.get("portTarget") or row.get("delivery") or "no-route-recorded"
    reason = row.get("reason")
    suffix = f" ({reason})" if reason else ""
    return f"{name} ×{count} [{status}; {route}]{suffix}"


def markdown(audit: dict[str, Any]) -> str:
    summary = audit["summary"]
    runtime_source = Path(audit["scope"]["runtimeSource"])
    runtime_argument = runtime_source.relative_to(ROOT).as_posix() if runtime_source.is_relative_to(ROOT) else runtime_source.as_posix()
    runtime_option = f' --runtime "{runtime_argument}"' if runtime_source != ROOT / "runtime" / "fnfmodtest_loader.luau" else ""
    lines = [
        "# Source-fidelity audit",
        "",
        f"Inventory generated from {summary['packs']} rehearsal-pack manifests, {summary['songs']} songs and {summary['difficulties']} difficulty charts.",
        "",
        "## Evidence and limits",
        "",
        "- The inventory reads the built manifests, chart files, import reports and source file hashes. When a source chart is available, the generator checks its declared and observed custom note types and confirms source hashes. Source script text is only scanned for literal callback-name markers. No imported Lua, HScript, Haxe or Stahen source is executed.",
        "- Converter labels (`native`, `supported-port`, `partial-port`, `unsupported`, `ignored`, `preview-only`, `counted-noop`, `source-noop`) describe conversion/import routing, not proof that an event worked in Afternight. `native` means the converter routes it to an engine event slot; it is not a live result. `partial-port` is explicitly approximate. `preview-only` is not a runtime port. `source-noop` means the reviewed source handler itself does nothing.",
        "- Current loader references are source inspection only. Gameplay rule keys with a code reference are not thereby proven in a live session. Unsupported or partially translated `Set Property` calls are listed by original property and value in the JSON evidence samples.",
        f"- Inspected loader: `{runtime_argument}`, version {audit['scope']['runtimeVersion']}, SHA-256 `{audit['scope']['runtimeSourceSha256']}`. This identifies the source used for code references; it does not validate later working edits.",
        "- Imported script inventories show `not-executed`/`imported=false`. Callback markers do not establish that a callback ran or that every callback has been found. Candidate source-handler links are filename/path matches, not semantic proof.",
        "- Text-related event names, explicit cue text fields and credit metadata are inventoried where present. Dynamic script-generated subtitles are not extracted by this static scan; video/audio was not transcribed or OCR-scanned.",
        "- The live verification ledger below points to the project handoff and recorded checks. Do not extend those observations to other songs, difficulties, later source changes, or full event fidelity.",
        f"- Machine-readable detail: [`fidelity-audit.json`](fidelity-audit.json). Rebuild with `python -B tools/fidelity_audit.py{runtime_option}` from the repository root. The script uses only the Python standard library.",
        "",
        "## Aggregate counts",
        "",
        f"- Event conversion-route rows across difficulty charts: `{json.dumps(summary['eventRouteCountsAcrossDifficultyEventTypes'], ensure_ascii=False, sort_keys=True)}`.",
        f"- Difficulties containing at least one unsupported, ignored, preview-only or counted-noop event: {summary['difficultiesWithUnsupportedIgnoredPreviewOrNoopRoutes']}.",
        f"- Difficulties containing at least one partial-port event: {summary['difficultiesWithPartialPorts']}.",
        f"- Source chart files resolved and source hashes confirmed: {summary['sourceChartsResolved']}/{summary['difficulties']}; built chart hashes confirmed: {summary['importedChartHashesVerified']}/{summary['difficulties']}.",
        f"- Source scripts inventoried: {summary['sourceScripts']}; resolved and hash-confirmed: {summary['sourceScriptsResolved']}/{summary['sourceScripts']} and {summary['sourceScriptHashesVerified']}/{summary['sourceScripts']}.",
        f"- Source charts with declared custom note-type definitions: {summary['chartsWithDeclaredCustomNoteTypes']}; with observed non-default values: {summary['chartsWithObservedNonDefaultNoteTypes']}; built charts retaining non-default note type labels: {summary['chartsWithObservedNonDefaultNoteTypesInBuiltChart']}. See each chart's JSON evidence for names and counts.",
        "- These counts are coverage indicators, not a fidelity score. Event counts are per event name in each difficulty, not unique source event occurrences across all packs.",
        "",
        "## Per-difficulty inventory",
        "",
        "Each row reports note counts, imported event routes, gameplay rule keys, media and presentation evidence. The JSON carries source samples, event parameters, cue paths, hash checks and complete script inventories.",
        "",
    ]
    for pack in audit["packs"]:
        lines.extend(
            [
                f"### {pack['pack']} ({pack['title']})",
                "",
                f"Source: `{pack.get('sourcePack')}` ({pack.get('sourceFormat')}); converter `{pack.get('converter')}` {pack.get('converterVersion')}; {pack['difficultyCount']} difficulty charts.",
                f"Source scripts: {pack['sourceScripts']['total']} inventoried; {pack['sourceScripts']['callbackOrStageReviewCandidates']} callback/stage review candidates by static name scan; {pack['sourceScripts']['sourceResolutionCount']} resolved and {pack['sourceScripts']['hashMatchCount']} source hashes match the manifest. All scripts remain marked not imported / not executed.",
                "",
                "| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |",
                "| --- | ---: | --- | --- | --- | --- |",
            ]
        )
        for song in pack["songs"]:
            for diff in song["difficulties"]:
                notes = diff["notes"]
                routes = "; ".join(event_label(row) for row in diff["events"]) or "none reported"
                note_types = diff["noteTypes"]
                type_parts = [f"declared {name}" for name in note_types["declaredInSource"]]
                type_parts.extend(
                    f"source {name} ×{count} -> built {note_types['observedNonDefaultInImportedChart'].get(name, 0)}"
                    for name, count in note_types["observedNonDefaultInSource"].items()
                )
                note_type_label = "; ".join(type_parts) or "no non-default type observed"
                gameplay = ", ".join(
                    f"{row['key']} ({'loader source reference' if row['currentLoaderCodeReference'] else 'no direct loader reference'})"
                    for row in diff["gameplayRules"]
                ) or "no manifest rules"
                media = diff["sceneAndMedia"]
                countdown = diff["countdown"]
                countdown_refs = countdown["referencedAssets"]
                countdown_present = sum(item["present"] for item in countdown_refs)
                countdown_label = (
                    f"pack metadata, assets {countdown_present}/{len(countdown_refs)} present"
                    if countdown["packCountdownDefined"]
                    else "no pack-specific metadata"
                )
                if countdown.get("songOverride"):
                    countdown_label += f", song override {countdown['songOverride']}"
                media_label = (
                    f"countdown={countdown_label}; stage={diff.get('stage') or '-'}; layers={media['sceneLayerCount']}; scene cues={media['sceneCueCount']}; media cues={media['mediaCueCount']}; "
                    f"text-named events={','.join(diff['subtitleOrTextEventNames']) or 'none identified'}; "
                    f"presentation={diff['presentation'].get('mode') or '-'} ({diff['presentation']['spriteAssetCount']} sprites); "
                    f"audio={len(diff['audio'])}; credits={'metadata' if diff['credits']['songMetadataPresent'] else 'no song metadata'}, credit events={diff['credits']['creditEventCount']}"
                )
                lines.append(
                    "| "
                    + " | ".join(
                        [
                            md_cell(f"{song['id']} / {diff['difficultyId']}"),
                            md_cell(f"{notes['opponent']}/{notes['player']}, {notes['holds']}; {diff['nativeEffects']} / {diff['cameraCues']}"),
                            md_cell(note_type_label),
                            md_cell(routes),
                            md_cell(gameplay),
                            md_cell(media_label),
                        ]
                    )
                    + " |"
                )
        lines.append("")

        scripts = pack["sourceScripts"]["callbackOrStageReviewCandidatePaths"]
        if scripts:
            lines.extend(
                [
                    "Callback/stage script review candidates (static names only; not a statement that they execute):",
                    "",
                ]
            )
            for script in scripts:
                markers = ", ".join(script["staticCallbackMarkers"]) or "stage/data path match"
                lines.append(f"- `{script['path']}`: {markers}.")
            lines.append("")

    lines.extend(
        [
            "## Concrete fidelity gaps by song and difficulty",
            "",
            "The rows below enumerate every event import-report entry marked unsupported, partial, ignored, preview-only or counted-noop. `Set Property` appears as an event with its original parameter samples in the JSON, including property names and values. A handler candidate is only a path-name correlation.",
            "",
        ]
    )
    for pack in audit["packs"]:
        pack_gap_lines: list[str] = []
        for song in pack["songs"]:
            for diff in song["difficulties"]:
                issue_rows = diff["fidelityGaps"]["unsupportedIgnoredPreviewOrNoop"] + diff["fidelityGaps"]["partialPorts"]
                if not issue_rows:
                    continue
                pack_gap_lines.append(f"- **{song['id']} / {diff['difficultyId']}**")
                for row in issue_rows:
                    samples = row.get("sourceSamples") or []
                    sample_text = ""
                    if samples:
                        sample_limit = 999 if row["name"].casefold() == "set property" else 4
                        compact = [
                            {key: sample.get(key) for key in ("time", "params") if key in sample}
                            for sample in samples[:sample_limit]
                        ]
                        sample_text = f"; source samples `{json.dumps(compact, ensure_ascii=False, separators=(',', ':'))}`"
                    candidates = row.get("sourceScriptCandidates") or []
                    candidate_text = f"; source script candidate(s): {', '.join(f'`{item}`' for item in candidates)}" if candidates else ""
                    pack_gap_lines.append(f"  - {event_label(row)}{sample_text}{candidate_text}.")
        if pack_gap_lines:
            lines.extend([f"### {pack['pack']}", "", *pack_gap_lines, ""])

    lines.extend(
        [
            "## Source note types and route limitations",
            "",
            "The JSON lists each source chart's `noteTypes` definitions, observed non-default note types in the original chart, the type values retained in the built chart, source hash resolution, and the converter warning. The table shows `source type × count -> built count`; this verifies conversion data only, not that the target runtime invokes a custom note-type script or reproduces its behavior. Codename import rejects custom numeric note types without an explicit gameplay port; Psych import can retain note type labels while the associated custom note-type callback still has no imported script. A declared type is not proof it appears in the chart. A missing source chart is marked unresolved, not assumed to have no custom types.",
            "",
            "For note-type fidelity, source and built chart counts establish whether labels survive conversion. Imported source note-type scripts are not executed, so note-specific health changes, visibility, animations or miss rules need an explicit local port and live test. Nocturnal Protocol's `CustardNote` has local runtime handling; both ending thresholds and replay remain in the live verification queue.",
            "",
            "Gameplay rules are listed per difficulty with their serialized values and loader references. A manifest key or code reference does not establish that the rule ran. See `HANDOFF.md` for the deployed loader version and named live checks, and `TODO.md` for the remaining gameplay matrix. This audit does not promote gameplay keys to live-verified.",
            "",
            "## Live verification ledger",
            "",
            "The generator does not run playback checks. Read `HANDOFF.md` for the version, song, difficulty and limits of each recorded observation:",
            "",
            "- **Rehearsal Studio, not the live client:** 113/113 chart starts, 62/62 stage swaps in both directions, 12 natural endings, and 29/29 video cues were verified for the Studio player. These checks establish chart loading and the recorded stage/media cases in that Studio artifact, not full gameplay-event parity or live Afternight behavior.",
            "- **Live Afternight:** the handoff records individual checks of sprite presentation, custom/native countdowns, cutscene audio, credits, 3D rooms and stage glow. Loader 1.5.7 records include Firebrand crowd/burst/movement, Mesmerized's natural end and beat-idle disable/re-enable, and Reflejo's actual-label intro preload. The camera checks use `build/event-ports-*-1.5.7-final-verification.json`; later Yuh/Bl3h intervals use `build/event-ports-*-1.5.7-1.8.7-final-verification.json`. File existence and converter status alone do not establish a playback result; inspect the corresponding record.",
            "- **Camera evidence correction:** Afternight replaces its camera tables between songs. Earlier multi-song observers that retained `globals.camGame` produced stale values after Stop. Their camera fields are superseded by the final runs using `globals.getCamera`. The old records remain available for their independent sound, media, event and cleanup observations. Converter 1.8.6 corrected cubic easing to native `cube*` names; 1.8.7 corrected Yuh/Bl3h circular easing to `circInOut`.",
            "- **Yuh completion correction:** the 1.5.7 / 1.8.7 run exposed a race between its scheduled default reset and the native tween's final write. That record is not a passing reset result. Converter 1.8.8 with loader 1.5.8 applies the source default from tween completion; see `build/event-ports-yuh-1.5.8-*-verification.json` and the handoff for final and replay observations.",
            "- **Friedrice fade correction:** the earlier camera checks did not measure fade visibility. A focused trace found native equal-time sorting dispatching its eight-second reveal before the instant blackout, which canceled the reveal. Converter 1.8.9 puts the blackout at song start and the reveal at step 1, matching the source lifecycle. Loader 1.5.9 changes only the version. The final natural-end, replay and interrupted-fade checks passed; `build/friedrice-fade-1.5.9-summary.json` links their observations and the earlier observer limitation. The native easing remains an approximation of the source `cubeOut`.",
            "- **Bullshit note visibility:** converter 1.8.10 removes three incorrect Game Fade cues. The reviewed section callbacks change character tint and a stage backdrop; notes and HUD stay visible in normal play. `build/note-visibility-1.5.10-summary.json` checks the natural ending, replay, normal-speed opacity samples, Verbalase's retained 30% receptor opacity and cleanup against the archived deployed loader hash. No Bullshit screenshot was saved. The remaining silhouette/backdrop/bloom gap emits `stage-silhouette-unported`. `build/note-visibility-route-audit-1.5.10.json` records the other explicit note-opacity routes and partial HUD/player-only mappings. The user is editing working files separately; deployment/reloads remain paused and the observations apply to the archived source.",
            "- **Layout and lighting observations:** `build/presentation-lighting-1.5.8-summary.json` links the measured Lágrimas sprite/video-container resize checks at 1280x720, 800x800 and 800x1000 and Izzy Song's night/day/Stop restoration. The portrait desktop capture shows the rendered sprite/notes/HUD; Frost's native portrait capture returned white. These checks do not establish every subtitle/credit layout, every room's source lighting or failure/natural-end coverage.",
            "- **Media evidence limits:** Reflejo's final opening check observed all 24 intro pages and 85 distinct frame offsets with no unloaded visible page/image. Its zero loudness matches the silent source. Yuh's source-muted storyboard uses volume 0 even when `PlaybackLoudness` reports a nonzero decoded signal. These measures and the offline FFmpeg audit do not establish speaker-output recording or every-frame coverage.",
            "- **Aire Muerto sprite checks:** loader 1.5.6 observations are recorded by song under `build/aire-*-1.5.6-verification.json`, with event names/times, changing frames, sheet readiness and Stop cleanup. Read the handoff for the observed intervals and media checks. These records do not establish full-song, every-frame or every-resolution fidelity. The earlier Reflejo 1.5.5 record retains a failed sheet-readiness observation; it is not a passing result.",
            "- **Open live checks:** full playthroughs of all difficulty charts, both Nocturnal endings, gameplay rules and custom note types, every converted clip, and the late Game Guardians room transition remain separate tasks in `TODO.md`. Runtime unit tests cover seek/pause/loop and cleanup cases but do not establish live rendering or audio for every asset.",
            "- No live claim is made here for event totals, note-type behavior, gameplay rule application, subtitles, credits coverage, or per-difficulty completeness unless the handoff explicitly names that observation. Asset/path presence and matching hashes prove source/build evidence only, not in-game rendering or sound output.",
            "",
            "## Highest-value remaining work",
            "",
            "1. Resolve the remaining unsupported routes listed above, using the original event parameters and handler evidence in the JSON. Keep empty source handlers separate from runtime omissions, and keep transient source camera changes separate from sustained zoom ports.",
            "2. Validate custom note-type behavior in each of the 36 charts with non-default note labels. The chart rows preserve source/built counts, while source callback implementations remain unimported. Begin with Nocturnal Protocol's `CustardNote` and any label whose source chart sample changes gameplay or animation.",
            "3. Check the visible limits of partial ports: character swaps may change only health icons; Sweet Business's selected avatar lacks its alternate idle; trails use 3D afterimages; Firebrand lacks the original tank rig clips even though crowd/burst/movement run; camera, screamer and flash effects can approximate the source. Image/video/subtitle events still need per-asset output checks. The event table includes each per-song instance and converter reason.",
            "4. Compare callback-bearing source scripts against actual imported routes, beginning with song-specific `data/`/`stages/` callbacks and custom event files named beside unresolved events. The static inventory intentionally avoids interpreting or executing scripts; review semantics and port each needed behavior explicitly.",
            "5. Run the remaining live matrix for gameplay rules, sprite-note animation, countdown, credits, pre-roll/video audio, subtitles, stage changes, and end/cleanup. Keep each observation tied to the exact pack, song, difficulty, loader hash and client build.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", type=Path, default=ROOT / "build" / "rehearsal-packs")
    parser.add_argument("--sources", type=Path, action="append", default=[])
    parser.add_argument("--runtime", type=Path, default=ROOT / "runtime" / "fnfmodtest_loader.luau")
    parser.add_argument("--json-out", type=Path, default=ROOT / "docs" / "fidelity-audit.json")
    parser.add_argument("--md-out", type=Path, default=ROOT / "docs" / "FIDELITY_AUDIT.md")
    args = parser.parse_args()

    source_roots = args.sources or [DEFAULT_SOURCES, ROOT / "FNFModTest (Uses Codename Engine)"]
    audit = build_audit(args.packs, source_roots, args.runtime)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.md_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.md_out.write_text(markdown(audit), encoding="utf-8")
    print(
        f"wrote {args.json_out} and {args.md_out}: "
        f"{audit['summary']['packs']} packs, {audit['summary']['songs']} songs, "
        f"{audit['summary']['difficulties']} difficulties"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
