import json
import math
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageStat

from converters import codename_to_afn, cutscene_convert as converter


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


class CutsceneBudgetTests(unittest.TestCase):
    def profile(self, width, height, rate, seconds):
        stream = {"width": width, "height": height, "avg_frame_rate": rate}
        duration = Fraction(seconds)
        fps, (w, h) = converter._frame_settings(stream, duration)
        columns, rows = converter._frame_grid(w, h)
        pages = math.ceil(math.ceil(duration * fps) / (columns * rows))
        self.assertLessEqual(max(columns * w, rows * h), 1024)
        self.assertLessEqual(pages, 216)
        self.assertLessEqual(abs(w - h * width / height), 1)
        self.assertLessEqual(w, width)
        self.assertLessEqual(h, height)
        return fps, (w, h), pages * columns * rows * w * h * 4 / 1024**2

    def test_short_clips_keep_source_detail_and_prefer_even_sampling(self):
        for width, height, rate, seconds, expected in [
            (1920, 1080, "60/1", "6.293333", 30),
            (1920, 1080, "60/1", "9.386667", 20),
            (718, 404, "641024/26665", "13.020020", 24),
            (1484, 1080, "12/1", "7.5", 12),
            (1920, 1080, "5445000/217597", "14.605011", 15),
        ]:
            with self.subTest(rate=rate, seconds=seconds):
                fps, (w, h), mib = self.profile(width, height, rate, seconds)
                self.assertEqual(fps, expected)
                self.assertGreaterEqual(h, min(432, height))
                self.assertLessEqual(mib, 352)
                if width == 718:
                    self.assertEqual((w, h), (718, 404))

    def test_long_background_improves_active_pixels_with_less_decoded_memory(self):
        fps, (width, height), mib = self.profile(1440, 1080, "24000/1001", "84.887438")
        self.assertEqual(fps, 12)
        self.assertEqual(width * 3, height * 4)
        self.assertGreater(width * height, 384 * 288 * 1.3)
        self.assertLessEqual(mib, 600)

    def test_mens_counts_both_instances_of_the_loop_and_all_unused_cells(self):
        fire = self.profile(1280, 720, "30000/1001", "15.103129")
        mens = self.profile(1920, 1080, "60/1", "22.649984")
        for fps, (w, h), _ in (fire, mens):
            self.assertEqual(fps, 15)
            self.assertGreater(w * h, 512 * 288 * 1.3)
        self.assertLessEqual(2 * fire[2] + mens[2], 640)
        self.assertLessEqual(fire[2] + mens[2], 480)

    def test_pixel_aspect_rotation_and_unknown_rate(self):
        source = {"width": 720, "height": 576, "sample_aspect_ratio": "16:15",
                  "avg_frame_rate": "0/0", "r_frame_rate": "25/1", "side_data_list": [{"rotation": -90}]}
        fps, (w, h) = converter._frame_settings(source, Fraction(2))
        self.assertEqual(fps, 25)
        self.assertEqual(w * 4, h * 3)
        source["r_frame_rate"] = "0/0"
        self.assertEqual(converter._frame_settings(source, Fraction(2))[0], 15)

    def test_oversized_automatic_conversion_stops_before_decoding(self):
        with self.assertRaisesRegex(converter.ConversionError, "budget"):
            converter._frame_settings({"width": 1920, "height": 1080}, Fraction(3600))


@unittest.skipUnless(FFMPEG and FFPROBE, "FFmpeg and FFprobe are required")
class CutsceneQualityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="cutscene-quality-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.video = self.root / "pattern.mkv"
        self.output = self.root / "output"
        self.stripes = bytes((0, 255, 255)) * (960 * 270 // 3)
        raw = b"".join(bytes([k * 20]) * (960 * 270) + self.stripes for k in range(10))
        subprocess.run(
            [FFMPEG, "-nostdin", "-v", "error", "-f", "rawvideo", "-pixel_format", "gray",
             "-video_size", "960x540", "-framerate", "50", "-i", "pipe:0", "-c:v", "ffv1", str(self.video)],
            input=raw, capture_output=True, check=True,
        )

    def test_real_sampling_detail_and_page_order(self):
        clip, path, size = converter.convert_video(self.video, self.output)
        self.assertEqual(json.loads(path.read_bytes()), clip)
        self.assertEqual(size, sum(p.stat().st_size for p in path.parent.iterdir()))
        self.assertEqual((clip["version"], clip["fps"], clip["frameCount"], clip["durationMs"]), (1, 25, 5, 200))
        w, h = clip["frameSize"]
        self.assertGreater(w, 512)
        self.assertEqual(w * 9, h * 16)
        values = []
        for page in clip["pages"]:
            with Image.open(self.output / page) as image:
                self.assertEqual(image.size, (w * clip["cols"], h * clip["rows"]))
                for y in range(0, image.height, h):
                    for x in range(0, image.width, w):
                        values.append(image.getpixel((x + w // 2, y + h // 4))[0])
        self.assertEqual(values, [0, 40, 80, 120, 160, 0])

        old_root = self.root / "legacy"
        old, _, _ = converter.convert_video(self.video, old_root, fps=15, frame_size=(512, 288))
        reference = Image.frombytes("L", (960, 270), self.stripes)

        def error(root, manifest):
            width, height = manifest["frameSize"]
            with Image.open(root / manifest["pages"][0]) as page:
                stripes = page.crop((0, height // 2, width, height)).convert("L")
                displayed = stripes.resize(reference.size, Image.Resampling.BILINEAR)
                return ImageStat.Stat(ImageChops.difference(reference, displayed)).rms[0]

        self.assertLess(error(self.output, clip), error(old_root, old) * 0.75)

    def test_sampling_keeps_the_video_offset_relative_to_the_audio_clock(self):
        delayed = self.root / "delayed.mkv"
        subprocess.run(
            [FFMPEG, "-nostdin", "-v", "error", "-itsoffset", "0.04", "-i", str(self.video),
             "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=0.24",
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "pcm_s16le", str(delayed)],
            capture_output=True, check=True,
        )
        clip, _, _ = converter.convert_video(delayed, self.output)
        self.assertEqual((clip["durationMs"], clip["fps"], clip["frameCount"]), (240, 25, 6))
        w, h = clip["frameSize"]
        values = []
        for page in clip["pages"]:
            with Image.open(self.output / page) as image:
                values.extend(image.getpixel((w // 2, y + h // 4))[0] for y in range(0, image.height, h))
        self.assertEqual(values, [0, 0, 40, 80, 120, 160])

    def test_rebuild_replaces_recipe_and_only_removes_owned_pages_after_success(self):
        first, path, _ = converter.convert_video(self.video, self.output)
        unrelated = path.parent / "page_998.png"
        unrelated.write_bytes(b"unrelated")
        outside = self.output / "page_999.png"
        outside.write_bytes(b"outside")
        first["pages"].append("cutscene/../page_999.png")
        path.write_text(json.dumps(first), encoding="utf-8")
        before = {p.name: p.read_bytes() for p in path.parent.iterdir()}
        with patch.object(converter, "_extract_audio", side_effect=converter.ConversionError("audio failed")):
            with self.assertRaisesRegex(converter.ConversionError, "audio failed"):
                converter.convert_video(self.video, self.output, fps=5, frame_size=(320, 240))
        self.assertEqual({p.name: p.read_bytes() for p in path.parent.iterdir()}, before)

        current, _, _ = converter.convert_video(self.video, self.output, fps=5, frame_size=(320, 240))
        self.assertEqual(current["frameSize"], [320, 240])
        self.assertEqual(len(current["pages"]), 1)
        self.assertFalse((self.output / first["pages"][1]).exists())
        self.assertEqual(unrelated.read_bytes(), b"unrelated")
        self.assertEqual(outside.read_bytes(), b"outside")
        with Image.open(self.output / current["pages"][0]) as image:
            self.assertEqual(image.size, (960, 960))
            self.assertIsNone(image.crop((0, 210, 320, 240)).getbbox())
            self.assertIsNotNone(image.crop((0, 120, 320, 210)).getbbox())

    def test_pack_cache_rejects_old_recipe_and_detects_changed_sheet(self):
        cache = self.root / "cache"
        previous = self.root / "previous.py"
        previous.write_text("obsolete conversion settings", encoding="utf-8")
        encode = converter.convert_video

        def legacy(video, output):
            return encode(video, output, fps=15, frame_size=(512, 288))

        with patch.object(converter, "__file__", str(previous)), patch.object(converter, "convert_video", legacy):
            old_clip, _, _ = codename_to_afn._cached_clip(self.video, cache)
        with patch.object(converter, "convert_video", wraps=encode) as convert:
            clip, directory, hashes = codename_to_afn._cached_clip(self.video, cache)
            self.assertGreater(clip["frameSize"][0], old_clip["frameSize"][0])
            self.assertEqual(codename_to_afn._cached_clip(self.video, cache), (clip, directory, hashes))
            self.assertEqual(convert.call_count, 1)
        (directory / clip["pages"][0]).write_bytes(b"damaged PNG")
        with self.assertRaises(codename_to_afn.ImportValidationError):
            codename_to_afn._cached_clip(self.video, cache)


if __name__ == "__main__":
    unittest.main()
