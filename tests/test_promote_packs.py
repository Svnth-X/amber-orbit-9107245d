import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from converters import codename_to_afn as converter
from tools import promote_packs as promotion
from tools import refresh_rehearsal as refresh
from tools.build_candidate import read, write
from tools.stage_rehearsal import digest


class PackPromotionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.candidate = self.root / "candidate"
        self.library = self.root / "library"
        self.pack = self.library / "ExampleImport"
        self.backups = self.root / "backups"
        self.sources = {"runtime/fnfmodtest_loader.luau": refresh.sha(b"release")}
        self.enterContext(patch.object(refresh, "ROOT", self.root))
        self.enterContext(patch.object(refresh, "candidate_sources", return_value=self.sources))
        for directory in (self.root / "build", self.library):
            (directory / "StageMaps").mkdir(parents=True)
            (directory / "StageMaps/index.json").write_bytes(b"{}")
        (self.root / "build/StageRehearsalFull.rbxlx").write_bytes(b"place")
        (self.library / "fnfmodtest_loader.luau").write_bytes(b"release")
        self.page = "Assets/Cutscenes/intro/page_000.png"
        self.old_page = "Assets/Cutscenes/intro/page_001.png"
        self.three = "Assets/Countdown/steps/three.png"
        self.clip = "Assets/Cutscenes/intro/cutscene.json"
        self.sheet = {"source": "intro.mp4", "pages": [self.page], "audio": "intro.ogg", "version": 1,
                      "frameSize": [10, 10], "fps": 1, "frameCount": 1, "durationMs": 1000, "cols": 1, "rows": 1}
        self.manifest = {
            "id": "example", "provenance": {"converterVersion": "1.9.0"},
            "countdown": {"steps": {"three": "", "two": "ready.png"}},
            "songs": [{"difficulties": [{
                "chart": "chart.json", "sha256": refresh.sha(b"new chart"),
                "audio": [{"path": "music.ogg", "sha256": refresh.sha(b"music")}],
                "scene": {"cues": [{"kind": "video", "cutscene": self.clip, "path": "intro.mp4"}]},
            }]}],
        }
        converter._write_output(self.pack, {
            "manifest.json": b'{"id":"example"}', "import-report.json": b"{}", "music.ogg": b"music",
            "chart.json": b"old chart", self.old_page: b"retired page",
        }, "example", replace=False)
        (self.pack / self.three).parent.mkdir(parents=True)
        (self.pack / self.three).write_bytes(b"unreferenced")
        (self.pack / "notes.txt").write_bytes(b"user notes")

    def build(self):
        pack = self.candidate / "packs" / self.pack.name
        converter._write_output(pack, {
            "manifest.json": json.dumps(self.manifest).encode(), "import-report.json": b"{}",
            "chart.json": b"new chart", "music.ogg": b"music", "ready.png": b"ready",
            self.clip: json.dumps(self.sheet).encode(), self.page: b"sheet", "intro.ogg": b"sound",
            "intro.mp4": b"video", "Art/new.png": b"art",
        }, "example", replace=False)
        report = self.candidate / "candidate-verification.json"
        write(report, {
            "loaderVersion": "1.7.0", "converterVersion": "1.9.0", "sourceSha256": self.sources,
            "savedPlaceSha256": refresh.sha(b"place"), "stageMapsSha256": {"index.json": refresh.sha(b"{}")},
            "packs": [{"folder": pack.name, "manifestSha256": digest(pack / "manifest.json")}],
        })
        write(self.candidate / "test-verification.json", {
            "result": "passed", "candidateReportSha256": digest(report), "sourceSha256": self.sources,
        })
        return pack

    def snapshot(self):
        return {p.relative_to(self.library): digest(p) if p.is_file() else None for p in self.library.rglob("*")}

    def test_overlay_preserves_extras_and_skips_identical_files_on_every_run(self):
        candidate = self.build()
        originals = self.snapshot()
        plan = promotion.plan(self.candidate, self.library)
        self.assertEqual(self.snapshot(), originals)
        self.assertEqual(plan["identical"], 2)
        self.assertEqual(plan["liveOnlyRetained"], sorted(f"ExampleImport/{name}"
                                                         for name in (self.three, self.old_page, "notes.txt")))
        self.assertEqual(plan["overwritten"], ["ExampleImport/.pfn-codename-import.json",
                                               "ExampleImport/chart.json", "ExampleImport/manifest.json"])
        backup = promotion.apply(plan, self.backups)
        self.assertEqual(read(backup / "plan.json"), plan)
        self.assertEqual(read(backup / "receipt.json")["liveOnlyRetained"], 3)
        self.assertEqual((backup / "before/ExampleImport/chart.json").read_bytes(), b"old chart")
        self.assertFalse((backup / "before/ExampleImport/music.ogg").exists())
        for path in candidate.rglob("*"):
            if path.is_file():
                self.assertEqual(digest(self.pack / path.relative_to(candidate)), digest(path))
        for name in [*plan["liveOnlyRetained"], "fnfmodtest_loader.luau", "StageMaps/index.json"]:
            self.assertEqual(digest(self.library / name), originals[Path(name)])
        again = promotion.plan(self.candidate, self.library)
        self.assertEqual(again["bytesToCopy"], 0)
        self.assertIsNone(promotion.apply(again, self.backups))
        self.assertEqual(list(self.backups.iterdir()), [backup])

    def test_a_retained_image_cannot_fill_a_missing_countdown_reference(self):
        self.manifest["countdown"]["steps"]["three"] = self.three
        self.build()
        with self.assertRaisesRegex(ValueError, "three.png"):
            promotion.plan(self.candidate, self.library)

    def test_a_retired_page_cannot_fill_a_missing_candidate_sheet(self):
        self.sheet["pages"] = [self.old_page]
        self.build()
        with self.assertRaisesRegex(ValueError, "page_001.png"):
            promotion.plan(self.candidate, self.library)

    def test_bad_hash_in_candidate_prevents_any_copy(self):
        pack = self.build()
        (pack / self.page).write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "modified"):
            promotion.plan(self.candidate, self.library)

    def test_failed_publish_restores_old_files_and_removes_only_new_files(self):
        self.build()
        originals = self.snapshot()
        plan = promotion.plan(self.candidate, self.library)
        replace = os.replace

        def interrupt(source, destination):
            if destination == self.pack / "manifest.json":
                self.assertEqual((self.pack / "chart.json").read_bytes(), b"new chart")
                self.assertTrue((self.pack / self.page).exists())
                raise OSError("interrupted")
            replace(source, destination)

        with patch.object(os, "replace", side_effect=interrupt), self.assertRaisesRegex(OSError, "interrupted"):
            promotion.apply(plan, self.backups)
        self.assertEqual(self.snapshot(), originals)
        self.assertFalse(list(self.backups.rglob("receipt.json")))

    def test_concurrent_edit_survives_a_stale_plan(self):
        self.build()
        plan = promotion.plan(self.candidate, self.library)
        (self.pack / "chart.json").write_bytes(b"local edit")
        edited = self.snapshot()
        with self.assertRaisesRegex(ValueError, "differs from the planned file"):
            promotion.apply(plan, self.backups)
        self.assertEqual(self.snapshot(), edited)

    def test_mismatched_loader_or_index_blocks_writes_even_after_planning(self):
        self.build()
        plan = promotion.plan(self.candidate, self.library)
        (self.library / "fnfmodtest_loader.luau").write_bytes(b"earlier release")
        drift = promotion.plan(self.candidate, self.library)
        self.assertFalse(drift["loaderMatches"])
        before = self.snapshot()
        for stale in (plan, drift):
            with self.assertRaisesRegex(ValueError, "loader"):
                promotion.apply(stale, self.backups)
        self.assertEqual(self.snapshot(), before)
        (self.library / "fnfmodtest_loader.luau").write_bytes(b"release")
        (self.library / "StageMaps/index.json").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "StageMaps"):
            promotion.plan(self.candidate, self.library)
        with self.assertRaisesRegex(ValueError, "StageMaps"):
            promotion.apply(plan, self.backups)
        self.assertFalse(self.backups.exists())

    def test_packs_first_preserves_the_previous_loader_and_reports_it_separately(self):
        self.build()
        loader = self.library / "fnfmodtest_loader.luau"
        loader.write_bytes(b"earlier release")
        plan = promotion.plan(self.candidate, self.library)
        backup = promotion.apply(plan, self.backups, packs_first=True)
        self.assertEqual(loader.read_bytes(), b"earlier release")
        self.assertFalse(read(backup / "receipt.json")["loaderMatches"])
        updated = promotion.plan(self.candidate, self.library)
        self.assertFalse(updated["loaderMatches"])
        self.assertEqual(updated["bytesToCopy"], 0)

    def test_loader_change_during_copy_rolls_back_only_pack_changes(self):
        self.build()
        loader = self.library / "fnfmodtest_loader.luau"
        loader.write_bytes(b"earlier release")
        before = self.snapshot()
        plan = promotion.plan(self.candidate, self.library)
        replace = os.replace

        def switch_loader(source, destination):
            replace(source, destination)
            if destination == self.pack / "manifest.json":
                loader.write_bytes(b"concurrent update")

        with patch.object(os, "replace", side_effect=switch_loader), self.assertRaisesRegex(ValueError, "loader changed"):
            promotion.apply(plan, self.backups, packs_first=True)
        before[loader.relative_to(self.library)] = refresh.sha(b"concurrent update")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(self.backups.rglob("receipt.json")))


if __name__ == "__main__":
    unittest.main()
