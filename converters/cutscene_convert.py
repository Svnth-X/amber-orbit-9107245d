"""Convert a video cutscene into bounded PNG frame sheets and OGG audio."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import closing
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from PIL import Image


MAX_IMAGE_SIZE = 1024
MAX_PAGES = 216
DEFAULT_FRAME_SIZE = (896, 504)
MAX_DECODED_BYTES = 352 * 1024**2
LONG_CLIP_BYTES = 600 * 1024**2


class ConversionError(ValueError):
    pass


def _media_duration(stream: dict) -> Fraction | None:
    duration_ts = stream.get("duration_ts")
    time_base = stream.get("time_base")
    if duration_ts not in (None, "N/A") and time_base not in (None, "N/A"):
        duration = int(duration_ts) * Fraction(time_base)
    else:
        value = stream.get("duration")
        if value in (None, "N/A"):
            return None
        duration = Fraction(value)
    if duration <= 0:
        raise ConversionError("The source media must have a positive duration")
    return duration


def _run(command: list[str], description: str) -> bytes:
    try:
        result = subprocess.run(command, capture_output=True, check=False)
    except OSError as exc:
        raise ConversionError(f"Could not start {description}: {exc}") from exc
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        if len(detail) > 1200:
            detail = detail[-1200:]
        raise ConversionError(f"{description} failed: {detail or result.returncode}")
    return result.stdout


def _probe(video: Path, ffprobe: str) -> tuple[dict, Fraction, bool]:
    output = _run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height,sample_aspect_ratio,avg_frame_rate,r_frame_rate,"
            "duration_ts,time_base,duration:stream_side_data=rotation:format=duration",
            "-of",
            "json",
            str(video),
        ],
        "ffprobe",
    )
    try:
        result = json.loads(output)
    except json.JSONDecodeError as exc:
        raise ConversionError("ffprobe returned invalid JSON") from exc
    streams = result.get("streams")
    if not isinstance(streams, list):
        raise ConversionError("ffprobe did not return a stream list")
    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    if video_stream is None:
        raise ConversionError("The source does not contain a video stream")
    audio_streams = [stream for stream in streams if stream.get("codec_type") == "audio"]

    durations = [
        duration
        for stream in [video_stream, *audio_streams]
        if (duration := _media_duration(stream)) is not None
    ]
    format_info = result.get("format", {})
    if isinstance(format_info, dict):
        container_duration = _media_duration(format_info)
        if container_duration is not None:
            durations.append(container_duration)
    if not durations:
        raise ConversionError("The source media has no measurable duration")
    return video_stream, max(durations), bool(audio_streams)


def _frame_grid(frame_width: int, frame_height: int) -> tuple[int, int]:
    columns = MAX_IMAGE_SIZE // frame_width
    rows = MAX_IMAGE_SIZE // frame_height
    if columns < 1 or rows < 1:
        raise ConversionError("The frame size must fit inside a 1024x1024 PNG")
    return columns, rows


def _display_size(stream: dict) -> tuple[int, int]:
    width, height = stream.get("width", 0), stream.get("height", 0)
    if width <= 0 or height <= 0:
        raise ConversionError("The source video has invalid frame dimensions")
    sar = stream.get("sample_aspect_ratio")
    if sar and sar not in ("N/A", "0:1"):
        ratio = Fraction(sar.replace(":", "/"))
        if ratio <= 0:
            raise ConversionError("The source video has an invalid pixel aspect ratio")
        if ratio < 1:
            width = max(1, round(width * ratio))
        else:
            height = max(1, round(height / ratio))
    # FFmpeg applies the display matrix before the scale filter.
    if any(data.get("rotation", 0) % 180 == 90 for data in stream.get("side_data_list", [])):
        return height, width
    return width, height


def _fit(source: tuple[int, int], bounds: tuple[int, int], *, upscale: bool = False) -> tuple[int, int]:
    width, height = source
    scale = min(Fraction(bounds[0], width), Fraction(bounds[1], height))
    if not upscale and scale >= 1:
        return source
    return max(1, round(width * scale)), max(1, round(height * scale))


def _rates(stream: dict, duration: Fraction) -> list[int]:
    native = 15
    for key in ("avg_frame_rate", "r_frame_rate"):
        value = stream.get(key)
        if value and value not in ("N/A", "0/0") and Fraction(value) > 0:
            native = max(1, round(Fraction(value)))
            break
    if duration > 30:
        return [min(native, 12)]
    # Integer divisors keep the same spacing between source frames on CFR clips.
    rates = [rate for rate in range(30, 15, -1) if native % rate == 0] if duration <= 15 else []
    return [*rates, min(native, 15)]


def _frame_settings(
    stream: dict, duration: Fraction, fps: int | None = None, frame_size: tuple[int, int] | None = None
) -> tuple[int, tuple[int, int]]:
    source = _display_size(stream)
    if fps is not None and (type(fps) is not int or fps <= 0):
        raise ConversionError("FPS must be a positive integer")
    if frame_size is not None:
        if any(type(side) is not int or side <= 0 for side in frame_size):
            raise ConversionError("Frame dimensions must be positive integers")
        _frame_grid(*frame_size)
        if fps is not None:
            return fps, frame_size

    # Both players preload entire sheets. Mens can hold three 15-23 second cues together.
    if frame_size:
        sizes = [frame_size]
    elif duration <= 15:
        sizes = [_fit(source, box) for box in (DEFAULT_FRAME_SIZE, (832, 468), (768, 432))]
    else:
        # At 340 pixels high, three frames fit per page instead of two.
        boxes = [(512, 336), (384, 252), (320, 180)]
        if duration <= 30:
            boxes.insert(0, (604, 340))
        sizes = [_fit(source, box) for box in boxes]
    rates = [fps] if fps else _rates(stream, duration)
    byte_limit = LONG_CLIP_BYTES if duration > 30 else MAX_DECODED_BYTES
    for rate in rates:
        for width, height in sizes:
            columns, rows = _frame_grid(width, height)
            cells = columns * rows
            pages = math.ceil(duration * rate / cells)
            if pages <= MAX_PAGES and pages * cells * width * height * 4 <= byte_limit:
                return rate, (width, height)
    raise ConversionError("Cutscene exceeds the page or memory budget. Choose a lower FPS or frame size.")


def _extract_frames(
    video: Path,
    ffmpeg: str,
    fps: int,
    frame_size: tuple[int, int],
    picture_size: tuple[int, int],
    expected_count: int,
) -> Iterator[bytes]:
    frame_width, frame_height = frame_size
    filters = (
        f"fps=fps={fps}:start_time=0:round=up,"
        f"scale={picture_size[0]}:{picture_size[1]}:flags=lanczos+accurate_rnd+full_chroma_int,"
        "setsar=1,format=rgb24,"
        f"pad={frame_width}:{frame_height}:(ow-iw)/2:(oh-ih)/2:color=black"
    )
    command = [
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(video),
        "-map", "0:v:0", "-an", "-sn", "-dn", "-vf", filters, "-frames:v", str(expected_count),
        "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    frame_bytes = frame_width * frame_height * 3
    # A second unread pipe can stall the decoder while the PNG encoder is busy.
    with tempfile.TemporaryFile() as errors:
        try:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors)
        except OSError as exc:
            raise ConversionError(f"Could not start frame extraction: {exc}") from exc
        with process:
            assert process.stdout is not None
            count = 0
            last = None
            try:
                while raw := process.stdout.read(frame_bytes):
                    if len(raw) != frame_bytes:
                        raise ConversionError("FFmpeg returned a truncated frame")
                    count += 1
                    last = raw
                    yield raw
                if process.wait():
                    errors.seek(max(0, errors.tell() - 1200))
                    detail = errors.read().decode("utf-8", errors="replace").strip()
                    raise ConversionError(f"frame extraction failed: {detail or process.returncode}")
            finally:
                if process.poll() is None:
                    process.kill()
    if last is None:
        raise ConversionError("FFmpeg did not extract any video frames")
    for _ in range(count, expected_count):
        yield last


def _extract_audio(video: Path, ffmpeg: str, duration: Fraction, has_audio: bool) -> bytes:
    if has_audio:
        return _run(
            [
                ffmpeg,
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(video),
                "-map",
                "0:a:0",
                "-vn",
                "-sn",
                "-dn",
                "-c:a",
                "libvorbis",
                "-q:a",
                "5",
                "-f",
                "ogg",
                "pipe:1",
            ],
            "audio extraction",
        )
    # Silent clips still carry an OGG track so the pre-roll player can use the
    # same audio-clock path as voiced cutscenes.
    return _run(
        [
            ffmpeg,
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-t",
            f"{float(duration):.6f}",
            "-c:a",
            "libvorbis",
            "-q:a",
            "5",
            "-f",
            "ogg",
            "pipe:1",
        ],
        "silent audio generation",
    )


def _write_pages(
    frames: Iterator[bytes],
    directory: Path,
    frame_size: tuple[int, int],
    frame_count: int,
) -> list[str]:
    width, height = frame_size
    columns, rows = _frame_grid(width, height)
    cells = columns * rows
    pages = []
    for index, raw in enumerate(frames):
        cell = index % cells
        if cell == 0:
            sheet = Image.new("RGB", (columns * width, rows * height))
        with Image.frombytes("RGB", frame_size, raw) as frame:
            sheet.paste(frame, (cell % columns * width, cell // columns * height))
        if cell == cells - 1 or index == frame_count - 1:
            name = f"page_{len(pages):03d}.png"
            sheet.save(directory / name, format="PNG", compress_level=6)
            sheet.close()
            pages.append(f"cutscene/{name}")
    return pages


def _previous_pages(manifest: Path) -> set[str]:
    try:
        previous = json.loads(manifest.read_bytes())
    except (FileNotFoundError, ValueError):
        return set()
    if not isinstance(previous, dict) or previous.get("version") != 1 or not isinstance(previous.get("pages"), list):
        return set()
    return {
        page for page in previous["pages"]
        if isinstance(page, str) and re.fullmatch(r"cutscene/page_[0-9]{3,}\.png", page)
    }


def convert_video(
    video: Path,
    output_root: Path,
    *,
    fps: int | None = None,
    frame_size: tuple[int, int] | None = None,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
) -> tuple[dict, Path, int]:
    video = video.expanduser().resolve()
    if not video.is_file():
        raise ConversionError(f"Source video does not exist: {video}")
    video_stream, duration, has_audio = _probe(video, ffprobe)
    fps, frame_size = _frame_settings(video_stream, duration, fps, frame_size)
    picture_size = _fit(_display_size(video_stream), frame_size, upscale=True)
    columns, rows = _frame_grid(*frame_size)
    frame_count = math.ceil(duration * fps)

    cutscene_dir = output_root.expanduser() / "cutscene"
    cutscene_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cutscene_dir / "cutscene.json"
    with tempfile.TemporaryDirectory(dir=cutscene_dir) as temp:
        staged = Path(temp)
        with closing(_extract_frames(video, ffmpeg, fps, frame_size, picture_size, frame_count)) as frames:
            pages = _write_pages(frames, staged, frame_size, frame_count)
        (staged / "audio.ogg").write_bytes(_extract_audio(video, ffmpeg, duration, has_audio))
        manifest = {
            "version": 1,
            "fps": fps,
            "durationMs": float(duration * 1000),
            "frameSize": list(frame_size),
            "cols": columns,
            "rows": rows,
            "frameCount": frame_count,
            "pages": pages,
            "audio": "cutscene/audio.ogg",
        }
        (staged / manifest_path.name).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        # Never publish a grid that points at sheets from two different conversions.
        obsolete = _previous_pages(manifest_path).difference(pages)
        manifest_path.unlink(missing_ok=True)
        for relative in [*pages, manifest["audio"]]:
            name = Path(relative).name
            (staged / name).replace(cutscene_dir / name)
        for relative in obsolete:
            (cutscene_dir / Path(relative).name).unlink(missing_ok=True)
        (staged / manifest_path.name).replace(manifest_path)
    total_bytes = manifest_path.stat().st_size + sum(
        (cutscene_dir / Path(relative).name).stat().st_size for relative in [*pages, manifest["audio"]]
    )
    return manifest, manifest_path, total_bytes


def _parse_frame_size(value: str) -> tuple[int, int]:
    try:
        parts = value.lower().split("x")
        if len(parts) != 2:
            raise ValueError
        width, height = (int(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT, for example 512x288") from exc
    if width <= 0 or height <= 0 or width > MAX_IMAGE_SIZE or height > MAX_IMAGE_SIZE:
        raise argparse.ArgumentTypeError("Frame dimensions must be between 1 and 1024 pixels")
    return width, height


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="source cutscene video with an audio stream")
    parser.add_argument("--output-root", type=Path, required=True, help="output directory that contains cutscene/")
    parser.add_argument("--fps", type=int, help="override the automatic frame rate")
    parser.add_argument("--frame-size", type=_parse_frame_size, metavar="WIDTHxHEIGHT",
                        help="fit the picture into a fixed frame instead of using the source aspect ratio")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable")
    parser.add_argument("--ffprobe", default="ffprobe", help="FFprobe executable")
    args = parser.parse_args(argv)
    try:
        manifest, manifest_path, total_bytes = convert_video(
            args.video,
            args.output_root,
            fps=args.fps,
            frame_size=args.frame_size,
            ffmpeg=args.ffmpeg,
            ffprobe=args.ffprobe,
        )
    except (ConversionError, OSError) as exc:
        print(f"Cutscene conversion failed: {exc}", file=sys.stderr)
        return 2

    print(f"Duration: {manifest['durationMs']:.3f} ms")
    width, height = manifest["frameSize"]
    print(f"Frames: {manifest['frameCount']} at {manifest['fps']} fps, {width}x{height}")
    print(f"Pages: {len(manifest['pages'])}")
    print(f"Total output: {total_bytes:,} bytes")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
