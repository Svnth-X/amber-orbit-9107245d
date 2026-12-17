"""Promote an exported map library and loader with hash checks and a backup."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def pack_inventory(parent):
    return {path.relative_to(parent).as_posix(): digest(path)
            for manifest in parent.glob("*/manifest.json") for path in manifest.parent.rglob("*") if path.is_file()}


def atomic_copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".pfn-map-", dir=target.parent)
    os.close(handle)
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)


def deploy(candidate, live):
    report = json.loads((candidate / "export-report.json").read_bytes())
    loader = ROOT / "runtime/fnfmodtest_loader.luau"
    if digest(Path(report["source"])) != report["sourceSha256"]:
        raise ValueError("Studio place changed after export")
    expected = {entry["name"] + ".rbxmx": entry["sha256"] for entry in report["maps"]}
    expected["index.json"] = digest(candidate / "index.json")
    if any(digest(candidate / name) != sha for name, sha in expected.items()):
        raise ValueError("Exported map changed")
    rehearsal = ROOT / "build/StageMaps"
    if (rehearsal / "index.json").read_bytes() != (candidate / "index.json").read_bytes():
        raise ValueError("Rehearsal routing changed")
    if (live / "StageMaps/index.json").read_bytes() != (candidate / "index.json").read_bytes():
        raise ValueError("Live routing differs")
    before_packs = {"live": pack_inventory(live), "rehearsal": pack_inventory(ROOT / "build/rehearsal-packs")}
    backup = Path(tempfile.mkdtemp(prefix="maps-pre-1.6.0-", dir=Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"))
    previous = {}
    for label, parent in (("rehearsal", rehearsal), ("live", live / "StageMaps")):
        previous[label] = {name: digest(parent / name) for name in expected}
        for name in expected:
            if (parent / name).is_file():
                target = backup / label / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(parent / name, target)
    shutil.copy2(live / loader.name, backup / "fnfmodtest_loader.pre-1.6.0.luau")
    plan = {"backup": str(backup), "loaderBefore": digest(live / loader.name),
            "loaderAfter": digest(loader), "previous": previous, "expected": expected,
            "sourceSha256": report["sourceSha256"]}
    (backup / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    for label, parent in (("rehearsal", rehearsal), ("live", live / "StageMaps")):
        if any(digest(parent / name) != previous[label][name] for name in expected):
            raise ValueError(f"Concurrent map change: {label}")
        for name, sha in expected.items():
            if digest(parent / name) != sha:
                atomic_copy(candidate / name, parent / name)
        if any(digest(parent / name) != sha for name, sha in expected.items()):
            raise ValueError(f"Map verification failed: {label}")
    atomic_copy(loader, live / loader.name)
    after_packs = {"live": pack_inventory(live), "rehearsal": pack_inventory(ROOT / "build/rehearsal-packs")}
    if before_packs != after_packs or digest(loader) != digest(live / loader.name):
        raise ValueError("Deployment verification failed")
    shutil.copy2(loader, ROOT / "build/deployed-fnfmodtest_loader-1.6.0.luau")
    receipt = {"ok": True, "loaderVersion": "1.6.0", "backup": str(backup), "loaderSha256": digest(loader),
               "sourceSha256": report["sourceSha256"], "maps": report["mapCount"], "profiles": report["profileCount"],
               "palettes": len(report["palettes"]), "chartRoutes": report["charts"], "mapChanges": report["mapChanges"],
               "liveMapsChanged": sum(previous["live"][name] != sha for name, sha in expected.items() if name.endswith(".rbxmx")),
               "packFilesVerifiedUnchanged": len(before_packs["live"]), "chartAudioOrPackFilesWritten": 0}
    (ROOT / "build/live-deployment-1.6.0.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (backup / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--live-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(deploy(args.candidate, args.live_root), indent=2))


if __name__ == "__main__":
    main()
