"""Camera accounting and sibling events.json coverage checks.

Run: python -B -m unittest discover -s tests -p test_event_coverage.py -v
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "converters" / "codename_to_afn.py"
SPEC = importlib.util.spec_from_file_location("codename_to_afn", SCRIPT)
IMPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORTER)


def note(time=0, lane=0, sustain=0):
    return {"time": time, "id": lane, "sLen": sustain, "type": 0}


def codename_chart(events):
    return {
        "codenameChart": True, "scrollSpeed": 2.5, "stage": "authored-stage",
        "noteTypes": [], "events": events,
        "strumLines": [
            {"type": 0, "characters": ["authored-opponent"], "notes": [note(0, 3)]},
            {"type": 1, "characters": ["bf"], "notes": [note(500.5, 1)]},
            {"type": 2, "characters": ["gf"], "notes": []},
        ],
    }


def codename_metadata():
    return {"bpm": 120, "displayName": "Authored Song", "needsVoices": True}


def row(report, name):
    return next(entry for entry in report["eventReport"] if entry["name"] == name)


def psych_chart(events):
    return {"song": {
        "song": "fixture", "bpm": 120, "speed": 2.5,
        "player1": "bf", "player2": "opp", "stage": "stage", "needsVoices": True,
        "notes": [
            {"sectionBeats": 4, "mustHitSection": False, "sectionNotes": [[0, 0, 0]]},
            {"sectionBeats": 4, "mustHitSection": True, "sectionNotes": [[2000, 0, 0]]},
        ],
        "events": events,
    }}


TWEEN_DAD = ["camera tween", "dad", "sineInOut,2"]


class CodenameCameraAccountingTests(unittest.TestCase):
    def test_same_time_conflict_supersedes_first_and_keeps_last_wins_cue(self):
        source = codename_chart([
            {"time": 100, "name": "Camera Movement", "params": [0]},
            {"time": 100, "name": "Camera Movement", "params": [1]},
        ])
        out, report = IMPORTER.convert_chart(source, codename_metadata())
        self.assertEqual(out["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 0}, {"StrumTime": 100, "Target": 1}])
        movement = row(report, "Camera Movement")
        self.assertEqual(movement["count"], 2)
        self.assertEqual(movement["deliveries"], {"song.camEvents": 1, "superseded": 1})
        self.assertEqual(sum(movement["deliveries"].values()), movement["count"])
        self.assertEqual(len(report["sourceEvents"]), 2)

    def test_consecutive_same_target_is_coalesced_and_warned(self):
        source = codename_chart([
            {"time": 100, "name": "Camera Movement", "params": [1]},
            {"time": 200, "name": "Camera Movement", "params": [1]},
        ])
        out, report = IMPORTER.convert_chart(source, codename_metadata())
        self.assertEqual(out["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 0}, {"StrumTime": 100, "Target": 1}])
        movement = row(report, "Camera Movement")
        self.assertEqual(movement["deliveries"], {"song.camEvents": 1, "coalesced": 1})
        self.assertIn("camera-coalesced", [w["code"] for w in report["warnings"]])

    def test_camera_position_same_time_conflict_is_superseded_and_warned(self):
        source = codename_chart([
            {"time": 100, "name": "Camera Position",
             "params": [700, 550, False, 4, "expo", "Out", False]},
            {"time": 100, "name": "Camera Position",
             "params": [700, 500, True, 4, "expo", "Out", False]},
        ])
        out, report = IMPORTER.convert_chart(source, codename_metadata(), position_origin=(700, 500))
        cue = next(c for c in out["song"]["camEvents"] if c["StrumTime"] == 100)
        self.assertEqual(cue, {"StrumTime": 100, "Target": 2, "Duration": 4,
                               "Easing": "Exponential", "EasingDirection": "Out"})
        position = row(report, "Camera Position")
        self.assertEqual(position["count"], 2)
        self.assertEqual(position["deliveries"], {"song.camEvents": 1, "superseded": 1})
        self.assertIn("camera-superseded", [w["code"] for w in report["warnings"]])
        self.assertEqual(len(report["sourceEvents"]), 2)


class PsychCameraTweenTests(unittest.TestCase):
    def cue_at(self, out, time):
        return next(c for c in out["song"]["camEvents"] if c["StrumTime"] == time)

    def test_tween_timing_preserved_with_same_target_speed_only_either_order(self):
        target = ["camera_target", "dad", "1"]
        for label, pair in (("tween-first", [TWEEN_DAD, target]),
                            ("target-first", [target, TWEEN_DAD])):
            with self.subTest(order=label):
                out, report = IMPORTER.convert_psych_chart(
                    psych_chart([[2500, pair]]))
                cue = self.cue_at(out, 2500)
                self.assertEqual(cue["Target"], 0)
                self.assertEqual(cue["Duration"], 16.0)
                self.assertEqual(cue["Easing"], "Sine")
                self.assertEqual(cue["EasingDirection"], "InOut")
                tween = row(report, "camera tween")
                self.assertEqual(tween["deliveries"], {"song.camEvents": 1})
                self.assertEqual(row(report, "camera_target")["deliveries"], {"song.camEvents": 1})
                self.assertEqual(len(report["sourceEvents"]), 2)

    def test_conflicting_speed_target_does_not_inherit_prior_pan(self):
        pair = [["camera tween", "bf", "sineInOut,2"], ["camera_target", "dad", "1"]]
        out, report = IMPORTER.convert_psych_chart(psych_chart([[2500, pair]]))
        cue = self.cue_at(out, 2500)
        self.assertEqual(cue, {"StrumTime": 2500, "Target": 0})
        self.assertEqual(row(report, "camera tween")["deliveries"], {"superseded": 1})
        self.assertEqual(row(report, "camera_target")["deliveries"], {"song.camEvents": 1})

    def test_snap_supersedes_same_time_tween(self):
        pair = [TWEEN_DAD, ["camera_target", "dad", "snap"]]
        out, report = IMPORTER.convert_psych_chart(psych_chart([[2500, pair]]))
        cue = self.cue_at(out, 2500)
        self.assertEqual(cue, {"StrumTime": 2500, "Target": 0, "Easing": "Instant"})
        self.assertEqual(row(report, "camera tween")["deliveries"], {"superseded": 1})

    def test_repeated_tween_to_same_target_is_coalesced(self):
        out, report = IMPORTER.convert_psych_chart(
            psych_chart([[2500, [TWEEN_DAD]], [2600, [list(TWEEN_DAD)]]]))
        self.assertEqual(self.cue_at(out, 2500)["Target"], 0)
        self.assertNotIn(2600, [c["StrumTime"] for c in out["song"]["camEvents"]])
        tween = row(report, "camera tween")
        self.assertEqual(tween["count"], 2)
        self.assertEqual(tween["deliveries"], {"song.camEvents": 1, "coalesced": 1})
        self.assertEqual(sum(tween["deliveries"].values()), tween["count"])


def write_variant_pack(root, *, declared_events):
    pack = root / "psychpack"
    for folder in ("data/testsong", "data/other-mix", "songs/testsong",
                   "songs/other-mix", "characters", "images/icons"):
        (pack / folder).mkdir(parents=True)
    (pack / "pack.json").write_text(json.dumps(
        {"name": "Psych Fixture", "author": "Fixture Artist", "version": "1"}), encoding="utf-8")

    def chart(declared):
        return {"song": {
            "song": declared, "bpm": 120, "speed": 2.5, "player1": "bf", "player2": "opp",
            "stage": "stage", "needsVoices": True,
            "notes": [
                {"sectionBeats": 4, "mustHitSection": False, "sectionNotes": [[0, 0, 0], [500, 5, 0]]},
                {"sectionBeats": 4, "mustHitSection": True, "sectionNotes": [[2000, 1, 0]]},
            ],
            "events": [],
        }}

    (pack / "data" / "testsong" / "testsong.json").write_text(
        json.dumps(chart("testsong")), encoding="utf-8")
    (pack / "data" / "testsong" / "testsong-raffi.json").write_text(
        json.dumps(chart("Other Mix")), encoding="utf-8")
    (pack / "data" / "testsong" / "events.json").write_text(json.dumps(
        {"events": [[1000, [["Play Animation", "sibling-only", "bf"]]]]}), encoding="utf-8")
    if declared_events:
        (pack / "data" / "other-mix" / "events.json").write_text(json.dumps(
            {"events": [[1500, [["Play Animation", "declared-only", "bf"]]]]}), encoding="utf-8")
    (pack / "characters" / "opp.json").write_text(
        json.dumps({"healthicon": "icon-opp"}), encoding="utf-8")
    (pack / "images" / "icons" / "icon-opp.png").write_bytes(b"fake-png-bytes")
    for folder in ("testsong", "other-mix"):
        for name in ("Inst.ogg", "Voices.ogg"):
            (pack / "songs" / folder / name).write_bytes(b"fixture-audio:" + name.encode())
    return pack


class SiblingEventsWarningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pfn-event-coverage-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def convert_variant(self, declared_events):
        pack = write_variant_pack(self.root / ("declared" if declared_events else "missing"),
                                  declared_events=declared_events)
        output = self.root / ("out-declared" if declared_events else "out-missing")
        manifest = IMPORTER.convert_pack(pack, output, "fixture")
        difficulties = {d["id"]: d for d in manifest["songs"][0]["difficulties"]}
        return manifest, output, difficulties

    def test_sibling_events_warn_and_are_never_injected(self):
        for declared_events in (True, False):
            with self.subTest(declared_events=declared_events):
                manifest, output, difficulties = self.convert_variant(declared_events)
                warnings = [w for w in manifest["warnings"]
                            if w.get("code") == "unloaded-sibling-events"]
                self.assertEqual(len(warnings), 1)
                self.assertTrue(warnings[0]["chart"].endswith("testsong-raffi.json"))
                variant_text = (output / difficulties["raffi"]["chart"]).read_text(encoding="utf-8")
                self.assertNotIn("sibling-only", variant_text)
                if declared_events:
                    self.assertIn("declared-only", variant_text)
                else:
                    self.assertNotIn("declared-only", variant_text)
                base_text = (output / difficulties["normal"]["chart"]).read_text(encoding="utf-8")
                self.assertIn("sibling-only", base_text)


if __name__ == "__main__":
    unittest.main()
