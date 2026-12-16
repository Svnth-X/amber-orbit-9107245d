"""Stahen Redmix stage locks, brightness pulses and section changes."""

import math
from collections import defaultdict


RULE = "4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5"
MAIN_STAGE = "075dd06fb87dda5d1927d944a3e3ae98558b0a004a034a11d581ac9b29ca2b3e"
ALT_STAGE = "47ab453326f7663f07794da16dac9b519d829fcdb9efa278e4f4bfcc99d75570"


def compile_track(song, events, hashes, zoom, step_ms):
    handled, groups, camera = set(), defaultdict(list), []
    title = song["song"].casefold()
    centered = MAIN_STAGE in hashes
    toggles = []

    def focus(time):
        camera.append({"time": time, "name": "camera_target", "params": ["all" if centered else "", ""]})

    def zoom_to(time, target, seconds):
        relative = round(target / zoom, 6)
        if seconds:
            steps = round(seconds * song["bpm"] / 15, 4)
            groups[time].append(["Codename Camera Zoom", [True, relative, "camGame", steps, "circ", "Out", "direct", False], ""])
        else:
            groups[time].append(["Set Camera Zoom", relative, 0])

    if centered:
        focus(0)
    if RULE in hashes:
        groups[0].append(["Afternight Fade Underlay", 0, 0.5])
    last_pulse = last_fire = None
    for i, event in enumerate(events):
        time, name = event["time"], event["name"]
        a, b = (event["params"] + ["", ""])[:2]
        if name == "ortasikis" and hashes & {MAIN_STAGE, ALT_STAGE}:
            centered = not centered
            toggles.append((time, centered))
            zoom_to(time, 0.5 if centered else 0.6, 0.5 if centered else 0.8)
            focus(time)
        elif RULE not in hashes:
            continue
        elif name == "cameraZoomIn":
            try:
                target, seconds = float(a), float(b or 0)
            except (TypeError, ValueError):
                continue
            if target <= 0 or seconds < 0 or not math.isfinite(target + seconds):
                continue
            zoom_to(time, target, seconds)
        elif name == "gaz":
            if last_fire is not None and time != last_fire:
                groups[time].append(["Afternight Flash Underlay", 1, "#AAAAAA"])
            last_fire = time
            groups[time].append(["Afternight Fade Underlay", 0, 0.5 if b == "acik" else 0])
        elif name == "Stahen0":
            # The source restarts the same subtle overlay on stacked events.
            if time != last_pulse:
                groups[time].append(["Add Camera Zoom", 0.02, 0])
                last_pulse = time
        else:
            continue
        handled.add(i)

    step, side, cursor = 0, True, 0
    centered = MAIN_STAGE in hashes
    for index, section in enumerate(song["notes"]):
        time = step_ms(step)
        step += (section.get("sectionBeats") or (section.get("lengthInSteps") or 16) / 4) * 4
        while cursor < len(toggles) and toggles[cursor][0] <= time:
            centered = toggles[cursor][1]
            cursor += 1
        if ALT_STAGE in hashes and not centered and bool(section.get("mustHitSection")) != side:
            side = not side
            zoom_to(time, 0.6 if side else 0.4, 2)
        if title == "bullshit" and RULE in hashes and index in (40, 56, 72):
            groups[time].append(["Afternight Game Fade", index == 56, 1])
        if title == "painless" and MAIN_STAGE in hashes and index in (56, 60, 64):
            for cam in ("camGame", "camHUD"):
                groups[time].append(["Set Property", cam + ".angle", {56: 10, 60: -10, 64: 0}[index]])
    return handled, sorted(groups.items()), camera, []
