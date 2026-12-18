import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import deploy_stage_maps as deployment


class MapDeploymentArchiveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pfn-map-deployment-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.candidate = self.root / "candidate"
        self.live = self.root / "live"
        self.local = self.root / "local"
        self.backups = self.local / "Temp/opencode"
        self.rehearsal = self.root / "build/StageMaps"
        for folder in (self.candidate, self.live / "StageMaps", self.rehearsal,
                       self.root / "runtime", self.backups):
            folder.mkdir(parents=True)
        self.enterContext(patch.object(deployment, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.local)}))
        self.loader = self.root / "runtime/fnfmodtest_loader.luau"
        self.loader.write_bytes(b'local module = { VERSION = "1.7.0", }\nreturn module\n')
        (self.live / self.loader.name).write_bytes(b"previous live loader")
        source = self.root / "authored.rbxlx"
        source.write_bytes(b"authored place")
        for folder in (self.candidate, self.live / "StageMaps", self.rehearsal):
            (folder / "index.json").write_bytes(b"[]")
            (folder / "Room.rbxmx").write_bytes(b"new room" if folder == self.candidate else b"old room")
        report = {"source": str(source), "sourceSha256": deployment.digest(source),
                  "maps": [{"name": "Room", "sha256": deployment.digest(self.candidate / "Room.rbxmx")}],
                  "mapCount": 1, "profileCount": 0, "palettes": [], "charts": 0, "mapChanges": 0}
        (self.candidate / "export-report.json").write_text(json.dumps(report), encoding="utf-8")
        self.archive = self.root / "build/deployed-fnfmodtest_loader-1.7.0.luau"

    def snapshot(self):
        return {path.relative_to(self.root): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file()}

    def test_deployment_preserves_historical_evidence_and_records_actual_version(self):
        history = {"deployed-fnfmodtest_loader-1.6.0.luau": b"verified 1.6.0 loader",
                   "live-deployment-1.6.0.json": b"verified 1.6.0 receipt",
                   "live-deployment-1.7.0.json": b"earlier 1.7.0 receipt"}
        for name, data in history.items():
            (self.root / "build" / name).write_bytes(data)
        receipt = deployment.deploy(self.candidate, self.live)
        backup = Path(receipt["backup"])
        self.assertEqual(receipt["loaderVersion"], "1.7.0")
        self.assertEqual(receipt["loaderArchive"], str(self.archive))
        self.assertEqual(receipt["loaderSha256"], deployment.digest(self.loader))
        self.assertEqual(self.archive.read_bytes(), self.loader.read_bytes())
        self.assertEqual((self.live / self.loader.name).read_bytes(), self.loader.read_bytes())
        self.assertEqual((self.live / "StageMaps/Room.rbxmx").read_bytes(), b"new room")
        self.assertEqual((backup / "fnfmodtest_loader.pre-update.luau").read_bytes(), b"previous live loader")
        self.assertEqual(json.loads((backup / "receipt.json").read_bytes()), receipt)
        self.assertEqual(json.loads((backup / "plan.json").read_bytes())["loaderVersion"], "1.7.0")
        for name, data in history.items():
            self.assertEqual((self.root / "build" / name).read_bytes(), data)

    def test_conflicting_same_version_archive_blocks_all_deployment_writes(self):
        self.archive.write_bytes(b"different 1.7.0 loader")
        original = self.snapshot()
        with self.assertRaisesRegex(ValueError, "already archived for 1.7.0"):
            deployment.deploy(self.candidate, self.live)
        self.assertEqual(self.snapshot(), original)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_repeated_deployment_reuses_archive_and_preserves_both_receipts(self):
        first = deployment.deploy(self.candidate, self.live)
        archive_stat = self.archive.stat()
        first_path = Path(first["backup"]) / "receipt.json"
        first_data = first_path.read_bytes()
        second = deployment.deploy(self.candidate, self.live)
        self.assertNotEqual(first["backup"], second["backup"])
        self.assertEqual(first_path.read_bytes(), first_data)
        self.assertEqual(json.loads((Path(second["backup"]) / "receipt.json").read_bytes()), second)
        self.assertEqual(self.archive.stat().st_mtime_ns, archive_stat.st_mtime_ns)
        self.assertEqual(self.archive.read_bytes(), self.loader.read_bytes())

    def test_source_edit_during_map_copy_uses_the_recorded_loader_snapshot(self):
        loader_data = self.loader.read_bytes()
        copy = deployment.atomic_copy

        def change_source(source, target):
            copy(source, target)
            if target.suffix == ".rbxmx":
                self.loader.write_bytes(b'VERSION = "1.8.0"')

        with patch.object(deployment, "atomic_copy", side_effect=change_source):
            receipt = deployment.deploy(self.candidate, self.live)
        self.assertEqual(receipt["loaderVersion"], "1.7.0")
        self.assertEqual(self.archive.read_bytes(), loader_data)
        self.assertEqual((self.live / self.loader.name).read_bytes(), loader_data)
        self.assertEqual(receipt["loaderSha256"], deployment.digest(self.archive))


if __name__ == "__main__":
    unittest.main()
