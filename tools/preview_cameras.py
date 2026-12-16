"""Build an offline, audio-synced cue viewer for converted packs under build/."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import quote


BUILD = Path(__file__).resolve().parents[1] / "build"
SAMPLES_PER_SECOND = 4000


def waveform(path: Path) -> tuple[float, list[int]]:
    # Each difficulty follows its instrumental's clock.
    pcm = subprocess.check_output([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1",
        "-ar", str(SAMPLES_PER_SECOND), "-f", "u8", "pipe:1",
    ])
    if not pcm:
        raise ValueError(f"No audio in {path}")
    width = min(512, len(pcm))
    peaks = []
    for i in range(width):
        chunk = pcm[i * len(pcm) // width:(i + 1) * len(pcm) // width]
        peaks.append(max(128 - min(chunk), max(chunk) - 128))
    loudest = max(peaks) or 1
    return len(pcm) * 1000 / SAMPLES_PER_SECOND, [round(100 * (v / loudest) ** 0.7) for v in peaks]


def pack_file(root: Path, name: str) -> Path:
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Expected a file in {root}, got {name}")
    return path


def preview_media(root: Path, diff: dict, recording: Path) -> tuple[Path, list, bool]:
    """Mix cue sounds into a separate preview file, leaving every original stem intact."""
    cues = diff.get("mediaCues", [])
    scene = diff.get("scene")
    if not cues and not scene:
        return recording, [], False
    sources = [(pack_file(root, a["path"]), 0, a["volume"]) for a in diff["audio"]]
    visuals = []
    for cue in (scene or {}).get("cues", []):
        if cue.get("preRoll") or cue["kind"] == "sprite" or "source" in cue or "sheet" in cue or "ending" in cue:
            continue
        asset = pack_file(root, cue["path"])
        label = "playVideo" if cue["kind"] == "video" else asset.stem
        visuals.append([cue["time"], cue["end"], label, quote(asset.relative_to(BUILD).as_posix())])
    for cue in cues:
        asset = pack_file(root, cue["path"])
        if cue["name"] == "Play Sound":
            sources.append((asset, cue["time"], cue["volume"]))
        else:
            visuals.append([cue["time"], cue["end"], cue["name"], quote(asset.relative_to(BUILD).as_posix())])
    if len(sources) == 1:
        return recording, visuals, False
    mixes = BUILD / "preview-audio"
    mixes.mkdir(exist_ok=True)
    output = mixes / f"{root.name}-{Path(diff['chart']).stem}.ogg"
    if output.is_file() and all(asset.stat().st_mtime_ns <= output.stat().st_mtime_ns for asset, _, _ in sources) and (root / "manifest.json").stat().st_mtime_ns <= output.stat().st_mtime_ns:
        return output, visuals, True
    args = ["ffmpeg", "-nostdin", "-loglevel", "error"]
    filters = []
    for index, (asset, time, volume) in enumerate(sources):
        args.extend(["-i", str(asset)])
        filters.append(f"[{index}:a]volume={float(volume)},adelay={round(time)}:all=1[a{index}]")
    inputs = "".join(f"[a{i}]" for i in range(len(sources)))
    filters.append(f"{inputs}amix=inputs={len(sources)}:duration=first:normalize=0,alimiter=latency=1[mix]")
    with tempfile.TemporaryDirectory(dir=mixes) as staging:
        temp = Path(staging) / "mix.ogg"
        subprocess.run([*args, "-filter_complex", ";".join(filters), "-map", "[mix]", "-c:a", "libvorbis",
                        "-q:a", "5", str(temp)], check=True)
        temp.replace(output)
    return output, visuals, True


def collect_tracks() -> list[dict]:
    tracks = []
    audio = {}
    for manifest in sorted(BUILD.glob("*/manifest.json")):
        pack = json.loads(manifest.read_text(encoding="utf-8"))
        if pack.get("schema") != "pfn-mod/1":
            continue
        root = manifest.parent
        for song in pack["songs"]:
            for diff in song["difficulties"]:
                path = pack_file(root, diff["chart"])
                data = json.loads(path.read_text(encoding="utf-8"))
                chart = data["song"]
                turns = chart.get("camEvents", [])
                if not turns:
                    raise ValueError(f"No camera cues in {path}. Rebuild the pack with converter 1.2 or newer.")
                inst = next(a for a in diff["audio"] if a["role"] == "instrumental")
                recording = pack_file(root, inst["path"])
                recording, visuals, mixed = preview_media(root, diff, recording)
                if recording not in audio:
                    audio[recording] = waveform(recording)
                duration, peaks = audio[recording]
                events = [[time, *item] for time, group in chart["events"] for item in group]
                events.extend([e["time"], e["name"], *e["params"]] for e in data["pfnEvents"])
                events.sort(key=lambda event: event[0])
                late_notes = sum(note[0] >= duration for section in chart["notes"] for note in section["sectionNotes"])
                late_cues = sum(cue["StrumTime"] >= duration for cue in turns) + sum(e[0] >= duration for e in events)
                if late_notes or late_cues:
                    print(f"{path.name} has {late_cues} cues and {late_notes} notes at or beyond {duration / 1000:.2f} s")
                tracks.append({
                    "id": f"{root.name}/{song['id']}.{diff['id']}", "pack": pack["title"],
                    "name": song["title"], "difficulty": diff["name"], "bpm": chart["bpm"],
                    "tempo": data.get("bpmChanges", []), "turns": turns, "events": events,
                    "visuals": visuals, "mixed": mixed,
                    "src": quote(recording.relative_to(BUILD).as_posix()), "duration": duration,
                    "peaks": peaks, "lateCues": late_cues, "lateNotes": late_notes,
                })
    return tracks


def main() -> None:
    tracks = collect_tracks()
    if not tracks:
        raise SystemExit("No converted packs found under build/.")
    template = Path(__file__).with_name("camera-preview.html").read_text(encoding="utf-8")
    payload = json.dumps(tracks, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    output = BUILD / "camera-preview.html"
    output.write_text(template.replace("__TRACKS_JSON__", payload), encoding="utf-8")
    print(f"Wrote {len(tracks)} charts to {output}")


if __name__ == "__main__":
    main()
