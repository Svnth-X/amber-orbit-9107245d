import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from converters import stage_scenes

DURATION = 30000


def event(name, time):
    return {"time": time, "name": name, "params": ["", ""]}


def extra_cues(events, hashes, duration=DURATION):
    return stage_scenes.extra_cues(set(hashes), lambda step: step * 500, events, duration)


def by_path(cues, fragment):
    return [cue for cue in cues if fragment in cue["path"]]


class StubSources:
    def __init__(self, root):
        self.root = root

    def add(self, path):
        return {"path": str(path)}


class GatingTests(unittest.TestCase):
    def test_required_hashes_are_exact(self):
        self.assertEqual(stage_scenes.H_AHHA_EVENT,
                         "20ff3105a0a2efd6fb4771f0048366cc736a8cd05cbbabf92a460cca2ae09bb3")
        self.assertEqual(stage_scenes.H_SPEEDZ_STAGE,
                         "edba9a3a8cd4f9d43299f921187d430b4580ef2464acf088f73fc824adad7c7b")
        self.assertEqual(stage_scenes.H_ANGELA_EVENT,
                         "462570c6bd4aba1ee79cc163468e906172898e4da8ff272ac7217e1aae64c26c")
        self.assertEqual(stage_scenes.H_UNANGELA_EVENT,
                         "5b35720e395d638fcff5edd498b3f4ca18e571438f4c715f12d27057219dc681")
        self.assertEqual(stage_scenes.H_CRYPBG3_STAGE,
                         "2409ea9f3011ff09c166b1e8bd6fb3155ca076f047096de875a4b3f7aa6e7c16")

    def test_ahha_requires_handler_and_stage_hashes(self):
        events = [event("ahha", 1000)]
        both = {stage_scenes.H_AHHA_EVENT, stage_scenes.H_SPEEDZ_STAGE}
        self.assertEqual(len(by_path(extra_cues(events, both), "ahha")), 1)
        for hashes in ({stage_scenes.H_AHHA_EVENT}, {stage_scenes.H_SPEEDZ_STAGE}, set()):
            self.assertEqual(by_path(extra_cues(events, hashes), "ahha"), [])

    def test_event_names_are_case_sensitive(self):
        hashes = {stage_scenes.H_AHHA_EVENT, stage_scenes.H_SPEEDZ_STAGE,
                  stage_scenes.H_ANGELA_EVENT, stage_scenes.H_CRYPBG3_STAGE}
        cues = extra_cues([event("Ahha", 1000), event("ANGELA", 2000)], hashes)
        self.assertEqual(cues, [])


class AhhaCueTests(unittest.TestCase):
    HASHES = {stage_scenes.H_AHHA_EVENT, stage_scenes.H_SPEEDZ_STAGE}

    def test_duplicates_are_kept_and_reveal_persists_to_song_end(self):
        times = [17413.7931034483, 54482.7586206897, 54482.7586206897,
                 113103.448275862, 113103.448275862, 114482.758620689, 114482.758620689]
        cues = by_path(extra_cues([event("ahha", time) for time in times], self.HASHES, 180000), "ahha")
        self.assertEqual([(cue["time"], cue["end"]) for cue in cues],
                         [(time, 180000) for time in times])
        for cue in cues:
            self.assertEqual(cue["path"], "images/stages/speedz/ahha.png")
            self.assertEqual(cue["sheetPrefix"], "ahha")
            self.assertEqual(cue["fps"], 24)
            self.assertNotEqual(cue.get("loop"), True)
            self.assertEqual(cue["rect"], [0.59375, 0.069444, 0.703125, 0.486111])


class AngelaCueTests(unittest.TestCase):
    HASHES = {stage_scenes.H_ANGELA_EVENT, stage_scenes.H_UNANGELA_EVENT,
              stage_scenes.H_CRYPBG3_STAGE}

    def test_character_events_do_not_create_overlays(self):
        for names in (("angela", "unangela"), ("angela", "angela"), ("unangela", "angela")):
            with self.subTest(names=names):
                self.assertEqual(extra_cues([event(name, 10000 + i * 2000)
                                             for i, name in enumerate(names)], self.HASHES), [])

    def test_omitting_characters_preserves_animated_lettering(self):
        hashes = self.HASHES | AhhaCueTests.HASHES
        cues = extra_cues([event("angela", 10000), event("ahha", 11000),
                           event("unangela", 12000)], hashes)
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["path"], "images/stages/speedz/ahha.png")
        self.assertEqual(cues[0]["sourceEventIndex"], 1)


class SheetBuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.artifacts = {}
        self.warnings = []
        ahha_dir = self.root / "images/stages/speedz"
        ahha_dir.mkdir(parents=True)
        atlas = Image.new("RGBA", (8, 4), (0, 0, 0, 0))
        atlas.putpixel((0, 0), (255, 0, 0, 255))
        for x in (1, 2):
            for y in (0, 1):
                atlas.putpixel((x, y), (0, 255, 0, 255))
        atlas.putpixel((3, 0), (0, 0, 255, 255))
        atlas.save(ahha_dir / "ahha.png")
        (ahha_dir / "ahha.xml").write_text(
            "<TextureAtlas>"
            '<SubTexture name="ahha0000" x="0" y="0" width="1" height="1" frameX="0" frameY="0" frameWidth="4" frameHeight="4"/>'
            '<SubTexture name="ahha0001" x="1" y="0" width="2" height="2" frameX="-1" frameY="-1" frameWidth="4" frameHeight="4"/>'
            '<SubTexture name="other0000" x="3" y="0" width="1" height="1" frameX="0" frameY="0" frameWidth="4" frameHeight="4"/>'
            "</TextureAtlas>", encoding="utf-8")
        sofia_dir = self.root / "images/stages/cryp"
        sofia_dir.mkdir(parents=True)
        atlas = Image.new("RGBA", (4, 2), (0, 0, 0, 0))
        atlas.putpixel((0, 0), (255, 255, 0, 255))
        atlas.putpixel((1, 0), (0, 255, 255, 255))
        atlas.putpixel((2, 0), (255, 0, 255, 255))
        atlas.save(sofia_dir / "SofiaCRYPGF.png")
        (sofia_dir / "SofiaCRYPGF.xml").write_text(
            "<TextureAtlas>"
            '<SubTexture name="SofiaSurpise0000" x="0" y="0" width="1" height="1" frameX="0" frameY="0" frameWidth="2" frameHeight="2"/>'
            '<SubTexture name="SofiaSurpise0001" x="1" y="0" width="1" height="1" frameX="0" frameY="0" frameWidth="2" frameHeight="2"/>'
            '<SubTexture name="SofiaBoppinh0000" x="2" y="0" width="1" height="1" frameX="0" frameY="0" frameWidth="2" frameHeight="2"/>'
            "</TextureAtlas>", encoding="utf-8")
        many_dir = self.root / "images/many"
        many_dir.mkdir(parents=True)
        Image.new("RGBA", (8, 5), (10, 20, 30, 255)).save(many_dir / "many.png")
        frames = "".join(
            f'<SubTexture name="many{index:04d}" x="{index % 8}" y="{index // 8}" width="1" height="1"/>'
            for index in range(40))
        (many_dir / "many.xml").write_text(f"<TextureAtlas>{frames}</TextureAtlas>", encoding="utf-8")

    def build(self, cues):
        return stage_scenes.build("yerman", self.root, "hope", "unknownstage", cues,
                                  self.artifacts, StubSources(self.root), self.warnings)

    def sheet_image(self, cue):
        return Image.open(io.BytesIO(self.artifacts[cue["path"]]))

    def test_prefixed_sheet_uses_canvas_size_and_frame_offsets(self):
        scene = self.build([{"time": 0, "end": 1000, "kind": "image", "fps": 24,
                             "path": "images/stages/speedz/ahha.png", "sheetPrefix": "ahha"}])
        cue = scene["cues"][0]
        self.assertNotIn("sheetPrefix", cue)
        self.assertEqual(cue["path"], "Assets/Scenes/images/stages/speedz/ahha-ahha.png")
        self.assertEqual(cue["sheet"], [4, 4, 2, 2])
        with self.sheet_image(cue) as sheet:
            self.assertEqual(sheet.size, (8, 4))
            self.assertEqual(sheet.crop((0, 0, 4, 4)).getbbox(), (0, 0, 1, 1))
            second = sheet.crop((4, 0, 8, 4))
            self.assertEqual(second.getbbox(), (1, 1, 3, 3))
            self.assertEqual(second.getpixel((1, 1)), (0, 255, 0, 255))

    def test_same_path_prefixes_get_distinct_sheets(self):
        scene = self.build([
            {"time": 0, "end": 1000, "kind": "image", "fps": 24, "sheetPrefix": "SofiaSurpise",
             "path": "images/stages/cryp/SofiaCRYPGF.png"},
            {"time": 1000, "end": 2000, "kind": "image", "fps": 24, "loop": True,
             "sheetPrefix": "SofiaBoppinh", "path": "images/stages/cryp/SofiaCRYPGF.png"},
        ])
        surprise, idle = scene["cues"]
        self.assertNotEqual(surprise["path"], idle["path"])
        self.assertEqual(surprise["sheet"][3], 2)
        self.assertEqual(idle["sheet"][3], 1)
        self.assertTrue(surprise["path"].endswith("SofiaCRYPGF-SofiaSurpise.png"))
        self.assertTrue(idle["path"].endswith("SofiaCRYPGF-SofiaBoppinh.png"))

    def test_legacy_sheet_path_is_unchanged(self):
        scene = self.build([{"time": 0, "end": 1000, "kind": "image", "fps": 24,
                             "path": "images/stages/speedz/ahha.png"}])
        cue = scene["cues"][0]
        self.assertEqual(cue["path"], "Assets/Scenes/images/stages/speedz/ahha.png")
        self.assertEqual(cue["sheet"], [1, 1, 2, 3])

    def test_prefixed_sheet_allows_more_than_legacy_frame_cap(self):
        with self.assertRaisesRegex(ValueError, "Invalid frame count"):
            self.build([{"time": 0, "end": 1000, "kind": "image", "fps": 24,
                         "path": "images/many/many.png"}])
        scene = self.build([{"time": 0, "end": 1000, "kind": "image", "fps": 24,
                             "sheetPrefix": "many", "path": "images/many/many.png"}])
        self.assertEqual(scene["cues"][0]["sheet"], [1, 1, 7, 40])


if __name__ == "__main__":
    unittest.main()
