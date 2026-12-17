import json
import math
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from PIL import Image

from converters.cutscene_convert import convert_video


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


@unittest.skipUnless(FFMPEG and FFPROBE, "FFmpeg and FFprobe are required")
class CutsceneConvertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary_directory = tempfile.TemporaryDirectory(prefix="cutscene-convert-test-")
        cls.root = Path(cls.temporary_directory.name)
        cls.video = cls.root / "ordered-frames.mkv"
        cls.values = [24, 48, 72, 96, 120, 144, 168]
        raw_frames = b"".join(bytes((value, value, value)) * 16 for value in cls.values)
        subprocess.run(
            [
                FFMPEG,
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pixel_format",
                "rgb24",
                "-video_size",
                "4x4",
                "-framerate",
                "2",
                "-i",
                "pipe:0",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-frames:v",
                str(len(cls.values)),
                "-t",
                "3.5",
                "-c:v",
                "ffv1",
                "-pix_fmt",
                "bgr0",
                "-c:a",
                "pcm_s16le",
                str(cls.video),
            ],
            input=raw_frames,
            capture_output=True,
            check=True,
        )

    @classmethod
    def tearDownClass(cls):
        cls.temporary_directory.cleanup()

    def test_pages_preserve_frame_order_and_leave_final_cells_empty(self):
        output_root = self.root / "pack"
        manifest, manifest_path, _ = convert_video(
            self.video,
            output_root,
            fps=2,
            frame_size=(512, 288),
            ffmpeg=FFMPEG,
            ffprobe=FFPROBE,
        )

        self.assertEqual(manifest["frameCount"], len(self.values))
        self.assertEqual(manifest["cols"], 2)
        self.assertEqual(manifest["rows"], 3)
        self.assertEqual(manifest["pages"], ["cutscene/page_000.png", "cutscene/page_001.png"])
        self.assertEqual(manifest["audio"], "cutscene/audio.ogg")
        self.assertEqual(manifest_path, output_root / "cutscene" / "cutscene.json")
        self.assertEqual(json.loads(manifest_path.read_text(encoding="utf-8")), manifest)

        observed = []
        for page_path in manifest["pages"]:
            with Image.open(output_root / page_path) as image:
                self.assertLessEqual(image.width, 1024)
                self.assertLessEqual(image.height, 1024)
                page_values = []
                for row in range(manifest["rows"]):
                    for column in range(manifest["cols"]):
                        center = image.getpixel((column * 512 + 256, row * 288 + 144))
                        page_values.append(center[0])
                observed.append(page_values)

        self.assertEqual(observed[0], self.values[:6])
        self.assertEqual(observed[1], [self.values[6], 0, 0, 0, 0, 0])

    def test_manifest_duration_uses_container_fallback_and_audio_is_preserved(self):
        output_root = self.root / "duration-pack"
        manifest, _, _ = convert_video(
            self.video,
            output_root,
            fps=2,
            frame_size=(512, 288),
            ffmpeg=FFMPEG,
            ffprobe=FFPROBE,
        )
        probe = json.loads(
            subprocess.run(
                [
                    FFPROBE,
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_type,duration_ts,time_base,duration:format=duration",
                    "-of",
                    "json",
                    str(self.video),
                ],
                capture_output=True,
                check=True,
                text=True,
            ).stdout
        )
        video_stream = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
        self.assertNotIn("duration_ts", video_stream)
        source_duration = Fraction(probe["format"]["duration"])
        self.assertAlmostEqual(manifest["durationMs"], float(source_duration * 1000), places=3)
        self.assertEqual(manifest["frameCount"], math.ceil(source_duration * manifest["fps"]))

        audio_path = output_root / manifest["audio"]
        audio_probe = json.loads(
            subprocess.run(
                [
                    FFPROBE,
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_type,codec_name,duration_ts,time_base,duration",
                    "-of",
                    "json",
                    str(audio_path),
                ],
                capture_output=True,
                check=True,
                text=True,
            ).stdout
        )
        audio_stream = audio_probe["streams"][0]
        self.assertEqual(audio_stream["codec_type"], "audio")
        self.assertEqual(audio_stream["codec_name"], "vorbis")
        audio_duration = Fraction(int(audio_stream["duration_ts"])) * Fraction(audio_stream["time_base"])
        self.assertAlmostEqual(float(audio_duration), float(source_duration), delta=0.05)

    def test_longer_audio_holds_the_final_video_frame(self):
        extended_video = self.root / "audio-longer.mkv"
        subprocess.run(
            [
                FFMPEG,
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(self.video),
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-t",
                "3.75",
                "-c:v",
                "copy",
                "-c:a",
                "pcm_s16le",
                str(extended_video),
            ],
            capture_output=True,
            check=True,
        )

        output_root = self.root / "audio-longer-pack"
        manifest, _, _ = convert_video(
            extended_video,
            output_root,
            fps=2,
            frame_size=(512, 288),
            ffmpeg=FFMPEG,
            ffprobe=FFPROBE,
        )
        self.assertAlmostEqual(manifest["durationMs"], 3750, places=3)
        self.assertEqual(manifest["frameCount"], 8)

        with Image.open(output_root / manifest["pages"][1]) as image:
            self.assertEqual(image.getpixel((256, 144))[0], self.values[6])
            self.assertEqual(image.getpixel((768, 144))[0], self.values[6])
            self.assertEqual(image.getpixel((256, 432)), (0, 0, 0))

        audio_path = output_root / manifest["audio"]
        audio_probe = json.loads(
            subprocess.run(
                [
                    FFPROBE,
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_type,duration_ts,time_base,duration",
                    "-of",
                    "json",
                    str(audio_path),
                ],
                capture_output=True,
                check=True,
                text=True,
            ).stdout
        )
        audio_stream = audio_probe["streams"][0]
        audio_duration = Fraction(int(audio_stream["duration_ts"])) * Fraction(audio_stream["time_base"])
        self.assertGreater(float(audio_duration), 3.7)

    def test_video_without_audio_gets_a_silent_track_with_matching_duration(self):
        silent_video = self.root / "no-audio.mkv"
        subprocess.run(
            [FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(self.video),
             "-map", "0:v:0", "-c:v", "copy", str(silent_video)],
            capture_output=True, check=True,
        )
        output_root = self.root / "silent-pack"
        manifest, _, _ = convert_video(
            silent_video, output_root, fps=2, frame_size=(512, 288), ffmpeg=FFMPEG, ffprobe=FFPROBE,
        )
        audio_probe = json.loads(subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries", "stream=codec_type,duration_ts,time_base",
             "-of", "json", str(output_root / manifest["audio"])],
            capture_output=True, check=True, text=True,
        ).stdout)
        stream = audio_probe["streams"][0]
        duration = Fraction(int(stream["duration_ts"])) * Fraction(stream["time_base"])
        self.assertEqual(stream["codec_type"], "audio")
        self.assertAlmostEqual(float(duration) * 1000, manifest["durationMs"], delta=50)
        self.assertEqual(manifest["frameCount"], len(self.values))


if __name__ == "__main__":
    unittest.main()
