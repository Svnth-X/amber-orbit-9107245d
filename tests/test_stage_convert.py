import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from converters import stage_convert


def _sprite(name, image, **options):
    return {
        "name": name, "image": f"stage2/{image}", "type": "sprite", "x": 0, "y": 0,
        "scale": [1, 1], "scroll": [1, 1], "alpha": 1, "angle": 0, "color": "FFFFFF",
        "flipX": False, "flipY": False, **options,
    }


class StageConversionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "bin"
        self.output = Path(temp.name) / "pilot"
        mod = self.source / "mods/GameOverse"
        self.song = mod / "data/game-guardians"
        self.art = mod / "images/stage2"
        stages = mod / "stages"
        for folder in (self.song, self.art, stages):
            folder.mkdir(parents=True)

        objects = [
            _sprite("sprite1", "cielo", x=-50, y=-80, scale=[1.2, 1]),
            *[_sprite(name, name) for name in ("bola", "flappers", "dino", "dad4")],
            {"type": "gf"}, {"type": "dad"}, {"type": "boyfriend"},
            _sprite("sprite13", "cielo2", scale=[20, 12]),
            _sprite("sprite15", "laser2", type="animatedSprite", x=1375, y=-388,
                    firstAnimation="idle", scroll=[1.1, 1.1], animations=[
                        {"anim": "idle", "name": "laser", "loop": True, "fps": 24},
                    ]),
            _sprite("sprite12", "ciudad copia", x=450, y=181, scroll=[1.1, 1.1], alpha=0.6, flipX=True),
            _sprite("sprite3", "stageback", x=950, y=850),
        ]
        (stages / "stage2.json").write_text(json.dumps({"defaultZoom": 0.7, "objects": objects}), encoding="utf-8")
        (stages / "stage2.lua").write_text('''function onCreate()
            setProperty("sprite12.visible",false)
            setProperty("sprite13.visible",false)
            setProperty("sprite15.visible",false)
        end''', encoding="utf-8")
        self.swap = self.song / "fondo.lua"
        self.swap.write_text('''function onBeatHit()
            if curBeat==532 then
                setProperty("sprite12.visible",true)
                setProperty("sprite13.visible",true)
                setProperty("sprite15.visible",true)
            end
        end''', encoding="utf-8")
        chart = {"song": "game-guardians", "stage": "stage2", "bpm": 175, "notes": [
            {"sectionBeats": 222, "changeBPM": False, "bpm": 150},
            {"sectionBeats": 72, "changeBPM": True, "bpm": 140},
            {"sectionBeats": 284, "changeBPM": True, "bpm": 175},
        ]}
        (self.song / "game-guardians.json").write_text(json.dumps(chart), encoding="utf-8")
        Image.new("RGB", (2048, 1200), "blue").save(self.art / "cielo.png")
        Image.new("RGB", (100, 100), "red").save(self.art / "cielo2.png")
        Image.new("RGBA", (30, 30), "white").save(self.art / "ciudad copia.png")
        Image.new("RGBA", (100, 100), "yellow").save(self.art / "stageback.png")
        atlas = Image.new("RGBA", (4, 2), "lime")
        atlas.paste("white", (2, 0, 4, 2))
        atlas.save(self.art / "laser2.png")
        self.xml = self.art / "laser2.xml"
        frames = [
            f'<SubTexture name="{name}" x="{left}" y="0" width="2" height="2" '
            f'frameX="-{offset}" frameY="-2" frameWidth="6" frameHeight="5"/>'
            for name, left, offset in [("laser0002", 2, 3), ("laser0000", 0, 1),
                                       ("other0000", 2, 0), ("laser0001", 0, 1)]
        ]
        self.xml.write_text("<TextureAtlas>" + "".join(frames) + "</TextureAtlas>", encoding="utf-8")

    def test_direct_cli_exports_contract_and_preserves_source_geometry(self):
        subprocess.run([sys.executable, "-B", stage_convert.__file__, str(self.source), "--output-root",
                        str(self.output)], cwd=self.source.parent, check=True, capture_output=True)
        manifest = json.loads((self.output / "stage/stage.json").read_bytes())
        self.assertEqual(set(manifest), {"version", "zoom", "variants", "changes"})
        self.assertEqual((manifest["version"], manifest["zoom"]), (1, 0.7))
        self.assertEqual(manifest["changes"], [{"timeMs": 188571.429, "variant": "guardianred"}])
        self.assertEqual(set(manifest["variants"]), {"stage2", "guardianred"})
        normal = manifest["variants"]["stage2"]
        red = manifest["variants"]["guardianred"]
        self.assertEqual(normal, [red[0], red[-1]])
        self.assertEqual([layer["name"] for layer in red],
                         ["sprite1", "sprite13", "sprite15", "sprite12", "sprite3"])
        self.assertEqual([layer["z"] for layer in red], [1, 9, 10, 11, 12])
        self.assertEqual(normal[0], {
            "name": "sprite1", "image": "stage/cielo.png", "x": -50, "y": -80, "w": 2457.6,
            "h": 1200, "z": 1, "scroll": [1, 1], "alpha": 1, "flipX": False, "sheet": None, "fps": 0,
        })
        for layer in red:
            self.assertEqual(set(layer), set(normal[0]))
            self.assertEqual(Path(layer["image"]).parent, Path("stage"))
            with Image.open(self.output / layer["image"]) as image:
                self.assertEqual(image.format, "PNG")
                self.assertLessEqual(max(image.size), 1024)
        city = red[3]
        self.assertEqual(city["image"], "stage/ciudad_copia.png")
        self.assertEqual((city["scroll"], city["alpha"], city["flipX"]), ([1.1, 1.1], 0.6, True))

    def test_previews_show_the_swap_and_keep_the_foreground(self):
        stage_convert.convert_stage(self.source, self.output)
        for variant, color in (("stage2", (0, 0, 255)), ("guardianred", (255, 0, 0))):
            with Image.open(self.output / f"stage/preview_{variant}.png") as preview:
                self.assertEqual(preview.size, (1024, 576))
                self.assertEqual(preview.getpixel((512, 288)), color)
                self.assertEqual(preview.getpixel((512, 460)), (255, 255, 0))

    def test_laser_frames_recover_trim_order_and_repeated_cells(self):
        manifest = stage_convert.convert_stage(self.source, self.output)
        laser = manifest["variants"]["guardianred"][2]
        width, height, columns, count = laser["sheet"]
        self.assertEqual((width, height, count, laser["fps"]), (6, 5, 3, 24))
        self.assertEqual((laser["w"], laser["h"]), (6, 5))
        with Image.open(self.output / laser["image"]) as sheet:
            frames = []
            for index in range(count):
                left = index % columns * width
                top = index // columns * height
                frames.append(sheet.crop((left, top, left + width, top + height)))
        self.assertEqual(frames[0].getbbox(), (1, 2, 3, 4))
        self.assertEqual(frames[0].getpixel((1, 2)), (0, 255, 0, 255))
        self.assertEqual(frames[0].tobytes(), frames[1].tobytes())
        self.assertEqual(frames[2].getbbox(), (3, 2, 5, 4))
        self.assertEqual(frames[2].getpixel((3, 2)), (255, 255, 255, 255))

    def test_full_size_laser_grid_fits_the_texture_limit(self):
        self.assertEqual(stage_convert._grid(247, 1447, 18), (87, 512, 9, 2))

    def test_change_time_follows_the_script_and_chart(self):
        self.swap.write_text(self.swap.read_text(encoding="utf-8").replace("532", "223"), encoding="utf-8")
        manifest = stage_convert.convert_stage(self.source, self.output)
        self.assertEqual(manifest["changes"][0]["timeMs"], round(222 * 60000 / 175 + 60000 / 140, 3))

    def test_mismatched_visibility_is_rejected_before_writing(self):
        self.swap.write_text(self.swap.read_text(encoding="utf-8").replace("sprite15", "sprite3"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "visibility"):
            stage_convert.convert_stage(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_trim_outside_the_canvas_is_rejected(self):
        metadata = self.xml.read_text(encoding="utf-8")
        self.xml.write_text(metadata.replace('frameY="-2"', 'frameY="-4"'), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid trim"):
            stage_convert.convert_stage(self.source, self.output)

    def test_source_tree_is_read_only(self):
        with self.assertRaisesRegex(ValueError, "outside the source"):
            stage_convert.convert_stage(self.source, self.source / "export")
        self.assertFalse((self.source / "export").exists())


if __name__ == "__main__":
    unittest.main()
