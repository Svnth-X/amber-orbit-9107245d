import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from converters import codename_to_afn as converter


class PresentationAssetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="pfn-presentation-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.sources = converter._Sources(self.root)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def countdown_files(self, image_dir="images", sound_dir="sounds"):
        for name in ("ready.png", "set.png", "go.png"):
            self.write(f"{image_dir}/{name}", b"fixture-" + name.encode())
        for name in ("intro3.ogg", "intro2.ogg", "intro1.ogg", "introGo.ogg"):
            self.write(f"{sound_dir}/{name}", b"OggS-fixture-" + name.encode())

    def test_countdown_keeps_sound_only_first_beat_then_ready_set_go(self):
        self.countdown_files()
        artifacts = {}
        countdown = converter._stage_static_countdown(self.root, artifacts, self.sources)
        self.assertEqual(countdown["steps"]["three"], "")
        for step, filename in (("two", "ready.png"), ("one", "set.png"), ("go", "go.png")):
            self.assertEqual(artifacts[countdown["steps"][step]][0].name, filename)
        self.assertEqual(len(artifacts), 7)
        self.assertEqual(artifacts[countdown["sounds"]["go"]][0].name, "introGo.ogg")

    def test_countdown_prefers_game_default_over_pixel_stage_variant(self):
        self.countdown_files("images/stages/school/ui", "sounds/pixel")
        self.countdown_files("images/game", "sounds")
        artifacts = {}
        countdown = converter._stage_static_countdown(self.root, artifacts, self.sources)
        self.assertEqual(artifacts[countdown["steps"]["two"]][0].parent, self.root / "images/game")
        self.assertEqual(artifacts[countdown["sounds"]["three"]][0].parent, self.root / "sounds")

    def test_incomplete_countdown_uses_native_fallback_without_partial_assets(self):
        self.write("sounds/intro3.ogg", b"OggS-fixture")
        artifacts = {}
        catalog = [{"id": "mesmerized"}]
        countdown = converter._apply_countdown_metadata(
            catalog, self.root, artifacts, self.sources, skip_key=None)
        self.assertIsNone(countdown)
        self.assertNotIn("countdown", catalog[0])
        self.assertEqual(artifacts, {})

    def test_source_skip_uses_the_verified_difficulty_binding_when_the_pack_has_assets(self):
        self.countdown_files()
        reason = "data/Shatan/shatanScript.lua"
        script = self.write(reason, b"error('inert source fixture')")
        digest = hashlib.sha256(script.read_bytes()).hexdigest()
        self.sources.add(script)
        catalog = [{"id": "Shatan", "difficulties": [{"id": "normal", "chart": "shatan.json"}]},
                   {"id": "shh", "difficulties": [{"id": "normal", "chart": "shh.json"}]}]
        with patch.dict(converter.COUNTDOWN_SKIP_SHA256, {reason: digest}):
            countdown = converter._apply_countdown_metadata(
                catalog, self.root, {}, self.sources, skip_key="frenemy", source_root=self.root,
                difficulty_bindings={"shatan.json": {"resource": "shatan", "hashes": {digest}},
                                     "shh.json": {"resource": "shh", "hashes": set()}})
        self.assertIsNotNone(countdown)
        self.assertEqual(catalog[0]["difficulties"][0]["countdown"],
                         {"skip": True, "source": reason, "sourceSha256": digest})
        self.assertFalse(catalog[1]["difficulties"][0]["countdown"]["skip"])
        self.assertNotIn("countdown", catalog[0])

    def test_aire_uses_idle_prefix_and_preserves_trimmed_sprite_canvas(self):
        pixels = bytes((255, 0, 0, 255)) * 12
        self.write("images/characters/Sprite.PNG", converter._write_png_rgba(4, 3, pixels))
        self.write("images/characters/Sprite.XML", b'<TextureAtlas><SubTexture name="sing0000" x="0" y="0" width="1" height="1"/><SubTexture name="idle0000" x="1" y="0" width="2" height="2" frameWidth="4" frameHeight="3" frameX="-1" frameY="0"/></TextureAtlas>')
        self.write("characters/Actor.json", json.dumps({
            "image": "characters/sprite", "scale": 1, "sing_duration": 2.5,
            "animations": [{"anim": "idle", "name": "IDLE"}],
        }).encode())
        artifacts, warnings = {}, []
        sprite = converter._aire_sprite_presentation(
            self.root, "sample", "actor", artifacts, self.sources, warnings)
        self.assertEqual(warnings, [])
        self.assertEqual((sprite["width"], sprite["height"]), (4, 3))
        self.assertEqual(sprite["singDuration"], 2.5)
        width, height, cropped = converter._read_png_rgba(artifacts[sprite["path"]])
        self.assertEqual((width, height), (4, 3))
        self.assertEqual(cropped[:4], bytes((0, 0, 0, 0)))
        self.assertEqual(cropped[4:8], bytes((255, 0, 0, 255)))
        self.assertEqual(cropped[-4:], bytes((0, 0, 0, 0)))
        self.assertEqual((sprite["x"], sprite["y"]), (0.5, 0.5))

    def test_missing_aire_sprite_is_reported_without_failing_import(self):
        warnings = []
        self.assertIsNone(converter._aire_sprite_presentation(
            self.root, "sample", "absent", {}, self.sources, warnings))
        self.assertEqual(warnings[0]["code"], "missing-sprite-character")

    def test_credit_tables_are_data_and_keep_original_lines(self):
        script = self.write("custom_events/Frenemy Song Credit.lua", b'''artistCredit = { ["Shh"] = "A, B" }
charterCredit = { ["shh"] = "C" }
coderCredit = { ["shh"] = "D\\nE" }
error("must not run")
''')
        self.assertEqual(converter._frenemy_credit_tables(script), {
            "shh": {"artists": "A, B", "charters": "C", "coders": "D\nE"},
        })

    def test_shared_video_is_converted_once_and_both_cues_keep_provenance(self):
        source = self.write("intro.mp4", b"fixture-video")
        cues = [{"kind": "video", "path": "Assets/Scenes/intro.mp4", "preRoll": value}
                for value in (True, False)]
        catalog = [{"difficulties": [{"scene": {"cues": [cue]}} for cue in cues]}]
        artifacts = {"Assets/Scenes/intro.mp4": (source, self.sources.add(source))}

        def convert(video, output):
            cutscene = output / "cutscene"
            cutscene.mkdir()
            (cutscene / "page_000.png").write_bytes(b"fixture-page")
            (cutscene / "audio.ogg").write_bytes(b"OggS-fixture")
            return {"pages": ["cutscene/page_000.png"], "audio": "cutscene/audio.ogg"}, None, 0

        with patch.object(converter.cutscene_convert, "convert_video", side_effect=convert) as convert_mock:
            converter._attach_converted_cutscenes(catalog, artifacts, [])
        self.assertEqual(convert_mock.call_count, 1)
        self.assertEqual(cues[0]["cutscene"], cues[1]["cutscene"])
        self.assertEqual([cue["preRoll"] for cue in cues], [True, False])
        self.assertEqual(cues[0]["path"], "Assets/Scenes/intro.mp4")
        clip = json.loads(artifacts[cues[0]["cutscene"]])
        self.assertIn(clip["audio"], artifacts)
        self.assertTrue(all(page in artifacts for page in clip["pages"]))


if __name__ == "__main__":
    unittest.main()
