"""Promote an exported map library and loader with hash checks and a backup."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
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
    loader_data = loader.read_bytes()
    versions = re.findall(rb'\bVERSION\s*=\s*"(\d+\.\d+\.\d+)"', loader_data)
    if len(versions) != 1:
        raise ValueError("Expected one loader VERSION")
    version = versions[0].decode("ascii")
    loader_sha = hashlib.sha256(loader_data).hexdigest()
    archive = ROOT / "build" / f"deployed-fnfmodtest_loader-{version}.luau"
    if archive.exists() and digest(archive) != loader_sha:
        raise ValueError(f"Different loader already archived for {version}: {archive}")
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
    backup = Path(tempfile.mkdtemp(prefix=f"maps-pre-{version}-", dir=Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"))
    previous = {}
    for label, parent in (("rehearsal", rehearsal), ("live", live / "StageMaps")):
        previous[label] = {name: digest(parent / name) for name in expected}
        for name in expected:
            if (parent / name).is_file():
                target = backup / label / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(parent / name, target)
    shutil.copy2(live / loader.name, backup / "fnfmodtest_loader.pre-update.luau")
    loader_snapshot = backup / loader.name
    loader_snapshot.write_bytes(loader_data)
    plan = {"backup": str(backup), "loaderBefore": digest(live / loader.name),
            "loaderVersion": version, "loaderArchive": str(archive),
            "loaderAfter": loader_sha, "previous": previous, "expected": expected,
            "sourceSha256": report["sourceSha256"]}
    (backup / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    try:
        with archive.open("xb") as archived:
            archived.write(loader_data)
    except FileExistsError:
        if digest(archive) != loader_sha:
            raise ValueError(f"Different loader already archived for {version}: {archive}")
    for label, parent in (("rehearsal", rehearsal), ("live", live / "StageMaps")):
        if any(digest(parent / name) != previous[label][name] for name in expected):
            raise ValueError(f"Concurrent map change: {label}")
        for name, sha in expected.items():
            if digest(parent / name) != sha:
                atomic_copy(candidate / name, parent / name)
        if any(digest(parent / name) != sha for name, sha in expected.items()):
            raise ValueError(f"Map verification failed: {label}")
    atomic_copy(loader_snapshot, live / loader.name)
    after_packs = {"live": pack_inventory(live), "rehearsal": pack_inventory(ROOT / "build/rehearsal-packs")}
    if before_packs != after_packs or loader_sha != digest(live / loader.name):
        raise ValueError("Deployment verification failed")
    receipt = {"ok": True, "loaderVersion": version, "backup": str(backup),
               "loaderArchive": str(archive), "loaderSha256": loader_sha,
               "sourceSha256": report["sourceSha256"], "maps": report["mapCount"], "profiles": report["profileCount"],
               "palettes": len(report["palettes"]), "chartRoutes": report["charts"], "mapChanges": report["mapChanges"],
               "liveMapsChanged": sum(previous["live"][name] != sha for name, sha in expected.items() if name.endswith(".rbxmx")),
               "packFilesVerifiedUnchanged": len(before_packs["live"]), "chartAudioOrPackFilesWritten": 0}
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
