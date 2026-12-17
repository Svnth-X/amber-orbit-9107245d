"""Compare the reviewed charts with the actual stems selected for each difficulty."""

from __future__ import annotations

from collections import Counter
import math


CHARTS = {
    "memory-card": "f4004ac0896847c60f7d26dd03f4afed77038396e2c3b674054b053ce7b4dfb6",
    "chromokopia": "9fb391705454459e8a4e1e50bb9b5937df5aece25f6d67dd7ddf2dd7b9323954",
    "izzy-song": "6c5e07cbeff2d956d0908c0667c3097b31a15c12c430859d9f954b93691715ed",
}

# Match the rehearsal verifier's 1 ms allowance for sustain tails only.
TAIL_TOLERANCE_MS = 1


def _measure(stem, artifacts):
    from mutagen import File

    source, entry = artifacts[stem["path"]]
    if entry["sha256"] != stem["sha256"]:
        raise OSError(f"Audio provenance differs for {stem['path']}")
    media = File(source)
    duration = media.info.length * 1000 if media is not None else 0
    if not math.isfinite(duration) or duration <= 0:
        raise OSError(f"Cannot measure the recording at {stem['path']}")
    return {"path": stem["path"], "role": stem["role"], "sha256": stem["sha256"], "durationMs": duration}


def _note_coverage(song, recording_ms):
    late = []
    crossing = 0
    last_in_range = None
    for section in song["notes"]:
        for time, lane, length, *_ in section["sectionNotes"]:
            if time >= recording_ms:
                player = (lane < 4) == section["mustHitSection"]
                late.append((time, player))
            else:
                if last_in_range is None or time > last_in_range:
                    last_in_range = time
                if time + length > recording_ms + TAIL_TOLERANCE_MS:
                    crossing += 1
    players = sum(player for _, player in late)
    return {
        "headsBeyondRecording": len(late),
        "playerHeadsBeyondRecording": players,
        "opponentHeadsBeyondRecording": len(late) - players,
        "firstLateHeadMs": min((t for t, _ in late), default=None),
        "lastInRangeHeadMs": last_in_range,
        "holdsCrossingRecordingEnd": crossing,
    }


def _classify_izzy_images(scene, recording_ms):
    # A cue that starts in the song can outlast the music, including the muted background video.
    active, unreachable = [], []
    for cue in scene["cues"]:
        if (cue["kind"] == "image" and not cue.get("preRoll") and cue["time"] >= recording_ms
                and cue["path"].startswith("Assets/Scenes/images/stages/izzy/")):
            unreachable.append(cue)
        else:
            active.append(cue)
    if unreachable:
        scene["cues"] = active
        scene.setdefault("unreachableCues", []).extend(unreachable)
    return unreachable


def annotate_recording(difficulty: dict, chart: dict, report: dict, artifacts: dict) -> None:
    """Call once after scene assembly. Keep the source rows and chart duration for comparison."""
    song = chart["song"]
    song_id = song["song"]
    if (difficulty["id"] != "normal" or song_id not in CHARTS
            or difficulty["sourceSha256"] != CHARTS[song_id] or not difficulty.get("audio")):
        return

    stems = [_measure(stem, artifacts) for stem in difficulty["audio"]]
    recording_ms = next(stem["durationMs"] for stem in stems if stem["role"] == "instrumental")
    coverage = _note_coverage(song, recording_ms)
    heads = coverage["headsBeyondRecording"]
    crossing = coverage["holdsCrossingRecordingEnd"]
    unreachable = []
    if song_id in ("chromokopia", "izzy-song") and difficulty["stage"] == "izzybg" and "scene" in difficulty:
        unreachable = _classify_izzy_images(difficulty["scene"], recording_ms)

    stats = {
        "recordingMs": recording_ms, "recordingCoversNotes": not (heads or crossing),
        "headsBeyondRecording": heads, "holdsCrossingRecordingEnd": crossing,
        "unreachableImageCues": len(unreachable),
    }
    last_end = report["stats"]["lastSustainEndMs"]
    report["recording"] = {
        **coverage, "stems": stems,
        "overrunMs": max(0, last_end - recording_ms),
        "sourceEventsBeyondRecording": dict(Counter(
            event["name"] for event in report["sourceEvents"] if event["time"] >= recording_ms
        )),
        "cameraTurnsBeyondRecording": sum(c["StrumTime"] >= recording_ms for c in song["camEvents"]),
        "nativeEffectsBeyondRecording": sum(len(group) for t, group in song["events"] if t >= recording_ms),
        "unreachableImages": [{"path": c["path"], "startMs": c["time"], "endMs": c["end"]} for c in unreachable],
    }
    warnings = []
    if heads or crossing:
        detail = f"The instrumental ends at {recording_ms:.3f} ms."
        if heads:
            detail += f" {heads} heads fall outside it, starting at {coverage['firstLateHeadMs']:.3f} ms."
        if crossing:
            detail += (" One earlier hold extends past the end." if crossing == 1
                       else f" {crossing} earlier holds extend past the end.")
        warnings.append({"code": "recording-note-gap",
                         "message": f"{song['title']} needs matching audio through {last_end:.3f} ms. {detail}"})
    if unreachable:
        warnings.append({
            "code": "recording-unreachable-images",
            "message": (f"{song['title']} ends at {recording_ms:.3f} ms. "
                        f"See scene.unreachableCues for {len(unreachable)} later Izzy stage image cues."),
        })
    # The converter shares these lists. Reading a saved manifest and report creates separate copies.
    for target in (difficulty, report):
        target["stats"].update(stats)
        for warning in warnings:
            if warning not in target["warnings"]:
                target["warnings"].append(warning)
