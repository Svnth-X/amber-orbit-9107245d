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
        self.assertEqual(result["pfnEvents"], source["events"])
        self.assertAlmostEqual(result["pfnEvents"][1]["time"] / (60000 / 185), 287)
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
        self.assertEqual(result["pfnEvents"], source["events"])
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
        self.assertEqual(result["pfnEvents"], sorted(source["events"], key=lambda event: event["time"]))
        self.assertEqual(result["song"]["camEvents"], [])
        self.assertEqual(result["song"]["events"], [])
        self.assertNotIn("Vector2", json.dumps(result))
        statuses = {entry["name"]: entry for entry in report["eventReport"]}
        self.assertEqual(statuses["Camera Movement"]["status"], "supported-port")
        self.assertEqual(statuses["Unknown Effect"]["status"], "unsupported")
        self.assertEqual(statuses["HScript Call"]["status"], "partial-port")
        calls = {entry["name"]: entry["status"] for entry in statuses["HScript Call"]["calls"]}
        self.assertEqual(calls, {"beatSwitch": "supported-port", "tankShoot": "supported-port", "arbitraryFunction": "unsupported"})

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
        {"song": {"events": [[1000, [["Play Animation", "bf", "hey"]]]]}}), encoding="utf-8")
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

    def test_psych_chart_bpm_change_and_events(self):
        chart = {"song": {"song": "x", "bpm": 120, "speed": 2,
                          "notes": [
                              {"lengthInSteps": 16, "mustHitSection": False,
                               "sectionNotes": [[0, 0, 0]]},
                              {"sectionBeats": 4, "mustHitSection": True, "changeBPM": True, "bpm": 60,
                               "sectionNotes": [[2000, 1, 0]]},
                          ], "events": []}}
        result, report = IMPORTER.convert_psych_chart(
            chart, {"song": {"events": [[500, [["Play Animation", "bf", "hey"]]]]}}, song_id="x")
        self.assertEqual(result["bpmChanges"], [{"startTime": 2000.0, "bpm": 60}])
        self.assertEqual(result["song"]["notes"][0]["sectionBeats"], 4.0)
        self.assertNotIn("lengthInSteps", result["song"]["notes"][0])
        self.assertEqual(result["pfnEvents"], [{"time": 500, "name": "Play Animation", "params": ["bf", "hey"]}])
        self.assertEqual(report["stats"]["opponentNotes"], 1)
        self.assertEqual(report["stats"]["playerNotes"], 1)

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
        self.assertEqual(manifest["characterIcons"]["opp"], "icon-opp")
        difficulty = song["difficulties"][0]
        self.assertEqual(difficulty["id"], "normal")
        audio = {item["name"]: item["role"] for item in difficulty["audio"]}
        self.assertEqual(audio, {"Inst": "instrumental", "Voices-Player": "player-vocals",
                                 "Voices-Opponent": "opponent-vocals"})
        converted = read_json(self.output / difficulty["chart"])
        self.assertEqual(converted["bpmChanges"], [{"startTime": 2000.0, "bpm": 60}])
        self.assertEqual(converted["pfnEvents"][0]["name"], "Play Animation")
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
                self.assertEqual(converted["pfnEvents"], sorted(source["events"], key=lambda event: event["time"]))
                self.assertEqual(converted["song"]["camEvents"], [])
                self.assertLess(difficulty["stats"]["durationMs"], 1000000)
                self.assertGreater(difficulty["stats"]["durationMs"], difficulty["stats"]["lastSustainEndMs"])

    def test_real_tempo_changes_and_scroll_event_beats(self):
        brother = self.songs["oh-brother"]
        chart_data = read_json(self.output / brother["difficulties"][0]["chart"])
        self.assertEqual(brother["sourceBpm"], 92.5)
        self.assertEqual(brother["bpm"], 185)
        self.assertEqual(chart_data["song"]["bpm"], 185)
        self.assertEqual(chart_data["bpmChanges"], [{"startTime": 0, "bpm": 185}])
        scroll = [event for event in chart_data["pfnEvents"] if event["name"] == "Scroll Speed Change"]
        self.assertAlmostEqual(scroll[0]["time"] / (60000 / 185), 287)
        self.assertAlmostEqual(scroll[1]["time"] / (60000 / 185), 415)
        firebrand = read_json(self.output / self.songs["firebrand"]["difficulties"][0]["chart"])
        self.assertEqual(firebrand["song"]["bpm"], 150)
        self.assertEqual(firebrand["bpmChanges"], [{"startTime": 76800, "bpm": 123}])
        first, second = firebrand["song"]["notes"]
        self.assertAlmostEqual(first["sectionBeats"] * (60000 / 150), 76800)
        self.assertEqual(second["bpm"], 123)

    def test_real_split_voices_and_known_callbacks_are_reported_for_runtime_ports(self):
        for song_id, opponent_name in (("backrooms", "Voices-opp"), ("funk101", "Voices-senpai"), ("oh-brother", "Voices-bro")):
            audio = {item["name"]: item["role"] for item in self.songs[song_id]["audio"]}
            self.assertEqual(audio["Voices-bf"], "player-vocals")
            self.assertEqual(audio[opponent_name], "opponent-vocals")
        events = {entry["name"]: entry for entry in self.songs["firebrand"]["difficulties"][0]["eventReport"]}
        self.assertEqual(events["HScript Call"]["status"], "supported-port")
        self.assertEqual({call["name"] for call in events["HScript Call"]["calls"]}, {"beatSwitch", "tankShoot"})
        self.assertEqual(len(self.manifest["scripts"]), 31)
        self.assertEqual(self.manifest["title"], "Gumballs")
        self.assertTrue(all(item["status"] == "not-executed" for item in self.manifest["scripts"]))

    def test_all_real_event_families_are_preserved_and_classified(self):
        expected = {"Camera Movement": "supported-port", "Camera Modulo Change": "supported-port",
                    "Play Animation": "supported-port", "Scroll Speed Change": "supported-port",
                    "BPM Change": "native", "HScript Call": "supported-port"}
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


if __name__ == "__main__":
    unittest.main()
