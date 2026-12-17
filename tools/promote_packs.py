"""Compare a verified candidate with a pack library. Use --apply to copy changed pack files."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converters import codename_to_afn as converter
from tools import refresh_rehearsal as refresh
from tools.build_candidate import read, write
from tools.stage_rehearsal import digest, read_clip

MARKER = converter.OWNERSHIP_FILE
BACKUPS = ROOT / "build/pack-promotions"


def check_references(pack, manifest, files):
    def require(name, sha=None):
        if name not in files or (sha is not None and files[name] != sha):
            raise ValueError(f"{pack.name} has a missing or mismatched reference to {name}")

    def countdown(record):
        data = record.get("countdown") or {}
        for group in ("steps", "sounds"):
            for key, name in data.get(group, {}).items():
                if (group, key, name) != ("steps", "three", ""):
                    require(name)

    countdown(manifest)
    checked = set()
    for song in manifest["songs"]:
        countdown(song)
        for diff in song["difficulties"]:
            countdown(diff)
            require(diff["chart"], diff["sha256"])
            for stem in diff["audio"]:
                require(stem["path"], stem["sha256"])
            for cue in diff["scene"]["cues"]:
                require(cue["path"])
                if cue["kind"] == "video" and cue["cutscene"] not in checked:
                    require(cue["cutscene"])
                    clip = read_clip(pack, cue)
                    for name in [*clip["pages"], clip["audio"]]:
                        require(name)
                    checked.add(cue["cutscene"])


def candidate_files(candidate, report):
    refresh.verify_candidate(candidate, report)
    packs = candidate / "packs"
    folders = [record["folder"] for record in report["packs"]]
    if (not folders or len({f.casefold() for f in folders}) != len(folders)
            or converter._is_link(packs) or set(folders) != {p.name for p in packs.iterdir()}):
        raise ValueError("Pack folders differ from the candidate report")
    expected = {}
    for record in report["packs"]:
        folder = record["folder"]
        pack = packs / folder
        if not re.fullmatch(r"[\w-]+", folder) or converter._is_link(pack):
            raise ValueError(f"Invalid candidate folder {folder}")
        manifest = read(pack / "manifest.json")
        marker = (pack / MARKER).read_bytes()
        converter._validate_owned_output(pack, manifest["id"])
        if marker != (pack / MARKER).read_bytes():
            raise ValueError(f"Ownership changed while checking {folder}")
        files = {row["path"]: row["sha256"] for row in json.loads(marker)["files"]}
        if (files["manifest.json"] != record["manifestSha256"]
                or manifest["provenance"]["converterVersion"] != report["converterVersion"]):
            raise ValueError(f"Candidate manifest or converter version changed for {folder}")
        files[MARKER] = hashlib.sha256(marker).hexdigest()
        check_references(pack, manifest, files)
        expected.update({f"{folder}/{name}": sha for name, sha in files.items()})
    return expected


def library_files(target, folders):
    files = {}

    def visit(path):
        if converter._is_link(path):
            raise ValueError(f"Refusing a link in the pack library at {path}")
        if path.is_dir():
            for child in path.iterdir():
                visit(child)
        elif path.is_file():
            files[path.relative_to(target).as_posix()] = digest(path)
        else:
            raise ValueError(f"Expected a regular pack file or folder at {path}")

    for folder in folders:
        path = target / folder
        if path.exists() or converter._is_link(path):
            visit(path)
    return files


def inventory_hash(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def plan(candidate, target):
    candidate = candidate.resolve(strict=True)
    if not target.is_dir() or converter._is_link(target):
        raise ValueError("Choose an existing pack library")
    target = target.resolve(strict=True)
    if target.is_relative_to(candidate) or candidate.is_relative_to(target):
        raise ValueError("Choose a separate, existing pack library")
    report = read(candidate / "candidate-verification.json")
    expected = candidate_files(candidate, report)
    folders = [record["folder"] for record in report["packs"]]
    before = library_files(target, folders)
    paths = before.keys() | expected.keys()
    if len({name.casefold() for name in paths}) != len(paths):
        raise ValueError("Pack paths differ only by case")
    for name in expected:
        if any(parent.as_posix() in before for parent in Path(name).parents) or (target / name).is_dir():
            raise ValueError(f"File and directory conflict at {name}")
    for folder in folders:
        mod_id = read(candidate / "packs" / folder / MARKER)["modId"]
        for filename, key in ((MARKER, "modId"), ("manifest.json", "id")):
            path = target / folder / filename
            if path.is_file() and read(path)[key] != mod_id:
                raise ValueError(f"Different mod already uses {folder}")

    added = sorted(expected.keys() - before.keys())
    replaced = sorted(name for name in expected.keys() & before.keys() if expected[name] != before[name])
    retained = sorted(before.keys() - expected.keys())
    index = target / "StageMaps/index.json"
    loader = target / "fnfmodtest_loader.luau"
    if index.parent.exists() or loader.exists():
        if not index.is_file() or digest(index) != report["stageMapsSha256"]["index.json"]:
            raise ValueError("The library's StageMaps index differs from the candidate")
    loader_hash = report["sourceSha256"]["runtime/fnfmodtest_loader.luau"]
    installed_hash = digest(loader) if loader.exists() else None
    return {
        "candidate": str(candidate), "target": str(target), "folders": folders,
        "loaderVersion": report["loaderVersion"], "converterVersion": report["converterVersion"],
        "loaderSha256": loader_hash, "installedLoaderSha256": installed_hash,
        "loaderMatches": installed_hash == loader_hash if installed_hash is not None else None,
        "stageMapsIndexSha256": report["stageMapsSha256"]["index.json"],
        "stageMapsIndexMatch": True if index.exists() else None,
        "candidateInventorySha256": inventory_hash(expected), "candidateInventory": expected,
        "liveInventory": before, "added": added, "overwritten": replaced,
        "identical": len(expected) - len(added) - len(replaced), "liveOnlyRetained": retained,
        "bytesToCopy": sum((candidate / "packs" / name).stat().st_size for name in added + replaced),
    }


def check_library_version(target, plan):
    loader = target / "fnfmodtest_loader.luau"
    index = target / "StageMaps/index.json"
    if (digest(loader) if loader.exists() else None) != plan["installedLoaderSha256"]:
        raise ValueError("The installed loader changed after the pack comparison")
    if plan["stageMapsIndexMatch"] or index.parent.exists() or loader.exists():
        if not index.is_file() or digest(index) != plan["stageMapsIndexSha256"]:
            raise ValueError("The library's StageMaps index differs from the candidate")


def checked_copy(source, root, name, expected, previous):
    destination = root / name
    if not destination.is_relative_to(root) or destination.resolve() != destination or converter._is_link(destination):
        raise ValueError(f"Pack path changed at {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".pfn-", dir=destination.parent)
    os.close(fd)
    try:
        shutil.copy2(source, temporary)
        if digest(Path(temporary)) != expected:
            raise ValueError(f"Copy differs from the planned file {source}")
        actual = digest(destination) if destination.exists() else None
        if actual != previous:
            raise ValueError(f"Concurrent change at {destination}")
        os.replace(temporary, destination)
    finally:
        Path(temporary).unlink(missing_ok=True)


def apply(plan, backups=BACKUPS, *, packs_first=False):
    target = Path(plan["target"])
    if plan["loaderMatches"] is False and not packs_first:
        raise ValueError(f"The installed loader does not match the {plan['loaderVersion']} candidate")
    check_library_version(target, plan)
    source = Path(plan["candidate"]) / "packs"
    before, expected = plan["liveInventory"], plan["candidateInventory"]
    changes = plan["added"] + plan["overwritten"]
    if not changes:
        return None
    if backups.resolve().is_relative_to(target) or backups.resolve().is_relative_to(source.parent):
        raise ValueError("Keep pack backups outside the library and candidate")
    backups.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="packs-", dir=backups)).resolve()
    write(backup / "plan.json", plan)
    written = []
    new_dirs = set()
    try:
        for name in plan["overwritten"]:
            checked_copy(target / name, backup / "before", name, before[name], None)
        if library_files(target, plan["folders"]) != before:
            raise ValueError("The pack library changed during backup")
        check_library_version(target, plan)
        for name in plan["added"]:
            for parent in (target / name).parents:
                if parent.exists():
                    break
                new_dirs.add(parent)
        # Publish the manifests only after their charts and media are in place.
        for name in sorted(changes, key=lambda n: Path(n).name in ("manifest.json", MARKER)):
            checked_copy(source / name, target, name, expected[name], before.get(name))
            written.append(name)
        if library_files(target, plan["folders"]) != before | expected:
            raise ValueError("Pack verification failed after copying")
        check_library_version(target, plan)
        write(backup / "receipt.json", {
            "ok": True, "target": str(target), "candidateFilesVerified": len(expected),
            "candidateInventorySha256": plan["candidateInventorySha256"],
            "loaderMatches": plan["loaderMatches"], "installedLoaderSha256": plan["installedLoaderSha256"],
            "converterVersion": plan["converterVersion"], "identicalFiles": plan["identical"],
            "filesAdded": len(plan["added"]), "filesOverwritten": len(plan["overwritten"]),
            "bytesCopied": plan["bytesToCopy"], "liveOnlyRetained": len(plan["liveOnlyRetained"]),
            "liveOnlyFiles": plan["liveOnlyRetained"],
        })
    except BaseException as error:
        failures = []
        for name in reversed(written):
            try:
                if name in before:
                    checked_copy(backup / "before" / name, target, name, before[name], expected[name])
                elif (target / name).resolve() == target / name and digest(target / name) == expected[name]:
                    (target / name).unlink()
                else:
                    failures.append(name)
            except (ValueError, OSError):
                failures.append(name)
        for path in sorted(new_dirs, key=lambda p: len(p.parts), reverse=True):
            try:
                if path.resolve() == path:
                    path.rmdir()
            except OSError:
                pass
        error.add_note(f"Backup at {backup}")
        if failures:
            error.add_note(f"Could not restore {failures}")
        raise
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True, help="Folder containing the individual pack folders")
    parser.add_argument("--apply", action="store_true", help="Back up and overlay the changed pack files")
    parser.add_argument("--packs-first", action="store_true", help="Allow --apply before the loader update")
    parser.add_argument("--details", action="store_true", help="List added, changed and retained paths")
    args = parser.parse_args()
    result = plan(args.candidate, args.target)
    changes = ("added", "overwritten", "liveOnlyRetained")
    summary = {k: v for k, v in result.items() if k not in ("liveInventory", "candidateInventory", "folders")}
    summary["candidateFiles"] = len(result["candidateInventory"])
    if not args.details:
        summary.update({k: len(result[k]) for k in changes})
    updating = args.apply and (result["loaderMatches"] is not False or args.packs_first)
    backup = apply(result, packs_first=args.packs_first) if updating else None
    summary["applied"] = backup is not None
    if args.apply and not updating:
        summary["error"] = "Loader mismatch. Use --packs-first with --apply for a staged pack update."
    if backup:
        summary["backup"] = str(backup)
    print(json.dumps(summary, indent=2))
    pending = bool(result["added"] or result["overwritten"]) or result["loaderMatches"] is False
    return int(pending and not updating)


if __name__ == "__main__":
    sys.exit(main())
