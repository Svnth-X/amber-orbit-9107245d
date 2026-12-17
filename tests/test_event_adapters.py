import unittest

from converters import yen_effects, yerman_effects

OTHERFLOOR_ZOOM_OUT = "0f4d27546e6d2a8991d141bd3482b5099ff9150e3da90acb491d235158adb67d"


def event(time, name, *params):
    return {"time": time, "name": name, "params": list(params)}


def yerman(events, hashes, song=None, zoom=1.0):
    consumed, extra, _controls, _cues = yerman_effects.compile_track(
        song or {}, events, set(hashes), zoom, lambda step: step * 125)
    return consumed, dict(extra)


def yen(events, hashes, song=None, zoom=0.8):
    consumed, extra, _camera, _cues = yen_effects.compile_track(
        song or {}, events, set(hashes), zoom, lambda step: step * 125)
    return consumed, dict(extra)


CONTRAST_SONG = {"notes": [
    {"sectionBeats": 4, "mustHitSection": False, "sectionNotes": []},
    {"sectionBeats": 4, "mustHitSection": True, "sectionNotes": []},
]}


class HudByeByeTests(unittest.TestCase):
    HASHES = {yerman_effects.H_HUD_BYE}

    def test_fractional_alpha_emits_game_alpha_and_bounds_stay_hud_fade(self):
        events = [event(27600, "HUD bye bye", "0", "0.1"),
                  event(28400, "HUD bye bye", "1", "0.4"),
                  event(64000, "HUD bye bye", "0.3", "0.3"),
                  event(66800, "HUD bye bye", "1", "0.4")]
        consumed, extra = yerman(events, self.HASHES)
        self.assertEqual(consumed, {0, 1, 2, 3})
        self.assertEqual(extra[27600.0], [["Afternight HUD Fade", False, 0.1]])
        self.assertEqual(extra[28400.0], [["Afternight HUD Fade", True, 0.4]])
        self.assertEqual(extra[64000.0], [["Afternight Game Alpha", 0.3, 0.3]])
        self.assertEqual(extra[66800.0], [["Afternight HUD Fade", True, 0.4]])

    def test_invalid_fractional_alpha_is_not_consumed(self):
        for params in [("1.5", "0.3"), ("-0.5", "0.3"), ("", "0.3"), ("x", "0.3"),
                       ("0.3", ""), ("0.3", "-1")]:
            consumed, extra = yerman([event(1000, "HUD bye bye", *params)], self.HASHES)
            self.assertEqual(consumed, set(), params)
            self.assertEqual(extra, {}, params)

    def test_without_handler_hash_nothing_is_consumed(self):
        consumed, extra = yerman([event(1000, "HUD bye bye", "0.3", "0.3")], set())
        self.assertEqual(consumed, set())
        self.assertEqual(extra, {})


class CamZoomChangeTests(unittest.TestCase):
    HASHES = {yerman_effects.H_CAMZOOM_CHANGE}

    def test_contrast_section_override_leaves_event_unconsumed_and_unpersisted(self):
        hashes = self.HASHES | {yerman_effects.H_SONG_CONTRAST}
        consumed, extra = yerman([event(1000, "CamZoom Change", "sub", "0.25")],
                                 hashes, song=CONTRAST_SONG)
        self.assertEqual(consumed, set())
        self.assertNotIn(1000.0, extra)
        self.assertEqual(extra[0.0], [["Set Camera Zoom", 0.55, 0]])
        self.assertEqual(extra[2000.0], [["Set Camera Zoom", 0.75, 0]])

    def test_izzy_section_override_leaves_event_unconsumed_and_unpersisted(self):
        hashes = self.HASHES | {yerman_effects.H_IZZBG}
        consumed, extra = yerman([event(100, "CamZoom Change", "sub", "0.1")],
                                 hashes, song=CONTRAST_SONG)
        self.assertEqual(consumed, set())
        self.assertNotIn(100.0, extra)

    def test_empty_amount_and_unknown_op_are_not_consumed(self):
        hashes = self.HASHES | {yerman_effects.H_SONG_CONTRAST}
        for params in [("add", ""), ("mul", "0.1"), ("add", "x")]:
            consumed, extra = yerman([event(1000, "CamZoom Change", *params)],
                                     hashes, song=CONTRAST_SONG)
            self.assertEqual(consumed, set(), params)
            self.assertNotIn(1000.0, extra, params)

    def test_without_section_override_the_delta_is_sustained(self):
        consumed, extra = yerman([event(1000, "CamZoom Change", "sub", "0.25")], self.HASHES)
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[1000.0], [["Set Camera Zoom", 0.75, 0]])

    def test_without_handler_hash_nothing_is_consumed(self):
        consumed, extra = yerman([event(1000, "CamZoom Change", "sub", "0.25")], set())
        self.assertEqual(consumed, set())
        self.assertEqual(extra, {})


class ZoomOutTests(unittest.TestCase):
    def test_no_yerman_handler_means_zoom_out_is_never_consumed(self):
        events = [event(69565.217, "zoom out", ".7", ""),
                  event(73043.478, "zoom out", "1.1", ""),
                  event(86847.826, "zoom out", ".9", "")]
        for hashes in (set(), {OTHERFLOOR_ZOOM_OUT}):
            consumed, extra = yerman(events, hashes)
            self.assertEqual(consumed, set())
            self.assertEqual(extra, {})


class YermanCameraEasingTests(unittest.TestCase):
    def test_yuh_resets_default_zoom_after_tween_completion(self):
        consumed, extra = yerman([event(1000, "", "zoomIn", "")], {yerman_effects.H_FUEGOBG}, zoom=0.6)
        self.assertEqual(consumed, {0})
        tween = extra[1000.0][0]
        self.assertEqual(tween[0], "Codename Camera Zoom")
        self.assertEqual(tween[1][8], 1.041667)
        self.assertNotIn(1500.0, extra)

    def test_source_circular_and_cubic_tweens_use_native_flixel_names(self):
        for source, params, expected in (
            (yerman_effects.H_FUEGOBG, ["zoomIn", ""], ["circ", "InOut"]),
            (yerman_effects.H_FUEGOBG, ["testZoom", ""], ["cube", "Out"]),
            (yerman_effects.H_JOSEE, ["jump", ""], ["circ", "InOut"]),
        ):
            with self.subTest(source=source, params=params):
                consumed, extra = yerman([event(1000, "", *params)], {source})
                self.assertEqual(consumed, {0})
                tweens = [effect[1][4:6] for group in extra.values() for effect in group
                          if effect[0] == "Codename Camera Zoom"]
                self.assertTrue(tweens)
                self.assertTrue(all(easing == expected for easing in tweens), tweens)


class SetPropertyNotSwallowedTests(unittest.TestCase):
    def test_yerman_unknown_and_empty_properties_are_not_consumed(self):
        hashes = {yerman_effects.H_SONG_PAINT}
        for params in [("beatsPerZoom", "123123"), ("foo.bar", "1"), ("", ""), ("defaultCamZoom", "")]:
            consumed, extra = yerman([event(1000, "Set Property", *params)], hashes)
            self.assertEqual(consumed, set(), params)
            self.assertEqual(extra, {}, params)
        consumed, extra = yerman([{"time": 1000, "name": "Set Property", "params": []}], hashes)
        self.assertEqual(consumed, set())
        self.assertEqual(extra, {})

    def test_yerman_paint_known_property_still_consumed(self):
        consumed, extra = yerman([event(1000, "Set Property", "black_.alpha", "0.5")],
                                 {yerman_effects.H_SONG_PAINT})
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[1000.0], [["Afternight Fade Underlay", 0, 0.5]])

    def test_yen_unknown_and_empty_properties_are_not_consumed(self):
        for params in [("opponentCameraOffset[2]", "550"), ("opponentCameraOffset[0]", "NaN"), ("defaultCamZoom", ""),
                       ("cameraSpeed", ""), ("", "1")]:
            consumed, extra = yen([event(1000, "Set Property", *params)], set())
            self.assertEqual(consumed, set(), params)
            self.assertEqual(extra, {}, params)

    def test_yen_known_properties_still_consumed(self):
        consumed, extra = yen([event(1000, "Set Property", "cameraSpeed", "3")], set())
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[1000.0], [["Set Property", "camGame.cameraSpeed", 3]])


class YenSetCameraZoomTests(unittest.TestCase):
    HASHES = {yen_effects.H_SET_CAM_ZOOM}

    def test_friedrice_tween_duration_is_steps_not_milliseconds(self):
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", "70, cubeOut")], self.HASHES)
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[0.0], [["Codename Camera Zoom",
                                        [True, 0.875, "camGame", 70, "cube", "Out", "direct", False], ""]])

    def test_cubic_alias_uses_the_native_flixel_cube_name(self):
        for easing in ("cubeOut", "cubicOut"):
            consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", "70, " + easing)], self.HASHES)
            self.assertEqual(consumed, {0})
            self.assertEqual(extra[0.0][0][1][4:6], ["cube", "Out"])

    def test_empty_and_zero_durations_are_instant(self):
        for value2 in ("", "0, cubeOut"):
            consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", value2)], self.HASHES)
            self.assertEqual(consumed, {0}, value2)
            self.assertEqual(extra[0.0], [["Set Camera Zoom", 0.875, 0]], value2)

    def test_missing_ease_defaults_to_linear(self):
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", "70")], self.HASHES)
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[0.0][0][1][4:], ["linear", "InOut", "direct", False])

    def test_unknown_or_empty_ease_is_not_consumed(self):
        for value2 in ("70, wobbleIn", "70,", "70, "):
            consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", value2)], self.HASHES)
            self.assertEqual(consumed, set(), value2)
            self.assertEqual(extra, {}, value2)

    def test_invalid_zoom_or_duration_is_not_consumed(self):
        for value1, value2 in [("", "70, cubeOut"), ("0", "70, cubeOut"),
                               ("0.7", "-5, cubeOut"), ("0.7", "x, cubeOut")]:
            consumed, extra = yen([event(0, "Set Camera Zoom", value1, value2)], self.HASHES)
            self.assertEqual(consumed, set(), (value1, value2))
            self.assertEqual(extra, {}, (value1, value2))

    def test_stage_mode_token_is_exact(self):
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.5,stage", "")], self.HASHES)
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[0.0], [["Set Camera Zoom", 0.5, 0]])
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.5, stage", "")], self.HASHES)
        self.assertEqual(consumed, {0})
        self.assertEqual(extra[0.0], [["Set Camera Zoom", 0.625, 0]])

    def test_without_handler_hash_nothing_is_consumed(self):
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", "70, cubeOut")], set())
        self.assertEqual(consumed, set())
        self.assertEqual(extra, {})

    def test_friedrice_buck_initial_zoom_precedes_the_intro_tween_and_tilt_uses_3d_rotation(self):
        hashes = self.HASHES | {yen_effects.H_FRIEDRICE_LUA, yen_effects.CHART_FRIEDRICE_BUCK,
                               yen_effects.H_CAMERA_ANGLE}
        consumed, extra = yen([event(0, "Set Camera Zoom", "0.7", "70, cubeOut"),
                               event(0, "camera angle bro", "30", "0.0001"),
                               event(115.385, "camera angle bro", "0", "7")], hashes)
        self.assertEqual(consumed, {0, 1, 2})
        self.assertEqual(extra[0.0][0], ["Codename Camera Zoom",
                          [False, 0.25, "camGame", 0, "linear", "InOut", "direct", False], ""])
        self.assertIn(["Set Property", "camGame.offset.rotation.z", 30], extra[0.1])
        self.assertIn(["Set Property", "camGame.offset.rotation.z", 0], extra[7115.385])
        _, old = yen([], self.HASHES | {yen_effects.H_FRIEDRICE_LUA})
        self.assertNotIn(0.0, old)


class YenFriedriceFadeTests(unittest.TestCase):
    def test_intro_blackout_precedes_the_eight_second_reveal(self):
        hashes = {yen_effects.H_FRIEDRICE_LUA, yen_effects.CHART_FRIEDRICE_BUCK}
        _, extra = yen([], hashes)
        fades = [(time, effect[1:]) for time, group in sorted(extra.items())
                 for effect in group if effect[0] == "Afternight Fade Underlay"]
        self.assertEqual(fades, [(0.0, [0, 1]), (125.0, [8, 0])])

    def test_intro_fade_requires_both_reviewed_script_and_buck_chart(self):
        for hashes in (set(), {yen_effects.H_FRIEDRICE_LUA},
                       {yen_effects.CHART_FRIEDRICE_BUCK}):
            with self.subTest(hashes=hashes):
                _, extra = yen([], hashes)
                self.assertFalse(any(effect[0] == "Afternight Fade Underlay"
                                     for group in extra.values() for effect in group))


class YenCameraOffsetTests(unittest.TestCase):
    def test_offsets_persist_through_section_turns_and_reset_on_the_same_target(self):
        from converters import codename_to_afn as importer
        source = {"song": {"song": "fixture", "bpm": 120, "speed": 2, "notes": [
            {"mustHitSection": False, "lengthInSteps": 16, "sectionNotes": []},
            {"mustHitSection": True, "lengthInSteps": 16, "sectionNotes": []},
            {"mustHitSection": False, "lengthInSteps": 16, "sectionNotes": []}],
            "events": [[500, [["Set Property", "opponentCameraOffset[0]", "550"],
                              ["Set Property", "opponentCameraOffset[1]", "100"]]],
                       [4500, [["Set Property", "opponentCameraOffset[0]", "0"],
                               ["Set Property", "opponentCameraOffset[1]", "0"]]]]}}
        chart, report = importer.convert_psych_chart(source, collection="yen")
        self.assertEqual(chart["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 0},
            {"StrumTime": 500, "Target": 0, "Position": {"X": 550, "Y": 100}},
            {"StrumTime": 2000, "Target": 1},
            {"StrumTime": 4000, "Target": 0, "Position": {"X": 550, "Y": 100}},
            {"StrumTime": 4500, "Target": 0}])
        self.assertEqual(report["eventReport"][0]["deliveries"], {"song.camEvents": 4})

    def test_set_target_preserves_offsets_tween_and_release(self):
        from converters import codename_to_afn as importer
        source = {"song": {"song": "fixture", "bpm": 120, "speed": 2,
            "notes": [{"mustHitSection": False, "lengthInSteps": 32, "sectionNotes": []}],
            "events": [[500, [["Set Camera Target", "bf,75,-25", "8, quadOut"]]],
                       [2000, [["Set Camera Target", "", ""]]]]}}
        chart, _ = importer.convert_psych_chart(source, collection="yen",
                                               script_hashes={yen_effects.H_SET_CAM_TARGET})
        self.assertEqual(chart["song"]["camEvents"], [
            {"StrumTime": 0, "Target": 0},
            {"StrumTime": 500, "Target": 1, "Position": {"X": 75, "Y": -25},
             "Duration": 8, "Easing": "Quad", "EasingDirection": "Out"},
            {"StrumTime": 2000, "Target": 0}])


if __name__ == "__main__":
    unittest.main()
