"""Convert a video cutscene into bounded PNG frame sheets and OGG audio."""

from __future__ import annotations

import argparse
from fractions import Fraction
import io
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image


MAX_IMAGE_SIZE = 1024
DEFAULT_FRAME_SIZE = (512, 288)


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
            "stream=codec_type,width,height,duration_ts,time_base,duration:format=duration",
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


def _extract_frames(
    video: Path,
    ffmpeg: str,
    fps: int,
    frame_size: tuple[int, int],
    duration: Fraction,
) -> tuple[bytes, int]:
    frame_width, frame_height = frame_size
    expected_count = math.ceil(duration * fps)
    filters = (
        f"setpts=PTS-STARTPTS,fps=fps={fps}:start_time=0:round=up,"
        f"scale={frame_width}:{frame_height}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={frame_width}:{frame_height}:(ow-iw)/2:(oh-ih)/2:color=black,"
        "setsar=1,format=rgb24"
    )
    raw = _run(
        [
            ffmpeg,
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-dn",
            "-vf",
            filters,
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        "frame extraction",
    )
    frame_bytes = frame_width * frame_height * 3
    if len(raw) % frame_bytes != 0:
        raise ConversionError("FFmpeg returned a truncated frame")
    frame_count = len(raw) // frame_bytes
    if frame_count == 0:
        raise ConversionError("FFmpeg did not extract any video frames")
    if frame_count < expected_count:
        raw += raw[-frame_bytes:] * (expected_count - frame_count)
    elif frame_count > expected_count:
        raw = raw[: expected_count * frame_bytes]
    return raw, expected_count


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


def convert_video(
    video: Path,
    output_root: Path,
    *,
    fps: int = 15,
    frame_size: tuple[int, int] = DEFAULT_FRAME_SIZE,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
) -> tuple[dict, Path, int]:
    if fps <= 0:
        raise ConversionError("FPS must be a positive integer")
    frame_width, frame_height = frame_size
    if frame_width <= 0 or frame_height <= 0:
        raise ConversionError("Frame dimensions must be positive integers")
    columns, rows = _frame_grid(frame_width, frame_height)

    video = video.expanduser().resolve()
    if not video.is_file():
        raise ConversionError(f"Source video does not exist: {video}")
    video_stream, duration, has_audio = _probe(video, ffprobe)
    if video_stream.get("width", 0) <= 0 or video_stream.get("height", 0) <= 0:
        raise ConversionError("The source video has invalid frame dimensions")

    raw, frame_count = _extract_frames(video, ffmpeg, fps, frame_size, duration)
    audio = _extract_audio(video, ffmpeg, duration, has_audio)
    page_capacity = columns * rows
    page_count = math.ceil(frame_count / page_capacity)
    cutscene_dir = output_root.expanduser() / "cutscene"
    cutscene_dir.mkdir(parents=True, exist_ok=True)

    frame_bytes = frame_width * frame_height * 3
    page_paths: list[str] = []
    output_files: list[Path] = []
    page_width = columns * frame_width
    page_height = rows * frame_height
    for page_index in range(page_count):
        first_frame = page_index * page_capacity
        last_frame = min(first_frame + page_capacity, frame_count)
        sheet = Image.new("RGB", (page_width, page_height), (0, 0, 0))
        for index in range(first_frame, last_frame):
            cell_index = index - first_frame
            x = cell_index % columns * frame_width
            y = cell_index // columns * frame_height
            offset = index * frame_bytes
            frame = Image.frombytes("RGB", frame_size, raw[offset : offset + frame_bytes])
            sheet.paste(frame, (x, y))
        page_name = f"page_{page_index:03d}.png"
        page_path = cutscene_dir / page_name
        with io.BytesIO() as encoded:
            sheet.save(encoded, format="PNG", optimize=True)
            page_path.write_bytes(encoded.getvalue())
        output_files.append(page_path)
        page_paths.append(f"cutscene/{page_name}")

    audio_path = cutscene_dir / "audio.ogg"
    audio_path.write_bytes(audio)
    output_files.append(audio_path)
    manifest = {
        "version": 1,
        "fps": fps,
        "durationMs": float(duration * 1000),
        "frameSize": [frame_width, frame_height],
        "cols": columns,
        "rows": rows,
        "frameCount": frame_count,
        "pages": page_paths,
        "audio": "cutscene/audio.ogg",
    }
    manifest_path = cutscene_dir / "cutscene.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    output_files.append(manifest_path)
    total_bytes = sum(path.stat().st_size for path in output_files)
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
    parser.add_argument("--fps", type=int, default=15, help="output frame rate (default: 15)")
    parser.add_argument("--frame-size", type=_parse_frame_size, default=DEFAULT_FRAME_SIZE, metavar="WIDTHxHEIGHT")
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
    print(f"Frames: {manifest['frameCount']}")
    print(f"Pages: {len(manifest['pages'])}")
    print(f"Total output: {total_bytes:,} bytes")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
