import hashlib
import json
from pathlib import Path
import unittest

from converters import codename_to_afn as converter, stahen_effects, yen_effects, yerman_effects


ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted")
HUD = yerman_effects.H_HUD_BYE
LANE_WRITES = {"Afternight Game Alpha", "Afternight Game Fade",
               "Afternight Strums Alpha", "Afternight Strums Side Alpha"}


def actions(chart, *names):
    return [(time, action) for time, group in chart["song"]["events"]
            for action in group if action[0] in names]


def fixture(events, hashes, collection="yerman"):
    return converter.convert_psych_chart(
        {"song": "fixture", "bpm": 120, "notes": [{}], "events": events},
        script_hashes=hashes, collection=collection)


class VisualEventTests(unittest.TestCase):
    def test_verbalase_pairs_the_fraction_and_restore_even_with_a_camera_turn(self):
        chart, report = fixture([
            [64000, [["HUD bye bye", "0.3", "0.3"], ["Camera Flash", "ffffff", "1"]]],
            [66800, [["HUD bye bye", "1", "0.4"], ["camera_target", "dad", ""]]],
        ], {HUD, yerman_effects.H_CAMERA_FLASH})
        self.assertEqual(chart["pfnEvents"], [
            {"time": 64000, "name": "PFN HUD Alpha", "params": [0.3, 0.3, "quadIn", HUD]},
            {"time": 66800, "name": "PFN HUD Alpha", "params": [1, 0.4, "quadIn", HUD]},
        ])
        self.assertEqual(actions(chart, "Afternight HUD Alpha", "Afternight HUD Fade"), [
            (64000, ["Afternight HUD Alpha", 0.3, 0.3]), (66800, ["Afternight HUD Fade", True, 0.4])])
        self.assertEqual(actions(chart, "Afternight Flash"), [(64000, ["Afternight Flash", 1, "#FFFFFF"])])
        self.assertFalse(actions(chart, *LANE_WRITES))
        row = next(row for row in report["eventReport"] if row["name"] == "HUD bye bye")
        self.assertEqual((row["status"], row["deliveries"]), ("partial-port", {"pfnEvents": 2}))
        self.assertIn("song.events", row["delivery"])

    def test_unreviewed_invalid_and_direct_local_inputs_cannot_create_a_multiplier(self):
        for name, params, hashes in (
            ("HUD bye bye", ["0", "1"], set()),
            ("HUD bye bye ", ["0", "1"], {HUD}),
            ("HUD bye bye", [True, "0"], {HUD}),
            ("HUD bye bye", ["1.01", "0"], {HUD}),
            ("HUD bye bye", ["0.3", "-1"], {HUD}),
            ("HUD bye bye", ["nan", "0"], {HUD}),
            ("HUD bye bye", ["0", "1e308"], {HUD}),
            ("PFN HUD Alpha", [0, 1, "quadIn", HUD], {HUD}),
        ):
            with self.subTest(name=name, params=params):
                chart, report = fixture([[0, [[name, *params]]]], hashes)
                self.assertFalse(chart["song"]["events"])
                self.assertFalse(any(e["name"] == "PFN HUD Alpha" for e in chart["pfnEvents"]))
                self.assertEqual(report["eventReport"][0]["status"], "unsupported")

    def test_non_lane_fades_stay_independent_at_the_same_time(self):
        chart, _ = fixture([[500, [["Cinematics", "1", ""], ["Set Property", "camGame.alpha", "0"],
                                  ["HUD bye bye", "0.3", "0.3"]]],
                            [1500, [["Cinematics", "", "2"], ["Set Property", "camGame.alpha", "1"]]]], {HUD})
        self.assertEqual(actions(chart, "Afternight Fade Underlay"), [
            (500, ["Afternight Fade Underlay", 0, 1]), (1500, ["Afternight Fade Underlay", 0, 0])])
        self.assertEqual(actions(chart, "Afternight HUD Fade"), [
            (500, ["Afternight HUD Fade", False, 0.25]), (1500, ["Afternight HUD Fade", True, 0.25])])
        self.assertEqual([e["time"] for e in chart["pfnEvents"]], [500])
        self.assertFalse(actions(chart, *LANE_WRITES))

    def test_black_screen_supersedes_only_timed_same_tag_cues(self):
        chart, report = fixture([
            [1000, [["BlackScreen", "off", "0.2"], ["BlackScreen", "off", "0.1"]]],
            [1001, [["BlackScreen", "on", "0.3"], ["BlackScreen", "off", "0.4"]]],
            [1002, [["BlackScreen", "on", "0"], ["BlackScreen", "on", "0.5"]]],
        ], {converter.CUSTOM_HANDLERS["BlackScreen"]}, collection="")
        self.assertEqual([(t, *a[1:]) for t, a in actions(chart, "Afternight Fade Underlay")], [
            (1000, 0.1, 0), (1001, 0.3, 1), (1001, 0.4, 0), (1002, 0, 1), (1002, 0.5, 1)])
        self.assertEqual(report["eventReport"][0]["deliveries"], {"song.events": 5, "superseded": 1})

    def test_sweet_and_game_guardians_require_their_reviewed_binding(self):
        for hashes in ({yen_effects.H_SWEET_HX}, {yen_effects.CHART_SWEET_BUCK},
                       {yen_effects.H_SWEET_HX, yen_effects.CHART_SWEET_OLD}):
            chart, _ = fixture([], hashes, "yen")
            self.assertFalse(actions(chart, "Afternight Flash Underlay"))
        chart, _ = fixture([], {converter.GAME_GUARDIANS_NORMAL_SHA256}, "")
        self.assertFalse(chart["song"]["events"])
        chart, _ = fixture([[0, [["Flash Camera", "1", ""], ["flash", "0.5", ""]]]], set(), "")
        self.assertEqual(actions(chart, "Afternight Flash"), [
            (0, ["Afternight Flash", 1, "#FFFFFF"]), (0, ["Afternight Flash", 0.5, "#FFFFFF"])])


@unittest.skipUnless(ORIGINALS.is_dir(), "Supplied mod sources are unavailable")
class SuppliedVisualEventTests(unittest.TestCase):
    def checked(self, path, digest):
        data = (ORIGINALS / path).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), digest, path)
        return data

    def test_all_playable_yerman_hud_cues_keep_their_source_values(self):
        source = self.checked("yerman/mods/custom_events/HUD bye bye.lua", HUD)
        self.assertIn(b"doTweenAlpha('hudTween', 'camHUD', v1, v2, 'quadIn')", source)
        audit = json.loads((ROOT / "docs/fidelity-audit.json").read_text(encoding="utf-8"))
        pack = next(pack for pack in audit["packs"] if pack["pack"] == "YermanImport")
        affected = {}
        for song in pack["songs"]:
            for diff in song["difficulties"]:
                path = ORIGINALS / pack["sourcePack"] / diff["sourceChart"]
                data = converter._read_json(path)
                chart, _ = converter.convert_psych_chart(data, collection="yerman", script_hashes={HUD})
                source = converter._psych_song(data)
                expected = [(round(t, 3), float(e[1]), float(e[2])) for t, group, *_ in source.get("events", [])
                            for e in group if e[0] == "HUD bye bye"]
                cues = [e for e in chart["pfnEvents"] if e["name"] == "PFN HUD Alpha"]
                self.assertEqual([(e["time"], *e["params"][:2]) for e in cues], sorted(expected), path)
                self.assertFalse(actions(chart, *LANE_WRITES), path)
                for event in cues:
                    alpha, seconds, ease, digest = event["params"]
                    self.assertEqual((ease, digest), ("quadIn", HUD))
                    widget = (["Afternight HUD Fade", bool(alpha), seconds] if alpha in (0, 1)
                              else ["Afternight HUD Alpha", alpha, seconds])
                    self.assertIn(widget, dict(chart["song"]["events"])[event["time"]])
                if cues:
                    affected[song["id"]] = len(cues)
        self.assertEqual((len(affected), sum(affected.values()), affected["verbalase"]), (12, 26, 4))

    def test_nocturnal_keeps_29_fades_and_all_30_source_records(self):
        base = "nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/"
        script = self.checked(base + "custom_events/BlackScreen.lua", converter.CUSTOM_HANDLERS["BlackScreen"])
        self.assertIn(b"doTweenAlpha('blackFadeOut', 'blackScreen', 0, speed, 'linear')", script)
        data = json.loads(self.checked(base + "data/nocturnal-protocol/nocturnal-protocol-hard.json",
                                      "505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a"))
        chart, report = converter.convert_psych_chart(data, script_hashes={converter.CUSTOM_HANDLERS["BlackScreen"]})
        raw = [e for e in report["sourceEvents"] if e["name"] == "BlackScreen"]
        time = 156631.578947368
        self.assertEqual([e["params"] for e in raw if e["time"] == time], [["off", "0.1"], ["off", "0.2"]])
        fades = actions(chart, "Afternight Fade Underlay")
        self.assertEqual((len(raw), len(fades)), (30, 29))
        self.assertEqual([a for t, a in fades if t == time], [["Afternight Fade Underlay", 0.2, 0]])
        self.assertEqual([(t, *a[1:]) for t, a in fades if t != time],
                         [(e["time"], float(e["params"][1]), int(e["params"][0] == "on"))
                          for e in raw if e["time"] != time])

    def test_sweet_opens_with_one_black_stage_flash(self):
        base = "yen/assets/shared/"
        folder = base + "data/sweet-business/"
        data = json.loads(self.checked(folder + "sweet-business-buck.json", yen_effects.CHART_SWEET_BUCK))
        script = self.checked(folder + "scripts/script.hx", yen_effects.H_SWEET_HX)
        self.assertIn(b"game.camGame.flash(FlxColor.BLACK, 10)", script)
        white = "e71d9e0573c77ac1104c298cf321739806b9c6eba0b2960997c60470e328ec24"
        self.checked(base + "custom_events/Flash Camera.lua", white)
        chart, _ = converter.convert_psych_chart(data, collection="yen", script_hashes={
            yen_effects.CHART_SWEET_BUCK, yen_effects.H_SWEET_HX, white})
        self.assertEqual(dict(chart["song"]["events"])[0], [["Afternight Flash Underlay", 10, "#000000"]])
        self.assertIn((22325.5813953488, ["Afternight Flash Underlay", 1, "#FFFFFF"]),
                      actions(chart, "Afternight Flash Underlay"))

    def test_game_guardians_screen_blackouts_and_stage_flash_use_distinct_layers(self):
        base = "FNF x Gameoverse/bin/mods/GameOverse/"
        folder = base + "data/game-guardians/"
        data = json.loads(self.checked(folder + "game-guardians.json", converter.GAME_GUARDIANS_NORMAL_SHA256))
        events = json.loads(self.checked(folder + "events.json",
                            "eb147674d5267326f108bd8da40255cd3a7e25156cbc82a70cad6451c88bc9de"))
        script = self.checked(folder + "effects.lua", converter.GAMEOVERSE_EFFECTS_SHA256)
        self.assertIn(b"setObjectCamera('n', 'other')", script)
        white = "c3d340502f17568723b16e14ba217372c9d943eae64d0cc45f96631e25f7c7c0"
        self.checked(base + "custom_events/Flash Camera.lua", white)
        chart, _ = converter.convert_psych_chart(data, events, script_hashes={
            converter.GAMEOVERSE_EFFECTS_SHA256, converter.GAME_GUARDIANS_NORMAL_SHA256, white})
        self.assertEqual(actions(chart, "Afternight Fade", "Afternight Fade Underlay"), [
            (0, ["Afternight Fade", 9, 0]), (199542.857, ["Afternight Fade", 0.1, 1])])
        self.assertEqual(actions(chart, "Afternight Flash Underlay"),
                         [(188571.428571429, ["Afternight Flash Underlay", 1, "#FFFFFF"])])
        self.assertFalse(actions(chart, *LANE_WRITES))

    def test_miku_preserves_the_three_other_camera_flashes_and_intentional_game_fade(self):
        base = "Miku x Slenderfan/"
        data = json.loads(self.checked(base + "data/Stalker-a-Idol-miku-mix/Stalker-a-Idol-miku-mix-hard.json",
                                      "41a59e0027d74ecf0d36123b558b3a01d61f223788bcfab131599df0c40c8ece"))
        self.checked(base + "custom_events/Flash Camera.lua", converter.MIKU_STAGE_FLASH_SHA256)
        custom = converter.CUSTOM_HANDLERS["Custom Flash"]
        self.assertIn(b"setObjectCamera('flash', 'other')", self.checked(base + "custom_events/Custom Flash.lua", custom))
        chart, report = converter.convert_psych_chart(data, script_hashes={
            converter.MIKU_STAGE_FLASH_SHA256, custom, converter.MIKU_SWITCH_SHA256})
        for name, alias, count in [("Custom Flash", "Afternight Flash", 3), ("Flash Camera", "Afternight Flash Underlay", 8)]:
            times = [e["time"] for e in report["mergedEvents"] if e["name"] == name]
            self.assertEqual(len(times), count)
            self.assertEqual(actions(chart, alias), [(t, [alias, 1, "#FFFFFF"]) for t in times])
        self.assertEqual(actions(chart, *LANE_WRITES), [(102000, ["Afternight Game Fade", False, 4])])

    def test_bullshit_friedrice_and_yuh_keep_separate_visibility_rules(self):
        folder = "simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/data/bullshit/"
        data = json.loads(self.checked(folder + "bullshit-stx.json",
                                      "5ba5d6a9dcbe6f432e47d500cb806754d60280389f905ebb85b1ca9a351fc054"))
        chart, report = converter.convert_psych_chart(data, converter._read_json(ORIGINALS / folder / "events.json"),
            collection="simpgirl", script_hashes={stahen_effects.RULE, stahen_effects.MAIN_STAGE})
        self.assertFalse(actions(chart, *LANE_WRITES, "Afternight HUD Alpha", "Afternight HUD Fade"))
        self.assertFalse(any(e["name"] == "PFN HUD Alpha" for e in chart["pfnEvents"]))
        self.assertIn("stage-silhouette-unported", [w["code"] for w in report["warnings"]])

        data = json.loads(self.checked("yen/assets/shared/data/friedrice/friedrice-buck.json",
                                      yen_effects.CHART_FRIEDRICE_BUCK))
        chart, _ = converter.convert_psych_chart(data, collection="yen", script_hashes={
            yen_effects.CHART_FRIEDRICE_BUCK, yen_effects.H_FRIEDRICE_LUA})
        self.assertEqual(actions(chart, "Afternight Fade Underlay")[:2], [
            (0, ["Afternight Fade Underlay", 0, 1]), (115.385, ["Afternight Fade Underlay", 8, 0])])

        data = json.loads(self.checked("yerman/mods/data/yuh/yuh.json",
                                      "7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf"))
        chart, _ = converter.convert_psych_chart(data, stage_zoom=0.6, collection="yerman",
                                                 script_hashes={HUD, yerman_effects.H_FUEGOBG})
        self.assertEqual([(e["time"], e["name"], *e["params"][:3]) for e in chart["pfnEvents"]
                          if e["name"].endswith(" Alpha")], [(0, "PFN Player Alpha", 0, 0, "sineOut"),
                                                              (8333.333, "PFN Player Alpha", 1, 0.88889, "sineOut")])
        reset = [(t, a[1][8]) for t, a in actions(chart, "Codename Camera Zoom") if len(a[1]) == 9]
        self.assertEqual(reset, [(28000, 1.041667)])
