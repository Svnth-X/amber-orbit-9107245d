import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "converters"))
import candidate_effects as cand  # noqa: E402


class CandidateEffectsTests(unittest.TestCase):
    def test_myczoom_defaults_match_lua_tonumber_or_default(self):
        # Source (deadair MyCamZoom.lua): tonumber(value1) or 0.015, tonumber(value2) or 0.03;
        # sets camGame/camHUD to default+delta then tweens back over 0.4s sineOut.
        song = {"bpm": 120}
        events = [
            {"name": "MyCamZoom", "time": 100.0, "params": ["", ""]},
            {"name": "MyCamZoom", "time": 200.0, "params": []},
        ]
        handled, extra, controls, cues = cand.compile_track(song, events, {cand.H_DEADAIR_MYCAMZOOM}, 0.7, lambda s: s * 10)
        self.assertEqual(handled, {0, 1})
        self.assertEqual(controls, [])
        self.assertEqual(cues, [])
        self.assertEqual(extra, [
            (100.0, [["Add Camera Zoom", 0.015, 0.03]]),
            (200.0, [["Add Camera Zoom", 0.015, 0.03]]),
        ])

    def test_myczoom_custom_negative_and_hud_only_values(self):
        # Real chart evidence: negative zoom-out values and hud-only bump ('0','0.01') exist.
        song = {"bpm": 120}
        events = [
            {"name": "MyCamZoom", "time": 10.0, "params": ["-0.04", "-0.09"]},
            {"name": "MyCamZoom", "time": 20.0, "params": ["0", "0.01"]},
            {"name": "MyCamZoom", "time": 30.0, "params": ["", "0.2"]},
        ]
        handled, extra, _, _ = cand.compile_track(song, events, {cand.H_DEADAIR_MYCAMZOOM}, 0.7, lambda s: s)
        self.assertEqual(handled, {0, 1, 2})
        self.assertEqual(extra[0], (10.0, [["Add Camera Zoom", -0.04, -0.09]]))
        self.assertEqual(extra[1], (20.0, [["Add Camera Zoom", 0.0, 0.01]]))
        self.assertEqual(extra[2], (30.0, [["Add Camera Zoom", 0.015, 0.2]]))

    def test_myczoom_non_numeric_falls_back_to_defaults_like_lua(self):
        # Real chart evidence: ('True','0.0001') / ('False','0.0001') appear; Lua tonumber(nil)->default.
        song = {"bpm": 120}
        events = [
            {"name": "MyCamZoom", "time": 5.0, "params": ["True", "0.0001"]},
            {"name": "MyCamZoom", "time": 6.0, "params": ["False", "0.0001"]},
        ]
        handled, extra, _, _ = cand.compile_track(song, events, {cand.H_DEADAIR_MYCAMZOOM}, 0.7, lambda s: s)
        self.assertEqual(handled, {0, 1})
        self.assertEqual(extra[0][1], [["Add Camera Zoom", 0.015, 0.0001]])
        self.assertEqual(extra[1][1], [["Add Camera Zoom", 0.015, 0.0001]])

    def test_myczoom_hash_gate_blocks_unrelated_pack(self):
        song = {"bpm": 120}
        events = [{"name": "MyCamZoom", "time": 1.0, "params": ["", ""]}]
        handled, extra, controls, cues = cand.compile_track(song, events, {"deadbeef"}, 0.7, lambda s: s)
        self.assertEqual(handled, set())
        self.assertEqual(extra, [])
        self.assertEqual(controls, [])
        self.assertEqual(cues, [])

    def test_reddick_red_flash_fades_over_v1(self):
        # Source (77rings reddick.lua): makes full-screen red sprite, alpha 1, doTweenAlpha to 0 over v1 linear.
        song = {"bpm": 120}
        events = [{"name": "reddick", "time": 21785.0, "params": ["0.4", ""]}]
        handled, extra, controls, cues = cand.compile_track(song, events, {cand.H_77RINGS_REDDICK}, 0.7, lambda s: s)
        self.assertEqual(handled, {0})
        self.assertEqual(extra, [(21785.0, [["Afternight Flash", 0.4, "#FF0000"]])])
        self.assertEqual(controls, [])
        self.assertEqual(cues, [])

    def test_reddick_requires_matching_hash_and_valid_duration(self):
        song = {"bpm": 120}
        bad = [
            {"name": "reddick", "time": 1.0, "params": ["", ""]},   # missing duration
            {"name": "reddick", "time": 2.0, "params": ["wat", ""]}, # non-numeric
        ]
        handled, extra, _, _ = cand.compile_track(song, bad, {cand.H_77RINGS_REDDICK}, 0.7, lambda s: s)
        self.assertEqual(handled, set())
        self.assertEqual(extra, [])

        handled2, extra2, _, _ = cand.compile_track(song, [{"name": "reddick", "time": 1.0, "params": ["0.4", ""]}], set(), 0.7, lambda s: s)
        self.assertEqual(handled2, set())
        self.assertEqual(extra2, [])

    def test_unrelated_events_not_consumed(self):
        song = {"bpm": 120}
        events = [
            {"name": "Other", "time": 1.0, "params": []},
            {"name": "MyCamZoom", "time": 2.0, "params": ["0.01", "0.02"]},
        ]
        handled, extra, _, _ = cand.compile_track(song, events, {cand.H_DEADAIR_MYCAMZOOM}, 0.7, lambda s: s)
        self.assertEqual(handled, {1})
        self.assertEqual(extra, [(2.0, [["Add Camera Zoom", 0.01, 0.02]])])


if __name__ == "__main__":
    unittest.main()
