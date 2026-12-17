"""Timing data for the offline rehearsal's normalized charts."""


def rehearsal_timing(chart: dict, source_format: str | None) -> dict:
    if source_format == "Codename":
        # StrumLine.generate builds the whole chart at the initial step length.
        return {"codenameStepMs": 15000 / chart["song"]["bpm"]}
    if source_format != "PsychEngine":
        return {}

    sections, holds = [], []
    ms = step = 0
    for section in chart["song"]["notes"]:
        # Match the converter's cue precision without accumulating rounding error.
        start = round(ms, 3)
        if sections and start <= sections[-1][0]:
            raise ValueError("Psych section starts must increase at 0.001 ms precision")
        sections.append([start, step])
        # Some heads fall outside the section that authored them. PlayState uses the owning section.
        step_ms = 60 / section["bpm"] * 1000 / 4
        for time, lane, length, *kind in section.get("sectionNotes", []):
            if length <= 0 or (lane < 4) != section["mustHitSection"]:
                continue
            segments = int(length / step_ms + .5)
            last = time + (segments - 1) * step_ms if segments else False
            holds.append(((time, lane % 4, length, *kind), last))
        beats = section["sectionBeats"]
        ms += beats * (60000 / section["bpm"])
        step += beats * 4
    return {"sectionClock": sections, "psychHoldChecks": [last for _, last in sorted(holds)]}
