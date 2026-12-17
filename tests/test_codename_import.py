"""Offline importer checks. Run: python -m unittest discover -s tests -p test_codename_import.py -v"""

from __future__ import annotations

import copy
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "converters" / "codename_to_afn.py"
SPEC = importlib.util.spec_from_file_location("codename_to_afn", SCRIPT)
IMPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORTER)
ImportValidationError = IMPORTER.ImportValidationError


def note(time=0, lane=0, sustain=0, kind=0):
    return {"time": time, "id": lane, "sLen": sustain, "type": kind}


def chart():
    return {
        "codenameChart": True, "scrollSpeed": 2.5, "stage": "authored-stage",
        "noteTypes": [], "events": [],
        "strumLines": [
            {"type": 0, "characters": ["authored-opponent"],
             "notes": [note(1000.125, 0, 125.0625), note(0, 3)]},
            {"type": 1, "characters": ["bf"],
             "notes": [note(500.5, 1), note(1500.75, 2, 600.125)]},
            {"type": 2, "characters": ["gf"], "notes": []},
        ],
    }


def metadata():
    return {"bpm": 120, "displayName": "Authored Song", "needsVoices": True}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows(converted):
    return [row for section in converted["song"]["notes"] for row in section["sectionNotes"]]


def hashes(directory):
    return {path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(directory.rglob("*")) if path.is_file()}


def write_pack(root, *, source_chart=None, meta=None, voices=("Voices.ogg",)):
    pack = root / "pack"
    song = pack / "songs" / "authored song"
    (song / "charts").mkdir(parents=True)
    (song / "song").mkdir()
    (song / "charts" / "normal.json").write_text(
        json.dumps(source_chart if source_chart is not None else chart()), encoding="utf-8")
    (song / "meta.json").write_text(json.dumps(meta if meta is not None else metadata()), encoding="utf-8")
    # Tiny authored bytes test transport only; no claim that these are playable audio.
    for name in ("Inst.ogg", *voices):
        (song / "song" / name).write_bytes(b"OggS-authored-fixture-" + name.encode())
    return pack


class ChartConversionTests(unittest.TestCase):
    def test_absolute_camera_keeps_interrupted_moves_and_step_flashes(self):
        data = chart()
        data["events"] = [
            {"time": 5, "name": "Camera Position", "params": [720, 500, True, 1, "elastic", "Out", False]},
            {"time": 65.125, "name": "Camera Position", "params": [720, 500, True, 1, "sine", "Out", False]},
            {"time": 125, "name": "Camera Flash", "params": [True, -16777216, 4, "camHUD"]},
            {"time": 200, "name": "Camera Flash", "params": [False, -1, 1, "camHUD"]},
        ]
        out, _ = IMPORTER.convert_chart(data, metadata(), position_origin=(700, 500))
        camera = out["song"]["camEvents"]
        self.assertEqual([c["StrumTime"] for c in camera], [0, 5, 65.125])
        self.assertEqual(camera[1]["Position"], {"X": 20, "Y": 0})
        self.assertEqual(camera[1]["Easing"], "Elastic")
        self.assertEqual(camera[2]["Easing"], "Sine")
        self.assertEqual(out["song"]["events"], [
            [125, [["Afternight Flash Reverse", 0.5, "#000000"]]],
            [200, [["Afternight Flash", 0.125, "#FFFFFF"]]],
        ])

    def test_pair_mapping_and_precision_are_preserved(self):
        original = chart()
        before = copy.deepcopy(original)
        result, report = IMPORTER.convert_chart(original, metadata(), song_id="authored-song")
        self.assertEqual(rows(result), [
            [0, 3, 0, ""], [500.5, 5, 0, ""],
            [1000.125, 0, 125.0625, ""], [1500.75, 6, 600.125, ""],
        ])
        self.assertEqual(original, before, "conversion must not mutate its input")
        self.assertEqual(report["stats"]["opponentNotes"], 2)
        self.assertEqual(report["stats"]["playerNotes"], 2)
        self.assertEqual(report["stats"]["holds"], 2)
        self.assertEqual(report["stats"]["lastNoteMs"], 1500.75)
        self.assertEqual(report["stats"]["lastSustainEndMs"], 2100.875)
        self.assertEqual(result["song"]["keyCount"], 4)
        self.assertEqual(result["song"]["playerKeyCount"], 4)
        self.assertEqual(result["song"]["players"], 2)
        self.assertNotIn("codenameChart", result)
        self.assertNotIn("codenameChart", result["song"])
        self.assertNotIn("codenameEvents", result["song"])
        self.assertNotIn("bpmChanges", result)
        self.assertNotIn("afnOffset", result["song"])
        self.assertEqual(result["sliderVelocities"], [{"startTime": 0, "multiplier": 1}])

    def test_roles_follow_types_even_if_the_first_two_lines_are_reversed(self):
        source = chart()
        source["strumLines"][:2] = reversed(source["strumLines"][:2])
        result, _ = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(rows(result), rows(IMPORTER.convert_chart(chart(), metadata())[0]))

    def test_empty_extra_opponent_line_is_ignored_before_role_counting(self):
        source = chart()
        source["strumLines"][2]["type"] = 0
        result, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(len(rows(result)), 4)
        self.assertEqual(report["sourceStrumLines"][2]["role"], "extra-empty")
        source["strumLines"][2]["notes"] = [note()]
        with self.assertRaisesRegex(ImportValidationError, "extra nonempty"):
            IMPORTER.convert_chart(source, metadata())

    def test_section_duration_uses_milliseconds_and_covers_the_hold_tail(self):
        result, report = IMPORTER.convert_chart(chart(), metadata())
        section = result["song"]["notes"][0]
        # 2100.875 ms needs 4.20175 beats at 120, so round up to eight beats.
        self.assertEqual(section["sectionBeats"], 8)
        self.assertEqual(section["sectionBeats"] * 60000 / 120, 4000)
        self.assertEqual(report["stats"]["durationMs"], 4000)
        self.assertFalse(section["mustHitSection"])
        source = chart()
        source["strumLines"][0]["notes"] = []
        source["strumLines"][1]["notes"] = [note(1000, 1, 1000)]
        result, _ = IMPORTER.convert_chart(source, metadata())
        self.assertGreater(result["song"]["notes"][0]["sectionBeats"] * 500, 2000)

    def test_bpm_change_timing_and_holds_across_tempo_boundary(self):
        source = chart()
        source["strumLines"][0]["notes"] = [note(750.125, 0, 1000.5)]
        source["strumLines"][1]["notes"] = [note(1000.25, 3), note(1500.25, 1)]
        source["events"] = [{"time": 1000.25, "name": "BPM Change", "params": [240]}]
        result, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(result["bpmChanges"], [{"startTime": 1000.25, "bpm": 240}])
        first, second = result["song"]["notes"]
        self.assertAlmostEqual(first["sectionBeats"] * 60000 / 120, 1000.25)
        self.assertEqual(first["sectionNotes"], [[750.125, 0, 1000.5, ""]])
        self.assertEqual(second["sectionNotes"][0], [1000.25, 7, 0, ""])
        self.assertEqual(second["bpm"], 240)
        self.assertTrue(second["changeBPM"])
        self.assertAlmostEqual(first["sectionBeats"] * 500 + second["sectionBeats"] * 250,
                               report["stats"]["durationMs"])
        self.assertGreater(report["stats"]["durationMs"], 1750.625)

    def test_time_zero_bpm_is_folded_into_song_bpm_and_preserved_as_an_event(self):
        source = chart()
        source["events"] = [
            {"time": 0, "name": "BPM Change", "params": [185]},
            {"time": 93081.0810810811, "name": "Scroll Speed Change",
             "params": [True, 2.8, 4, "linear", "In"]},
        ]
        meta = metadata()
        meta["bpm"] = 92.5
        result, report = IMPORTER.convert_chart(source, meta)
        self.assertEqual(result["song"]["bpm"], 185)
        self.assertEqual(report["sourceBpm"], 92.5)
        self.assertEqual(result["bpmChanges"], [{"startTime": 0, "bpm": 185}])
        self.assertEqual(report["sourceEvents"], source["events"])
        self.assertEqual(result["pfnEvents"], [])
        self.assertAlmostEqual(result["song"]["events"][0][0] / (60000 / 185), 287)
        self.assertFalse(result["song"]["notes"][0]["changeBPM"])

    def test_simultaneous_events_and_stacked_notes_are_retained_and_reported(self):
        source = chart()
        source["strumLines"][0]["notes"] = [note(1, 1), note(1, 1), note(1, 2)]
        source["strumLines"][1]["notes"] = [note(1, 1)]
        source["events"] = [
            {"time": 1, "name": "Camera Movement", "params": [0]},
            {"time": 1, "name": "Camera Movement", "params": [0]},
        ]
        result, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(len(rows(result)), 4)
        self.assertEqual(report["sourceEvents"], source["events"])
        self.assertEqual(result["song"]["camEvents"], [{"StrumTime": 0, "Target": 0}])
        self.assertEqual(result["pfnEvents"], [])
        duplicates = report["duplicates"]
        self.assertEqual(duplicates["noteTimestamps"], [{"time": 1, "count": 4, "lanes": [1, 1, 2, 5]}])
        self.assertEqual(duplicates["noteLanes"][0]["count"], 2)
        self.assertEqual(duplicates["exactEvents"][0]["count"], 2)
        self.assertEqual(report["stats"]["stackedNoteGroups"], 1)

    def test_event_statuses_distinguish_ports_from_arbitrary_script_calls(self):
        source = chart()
        source["events"] = [
            {"time": 20, "name": "Unknown Effect", "params": ["literal data", {"x": 1}]},
            {"time": 0, "name": "Camera Movement", "params": [2]},
            {"time": 1, "name": "HScript Call", "params": ["beatSwitch", "4"]},
            {"time": 2, "name": "HScript Call", "params": ["tankShoot", ""]},
            {"time": 3, "name": "HScript Call", "params": ["arbitraryFunction", ""]},
            {"time": 4, "name": "Camera Modulo Change", "params": [4, 0.1]},
            {"time": 5, "name": "Play Animation", "params": [0, "ugh", True]},
            {"time": 6, "name": "Scroll Speed Change", "params": [True, 2.8, 4, "linear", "In", False]},
        ]
        result, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(report["sourceEvents"], source["events"])
        self.assertEqual([e["time"] for e in result["pfnEvents"]], [1, 2, 3, 20])
        self.assertEqual(result["song"]["camEvents"], [{"StrumTime": 0, "Target": 2}])
        self.assertEqual(result["song"]["events"], [
            [4, [["Codename Camera Bop", [4, 0.1], ""]]],
            [5, [["Codename Play Animation", [0, "ugh", True], ""]]],
            [6, [["Codename Scroll Speed Change", [True, 2.8, 4, "linear", "In", False], ""]]],
        ])
        self.assertNotIn("Vector2", json.dumps(result))
        statuses = {entry["name"]: entry for entry in report["eventReport"]}
        self.assertEqual(statuses["Camera Movement"]["status"], "native")
        self.assertEqual(statuses["Unknown Effect"]["status"], "unsupported")
        self.assertEqual(statuses["HScript Call"]["status"], "partial-port")
        calls = {entry["name"]: entry["status"] for entry in statuses["HScript Call"]["calls"]}
        self.assertEqual(calls, {"beatSwitch": "counted-noop", "tankShoot": "counted-noop", "arbitraryFunction": "unsupported"})

    def test_codename_camera_indices_conflicts_offset_and_invalid_target(self):
        source = chart()
        source["strumLines"][:2] = reversed(source["strumLines"][:2])
        source["events"] = [
            {"time": 125, "name": "Camera Movement", "params": [1]},
            {"time": 200, "name": "Camera Movement", "params": [0]},
            {"time": 200, "name": "Camera Movement", "params": [2]},
            {"time": 300, "name": "Camera Movement", "params": [2, True, 3, "sine", "Out", 24, -10]},
            {"time": 400, "name": "Camera Movement", "params": [99]},
            {"time": 500, "name": "Camera Movement", "params": [0, False]},
            {"time": 500, "name": "Play Animation", "params": [0, "hey", True]},
        ]
        before = copy.deepcopy(source)
        result, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(source, before)
        self.assertEqual(result["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 1}, {"StrumTime": 125, "Target": 0},
            {"StrumTime": 200, "Target": 2},
            {"StrumTime": 300, "Target": 2, "Position": {"X": 24, "Y": -10},
             "Duration": 3, "Easing": "Sine", "EasingDirection": "Out"},
            {"StrumTime": 500, "Target": 1, "Easing": "Instant"},
        ])
        self.assertEqual(result["song"]["events"], [[500, [["Codename Play Animation", [1, "hey", True], ""]]]])
        self.assertEqual(report["eventReport"][0]["deliveries"]["unsupported"], 1)
        self.assertFalse(result["pfnEvents"])

    def test_codename_single_camera_zoom_and_instant_scroll(self):
        source = chart()
        source["events"] = [
            {"time": 100, "name": "Add Camera Zoom", "params": [0.05, "camHUD"]},
            {"time": 200, "name": "Add Camera Zoom", "params": [0.1, "camGame"]},
            {"time": 200, "name": "Scroll Speed Change", "params": [False, 2.5, 8, "linear", "In"]},
            {"time": 250, "name": "Camera Modulo Change", "params": [8, 1, "STEP"]},
        ]
        result, _ = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(result["song"]["events"], [
            [100, [["Add Camera Zoom", 0, 0.05]]],
            [200, [["Add Camera Zoom", 0.1, 0], ["Codename Scroll Speed Change", [False, 2.5, 0, "linear", "In"], ""]]],
            [250, [["Codename Camera Bop", [2, 1, "STEP"], ""]]],
        ])

    def test_known_callback_name_does_not_authorize_an_unknown_signature(self):
        source = chart()
        source["events"] = [{"time": 0, "name": "HScript Call", "params": ["beatSwitch", "99"]}]
        _, report = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(report["eventReport"][0]["status"], "unsupported")

    def test_metadata_bpm_is_required_even_when_chart_root_has_bpm(self):
        source = chart()
        source["bpm"] = 150
        with self.assertRaisesRegex(ImportValidationError, "missing required bpm"):
            IMPORTER.convert_chart(source, {})

    def test_invalid_finite_numbers_lanes_layout_and_note_types_fail(self):
        cases = [("time", float("nan")), ("time", float("inf")), ("time", -1),
                 ("sLen", -0.25), ("sLen", float("-inf")), ("id", -1), ("id", 4),
                 ("id", 0.5), ("id", True), ("type", 1)]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                source = chart()
                source["strumLines"][0]["notes"][0][key] = value
                with self.assertRaises(ImportValidationError):
                    IMPORTER.convert_chart(source, metadata())
        for key, value in (("type", 2), ("type", "0"), ("keyCount", 5)):
            with self.subTest(key=key, value=value):
                source = chart()
                source["strumLines"][0][key] = value
                with self.assertRaises(ImportValidationError):
                    IMPORTER.convert_chart(source, metadata())
        for value in (0, -120, "120", True, float("nan")):
            meta = metadata()
            meta["bpm"] = value
            with self.subTest(bpm=value), self.assertRaises(ImportValidationError):
                IMPORTER.convert_chart(chart(), meta)
        source = chart()
        source["events"] = [{"time": 0, "name": "Unknown", "params": [{"nested": float("nan")}]}]
        with self.assertRaisesRegex(ImportValidationError, "finite"):
            IMPORTER.convert_chart(source, metadata())

    def test_bpm_parameter_string_is_numeric_but_nonfinite_and_missing_values_fail(self):
        source = chart()
        source["events"] = [{"time": 1.125, "name": "BPM Change", "params": ["123"]}]
        result, _ = IMPORTER.convert_chart(source, metadata())
        self.assertEqual(result["bpmChanges"], [{"startTime": 1.125, "bpm": 123.0}])
        for params in ([], ["nan"], [0], [True], ["not a tempo"]):
            source["events"][0]["params"] = params
            with self.subTest(params=params), self.assertRaises(ImportValidationError):
                IMPORTER.convert_chart(source, metadata())

    def test_empty_chart_and_nondefault_measure_are_bounded(self):
        source = chart()
        for line in source["strumLines"]:
            line["notes"] = []
        meta = metadata()
        meta["beatsPerMeasure"] = 3
        result, report = IMPORTER.convert_chart(source, meta)
        self.assertEqual(result["song"]["notes"][0]["sectionBeats"], 3)
        self.assertEqual(result["song"]["timeSignature"], "3/4")
        self.assertEqual(report["stats"]["durationMs"], 1500)


class PackConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pfn-codename-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "output"

    def test_manifest_paths_hashes_and_audio_are_local_and_byte_identical(self):
        pack = write_pack(self.root)
        before = hashes(pack)
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertEqual(manifest["schema"], "pfn-mod/1")
        song = manifest["songs"][0]
        difficulty = song["difficulties"][0]
        self.assertEqual(song["id"], "authored-song")
        self.assertEqual(song["bpm"], 120)
        self.assertFalse(song["stageImported"])
        self.assertEqual(difficulty["chart"], "Charts/authored-song.normal.json")
        self.assertEqual(difficulty["sourceChars"], [
            {"side": "L", "characters": ["authored-opponent"]},
            {"side": "R", "characters": ["bf"]}, {"side": "GF", "characters": ["gf"]},
        ])
        self.assertEqual(difficulty["audio"], song["audio"])
        for audio in song["audio"]:
            self.assertFalse(Path(audio["path"]).is_absolute())
            original = pack / "songs" / "authored song" / "song" / Path(audio["path"]).name
            copied = self.output / audio["path"]
            self.assertEqual(original.read_bytes(), copied.read_bytes())
            self.assertEqual(hashlib.sha256(copied.read_bytes()).hexdigest(), audio["sha256"])
        self.assertEqual(before, hashes(pack))
        self.assertEqual(read_json(self.output / "manifest.json"), manifest)

    def test_explicit_split_voice_suffixes_and_character_stem_names(self):
        for opponent, suffix, filenames in (
                ("authored-opponent", "-opp", ("Voices-bf.ogg", "Voices-opp.ogg")),
                ("senpai", "-senpai", ("Voices-bf.ogg", "Voices-senpai.ogg"))):
            with self.subTest(opponent=opponent), tempfile.TemporaryDirectory(dir=self.root) as subdir:
                source = chart()
                source["strumLines"][0].update(characters=[opponent], vocalsSuffix=suffix)
                source["strumLines"][1]["vocalsSuffix"] = "-bf"
                directory = Path(subdir)
                pack = write_pack(directory, source_chart=source, voices=filenames)
                manifest = IMPORTER.convert_pack(pack, directory / "out", "authored")
                audio = {item["name"]: item["role"] for item in manifest["songs"][0]["audio"]}
                self.assertEqual(audio, {"Inst": "instrumental", "Voices-bf": "player-vocals",
                                         Path(filenames[1]).stem: "opponent-vocals"})

    def test_split_voices_are_found_by_character_without_hardcoded_opponent_names(self):
        pack = write_pack(self.root, voices=("Voices-bf.ogg", "Voices-authored-opponent.ogg"))
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        audio = {item["name"]: item["role"] for item in manifest["songs"][0]["audio"]}
        self.assertEqual(audio["Voices-authored-opponent"], "opponent-vocals")
        self.assertEqual(audio["Voices-bf"], "player-vocals")

    def test_missing_metadata_missing_bpm_and_missing_audio_fail_without_output(self):
        pack = write_pack(self.root)
        song = pack / "songs" / "authored song"
        (song / "meta.json").unlink()
        with self.assertRaisesRegex(ImportValidationError, "missing"):
            IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertFalse(self.output.exists())
        (song / "meta.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ImportValidationError, "bpm"):
            IMPORTER.convert_pack(pack, self.output, "authored")
        (song / "meta.json").write_text(json.dumps(metadata()), encoding="utf-8")
        (song / "song" / "Inst.ogg").unlink()
        with self.assertRaisesRegex(ImportValidationError, "instrumental"):
            IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertFalse(self.output.exists())

    def test_multiple_difficulties_use_actual_chart_files_and_distinct_audio_bindings(self):
        source = chart()
        source["strumLines"][0]["vocalsSuffix"] = "-opp"
        source["strumLines"][1]["vocalsSuffix"] = "-bf"
        meta = metadata()
        meta["difficulties"] = ["NORMAL", "HARD"]
        pack = write_pack(self.root, source_chart=source, meta=meta,
                          voices=("Voices.ogg", "Voices-bf.ogg", "Voices-opp.ogg"))
        (pack / "songs" / "authored song" / "charts" / "hard.json").write_text(json.dumps(chart()), encoding="utf-8")
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        difficulties = {item["id"]: item for item in manifest["songs"][0]["difficulties"]}
        self.assertEqual(set(difficulties), {"normal", "hard"})
        self.assertEqual(len(difficulties["normal"]["audio"]), 3)
        self.assertEqual(len(difficulties["hard"]["audio"]), 2)
        self.assertNotIn("difficulty-metadata-mismatch", {warning["code"] for warning in manifest["warnings"]})

    def test_scripts_are_inventoried_with_hashes_but_not_copied_or_executed(self):
        pack = write_pack(self.root)
        script_dir = pack / "songs" / "authored song" / "scripts"
        script_dir.mkdir()
        script_bytes = b"// Authored inventory fixture; deliberately not Haxe code.\n"
        (script_dir / "visual.hx").write_bytes(script_bytes)
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertEqual(len(manifest["scripts"]), 1)
        script = manifest["scripts"][0]
        self.assertEqual(script["path"], "songs/authored song/scripts/visual.hx")
        self.assertEqual(script["sha256"], hashlib.sha256(script_bytes).hexdigest())
        self.assertEqual(script["status"], "not-executed")
        self.assertFalse(script["imported"])
        self.assertFalse(list(self.output.rglob("*.hx")))

    def test_mod_metadata_and_icon_are_optional_local_assets(self):
        pack = write_pack(self.root)
        config = pack / "data" / "config"
        config.mkdir(parents=True)
        (config / "modpack.ini").write_text(
            '[Common] # comment\nNAME="Authored Mod"\nVERSION="2"\nAUTHOR="Fixture Artist"\nICON="icon.png"\n',
            encoding="utf-8")
        (pack / "icon.png").write_bytes(b"authored-image-transfer-fixture")
        song_meta = metadata()
        song_meta["icon"] = "authored-icon"
        (pack / "songs" / "authored song" / "meta.json").write_text(json.dumps(song_meta), encoding="utf-8")
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertEqual(manifest["title"], "Authored Mod")
        self.assertEqual(manifest["version"], "2")
        self.assertEqual(manifest["songs"][0]["artist"], "Fixture Artist")
        self.assertEqual(manifest["songs"][0]["difficulties"][0]["icon"], "authored-icon")
        self.assertEqual((self.output / manifest["icon"]).read_bytes(), (pack / "icon.png").read_bytes())

    def test_deterministic_output_and_no_silent_overwrite(self):
        pack = write_pack(self.root)
        IMPORTER.convert_pack(pack, self.output, "authored")
        expected = hashes(self.output)
        second_output = self.root / "second-output"
        IMPORTER.convert_pack(pack, second_output, "authored")
        self.assertEqual(expected, hashes(second_output))
        with self.assertRaisesRegex(ImportValidationError, "already exists"):
            IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertEqual(expected, hashes(self.output))
        IMPORTER.convert_pack(pack, self.output, "authored", replace=True)
        self.assertEqual(expected, hashes(self.output))

    def test_replace_refuses_foreign_output_added_files_modified_files_and_other_ids(self):
        pack = write_pack(self.root)
        self.output.mkdir()
        (self.output / "user.txt").write_text("user work", encoding="utf-8")
        with self.assertRaisesRegex(ImportValidationError, "not importer-owned"):
            IMPORTER.convert_pack(pack, self.output, "authored", replace=True)
        self.assertEqual((self.output / "user.txt").read_text(), "user work")
        owned = self.root / "owned"
        IMPORTER.convert_pack(pack, owned, "authored")
        with self.assertRaisesRegex(ImportValidationError, "mod id"):
            IMPORTER.convert_pack(pack, owned, "different", replace=True)
        (owned / "user.txt").write_text("user work", encoding="utf-8")
        with self.assertRaisesRegex(ImportValidationError, "added or removed"):
            IMPORTER.convert_pack(pack, owned, "authored", replace=True)
        (owned / "user.txt").unlink()
        (owned / "Charts" / "authored-song.normal.json").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ImportValidationError, "modified"):
            IMPORTER.convert_pack(pack, owned, "authored", replace=True)

    def test_invalid_source_keeps_previous_output_and_input_untouched(self):
        pack = write_pack(self.root)
        IMPORTER.convert_pack(pack, self.output, "authored")
        before = hashes(self.output)
        source_path = pack / "songs" / "authored song" / "charts" / "normal.json"
        source = chart()
        source["strumLines"][0]["notes"][0]["id"] = 9
        source_path.write_text(json.dumps(source), encoding="utf-8")
        bad_input = source_path.read_bytes()
        with self.assertRaises(ImportValidationError):
            IMPORTER.convert_pack(pack, self.output, "authored", replace=True)
        self.assertEqual(before, hashes(self.output))
        self.assertEqual(source_path.read_bytes(), bad_input)

    def test_overlapping_paths_and_slug_collisions_are_rejected(self):
        pack = write_pack(self.root)
        for output in (pack, pack / "build", self.root):
            with self.subTest(output=output), self.assertRaisesRegex(ImportValidationError, "overlap"):
                IMPORTER.convert_pack(pack, output, "authored", replace=True)
        second = pack / "songs" / "authored-song"
        (second / "charts").mkdir(parents=True)
        (second / "meta.json").write_text(json.dumps(metadata()), encoding="utf-8")
        (second / "charts" / "normal.json").write_text(json.dumps(chart()), encoding="utf-8")
        with self.assertRaisesRegex(ImportValidationError, "collision"):
            IMPORTER.convert_pack(pack, self.output, "authored")
        self.assertFalse(self.output.exists())

    def test_global_event_data_is_merged_without_code_execution(self):
        pack = write_pack(self.root)
        event = {"time": 2.125, "name": "Unknown Global", "params": ["data"]}
        (pack / "songs" / "authored song" / "events.json").write_text(json.dumps({"events": [event]}), encoding="utf-8")
        manifest = IMPORTER.convert_pack(pack, self.output, "authored")
        difficulty = manifest["songs"][0]["difficulties"][0]
        self.assertEqual(read_json(self.output / difficulty["chart"])["pfnEvents"], [event])
        self.assertEqual(difficulty["eventReport"][0]["status"], "unsupported")

    def test_cli_reports_validation_errors_and_accepts_convert_command(self):
        pack = write_pack(self.root)
        command = [sys.executable, "-B", str(SCRIPT), "convert", str(pack),
                   "--output", str(self.output), "--id", "authored"]
        first = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(second.returncode, 2)
        self.assertIn("already exists", second.stderr)
        third = subprocess.run([*command, "--replace"], capture_output=True, text=True, check=False)
        self.assertEqual(third.returncode, 0, third.stderr)


def write_psych_pack(root):
    pack = root / "psychpack"
    (pack / "data" / "testsong").mkdir(parents=True)
    (pack / "songs" / "testsong").mkdir(parents=True)
    (pack / "characters").mkdir(parents=True)
    (pack / "images" / "icons").mkdir(parents=True)
    (pack / "pack.json").write_text(json.dumps(
        {"name": "Psych Fixture", "author": "Fixture Artist", "version": "3"}), encoding="utf-8")
    chart = {"song": {
        "song": "testsong", "bpm": 120, "speed": 2.5, "player1": "bf", "player2": "opp",
        "gfVersion": "gf", "stage": "stage", "needsVoices": True,
        "notes": [
            {"lengthInSteps": 16, "mustHitSection": False,
             "sectionNotes": [[0, 0, 0], [500, 5, 250]]},
            {"lengthInSteps": 16, "mustHitSection": True, "changeBPM": True, "bpm": 60,
             "sectionNotes": [[2000, 1, 0], [2500, 6, 0]]},
        ],
        "events": [],
    }}
    (pack / "data" / "testsong" / "testsong.json").write_text(json.dumps(chart), encoding="utf-8")
    (pack / "data" / "testsong" / "events.json").write_text(json.dumps(
        {"song": {"events": [[1000, [["Play Animation", "hey", "bf"]]]]}}), encoding="utf-8")
    (pack / "data" / "testsong" / "script.lua").write_bytes(b"-- fixture script; must not be copied or executed\n")
    (pack / "characters" / "opp.json").write_text(json.dumps({"healthicon": "icon-opp"}), encoding="utf-8")
    (pack / "images" / "icons" / "icon-opp.png").write_bytes(b"fake-png-bytes")
    for name in ("Inst.ogg", "Voices-Player.ogg", "Voices-Opponent.ogg"):
        (pack / "songs" / "testsong" / name).write_bytes(b"fixture-audio:" + name.encode())
    return pack


class PsychPackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pfn-psych-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "output"

    def test_yerman_zoom_uses_previous_default_and_reviewed_handler(self):
        adapter = IMPORTER.yerman_effects
        data = {"song": "fixture", "bpm": 120, "notes": [{"sectionNotes": [[0, 1, 0]]}],
                "events": [[100, [["Zoom Camera", "1.2", ""]]],
                           [200, [["CamZoom Change", "sub", ".25"]]],
                           [300, [["CamZoom Change", "add", ""]]],
                           [400, [["CamZoom Change", "add", 0.05]]]]}
        hashes = {adapter.H_ZOOM_CAMERA, adapter.H_CAMZOOM_CHANGE}
        out, report = IMPORTER.convert_psych_chart(data, collection="yerman", script_hashes=hashes, stage_zoom=2)
        self.assertEqual(out["song"]["events"], [[100, [["Set Camera Zoom", 0.6, 0]]],
                                                 [200, [["Set Camera Zoom", 0.475, 0]]],
                                                 [400, [["Set Camera Zoom", 0.5, 0]]]])
        self.assertEqual([e["time"] for e in out["pfnEvents"]], [300])
        row = next(r for r in report["eventReport"] if r["name"] == "CamZoom Change")
        self.assertEqual(row["deliveries"], {"song.events": 2, "pfnEvents": 1})
        for pack, scripts in (("yerman", {adapter.H_ZOOM_CAMERA}), ("otherfloor", hashes)):
            out, _ = IMPORTER.convert_psych_chart(data, collection=pack, script_hashes=scripts)
            self.assertEqual([e["time"] for e in out["pfnEvents"] if e["name"] == "CamZoom Change"], [200, 300, 400])

    def test_yerman_source_muted_storyboard_stays_muted_in_media_cues(self):
        adapter = IMPORTER.yerman_effects
        _, _, _, cues = adapter.compile_track(
            {"notes": [{"sectionBeats": 4, "sectionNotes": []}]},
            [], {adapter.H_FUEGOBG}, 1, lambda step: step * 125,
        )
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["path"], "videos/YUHSTORYBOARD.mp4")
        self.assertTrue(cues[0]["muted"])

    def test_yerman_zoom_preserves_invalid_changes(self):
        invalid = [["add"], ["add", None], ["add", True], ["add", "nan"], ["sub", "1_0"],
                   ["add", "1_0"], ["add", "1e308"], ["sub", "1"], [" add", ".1"], ["ADD", ".1"]]
        data = {"song": "fixture", "bpm": 120, "notes": [{"sectionNotes": [[0, 1, 0]]}],
                "events": [[100, [["CamZoom Change", *args] for args in invalid]],
                           [200, [["CamZoom Change ", "add", ".1"]]],
                           [300, [["CamZoom Change", "sub", ".25"]]]]}
        out, report = IMPORTER.convert_psych_chart(data, collection="yerman", stage_zoom=0.5,
                                                  script_hashes={IMPORTER.yerman_effects.H_CAMZOOM_CHANGE})
        self.assertEqual(out["pfnEvents"], report["sourceEvents"][:-1])
        self.assertEqual(out["song"]["events"], [[300, [["Set Camera Zoom", 0.5, 0]]]])

    def test_yerman_contrast_does_not_persist_changes_over_per_frame_zoom(self):
        adapter = IMPORTER.yerman_effects
        data = {"song": "contrast", "bpm": 120, "notes": [
            {"mustHitSection": False, "sectionNotes": [[0, 1, 0]]},
            {"mustHitSection": True, "sectionNotes": [[2100, 1, 0]]}],
            "events": [[250, [["CamZoom Change", "sub", "0.25"]]], [2250, [["CamZoom Change", "add", ""]]]]}
        out, report = IMPORTER.convert_psych_chart(data, collection="yerman", stage_zoom=2.55,
                                                  script_hashes={adapter.H_CAMZOOM_CHANGE, adapter.H_SONG_CONTRAST})
        self.assertEqual(out["song"]["events"], [[0, [["Set Camera Zoom", 0.215686, 0]]],
                                                 [2000, [["Set Camera Zoom", 0.294118, 0]]]])
        self.assertEqual(out["pfnEvents"], report["sourceEvents"])
        self.assertEqual(report["eventReport"][0]["status"], "unsupported")

    def test_simpgirl_actions_require_reviewed_stage_and_rule(self):
        source = {"song": "fixture", "bpm": 120, "notes": [{"sectionNotes": [[0, 1, 130]]}],
                  "events": [[125, [["Stahen0", "", ""]]], [230, [["ortasikis", "", ""]]]]}
        untouched, report = IMPORTER.convert_psych_chart(source, collection="simpgirl")
        self.assertEqual(report["gameplay"], {"health": {"version": 1, "opponentHit": [], "noteMiss": []}})
        self.assertEqual([e["name"] for e in untouched["pfnEvents"]], ["Stahen0", "ortasikis"])
        hashes = {IMPORTER.stahen_effects.RULE, IMPORTER.stahen_effects.ALT_STAGE}
        out, report = IMPORTER.convert_psych_chart(source, collection="simpgirl", script_hashes=hashes)
        self.assertEqual(report["gameplay"]["spaceHeal"], 0.1)
        self.assertEqual(report["gameplay"]["drain"], [[0, 0.01, 0.1]])
        self.assertEqual(out["song"]["camEvents"][-1], {"StrumTime": 230, "Target": 2})

    def test_otherfloor_directional_camera_releases_during_silence(self):
        data = {"song": "test", "bpm": 120, "format": "psych_v1", "notes": [
            {"mustHitSection": False, "sectionNotes": [[150, 0, 0], [300, 6, 0], [355, 7, 0]]},
            {"mustHitSection": True, "sectionNotes": [[2100, 0, 0]]}]}
        out, _ = IMPORTER.convert_psych_chart(data, collection="otherfloor", script_hashes={IMPORTER.psych_shortpacks.MOVE_CAM})
        turns = out["song"]["camEvents"]
        self.assertEqual([t["StrumTime"] for t in turns], [0, 300, 355, 1355, 2000, 2100, 3100])
        self.assertEqual(turns[1]["Position"], {"X": 0, "Y": -20})
        self.assertEqual(turns[3], {"StrumTime": 1355, "Target": 0})

    def test_shared_and_alternate_recordings_do_not_double_split_vocals(self):
        pack = write_psych_pack(self.root)
        for name in ["Voices.ogg", "Voiceswasted.ogg"]:
            (pack / "songs/testsong" / name).write_bytes(b"alternate")
        manifest = IMPORTER.convert_pack(pack, self.output, "test")
        self.assertCountEqual([stem["role"] for stem in manifest["songs"][0]["audio"]],
                              ["instrumental", "player-vocals", "opponent-vocals"])

    def test_v1_lanes_keep_the_same_singer_when_the_camera_turns(self):
        source = {"song": "x", "format": "psych_v1", "bpm": 120, "notes": [
            {"mustHitSection": False, "sectionNotes": [[0, 0, 125, "Hey!"], [250, 7, 0, "alt2"]]},
            {"mustHitSection": True, "sectionNotes": [[2000, 0, 125], [2500, 7, 0]]},
            {"gfSection": True, "mustHitSection": False, "sectionNotes": [[4000, 5, 0, "GF Sing"]]},
        ]}
        before = copy.deepcopy(source)
        for fmt in ("psych_v1", "psych_v1_convert"):
            for data in ({**source, "format": fmt}, {"song": {**source, "format": fmt}}):
                result, report = IMPORTER.convert_psych_chart(data)
                self.assertEqual(rows(result), [[0, 4, 125, "Hey!"], [250, 3, 0, "alt2"],
                                                [2000, 0, 125], [2500, 7, 0], [4000, 1, 0, "GF Sing"]])
                self.assertNotIn("format", result["song"])
                self.assertEqual(report["stats"]["opponentNotes"], 3)
                self.assertEqual(report["stats"]["playerNotes"], 2)
                self.assertEqual([t["Target"] for t in result["song"]["camEvents"]], [0, 1, 2])
        self.assertEqual(source, before)
        legacy, _ = IMPORTER.convert_psych_chart({"song": {**source, "format": "legacy"}})
        self.assertEqual(rows(legacy)[0], [0, 0, 125, "Hey!"])

    def test_oneshot_release_uses_only_gameoverse_and_merges_sibling_events(self):
        root = self.root / "download"
        mods = root / "bin" / "mods"
        mods.mkdir(parents=True)
        pack = mods / "GameOverse"
        write_psych_pack(self.root).rename(pack)
        data = pack / "data" / "game-guardians"
        (pack / "data" / "testsong").rename(data)
        (pack / "songs" / "testsong").rename(pack / "songs" / "game-guardians")
        original = data / "testsong.json"
        song = read_json(original)["song"]
        song.update(song="game-guardians", format="psych_v1", events=[[0, [["Cam Speed", "0.8", ""]]]])
        original.unlink()
        (data / "game-guardians.json").write_text(json.dumps(song), encoding="utf-8")
        (data / "metadata.json").write_text('{"songRating": 13}', encoding="utf-8")
        (mods / "other").mkdir()
        (mods / "other" / "demo.lua").write_text("ignored", encoding="utf-8")
        strip = IMPORTER._write_png_rgba(4, 1, bytes([1, 2, 3, 255] * 2 + [0, 0, 20, 255] * 2))
        (pack / "images" / "icons" / "icon-opp.png").write_bytes(strip)
        manifest = IMPORTER.convert_pack(root, self.output, "gameoverse")
        self.assertEqual(manifest["title"], "FNF x Gameoverse")
        self.assertFalse(any("other/" in f["path"] for f in manifest["provenance"]["files"]))
        track, = manifest["songs"]
        self.assertEqual(track["title"], "Game Guardians")
        self.assertEqual(track["iconWidth"], 150)
        _, _, pixels = IMPORTER._read_png_rgba((self.output / manifest["icon"]).read_bytes())
        self.assertIn(bytes([1, 2, 3, 255]), pixels)
        self.assertNotIn(bytes([0, 0, 20, 255]), pixels)
        diff, = track["difficulties"]
        self.assertTrue((root / diff["source"]).is_file())
        chart = read_json(self.output / diff["chart"])
        self.assertEqual(chart["song"]["events"], [[0, [["Set Property", "camGame.cameraSpeed", 0.8]]],
                                                   [1000, [["Play Animation", "hey", "bf"]]]])

    def test_target_zero_holds_across_sections_and_tweens_use_the_current_bpm(self):
        source = {"song": "pans", "bpm": 120, "notes": [
            {"mustHitSection": True, "sectionBeats": 1},
            {"mustHitSection": False, "sectionBeats": 1, "changeBPM": True, "bpm": 150},
            {"mustHitSection": True, "sectionBeats": 1}, {"mustHitSection": False},
        ], "events": [
            [100, [["camera_target", "dad", "snap"]]], [1000, [["camera_target", "x", "1"]]],
            [1200, [["camera tween", "600,580", "sineInOut,0.7,3"], ["Camera zoom with tween", "expoOut", "0.5,1,2"]]],
            [2100, [["camera tween", "bf", "expoIn,1"], ["camera_target", "dad", "snap"]]],
            [2200, [["camera_target", "all", "1.5"]]], [2300, [["camera_target", "u", "1"]]],
        ]}
        result, _ = IMPORTER.convert_psych_chart(source, stage_zoom=0.8)
        cues = result["song"]["camEvents"]
        self.assertEqual([(t["StrumTime"], t["Target"]) for t in cues],
                         [(0, 1), (100, 0), (1000, 1), (1200, 2), (2100, 0), (2200, 2), (2300, 0)])
        self.assertEqual((cues[3]["Duration"], cues[3]["Easing"], cues[3]["EasingDirection"]), (7, "Sine", "InOut"))
        self.assertEqual(cues[4]["Easing"], "Instant")
        self.assertIn(["Codename Camera Zoom", [True, 1.25, "camGame", 5, "expo", "Out", "direct", False], ""],
                      dict(result["song"]["events"])[1200])

    def test_bad_tweens_and_arbitrary_properties_stay_in_the_report(self):
        source = {"song": "bad-data", "bpm": 120, "notes": [{}], "events": [[100, [
            ["camera tween", "unknown", "expoIn,1"], ["Cam Speed", "NaN", ""],
            ["Set Property", "arbitrary.path", "1"], ["Camera zoom with tween", "expoOut", "1,inf"],
            ["ModchartBounce", "on", "on"],
        ]]]}
        chart, report = IMPORTER.convert_psych_chart(source)
        self.assertEqual(chart["song"]["events"], [])
        self.assertFalse(chart["pfnEvents"])
        self.assertEqual(len(report["sourceEvents"]), 5)
        self.assertTrue(all(e["status"] == "unsupported" for e in report["eventReport"]))

    def test_bars_close_and_hud_returns_to_rest_across_a_tempo_change(self):
        source = {"song": "bounce", "bpm": 120, "notes": [
            {"sectionBeats": 1}, {"changeBPM": True, "bpm": 60},
        ], "events": [[0, [["Cinematics", "1", ""], ["ModchartBounce", "on", "on"]]],
                      [1500, [["ModchartBounce", "off", "off"], ["Cinematics", "", "2"]]]]}
        result, _ = IMPORTER.convert_psych_chart(source)
        effects = dict(result["song"]["events"])
        self.assertIn(["Afternight Bars Underlay", 100 / 3, 0.5], effects[0])
        self.assertIn(["Set Property", "camHUD.y", 15], effects[125])
        self.assertIn(["Set Property", "camHUD.y", 15], effects[750])
        self.assertIn(["Set Property", "camGame.y", 15], effects[125])
        self.assertIn(["Set Property", "camGame.y", 15], effects[750])
        self.assertIn(["Set Property", "camHUD.angle", 0], effects[1500])
        self.assertIn(["Set Property", "camHUD.y", 0], effects[1500])
        self.assertIn(["Set Property", "camGame.y", 0], effects[1500])
        self.assertIn(["Afternight Bars Underlay", 0, 0.5], effects[1500])
        self.assertIn(["Afternight HUD Fade", True, 0.25], effects[1500])
        self.assertEqual(max(effects), 1500)

    def test_song_callbacks_follow_steps_and_require_a_recognized_script(self):
        source = {"song": "tempo", "bpm": 120, "notes": [
            {"sectionBeats": 2}, {"changeBPM": True, "bpm": 150, "sectionBeats": 850},
        ]}
        unrelated, _ = IMPORTER.convert_psych_chart(source, script_hashes={"unknown"})
        self.assertFalse(unrelated["song"]["events"])
        game, _ = IMPORTER.convert_psych_chart(source, script_hashes={IMPORTER.GAMEOVERSE_EFFECTS_SHA256})
        self.assertEqual(game["song"]["events"][-1], [225800, [["Afternight Fade Underlay", 0.1, 1]]])
        pibby, _ = IMPORTER.convert_psych_chart(source, script_hashes={IMPORTER.PIBBY_EVENTS_SHA256})
        shakes = [t for t, group in pibby["song"]["events"] if any(e[0] == "Screen Shake" for e in group)]
        self.assertEqual(shakes, [246600, 253000, 260200, 265800])

    def test_shelixir_intro_fade_requires_the_reviewed_song_script(self):
        source = {"song": "shelixir", "bpm": 150, "notes": [{"sectionBeats": 8}]}
        untouched, _ = IMPORTER.convert_psych_chart(source)
        self.assertEqual(untouched["song"]["events"], [])
        converted, report = IMPORTER.convert_psych_chart(
            source, script_hashes={IMPORTER.SHELIXIR_INTRO_SHA256})
        self.assertEqual(converted["song"]["events"], [[0, [["Afternight Fade", 8, 0]]]])
        self.assertEqual(report["scriptedEffects"], 1)

    def test_mesmerized_tilt_zoom_and_vertical_bounce_are_independent(self):
        source = {"song": "chorus", "bpm": 120, "notes": [
            {"sectionBeats": 1}, {"changeBPM": True, "bpm": 150},
        ], "events": [
            [0, [["HUD Bounce", "1", "2"], ["NewBounceHUD", "1", ""], ["CamBoomSpeed", "0.5", "1"]]],
            [900, [["HUD Bounce", "", ""], ["CamBoomSpeed", "", ""]]],
            [1300, [["NewBounceHUD", "", "2"]]],
        ]}
        hashes = {IMPORTER.CUSTOM_HANDLERS[k] for k in ("HUD Bounce", "NewBounceHUD", "CamBoomSpeed")}
        chart, report = IMPORTER.convert_psych_chart(source, source, script_hashes=hashes)
        effects = dict(chart["song"]["events"])
        self.assertEqual(report["stats"]["events"], 6)
        for ms, tilt, pulse in ((0, 4, 0.06), (500, -4, 0.02)):
            self.assertIn(["Set Property", "camHUD.angle", tilt], effects[ms])
            self.assertIn(["Add Camera Zoom", 0, pulse], effects[ms])
            self.assertEqual(effects[ms].count(["Add Camera Zoom", 0.015, 0.03]), 1)
        for ms, offset in ((250, -10), (500, 3), (700, -10), (1100, -10), (1300, 0)):
            for prop in ("camHUD.y", "camGame.y"):
                self.assertIn(["Set Property", prop, offset], effects[ms])
        self.assertIn(["Set Property", "camHUD.angle", 0], effects[900])
        self.assertFalse(any(e[0] == "Add Camera Zoom" for ms, g in effects.items() if ms >= 900 for e in g))
        unknown, _ = IMPORTER.convert_psych_chart(source, script_hashes={"unrelated"})
        self.assertEqual(unknown["song"]["events"], [])
        self.assertEqual(len(unknown["pfnEvents"]), 6)

    def test_miku_two_stage_zooms_credits_and_kaboom_cleanup(self):
        source = {"song": "miku", "bpm": 165, "notes": [{}], "events": [
            [0, [["Cam Zoom Tween", "1.05", "0.3"], ["Kaboom", "1", "3"], ["IntroMusic", "Composer", ""]]],
            [500, [["Cam Zoom Tween", "0.8", "0.4"]]], [1000, [["Kaboom", "0", "0"]]],
            [5000, [["Camera Switch", "4", "off"]]],
        ]}
        hashes = {IMPORTER.CUSTOM_HANDLERS[k] for k in ("Cam Zoom Tween", "Kaboom", "IntroMusic")}
        result, _ = IMPORTER.convert_psych_chart(source, stage_zoom=0.8,
                                                  script_hashes=hashes | {IMPORTER.MIKU_SWITCH_SHA256})
        groups = dict(result["song"]["events"])
        self.assertIn(["Afternight Subtitles", "Composer", ""], groups[0])
        self.assertEqual(groups[3000], [["Afternight Subtitles", "", ""]])
        self.assertEqual(groups[0][0][1], [True, 1.3125, "camGame", 3.3, "quad", "InOut", "direct", False])
        self.assertEqual(groups[500][0][1][1], 1)
        self.assertIn(["Set Property", "camGame.y", -18], groups[181.818])
        self.assertEqual({tuple(e) for e in groups[1000]}, {
            ("Set Property", f"{camera}.{axis}", 0) for camera in ("camHUD", "camGame") for axis in ("x", "y", "angle")})
        self.assertEqual(groups[5000], [["Afternight Fade Underlay", 4, 1], ["Afternight Game Fade", False, 4]])

    def test_nocturnal_swings_do_not_change_section_ownership(self):
        source = {"song": "nocturnal", "bpm": 120, "notes": [{"mustHitSection": True}], "events": [
            [0, [["CamSwing", "on", ""], ["BlackScreen", "on", "1"]]],
            [500, [["CamSwing", "off", ""], ["BlackScreen", "off", "0"], ["Screamers", "on", ""]]],
            [1000, [["CharSwing", "on", ""]]], [2000, [["CharSwing", "off", ""], ["Screamers", "off", ""]]],
        ]}
        hashes = {IMPORTER.CUSTOM_HANDLERS[k] for k in ("CamSwing", "CharSwing", "BlackScreen", "Screamers")}
        result, report = IMPORTER.convert_psych_chart(source, script_hashes=hashes)
        self.assertEqual(result["song"]["camEvents"], [{"StrumTime": 0, "Target": 1}])
        groups = dict(result["song"]["events"])
        for ms, angle in ((0, 0.841), (500, 0), (1000, -5), (1500, 5), (2000, 0)):
            self.assertIn(["Set Property", "camGame.angle", angle], groups[ms])
        self.assertIn(["Afternight Fade Underlay", 1, 1], groups[0])
        self.assertIn(["Afternight Fade Underlay", 0, 0], groups[500])
        self.assertEqual([(cue["time"], cue["end"]) for cue in report["mediaCues"]],
                         [(500, 1000), (1000, 1500), (1500, 2000)])

    def test_shared_bars_and_sound_cues_require_the_reviewed_handlers(self):
        source = {"song": "test", "bpm": 190, "notes": [{}], "events": [
            [0, [["Cinematics (With HUD)", "5", "90"], ["CInematics (with HUD)", "1", "90"]]],
            [1000, [["Play Sound", "intro3", "0.5"], ["Play Sound", "../other", "1"]]],
        ]}
        hashes = {IMPORTER.CUSTOM_HANDLERS["Cinematics (With HUD)"], IMPORTER.MEDIA_HANDLERS["Play Sound"]}
        chart, report = IMPORTER.convert_psych_chart(source, source, script_hashes=hashes)
        self.assertEqual(chart["song"]["events"], [[0, [["Afternight Bars Underlay", 25, 5]]]])
        self.assertEqual(report["mediaCues"], [{"time": 1000, "name": "Play Sound", "volume": 0.5,
                                                 "source": "sounds/intro3.ogg"}])
        self.assertEqual(len(report["duplicates"]["crossFileCopies"]), 4)
        self.assertEqual(len(chart["pfnEvents"]), 2)

    def test_miku_file_names_alone_do_not_allow_missing_vocals(self):
        pack = write_psych_pack(self.root)
        name = "Stalker-a-Idol-miku-mix"
        (pack / "data" / "testsong").rename(pack / "data" / name)
        (pack / "songs" / "testsong").rename(pack / "songs" / name)
        (pack / "data" / name / "testsong.json").rename(pack / "data" / name / f"{name}-hard.json")
        for path in (pack / "songs" / name).glob("Voices*"):
            path.unlink()
        (pack / "images" / "icons" / "icon-opp.png").write_bytes(IMPORTER._write_png_rgba(1, 1, bytes(4)))
        with self.assertRaisesRegex(ImportValidationError, "no vocal stems"):
            IMPORTER.convert_pack(pack, self.output, "fixture")
        self.assertFalse(self.output.exists())

    def test_psych_chart_bpm_change_and_events(self):
        chart = {"song": {"song": "x", "bpm": 120, "speed": 2,
                          "notes": [
                              {"lengthInSteps": 16, "mustHitSection": False,
                               "sectionNotes": [[0, 0, 0]]},
                              {"sectionBeats": 4, "mustHitSection": True, "changeBPM": True, "bpm": 60,
                               "sectionNotes": [[2000, 1, 0]]},
                          ], "events": []}}
        result, report = IMPORTER.convert_psych_chart(
            chart, {"song": {"events": [[500, [["Play Animation", "hey", "bf"]]]]}}, song_id="x")
        self.assertEqual(result["bpmChanges"], [{"startTime": 2000.0, "bpm": 60}])
        self.assertEqual(result["song"]["notes"][0]["sectionBeats"], 4.0)
        self.assertNotIn("lengthInSteps", result["song"]["notes"][0])
        self.assertEqual(result["song"]["events"], [[500, [["Play Animation", "hey", "bf"]]]])
        self.assertEqual(result["song"]["camEvents"], [{"StrumTime": 0, "Target": 0}, {"StrumTime": 2000, "Target": 1}])
        self.assertEqual(result["pfnEvents"], [])
        self.assertEqual(report["stats"]["opponentNotes"], 1)
        self.assertEqual(report["stats"]["playerNotes"], 1)

    def test_turns_follow_short_and_empty_sections_through_tempo_changes(self):
        source = {"song": {"bpm": 120, "notes": [
            {"lengthInSteps": 8, "mustHitSection": True, "changeBPM": True, "bpm": 150},
            {"sectionBeats": 1, "mustHitSection": True},
            {"sectionBeats": 2, "gfSection": True, "mustHitSection": True, "changeBPM": True, "bpm": 60},
            {"sectionBeats": 1.5, "gfSection": True},
            {"sectionBeats": 2, "mustHitSection": False, "sectionNotes": [[4800, 1, 0]]},
        ]}}
        result, _ = IMPORTER.convert_psych_chart(source)
        self.assertEqual(result["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 1}, {"StrumTime": 1200, "Target": 2},
            {"StrumTime": 4700, "Target": 0},
        ])
        self.assertEqual(rows(result), [[4800, 1, 0]])
        fixed, _ = IMPORTER.convert_psych_chart(source, fixed_center=True)
        self.assertEqual(fixed["song"]["camEvents"], [{"StrumTime": 0, "Target": 2}])

    def test_camera_holds_track_the_current_section_and_release_on_the_boundary(self):
        source = {"song": {"bpm": 120, "notes": [
            {"mustHitSection": side, "sectionBeats": 2} for side in (True, False, True, False, True, False)
        ], "events": [
            [500, [["Duet Cam", "0.6", ""]]], [1000, [["Duet Cam", "0.5", "keep"]]],
            [1500, [["Duet Cam", "", ""]]], [2000, [["Cam Both", "2", ""]]],
            [4400, [["Camera Follow Pos", "640", "360"]]], [5000, [["Camera Follow Pos", "", ""]]],
        ]}}
        result, _ = IMPORTER.convert_psych_chart(source, stage_zoom=0.5)
        turns = [(cue["StrumTime"], cue["Target"]) for cue in result["song"]["camEvents"]]
        self.assertEqual(turns, [(0, 1), (500, 2), (1500, 0), (2000, 2), (4000, 1), (4400, 2), (5000, 0)])
        self.assertEqual(result["song"]["events"], [[500, [["Set Camera Zoom", 1.2, 0]]],
                                                    [1000, [["Set Camera Zoom", 1, 0]]],
                                                    [1500, [["Set Camera Zoom", 1, 0]]]])
        self.assertFalse(result["pfnEvents"])

    def test_merge_cross_file_copies_but_keep_stacks_legacy_events_and_distinct_targets(self):
        pulse = ["Add Camera Zoom", "0.02", "0.04"]
        source = {"song": {"bpm": 120, "notes": [
            {"sectionNotes": [[0, 1, 50], [50, -1, "Screen Shake", "0.2, 0.01", "0.1, 0.03"]]},
        ], "events": [[100, [pulse, pulse, ["Set Cam Zoom", "0.7", "6"], ["Play Animation", "hey", "1"]]]]}}
        external = {"events": [[100, [pulse, ["Play Animation", "hey", "0"], ["Set Cam Zoom", "0.7", "6"],
                                      ["", "", ""], ["Frenemy Song Credit", "true", ""]]]]}
        result, report = IMPORTER.convert_psych_chart(source, external, stage_zoom=0.5)
        self.assertEqual(rows(result), [[0, 1, 50]])
        self.assertEqual(result["song"]["events"], [
            [50, [["Screen Shake", "0.2, 0.01", "0.1, 0.03"]]],
            [100, [pulse, pulse, ["Set Camera Zoom", 1.4, 6], ["Play Animation", "hey", "bf"],
                   ["Play Animation", "hey", "dad"]]],
        ])
        self.assertEqual(result["pfnEvents"], [{"time": 100, "name": "Frenemy Song Credit", "params": ["true", ""]}])
        self.assertEqual(len(report["duplicates"]["crossFileCopies"]), 2)
        self.assertEqual(len(report["sourceEvents"]), 10)
        self.assertEqual(report["stats"]["nativeEffects"], 6)

    def test_variant_uses_its_declared_recording_and_event_file(self):
        pack = write_psych_pack(self.root)
        alternate = read_json(pack / "data" / "testsong" / "testsong.json")
        alternate["song"].update(song="Other Mix", bpm=175)
        (pack / "data" / "testsong" / "testsong-raffi.json").write_text(json.dumps(alternate), encoding="utf-8")
        (pack / "data" / "other-mix").mkdir()
        (pack / "data" / "other-mix" / "events.json").write_text(json.dumps(
            {"events": [[3200, [["Add Camera Zoom", "0.02", "0.05"]]]]}), encoding="utf-8")
        (pack / "songs" / "other-mix").mkdir()
        for stem in ("Inst.ogg", "Voices.ogg"):
            (pack / "songs" / "other-mix" / stem).write_bytes(b"alternate recording")
        manifest = IMPORTER.convert_pack(pack, self.output, "psychfixture")
        base, variant = manifest["songs"][0]["difficulties"]
        self.assertEqual(base["audio"][0]["path"], "Audio/testsong/Inst.ogg")
        self.assertEqual([a["path"] for a in variant["audio"]], ["Audio/other-mix/Inst.ogg", "Audio/other-mix/Voices.ogg"])
        self.assertEqual(read_json(self.output / variant["chart"])["song"]["events"],
                         [[3200, [["Add Camera Zoom", "0.02", "0.05"]]]])
        self.assertEqual(read_json(self.output / base["chart"])["song"]["events"][0][0], 1000)

    def test_psych_pack_conversion(self):
        pack = write_psych_pack(self.root)
        manifest = IMPORTER.convert_pack(pack, self.output, "psychfixture")
        self.assertEqual(manifest["schema"], "pfn-mod/1")
        self.assertEqual(manifest["title"], "Psych Fixture")
        self.assertEqual(len(manifest["songs"]), 1)
        song = manifest["songs"][0]
        self.assertEqual(song["id"], "testsong")
        self.assertEqual(song["icon"], "icon-opp")
        self.assertEqual(song["iconPath"], "Assets/Icons/opp.png")
        self.assertEqual(manifest["characterIcons"]["opp"], "opp")
        difficulty = song["difficulties"][0]
        self.assertEqual(difficulty["id"], "normal")
        audio = {item["name"]: item["role"] for item in difficulty["audio"]}
        self.assertEqual(audio, {"Inst": "instrumental", "Voices-Player": "player-vocals",
                                 "Voices-Opponent": "opponent-vocals"})
        converted = read_json(self.output / difficulty["chart"])
        self.assertEqual(converted["bpmChanges"], [{"startTime": 2000.0, "bpm": 60}])
        self.assertEqual(converted["song"]["events"], [[1000, [["Play Animation", "hey", "bf"]]]])
        self.assertEqual(converted["pfnEvents"], [])
        self.assertEqual(len(manifest["scripts"]), 1)
        self.assertEqual(manifest["scripts"][0]["status"], "not-executed")
        self.assertFalse(list(self.output.rglob("*.lua")))


PACK = ROOT / "FNFModTest (Uses Codename Engine)"
SUMMARY = ROOT / "evidence" / "supplied-pack-summary.csv"


@unittest.skipUnless(PACK.is_dir() and SUMMARY.is_file(), "local supplied pack is not present")
class SuppliedPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="pfn-codename-real-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.output = Path(cls.temp.name) / "imported"
        cls.manifest = IMPORTER.convert_pack(PACK, cls.output, "fnfmodtest")
        cls.songs = {song["id"]: song for song in cls.manifest["songs"]}

    def test_all_eight_real_counts_pairs_sustains_and_hashes_match_source(self):
        with SUMMARY.open(encoding="utf-8", newline="") as handle:
            expected = list(csv.DictReader(handle))
        self.assertEqual(len(self.manifest["songs"]), 8)
        self.assertEqual(len(expected), 8)
        for entry in expected:
            with self.subTest(song=entry["song"]):
                song = self.songs[IMPORTER.slugify(entry["song"])]
                difficulty = song["difficulties"][0]
                self.assertEqual(difficulty["stats"]["opponentNotes"], int(entry["opponent_notes"]))
                self.assertEqual(difficulty["stats"]["playerNotes"], int(entry["player_notes"]))
                self.assertEqual(difficulty["sourceSha256"], entry["chart_sha256"])
                source = read_json(PACK / "songs" / entry["song"] / "charts" / "normal.json")
                converted = read_json(self.output / difficulty["chart"])
                expected_rows = sorted([
                    [item["time"], item["id"] + (4 if line["type"] == 1 else 0), item["sLen"], ""]
                    for line in source["strumLines"][:2] for item in line["notes"]
                ], key=lambda row: (row[0], row[1]))
                self.assertEqual(rows(converted), expected_rows)
                calls = sorted([event for event in source["events"] if event["name"] == "HScript Call"],
                               key=lambda event: event["time"])
                self.assertEqual(converted["pfnEvents"], [{**event, "name": "PFN Stage Call"} for event in calls])
                turns = converted["song"]["camEvents"]
                self.assertEqual(turns[0]["StrumTime"], 0)
                self.assertTrue(all(a["StrumTime"] < b["StrumTime"] and a["Target"] != b["Target"]
                                    for a, b in zip(turns, turns[1:])))
                for event in source["events"]:
                    if event["name"] == "Camera Movement":
                        active = next(cue for cue in reversed(turns) if cue["StrumTime"] <= event["time"])
                        self.assertEqual(active["Target"], event["params"][0])
                self.assertLess(difficulty["stats"]["durationMs"], 1000000)
                self.assertGreater(difficulty["stats"]["durationMs"], difficulty["stats"]["lastSustainEndMs"])

    def test_real_tempo_changes_and_scroll_event_beats(self):
        brother = self.songs["oh-brother"]
        chart_data = read_json(self.output / brother["difficulties"][0]["chart"])
        self.assertEqual(brother["sourceBpm"], 92.5)
        self.assertEqual(brother["bpm"], 185)
        self.assertEqual(chart_data["song"]["bpm"], 185)
        self.assertEqual(chart_data["bpmChanges"], [{"startTime": 0, "bpm": 185}])
        scroll = [time for time, group in chart_data["song"]["events"] if group[0][0] == "Codename Scroll Speed Change"]
        self.assertAlmostEqual(scroll[0] / (60000 / 185), 287)
        self.assertAlmostEqual(scroll[1] / (60000 / 185), 415)
        firebrand = read_json(self.output / self.songs["firebrand"]["difficulties"][0]["chart"])
        self.assertEqual(firebrand["song"]["bpm"], 150)
        self.assertEqual(firebrand["bpmChanges"], [{"startTime": 76800, "bpm": 123}])
        first, second = firebrand["song"]["notes"]
        self.assertAlmostEqual(first["sectionBeats"] * (60000 / 150), 76800)
        self.assertEqual(second["bpm"], 123)
        for cue in firebrand["song"]["camEvents"]:
            bpm = 150 if cue["StrumTime"] < 76800 else 123
            self.assertAlmostEqual(cue["Duration"] * 15000 / bpm, 1000)
            self.assertEqual(cue["Easing"], "Linear")

    def test_real_split_voices_and_known_callbacks_are_reported_for_runtime_ports(self):
        for song_id, opponent_name in (("backrooms", "Voices-opp"), ("funk101", "Voices-senpai"), ("oh-brother", "Voices-bro")):
            audio = {item["name"]: item["role"] for item in self.songs[song_id]["audio"]}
            self.assertEqual(audio["Voices-bf"], "player-vocals")
            self.assertEqual(audio[opponent_name], "opponent-vocals")
        events = {entry["name"]: entry for entry in self.songs["firebrand"]["difficulties"][0]["eventReport"]}
        self.assertEqual(events["HScript Call"]["status"], "partial-port")
        self.assertEqual({call["name"] for call in events["HScript Call"]["calls"]}, {"beatSwitch", "tankShoot"})
        self.assertTrue(all(call["noopCount"] == 0 and call["portedCount"] == call["count"]
                            for call in events["HScript Call"]["calls"]))
        firebrand = self.songs["firebrand"]["difficulties"][0]
        report = read_json(self.output / self.manifest["report"])
        chart_report = next(row for row in report["charts"] if row["song"] == "firebrand")
        source = read_json(PACK / firebrand["source"])
        self.assertEqual(chart_report["sourceEvents"], source["events"])
        callbacks = firebrand["scene"]["callbacks"]
        self.assertEqual(callbacks["sourceSha256"], IMPORTER.stage_scenes.FIREBRAND_STAGE)
        self.assertEqual(len(callbacks["heads"]), 8)
        self.assertEqual(len(callbacks["burst"]["animations"]["boom"]["frames"]), 10)
        self.assertEqual([cue["time"] for cue in firebrand["scene"]["cues"] if cue["kind"] == "sound"],
                         [event["time"] for event in source["events"]
                          if event["name"] == "HScript Call" and event["params"] == ["tankShoot", ""]])
        self.assertEqual(len(self.manifest["scripts"]), 31)
        self.assertEqual(self.manifest["title"], "Gumballs")
        self.assertTrue(all(item["status"] == "not-executed" for item in self.manifest["scripts"]))

    def test_all_real_event_families_are_preserved_and_classified(self):
        expected = {"Camera Movement": "native", "Camera Modulo Change": "native",
                    "Play Animation": "native", "Scroll Speed Change": "native",
                    "BPM Change": "native", "HScript Call": "partial-port"}
        found = {}
        for song in self.manifest["songs"]:
            for event in song["difficulties"][0]["eventReport"]:
                previous = found.setdefault(event["name"], event["status"])
                self.assertEqual(previous, event["status"])
        self.assertEqual(found, expected)

    def test_duplicate_camera_events_in_memory_card_are_not_silently_removed(self):
        report = read_json(self.output / self.manifest["report"])
        memory = next(row for row in report["charts"] if row["song"] == "memory-card")
        self.assertTrue(memory["duplicates"]["exactEvents"])
        self.assertEqual(sum(entry["count"] for entry in memory["eventReport"]), 78)
        self.assertEqual(len(memory["sourceEvents"]), 78)
        self.assertEqual(memory["stats"]["cameraCues"], 39)


if __name__ == "__main__":
    unittest.main()
