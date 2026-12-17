import copy
import hashlib
import json
import unittest
from pathlib import Path

from converters import codename_to_afn, recording_gaps, stage_scenes, yerman_effects


ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "build/parity-wave2-1.6.1/packs"
GUMBALLS = ROOT / "FNFModTest (Uses Codename Engine)"
YERMAN = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yerman")


class RecordingBoundaries(unittest.TestCase):
    def test_half_open_clock_counts_heads_once_and_allows_one_ms_of_tail_rounding(self):
        song = {"notes": [
            {"mustHitSection": True, "sectionNotes": [[1000, 0, 500], [900, 5, 101], [1100, 6, 0]]},
            {"mustHitSection": False, "sectionNotes": [[999, 0, 2.01], [1000, 7, 0]]},
        ]}
        counts = recording_gaps._note_coverage(song, 1000)
        self.assertEqual(counts["firstLateHeadMs"], 1000)
        self.assertEqual(counts["lastInRangeHeadMs"], 999)
        self.assertEqual(counts["headsBeyondRecording"], 3)
        self.assertEqual(counts["playerHeadsBeyondRecording"], 2)
        self.assertEqual(counts["opponentHeadsBeyondRecording"], 1)
        self.assertEqual(counts["holdsCrossingRecordingEnd"], 1)
        longer = recording_gaps._note_coverage(song, 1500)
        self.assertIsNone(longer["firstLateHeadMs"])
        self.assertEqual(longer["holdsCrossingRecordingEnd"], 0)

    def test_only_late_song_time_izzy_images_leave_the_active_list(self):
        image = {"kind": "image", "path": "Assets/Scenes/images/stages/izzy/speakerblast.png",
                 "time": 1000, "end": 1500}
        keep = [{**image, "time": 999.99}, {**image, "preRoll": True}, {**image, "kind": "video"},
                {**image, "path": "Assets/Scenes/images/elsewhere.png"}]
        scene = {"cues": [*keep, image]}
        recording_gaps._classify_izzy_images(scene, 1000)
        self.assertEqual(scene["cues"], keep)
        self.assertEqual(scene["unreachableCues"], [image])
        longer = {"cues": [image]}
        recording_gaps._classify_izzy_images(longer, 1200)
        self.assertEqual(longer, {"cues": [image]})

    def test_unreviewed_routes_and_chart_only_checks_need_no_audio_files(self):
        chart = {"song": {"song": "memory-card"}}
        diff = {"id": "normal", "sourceSha256": recording_gaps.CHARTS["memory-card"], "audio": []}
        for candidate in (diff, {**diff, "sourceSha256": "different", "audio": [{}]},
                          {**diff, "id": "other", "audio": [{}]}):
            original = copy.deepcopy(candidate)
            recording_gaps.annotate_recording(candidate, chart, {}, {})
            self.assertEqual(candidate, original)


@unittest.skipUnless(PACKS.is_dir(), "Requires the local 1.6.1 pack comparison")
class SuppliedRecordings(unittest.TestCase):
    def load_route(self, song_id, source):
        pack = PACKS / ("ImportedMod" if source == GUMBALLS else "YermanImport")
        manifest = json.loads((pack / "manifest.json").read_bytes())
        song = next(s for s in manifest["songs"] if s["id"] == song_id)
        diff = song["difficulties"][0]
        reports = json.loads((pack / "import-report.json").read_bytes())["charts"]
        report = next(r for r in reports if r["chart"] == diff["chart"])
        original = (source / diff["source"]).read_bytes()
        packed = (pack / diff["chart"]).read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(), diff["sourceSha256"])
        self.assertEqual(hashlib.sha256(packed).hexdigest(), diff["sha256"])
        provenance = {file["sha256"]: file for file in manifest["provenance"]["files"]}
        artifacts = {}
        for stem in diff["audio"]:
            entry = provenance[stem["sha256"]]
            path = source / entry["path"]
            for f in (path, pack / stem["path"]):
                self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(), stem["sha256"])
            artifacts[stem["path"]] = path, entry
        return json.loads(original), json.loads(packed), diff, report, artifacts

    @unittest.skipUnless(GUMBALLS.is_dir(), "Requires the original Codename pack")
    def test_memory_card_keeps_all_rows_and_reports_the_recording_gap(self):
        raw, packed, diff, _, artifacts = self.load_route("memory-card", GUMBALLS)
        root = GUMBALLS / "songs/memory card"
        metadata = json.loads((root / "meta.json").read_bytes())
        chart, report = codename_to_afn.convert_chart(raw, metadata, song_id="memory-card", linear_pan=True)
        diff["stats"], diff["warnings"] = report["stats"], report["warnings"]
        recording_gaps.annotate_recording(diff, chart, report, artifacts)
        self.assertEqual(chart["song"]["notes"], packed["song"]["notes"])
        stats = diff["stats"]
        self.assertEqual(stats["playerNotes"] + stats["opponentNotes"], 928)
        self.assertAlmostEqual(stats["durationMs"], 171428.57142857142)
        self.assertAlmostEqual(stats["recordingMs"], 5065200 * 1000 / 44100)
        self.assertFalse(stats["recordingCoversNotes"])
        details = report["recording"]
        self.assertEqual([stem["durationMs"] for stem in details["stems"]], [stats["recordingMs"]] * 2)
        self.assertEqual((stats["headsBeyondRecording"], stats["holdsCrossingRecordingEnd"]), (180, 0))
        self.assertEqual((details["opponentHeadsBeyondRecording"], details["playerHeadsBeyondRecording"]), (91, 89))
        self.assertEqual(details["firstLateHeadMs"], 132000)
        self.assertAlmostEqual(details["overrunMs"], 55071.42857143)
        self.assertEqual(details["sourceEventsBeyondRecording"], {"Camera Movement": 14})
        self.assertEqual(details["cameraTurnsBeyondRecording"], 7)
        self.assertEqual([w["code"] for w in diff["warnings"]].count("recording-note-gap"), 1)
        autosave = json.loads((root / "autosaves/normal01-01_23-05.json").read_bytes())

        def outside(data):
            return sorted((line["type"], n["time"], n["id"], n["sLen"], n["type"])
                          for line in data["strumLines"] for n in line["notes"] if n["time"] >= stats["recordingMs"])

        self.assertEqual(len(outside(raw)), 180)
        self.assertEqual(outside(raw), outside(autosave))

    @unittest.skipUnless(YERMAN.is_dir(), "Requires the original Yerman pack")
    def test_fresh_yerman_scene_assembly_preserves_media_provenance(self):
        sources = codename_to_afn._Sources(YERMAN)
        for song_id in ("chromokopia", "izzy-song"):
            with self.subTest(song=song_id):
                raw, packed, diff, _, artifacts = self.load_route(song_id, YERMAN)
                scripts = {sources.add(YERMAN / "mods/stages/izzybg.lua")["sha256"]}
                if song_id == "chromokopia":
                    scripts.add(sources.add(YERMAN / "mods/data/chromokopia/script.hx")["sha256"])
                chart, report = codename_to_afn.convert_psych_chart(
                    raw, song_id=song_id, script_hashes=scripts, stage_zoom=.45, collection="yerman")
                self.assertEqual(chart["song"]["notes"], packed["song"]["notes"])
                diff["stats"], diff["warnings"] = report["stats"], report["warnings"]
                diff["scene"] = stage_scenes.build("yerman", YERMAN / "mods", song_id, diff["stage"],
                                                   report["sceneCues"], artifacts, sources, report["warnings"])
                before = copy.deepcopy(diff["scene"]["cues"])
                recording_gaps.annotate_recording(diff, chart, report, artifacts)
                scene = diff["scene"]
                self.assertEqual(len(scene["unreachableCues"]), 5)
                self.assertEqual(scene["cues"] + scene["unreachableCues"], before)
                self.assertTrue(all(cue["path"] in artifacts for cue in before))
                self.assertEqual(len(scene["cues"]), 1 if song_id == "chromokopia" else 0)
                self.assertEqual([w["code"] for w in diff["warnings"]].count("recording-unreachable-images"), 1)

    @unittest.skipUnless(YERMAN.is_dir(), "Requires the original Yerman pack")
    def test_shared_stage_clock_against_three_recordings(self):
        script = YERMAN / "mods/stages/izzybg.lua"
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), yerman_effects.H_IZZBG)
        for song_id, bpm, samples, late_events in (("chromokopia", 145, 1460432, 64),
                                                    ("izzy-song", 110, 962182, 0),
                                                    ("adspace", 145, 4543784, 0)):
            with self.subTest(song=song_id):
                raw, chart, diff, report, artifacts = self.load_route(song_id, YERMAN)
                song = raw["song"]
                self.assertEqual(song["bpm"], bpm)
                self.assertFalse(any(section["changeBPM"] for section in song["notes"]))
                scripts = {yerman_effects.H_IZZBG}
                if song_id == "chromokopia":
                    scripts.add(yerman_effects.H_CHROMOKOPIA_SCRIPT)
                _, fresh = codename_to_afn.convert_psych_chart(
                    raw, song_id=song_id, script_hashes=scripts, stage_zoom=.45, collection="yerman")
                images = [cue for cue in fresh["sceneCues"] if cue["kind"] == "image"]
                self.assertEqual(len(images), 5)
                for cue, step in zip(images, (444, 444, 444, 664, 696)):
                    self.assertAlmostEqual(cue["time"], step * 15000 / bpm, delta=.001)
                old = copy.deepcopy((chart, diff, report))
                recording_gaps.annotate_recording(diff, chart, report, artifacts)
                if song_id == "adspace":
                    self.assertEqual((chart, diff, report), old)
                    self.assertTrue(all(c["time"] < samples * 1000 / 44100 for c in images))
                    continue
                self.assertEqual(chart, old[0])
                self.assertEqual(report["sceneCues"], old[2]["sceneCues"])
                self.assertAlmostEqual(diff["stats"]["recordingMs"], samples * 1000 / 44100)
                self.assertTrue(diff["stats"]["recordingCoversNotes"])
                self.assertEqual(diff["stats"]["unreachableImageCues"], 5)
                late = diff["scene"]["unreachableCues"]
                self.assertEqual(diff["scene"]["cues"] + late, old[1]["scene"]["cues"])
                self.assertEqual(len({c["path"] for c in late}), 4)
                self.assertEqual([c["time"] for c in late], [c["time"] for c in images])
                self.assertEqual(sum(report["recording"]["sourceEventsBeyondRecording"].values()), late_events)
                self.assertEqual(diff["warnings"][-1]["code"], "recording-unreachable-images")
                self.assertEqual(diff["scene"]["changes"][0]["stage"], "izzyday")
                if song_id == "chromokopia":
                    video, = diff["scene"]["cues"]
                    self.assertTrue(video["muted"])
                    self.assertEqual((video["time"], video["end"]), (13241.379, 98128.379))
                else:
                    self.assertEqual(diff["scene"]["cues"], [])
