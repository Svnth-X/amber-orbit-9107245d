"""Archive this investigation's retained Frost results without rerunning probes.

Usage: python tools/archive_investigation.py SESSION_CAPTURE SUPPORT_CAPTURE
The inputs are the JSON tool outputs from the named result batch and the
supporting-module/section-probe batch. Raw code stays in ignored folders.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def archive(session_path: Path, support_path: Path, root: Path) -> None:
    session = json.loads(session_path.read_text(encoding="utf-8"))
    support = json.loads(support_path.read_text(encoding="utf-8"))
    named = dict(zip(session["names"], session["results"], strict=True))
    for name, record in named.items():
        if record["status"] != "fulfilled":
            raise ValueError(f"Missing successful result: {name}")
    if len(support) != 2 or any(item["status"] != "fulfilled" for item in support):
        raise ValueError("Expected the supporting source and section probe results")

    evidence = root / "evidence"
    manifest_path = evidence / "manifest.json"
    previous_manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    )
    sources = dict(named["source_bundle_1"]["value"]["result"]["scripts"])
    sources.update(support[0]["value"]["result"]["scripts"])
    source_records = []
    for name, record in sorted(sources.items()):
        if not record["ok"]:
            raise ValueError(f"Failed decompile: {name}")
        content = record["source"].encode("utf-8")
        if len(content) != record["bytes"]:
            raise ValueError(f"Byte count mismatch: {name}")
        relative_path = Path("evidence") / "decompiled" / f"{name}.lua"
        destination = root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and destination.read_bytes() != content:
            raise FileExistsError(f"Refusing to replace a different source: {destination}")
        destination.write_bytes(content)
        source_records.append(
            {
                "name": name,
                "selector": record["selector"],
                "path": relative_path.as_posix(),
                "bytes": len(content),
                "split_line_count": record["source"].count("\n") + 1,
                "sha256": hashlib.sha256(content).hexdigest(),
                "kind": "decompiled-client-visible-code",
            }
        )

    # Retain only relevant individual results, avoiding duplicate graph returns.
    for name in ("game", "capabilities", "engine_connections", "input_connections", "data_connections"):
        write_json(evidence / "local" / f"{name}.json", named[name]["value"])

    remotes = named["remotes"]["value"]
    if remotes["truncated"] or len(remotes["results"]) != remotes["total"]:
        raise ValueError("Remote inventory was incomplete")
    with (evidence / "remote-inventory.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["selector", "class", "name", "parent"])
        writer.writeheader()
        writer.writerows({key: item[key] for key in writer.fieldnames} for item in remotes["results"])

    results = {
        "date": "2026-12-12",
        "place_id": 13042495892,
        "place_version": 1028,
        "format_identity_source_probes": named["format_identity_source_probes"]["value"]["result"],
        "section_duration_probe": support[1]["value"]["result"],
        "local_audio_probe": named["local_audio_probe"]["value"]["result"],
        "capability_behavior_verification": {
            "source": "Frost get_capabilities(verify=true) tool result, 2026-12-12",
            "provenance": "Manually transcribed from an earlier successful tool response; not contained in the two hashed capture inputs.",
            "verified": 28,
            "failed": 0,
            "unverified": 24,
            "cleanup_errors": [],
            "note": "Later availability-only snapshot does not retain behavioral verification flags.",
        },
        "idle_remote_capture": {
            "provenance": "Manually transcribed from remote_spy read/stop responses; not contained in the two hashed capture inputs.",
            "incoming": True,
            "include_own": False,
            "total": 0,
            "calls": [],
            "stopped": True,
            "coverage": "Short idle window only; no song playback or server behavior proof.",
            "limitation": "An additional anonymous callback remained visible after spy stop; ownership unconfirmed.",
        },
    }
    write_json(evidence / "probe-results.json", results)
    locators = named["runtime_locators"]["value"]["result"]
    write_json(evidence / "local" / "runtime_locators_complete.json", locators)
    selected_tables = {
        "modules": {"NetworkFunctions", "songIds"},
        "state": {"loadedSong", "inSong"},
        "globals": {"parseChart", "UnspawnedNotes"},
        "options": {"skipCountdown", "useModcharts", "useGimmicks"},
        "songPlayer": {"paused", "paths", "audios", "timeLength"},
    }
    upvalue_shapes = []
    for item in locators["upvalues"]:
        for role, keys in selected_tables.items():
            if keys.issubset(item.get("keys", [])):
                upvalue_shapes.append({"role": role, "observed_index": item["index"], "shape_keys": sorted(keys)})
    write_json(
        evidence / "runtime-state.json",
        {
            "date": "2026-12-12",
            "place_id": 13042495892,
            "place_version": 1028,
            "workspace_version": "1.9.2",
            "workspace_update": "Cutie Beam",
            "engine_module_version": "1.9.1",
            "state": named["runtime_state"]["value"]["result"],
            "locators": {
                "functions": locators["functions"],
                "upvalue_shapes": upvalue_shapes,
                "indices_are_stable_contracts": False,
                "complete_local_capture": "evidence/local/runtime_locators_complete.json",
            },
            "evidence_type": "live-read-only-introspection",
            "gameplay_handlers_called": False,
        },
    )
    # Keep focused captures added after the original two source bundles.
    captured_names = {item["name"] for item in source_records}
    source_records.extend(
        item for item in previous_manifest.get("sources", []) if item["name"] not in captured_names
    )
    manifest = {
        "schema": "pfn-investigation/1",
        "date": "2026-12-12",
        "target": {
            "name": "Project: Afternight",
            "place_id": 13042495892,
            "universe_id": 4557322431,
            "place_version": 1028,
        },
        "executor": "Frost 3.7.10",
        "proxy": {"version": "0.3.0", "transport": "workspace-graph", "build": "exec-20261212-173401"},
        "reference": {"directory": "C:/Users/Administrator/Desktop/Referencesandmods/AfternightCustomSongs", "commit": "8e90f9c", "player_version": "2.4.1", "modified": False},
        "capture_inputs": [
            {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in (session_path, support_path)
        ],
        "coverage": {
            "remote_total": remotes["total"],
            "remote_counts": remotes["counts"],
            "sources_complete_as_returned": True,
            "game_script_coverage": "Selected replicated/client scripts only; no whole-game completeness claim.",
            "decompile_caveat": "Decompiler output is recovered source; validate behavioral assumptions at runtime.",
            "normal_tool_truncation": "Main Client was cut at about 60KB by decompile_script; captured instead through run_script full result transport.",
            "native_rea_session_opened": False,
            "gameplay_tested": False,
            "network_gameplay_tested": False,
        },
        "sources": source_records,
    }
    if "supplied_inputs" in previous_manifest:
        manifest["supplied_inputs"] = previous_manifest["supplied_inputs"]
    write_json(manifest_path, manifest)
    print(f"Archived {len(source_records)} sources ({sum(item['bytes'] for item in source_records):,} bytes) and {remotes['total']} remote selectors")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_capture", type=Path)
    parser.add_argument("support_capture", type=Path)
    args = parser.parse_args()
    archive(args.session_capture, args.support_capture, Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    main()
