"""Build a separate rehearsal copy from the authored place and a verified candidate."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.parsers import expat
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converters.codename_to_afn import _validate_owned_output
from tools.export_studio_maps import name
from tools.stage_rehearsal import (converted_pilot, digest, install_asset, media_cue, pack_file,
                                   rehearsal_notes, room_name, rows, stage_rules, unmixed_cues)


PLAYER = ROOT / "runtime/StageRehearsal.client.luau"
DEFAULT_CANDIDATE = ROOT / "build/parity-1.7.0"
AUTHORED_PLAYER = "4f9ffaf23cc1462d3d44d65da19f459ef07a56fd0c5bf39c363252d04c2974a0"
AUTHORED_LOOK = "a18447ce53abf21bf02430a0ba86a362a795e5ea9241bfc9ea8bbac02fc25156"
MESMERIZED_MIX = "2489e340f4a0b6a00e5a0824625aabc145cb20e348f2b5c204c32a0ad1c0fb1d"
MESMERIZED_CUES = "af5ba090941727186276efa48357eb939b5ff2209a57ddca92c023f233b1499a"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text_spans(data, targets):
    """Locate direct string properties by stable XML referent, without serializing the scene."""
    parser = expat.ParserCreate()
    stack, found = [], {}

    def start(tag, attrs):
        key = None
        if (tag in ("ProtectedString", "string") and len(stack) >= 2
                and stack[-1][0] == "Properties" and stack[-2][0] == "Item"):
            pair = (stack[-2][1], attrs.get("name"))
            if pair in targets:
                key = pair
        stack.append((tag, attrs.get("referent"), key, parser.CurrentByteIndex))

    def end(tag):
        _, _, key, begin = stack.pop()
        if key is None:
            return
        left, right = data.index(b">", begin) + 1, parser.CurrentByteIndex
        if key in found or left >= right or not data.startswith(f"</{tag}>".encode(), right):
            raise ValueError(f"Ambiguous or empty rehearsal property {key}")
        found[key] = (left, right)

    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.Parse(data, True)
    if found.keys() != targets.keys():
        raise ValueError("Missing rehearsal properties")
    return found


def replace_properties(data, targets):
    spans = text_spans(data, targets)
    chunks, last = [], 0
    for key, (left, right) in sorted(spans.items(), key=lambda item: item[1]):
        chunks.extend((data[last:left], escape(targets[key]).encode("utf-8")))
        last = right
    chunks.append(data[last:])
    return b"".join(chunks)


def player_fields(data):
    root = ET.fromstring(data)
    player, = [obj for obj in root.iter("Item") if obj.get("class") == "LocalScript" and name(obj) == "PFNStagePlayer"]
    look, = [obj for obj in player.findall("Item") if obj.get("class") == "ModuleScript" and name(obj) == "StageLook"]
    library, = [obj for obj in player.findall("Item") if obj.get("class") == "Folder" and name(obj) == "Rehearsal"]
    maps, = [obj for obj in player.findall("Item") if obj.get("class") == "Folder" and name(obj) == "StageMaps"]

    def source(obj):
        return obj.findtext("Properties/ProtectedString[@name='Source']") or obj.findtext("Properties/string[@name='Source']")

    if sha(source(look).encode()) != AUTHORED_LOOK:
        raise ValueError("StageLook differs from the reviewed implementation")
    fields = {(player.attrib["referent"], "Source"): source(player)}
    tracks = {}
    items = library.findall("Item")
    if {name(obj) for obj in items} != {f"Track{i+1}" for i in range(len(items))}:
        raise ValueError("Expected contiguous rehearsal tracks")
    for obj in items:
        key = (obj.attrib["referent"], "Value")
        text = obj.findtext("Properties/string[@name='Value']")
        track = json.loads(text)
        if obj.get("class") != "StringValue" or key in fields or track["id"] in tracks:
            raise ValueError(f"Duplicate or invalid track {name(obj)}")
        fields[key] = text
        tracks[track["id"]] = (key, track)
    return fields, tracks, {name(model) for model in maps.findall("Item")}


def refresh_track(track, pack, manifest, song, diff, asset):
    chart_path = pack_file(pack, diff["chart"])
    if digest(chart_path) != diff["sha256"]:
        raise ValueError(f"Chart hash mismatch for {track['id']}")
    chart = json.loads(chart_path.read_bytes())
    out = chart["song"]
    if sorted(map(list, rows(out).elements())) != track["notes"]:
        raise ValueError(f"Note rows differ for {track['id']}")
    stage = diff["stage"].casefold()
    names = {key: room_name(key, song["id"] if key == stage else "") for key in [stage, *diff["scene"].get("sets", {})]}
    changes = [{"time": c["time"], "map": names[c["stage"]]} for c in diff["scene"].get("changes", [])]
    if (track["scene"]["room"], track["scene"]["changes"]) != (names[stage], changes):
        raise ValueError(f"Authored room routing differs for {track['id']}")
    cues = list(unmixed_cues(diff))
    if len(cues) != len(diff["scene"]["cues"]):
        # The saved Mesmerized recording already contains all four count-in samples.
        if (track["id"] != "mesmerized/mesmerized/mesmerized" or not track["audio"].endswith(MESMERIZED_MIX[:24]+".ogg")
                or sha(json.dumps(diff["mediaCues"], sort_keys=True).encode()) != MESMERIZED_CUES):
            raise ValueError(f"Unreviewed mixed event audio for {track['id']}")
    scene = {**track["scene"], "cues": [media_cue(pack, cue, asset) if not (track.get("pilot") and cue.get("preRoll"))
                                       else cue for cue in cues]}
    if track.get("pilot"):
        intro, = [cue for cue in cues if cue.get("preRoll") and cue["kind"] == "video"]
        track = {**track, "pilot": converted_pilot(pack, intro, asset)}
    rules = stage_rules(manifest, diff, chart)
    if rules.get("health", {}).get("version") != 1:
        raise ValueError(f"Missing reviewed health program for {track['id']}")
    return {**track, "gameplay": rules, "scene": scene, "bpm": out["bpm"], "speed": out["speed"],
            "noteImages": rehearsal_notes(rules, pack, asset),
            "composer": diff.get("composer"), "lateHeads": diff["stats"].get("headsBeyondRecording", 0),
            "tempo": chart.get("bpmChanges", []), "events": out["events"], "camera": out["camEvents"]}


def candidate_sources():
    files = [*sorted((ROOT / "converters").glob("*.py")), PLAYER, ROOT / "runtime/fnfmodtest_loader.luau",
             *(ROOT / "tools" / f"{name}.py" for name in
               ("stage_rehearsal", "stage_rooms", "export_studio_maps", "refresh_rehearsal", "build_candidate"))]
    return {file.relative_to(ROOT).as_posix(): digest(file) for file in files}


def verify_candidate(candidate, receipt):
    verification_path = candidate / "test-verification.json"
    verification = json.loads(verification_path.read_bytes())
    if (verification["result"] != "passed"
            or verification["candidateReportSha256"] != digest(candidate / "candidate-verification.json")):
        raise ValueError("Candidate verification receipt does not match the candidate report")
    current = candidate_sources()
    if verification["sourceSha256"] != current or receipt["sourceSha256"] != current:
        raise ValueError("The candidate sources do not match the build and test receipts")
    for relative, expected in receipt["stageMapsSha256"].items():
        if digest(ROOT / "build/StageMaps" / relative) != expected:
            raise ValueError(f"Authored map changed after candidate verification: {relative}")
    if digest(ROOT / "build/StageRehearsalFull.rbxlx") != receipt["savedPlaceSha256"]:
        raise ValueError("Authored place changed after candidate verification")


def with_checks(data, test_source):
    marker = b'<Item class="ReplicatedStorage"'
    if data.count(marker) != 1 or b"PFNRehearsalChecks" in data:
        raise ValueError("Expected a single storage service without rehearsal checks")
    offset = data.index(b"</Properties>", data.index(marker)) + len(b"</Properties>")
    source = escape("return function()\n" + test_source + "\nend")
    module = ('<Item class="ModuleScript" referent="RBXPFNRehearsalChecks"><Properties>'
              '<string name="Name">PFNRehearsalChecks</string>'
              f'<ProtectedString name="Source">{source}</ProtectedString></Properties></Item>').encode()
    return data[:offset] + module + data[offset:]


def build_copy(place, candidate, output, content, *, include_checks=False):
    if output.exists():
        raise FileExistsError(f"Choose a new directory for the rehearsal copy. Already exists: {output}")
    receipt_path = candidate / "candidate-verification.json"
    receipt = json.loads(receipt_path.read_bytes())
    verify_candidate(candidate, receipt)
    data = place.read_bytes()
    if sha(data) != receipt["savedPlaceSha256"]:
        raise ValueError("Place differs from the candidate's saved reference")
    fields, tracks, rooms = player_fields(data)
    player_key = next(key for key in fields if key[1] == "Source")
    if sha(fields[player_key].encode()) != AUTHORED_PLAYER:
        raise ValueError("Unreviewed player source")
    if {f"{room}.rbxmx" for room in rooms} != {key for key in receipt["stageMapsSha256"] if key.endswith(".rbxmx")}:
        raise ValueError("Map inventory differs from the candidate")
    fields[player_key] = PLAYER.read_text(encoding="utf8")
    counts, charts, sources, installed = Counter(), {}, {}, {}

    def asset(path):
        uri = install_asset(path, None)
        sources[uri] = path
        return uri

    def retained(uri):
        if uri in installed:
            return
        if not re.fullmatch(r"rbxasset://(sounds|textures)/PFNStageRehearsal/[0-9a-f]{24}\.(png|ogg)", uri):
            raise ValueError(f"Unexpected local media URI {uri}")
        path = pack_file(content, uri.removeprefix("rbxasset://"))
        full = digest(path)
        if full[:24] != path.stem or (path.stem == MESMERIZED_MIX[:24] and full != MESMERIZED_MIX):
            raise ValueError(f"Saved media hash mismatch at {path}")
        installed[uri] = full

    for record in receipt["packs"]:
        folder = record["folder"]
        if not re.fullmatch(r"[\w-]+", folder):
            raise ValueError(f"Invalid pack folder {folder}")
        pack = candidate / "packs" / folder
        raw = (pack / "manifest.json").read_bytes()
        if sha(raw) != record["manifestSha256"]:
            raise ValueError(f"Manifest hash mismatch for {folder}")
        manifest = json.loads(raw)
        _validate_owned_output(pack, manifest["id"])
        for song in manifest["songs"]:
            for diff in song["difficulties"]:
                route = "/".join([manifest["id"], song["id"], diff["id"]])
                if route not in tracks:
                    raise ValueError(f"Unexpected or duplicate chart {route}")
                key, old = tracks.pop(route)
                for uri in [old["audio"], old["skin"], old.get("custardSkin")]:
                    if uri:
                        retained(uri)
                track = refresh_track(old, pack, manifest, song, diff, asset)
                fields[key] = json.dumps(track, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
                counts.update(charts=1, notes=len(track["notes"]), events=sum(len(g) for _, g in track["events"]),
                              eventTracksChanged=int(old["events"] != track["events"]),
                              cameraTracksChanged=int(old["camera"] != track["camera"]), changes=len(track["scene"]["changes"]))
                counts.update(cue["kind"] for cue in track["scene"]["cues"])
                charts[route] = {"schema": manifest["schema"], "converter": manifest["provenance"]["converterVersion"],
                                 "sourceSha256": diff["sourceSha256"], "chartSha256": diff["sha256"],
                                 "trackSha256": sha(fields[key].encode())}
    if tracks or (counts["charts"], counts["notes"]) != (receipt["charts"], receipt["notes"]):
        raise ValueError("Candidate must cover every saved chart exactly once")
    result = replace_properties(data, fields)
    if player_fields(result)[0] != fields:
        raise ValueError("Serialized player or chart data changed during assembly")
    additions = {}
    for uri, source in sources.items():
        target = content / uri.removeprefix("rbxasset://")
        if target.exists():
            retained(uri)
            if installed[uri] != digest(source):
                raise ValueError(f"Media collision at {target}")
        else:
            additions[uri] = digest(source)
    report = {"sourcePlaceSha256": sha(data), "placeSha256": sha(result), "candidateReportSha256": digest(receipt_path),
              "playerSha256": sha(fields[player_key].encode()), "stageLookSha256": AUTHORED_LOOK,
              "maps": len(rooms), "counts": counts, "tracks": charts, "addedMedia": additions, "retainedMedia": installed}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "rehearsal"
        staged.mkdir()
        (staged / "StageRehearsalCandidate.rbxlx").write_bytes(result)
        if include_checks:
            test_source = (ROOT / "tests/rehearsal_studio.luau").read_bytes()
            checked = with_checks(result, test_source.decode("utf8"))
            if player_fields(checked)[0] != fields:
                raise ValueError("Test place differs from the rehearsal player")
            (staged / "StageRehearsalChecks.rbxlx").write_bytes(checked)
            report.update(checksSha256=sha(test_source), checksPlaceSha256=sha(checked))
        report_text = json.dumps(report, indent=2, allow_nan=False) + "\n"
        (staged / "verification.json").write_text(report_text, encoding="utf-8")
        for uri in additions:
            if install_asset(sources[uri], content) != uri:
                raise ValueError(f"Media changed during installation at {uri}")
        staged.rename(output)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--place", type=Path, default=ROOT / "build/StageRehearsalFull.rbxlx")
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--output", type=Path, required=True, help="New directory for the place and verification report")
    parser.add_argument("--studio", type=Path, required=True, help="Installed RobloxStudioBeta.exe for local media")
    parser.add_argument("--include-checks", action="store_true", help="Add a separate copy with callable Studio checks")
    args = parser.parse_args()
    if args.studio.name != "RobloxStudioBeta.exe" or not args.studio.is_file():
        parser.error("--studio requires an installed RobloxStudioBeta.exe")
    report = build_copy(args.place, args.candidate, args.output, args.studio.parent / "content",
                        include_checks=args.include_checks)
    print(json.dumps({"counts": report["counts"], "addedMedia": len(report["addedMedia"]),
                      "maps": report["maps"], "placeSha256": report["placeSha256"]}, indent=2))
