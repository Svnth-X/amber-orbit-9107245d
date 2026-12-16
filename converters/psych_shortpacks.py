"""Song-specific motion and media in Aire Muerto, Otherfloor and Scream."""

import math
from collections import defaultdict


DELGADO = "3d5a7015f1e2ba1050078b0fd19f06d044aa8c3284169a29afcb547e2a61c454"
FLORECITA = "2802a9b307a3d38fa981756ae5e860a3b548625714828d90966922af29c564ed"
PALO = "4754060f1e99c0e94b709ed44945881a0d118e96cb93f3740185334986d3e97b"
REFLEJO = "9d6b2d1877cd0a08315a92c12f003338e90faf4671240b0724627998ebf7e63e"
VIDEO_SPRITE = "b723a2d77454d9489170f0a324d4783a586418f60911c5d9a1353eef22d2183f"
CHICKEN = "df6bb33345a2791422f5530ba9e22b71578b5e160be7458232f6341fcf953a79"
MOVE_CAM = "e242a8416c1d073c5ad7356cfb67ccdc7622c207330e857362a7ed2b3e4810a0"
SCREAM_CAM = "722f8bedd508f5ea4f84846ea2e6367048ea7fe32d44c6797399c1ff0057b9c7"
LOADING = "f646fc893160192cdf3008b16ae50d1beb0735a42adf28b4426be65461a6af72"


def directional_camera(turns: list, sections: list, hashes: set[str]) -> list:
    distance = 20 if MOVE_CAM in hashes else 10 if SCREAM_CAM in hashes else 0
    if not distance:
        return turns
    # Stack simultaneous notes by time before moving the camera. The final head wins.
    timeline = {turn["StrumTime"]: [turn, []] for turn in turns}
    for sec in sections:
        for time, lane, *_ in sec["sectionNotes"]:
            player = sec["mustHitSection"] == (lane < 4)
            timeline.setdefault(time, [None, []])[1].append((int(player), lane % 4))
    out = []
    target, x, y = 0, 0, 0
    last_hit = None
    for time, (turn, notes) in sorted(timeline.items()):
        if last_hit is not None and distance == 20 and time > last_hit + 1000:
            out.append({"StrumTime": last_hit + 1000, "Target": target})
            x = y = 0
            last_hit = None
        prev = target, x, y
        if turn:
            target, x, y = turn["Target"], 0, 0
            last_hit = None
        for side, lane in notes:
            if side == target:
                if distance == 20:
                    x = y = 0
                if lane in (0, 3):
                    x = -distance if lane == 0 else distance
                else:
                    y = distance if lane == 1 else -distance
                last_hit = time
        if out and (target, x, y) == prev:
            continue
        cue = {"StrumTime": time, "Target": target}
        if x or y:
            cue["Position"] = {"X": x, "Y": y}
        out.append(cue)
    if last_hit is not None and distance == 20:
        out.append({"StrumTime": last_hit + 1000, "Target": target})
    return out


def compile_track(song, events, hashes, zoom, step_ms):
    groups, cues = defaultdict(list), []

    def offset(time, y):
        for camera in ("camGame", "camHUD"):
            groups[time].append(["Set Property", camera + ".y", round(y, 3)])

    if VIDEO_SPRITE in hashes:
        for gate, video, duration in [(FLORECITA, "Florecita_Intro", 25152), (REFLEJO, "Reflejo_Intro", 9387)]:
            if gate in hashes:
                cues.append({"time": 0, "end": duration, "kind": "video", "path": f"videos/{video}.mp4"})
    start = step_ms(1)
    for gate, card, fade, duration in [(DELGADO, "se-busca", 1.5, 6000), (FLORECITA, "lagrimas-de-sangre", 1.2, 6200),
                                       (PALO, "detras-del-palo", 1.5, 6200)]:
        if gate in hashes:
            groups[0].append(["Afternight Fade Underlay", 0, 0.5])
            groups[start + 5000].append(["Afternight Fade Underlay", fade, 0])
            cues.append({"time": start, "end": start + duration, "kind": "image", "titleCard": True,
                         "path": f"images/titlecards/{card}.png"})
    if DELGADO in hashes:
        # Native charts move both banks together. Studio evaluates the original phase per lane.
        for step in range(384, 512):
            time = step_ms(step)
            bpm = 15000 / (step_ms(step + 1) - time)
            offset(time, 10 * math.cos(time / 900 * bpm / 50 * math.pi))
        offset(step_ms(512), 0)
    if PALO in hashes:
        offset(0, -200)
        for sample in range(9):
            u = sample / 8
            progress = 4 * u ** 3 if u < 0.5 else 1 - 4 * (1 - u) ** 3
            offset(step_ms(67) + u * 1000, 200 * (progress - 1))
    if CHICKEN in hashes:
        cues.append({"time": start, "end": start + 28208, "kind": "video", "path": "videos/galo.mp4"})
    if LOADING in hashes:
        cues.append({"time": 0, "end": 3500, "kind": "image", "path": "images/loadingscreen/loadingBG.png", "preRoll": True})
    return set(), sorted(groups.items()), [], cues
