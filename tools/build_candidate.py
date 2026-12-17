"""Rebuild the represented songs from supplied originals into a separate verified candidate."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converters import codename_to_afn as converter
from tools import refresh_rehearsal as refresh
from tools.stage_rehearsal import digest, pack_file, read_clip, rehearsal_notes, rows, stage_rules, verify


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sources(folder):
    return {p.relative_to(folder).as_posix(): digest(p) for p in folder.rglob("*") if p.is_file()}


def compare(old, new, directory):
    previous = {(song["id"], d["id"]): d for song in old["songs"] for d in song["difficulties"]}
    scripts = {s["sha256"] for s in new["scripts"] if not s["imported"]}
    clips = {}
    for song in new["songs"]:
        for diff in song["difficulties"]:
            key = (song["id"], diff["id"])
            before = previous.pop(key)
            if before["sourceSha256"] != diff["sourceSha256"] or before["audio"] != diff["audio"]:
                raise ValueError(f"Unexpected chart source or stem change for {key}")
            health = diff["gameplay"]["health"]
            if health["version"] != 1 or any(h["sourceSha256"] not in scripts
                                             for h in health["opponentHit"] + health["noteMiss"]):
                raise ValueError(f"Unverified health rule for {key}")
            chart = read(pack_file(directory, diff["chart"]))
            rules = stage_rules(new, diff, chart)
            images = rehearsal_notes(rules, directory, digest)
            if any(rule["sourceSha256"] not in scripts for rule in rules.get("gimmicks", {}).values()):
                raise ValueError(f"Unknown special note script for {key}")
            if rules.get("custard"):
                pickups = sorted([t, lane] for t, side, lane, hold, kind in rows(chart["song"]).elements()
                                 if kind == "CustardNote" and side == 1 and not hold)
                if ("CustardNote" not in images or len(pickups) != rules["custard"]["goal"]
                        or rules["gimmicks"]["CustardNote"]["targets"] != pickups):
                    raise ValueError(f"Custard art or targets differ from the chart for {key}")
            for cue in diff["scene"]["cues"]:
                if cue["kind"] != "video" or cue["path"] in clips:
                    continue
                clip = read_clip(directory, cue)
                clips[cue["path"]] = {
                    "size": clip["frameSize"], "fps": clip["fps"], "frames": clip["frameCount"],
                    "pages": len(clip["pages"]), "bytes": sum(pack_file(directory, p).stat().st_size for p in clip["pages"])
                }
    if previous or any(s["imported"] for s in new["scripts"]):
        raise ValueError(f"Missing routes or executable imports in {new['id']}")
    return clips


def build(output, baseline, cache):
    reference = read(baseline / "candidate-verification.json")
    place = ROOT / "build/StageRehearsalFull.rbxlx"
    maps = ROOT / "build/StageMaps"
    if output.exists():
        raise FileExistsError(f"Choose a new candidate directory: {output}")
    if digest(place) != reference["savedPlaceSha256"] or sources(maps) != reference["stageMapsSha256"]:
        raise ValueError("Authored place or map library changed since the reference build")
    inventory = refresh.candidate_sources()
    loader_version = re.search(r'\bVERSION = "([\d.]+)"', (ROOT / "runtime/fnfmodtest_loader.luau").read_text("utf8"))[1]
    report = {"loaderVersion": loader_version, "converterVersion": converter.CONVERTER_VERSION,
              "sourceSha256": inventory, "stageMapsSha256": reference["stageMapsSha256"],
              "savedPlaceSha256": reference["savedPlaceSha256"], "reference": baseline.name, "packs": []}
    for record in reference["packs"]:
        folder = record["folder"]
        if not re.fullmatch(r"[\w-]+", folder):
            raise ValueError(f"Invalid pack folder {folder}")
        prior = baseline / "packs" / folder
        if digest(prior / "manifest.json") != record["manifestSha256"]:
            raise ValueError(f"Reference manifest changed for {folder}")
        old = read(prior / "manifest.json")
        source = Path(record["source"])
        pack = output / "packs" / folder
        manifest = converter.convert_pack(source, pack, old["id"], title=old["title"], version=old["version"],
                                          clip_cache=cache)
        converter._validate_owned_output(pack, old["id"])
        verification = verify(source / "assets" if folder == "KoraImport" else source, pack, manifest)
        clips = compare(old, manifest, pack)
        report["packs"].append({"folder": folder, "source": str(source), "manifestSha256": digest(pack / "manifest.json"),
                                "verification": verification, "clips": clips,
                                "audioEntries": sum(len(d["audio"]) for s in manifest["songs"] for d in s["difficulties"])})
        print(folder, verification["charts"], "charts,", len(clips), "clips", flush=True)
    for k in ("songs", "charts", "notes", "videos", "swaps"):
        report[k] = sum(p["verification"][k] for p in report["packs"])
    report["audioEntries"] = sum(p["audioEntries"] for p in report["packs"])
    if any(report[k] != reference[k] for k in ("songs", "charts", "notes", "audioEntries")):
        raise ValueError("Candidate inventory differs from the reviewed song library")
    if digest(place) != report["savedPlaceSha256"] or sources(maps) != report["stageMapsSha256"]:
        raise ValueError("Authored content changed during the build")
    if inventory != refresh.candidate_sources():
        raise ValueError("Source files changed during the build")
    write(output / "candidate-verification.json", report)
    return report


def test(output):
    path = output / "candidate-verification.json"
    report = read(path)
    before = digest(path)
    command = ["-B", "-m", "unittest", "discover", "-s", "tests", "-q"]
    run = subprocess.run([sys.executable, *command], cwd=ROOT, capture_output=True, text=True)
    print(run.stdout, run.stderr)
    run.check_returncode()
    match = re.search(r"Ran (\d+) tests in ([\d.]+)s\s+OK\s*$", run.stderr)
    if not match or report["sourceSha256"] != refresh.candidate_sources() or digest(path) != before:
        raise ValueError("Tests skipped or candidate sources changed")
    write(output / "test-verification.json", {"result": "passed", "tests": int(match[1]),
                                              "durationSeconds": float(match[2]), "command": "python " + " ".join(command),
                                              "candidateReportSha256": before, "sourceSha256": report["sourceSha256"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=ROOT / "build/parity-wave2-1.6.1")
    parser.add_argument("--output", type=Path, default=refresh.DEFAULT_CANDIDATE)
    parser.add_argument("--cache", type=Path, default=ROOT / "build/media-1.7.0")
    parser.add_argument("--test-only", action="store_true")
    args = parser.parse_args()
    if not args.test_only:
        build(args.output, args.baseline, args.cache)
    test(args.output)
