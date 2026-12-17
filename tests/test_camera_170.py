import hashlib
import json
from pathlib import Path
import unittest

from converters import codename_to_afn as converter, yerman_effects as yerman


MOD = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yerman/mods")


def actions(groups, name):
    return [(time, action[1:]) for time, group in groups for action in group if action[0] == name]


def yuh_cues(events, hashes, zoom=0.6):
    track = []
    cues = [{"time": t, "name": "", "params": [name, ""]} for t, name in events]
    consumed, groups, _, _ = yerman.compile_track(
        {"bpm": 135}, cues, hashes, zoom, lambda step: step * 15000 / 135, rendered_zoom=track)
    return track, consumed, groups


class CameraOwnershipTests(unittest.TestCase):
    def test_retrigger_and_kill_cut_only_the_owned_interval(self):
        plan, consumed, groups = yuh_cues([(0, "testZoom"), (50, "testZoom"), (80, "killTest")],
                                          {yerman.H_FUEGOBG, yerman.CHART_YUH})
        self.assertEqual(consumed, {0, 1, 2})
        self.assertFalse(groups)
        self.assertEqual([cue.get("cancelAt") for cue in plan], [50, 80, None])
        self.assertEqual([cue["seconds"] for cue in plan[:2]], [1 / 9, 1 / 9])
        self.assertEqual(plan[-1], {"time": 80, "op": "killTest", "sourceSha256": yerman.H_FUEGOBG})
        fresh, _, _ = yuh_cues([(0, "testZoom")], {yerman.H_FUEGOBG, yerman.CHART_YUH})
        self.assertNotIn("cancelAt", fresh[0])

    def test_unreviewed_combinations_keep_their_prior_output(self):
        for hashes, stage in [({yerman.H_FUEGOBG}, 0.6), ({yerman.CHART_YUH}, 0.6),
                              ({yerman.CHART_YUH, yerman.H_FUEGOBG}, 0.8)]:
            with self.subTest(hashes=hashes, stage=stage):
                plan, consumed, groups = yuh_cues([(500, "testZoom")], hashes, stage)
                self.assertFalse(plan)
                self.assertEqual(bool(consumed), yerman.H_FUEGOBG in hashes)
                self.assertEqual(len(actions(groups, "Codename Camera Zoom")), 2 if consumed else 0)
        chart, _ = converter.convert_psych_chart(
            {"song": "fixture", "bpm": 98, "notes": [{"sectionBeats": 40}]},
            collection="yerman", script_hashes={yerman.H_STAGE_12AM}, stage_zoom=0.3)
        self.assertEqual([a[0][3] for _, a in actions(chart["song"]["events"], "Codename Camera Zoom")], [65, 65])
        self.assertFalse(actions(chart["song"]["events"], "Codename Camera Bop"))


@unittest.skipUnless(MOD.is_dir(), "Supplied Yerman recordings unavailable")
class SuppliedCameraTests(unittest.TestCase):
    def source(self, path, digest):
        data = (MOD / path).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), digest, path)
        return data

    def recording(self, name, digest, script, script_hash, zoom, extra=()):
        raw = json.loads(self.source(f"data/{name}/{name}.json", digest))
        song = converter._psych_song(raw)
        self.assertFalse(any(section.get("changeBPM") for section in song["notes"]))
        self.assertEqual(converter._read_json(MOD / f"stages/{song['stage']}.json")["defaultZoom"], zoom)
        self.source("stages/" + script, script_hash)
        hashes = {digest, script_hash, *extra}
        chart, report = converter.convert_psych_chart(raw, stage_zoom=zoom, collection="yerman", script_hashes=hashes)
        plan = []
        _, groups, controls, _ = yerman.compile_track(
            song, report["mergedEvents"], hashes, zoom, lambda step: step * 15000 / song["bpm"], rendered_zoom=plan)
        return chart["song"]["events"], report["mergedEvents"], plan, groups, controls

    def test_yuh_preserves_zoom_in_and_the_additive_pulse_at_kill(self):
        native, events, plan, groups, _ = self.recording(
            "yuh", yerman.CHART_YUH, "fuegobg.lua", yerman.H_FUEGOBG, 0.6)
        tests = [round(e["time"], 3) for e in events if e["name"] == "" and e["params"][0] == "testZoom"]
        self.assertEqual((len(tests), tests[0], tests[-1]), (34, 56888.889, 68777.778))
        self.assertEqual([cue["time"] for cue in plan if cue["op"] == "testZoom"], tests)
        for cue in plan[:-1]:
            self.assertEqual(cue["sourceSha256"], yerman.H_FUEGOBG)
            self.assertEqual((cue["target"], cue["hudDelta"], cue["ease"]), (1.0875, 0.01305, "cubeOut"))
            self.assertAlmostEqual(cue["seconds"] * 135 * 4 / 60, 1)
            self.assertTrue(cue["suspendBop"])
            self.assertNotIn("cancelAt", cue)
        self.assertEqual(plan[-1], {"time": 69333.333, "op": "killTest", "sourceSha256": yerman.H_FUEGOBG})
        self.assertTrue(any(round(t, 3) == plan[-1]["time"] for t, _ in actions(native, "Add Camera Zoom")))
        reset = [(28000, [[True, 1.333333, "camGame", 4, "circ", "InOut", "direct", False, 1.041667], ""])]
        self.assertEqual(actions(groups, "Codename Camera Zoom"), reset)
        self.assertEqual(actions(native, "Codename Camera Zoom")[:1], reset)
        self.assertEqual(len(actions(groups, "PFN Player Alpha")), 2)

    def test_midnight_keeps_seconds_and_later_default_changes(self):
        self.source("data/12am/12am.lua", yerman.H_SONG_12AM)
        native, _, plan, groups, _ = self.recording(
            "12am", yerman.CHART_12AM, "12am.hx", yerman.H_STAGE_12AM, 0.3,
            (yerman.H_SONG_12AM, yerman.H_CAMZOOM_CHANGE))
        tweens = actions(native, "Codename Camera Zoom")
        self.assertEqual([t for t, _ in tweens], [0, 10000])
        for _, (args, _) in tweens:
            self.assertAlmostEqual(args[3] * 15000 / 98, 10000)
            self.assertEqual(args[4:6], ["cube", "InOut"])
        self.assertEqual([(t, a[0]) for t, a in actions(native, "Codename Camera Bop")],
                         [(t, [999999999999999999, strength]) for t, strength in
                          [(0, 1), (19591.837, 0), (39183.673, 1), (78367.347, 1)]])
        self.assertEqual(plan, [{"time": 0, "op": "intro", "sourceSha256": yerman.H_STAGE_12AM,
                                 "start": 0.5, "target": 1.333333, "returnToDefault": True,
                                 "secondsPerLeg": 10, "ease": "cubeInOut"}])
        self.assertFalse(actions(groups, "Codename Camera Zoom"))
        self.assertEqual(actions(groups, "Set Camera Zoom"), [(78367.347, [1.333333, 0]), (97959.184, [1, 0])])
        self.assertEqual(actions(groups, "Afternight Fade Underlay"), [(0, [10, 0])])

    def test_bl3h_durations_and_camera_layer(self):
        native, _, plan, _, controls = self.recording(
            "bl3h", yerman.CHART_BL3H, "josee.hx", yerman.H_JOSEE, 0.5)
        self.assertFalse(plan)
        self.assertEqual(actions(native, "Afternight Flash Underlay"), [(9300, [0.5, "#FFFFFF"])])
        self.assertEqual(actions(native, "Afternight Flash"), [])
        tweens = actions(native, "Codename Camera Zoom")
        self.assertEqual([(t, a[0][1]) for t, a in tweens], [(67718.447, 1.2), (68218.447, 1)])
        for (_, (args, _)), seconds in zip(tweens, (0.5, 0.2)):
            self.assertAlmostEqual(args[3] * 15 / 103, seconds)
            self.assertEqual(args[4:6], ["circ", "InOut"])
        self.assertEqual([(e["time"], e["params"][0]) for e in controls], [(67718.447, "dad"), (68568.447, "")])
