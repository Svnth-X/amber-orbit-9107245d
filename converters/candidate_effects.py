"""Candidate Psych custom-event adapters (opt-in, hash-gated).

Each behaviour is gated on the SHA-256 of the exact source Lua file it
translates. Nothing here is wired into the main converter; callers opt in by
passing a matching script hash set.
"""

H_DEADAIR_MYCAMZOOM = "70b52fc20feaba93063221d1128fcaa95fb8a8e7d3a130a81404e271feba0c96"
H_77RINGS_REDDICK = "ce73c3dda78bab16bd2ccc528e3f3da308d0e3e4b3ffb16c9ecc6bebeedf09b8"

_DEFAULT_GAME_ZOOM = 0.015
_DEFAULT_HUD_ZOOM = 0.03


def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and number not in (float("inf"), float("-inf")) else None


def compile_track(song, events, hashes, zoom, step_ms):
    hashes = hashes or set()
    handled = set()
    groups = {}

    def emit(index, when, action):
        if when is None:
            return
        handled.add(index)
        bucket = groups.setdefault(round(float(when), 3), [])
        if action not in bucket:
            bucket.append(action)

    for index, event in enumerate(events if isinstance(events, list) else []):
        if not isinstance(event, dict):
            continue
        name = event.get("name")
        when = _num(event.get("time"))
        params = event.get("params") if isinstance(event.get("params"), list) else []
        p1 = params[0] if len(params) > 0 else ""
        p2 = params[1] if len(params) > 1 else ""

        if name == "MyCamZoom" and H_DEADAIR_MYCAMZOOM in hashes:
            # Source: deadair MyCamZoom.lua sets camGame.zoom = defaultGameZoom + value1
            # (default 0.015) and camHUD.zoom = defaultHudZoom + value2 (default 0.03),
            # then tweens both back to the captured defaults over 0.4s sineOut. This is
            # the same bump as Psych "Add Camera Zoom".
            game_zoom = _num(p1) if str(p1).strip() != "" else _DEFAULT_GAME_ZOOM
            if game_zoom is None:
                game_zoom = _DEFAULT_GAME_ZOOM
            hud_zoom = _num(p2) if str(p2).strip() != "" else _DEFAULT_HUD_ZOOM
            if hud_zoom is None:
                hud_zoom = _DEFAULT_HUD_ZOOM
            emit(index, when, ["Add Camera Zoom", game_zoom, hud_zoom])

        elif name == "reddick" and H_77RINGS_REDDICK in hashes:
            # Source: 77rings reddick.lua creates a full-screen red sprite ('red' image),
            # sets alpha to 1, then doTweenAlpha(..., 0, v1, 'linear'). Faithful as a
            # red full-screen flash/fade-out over v1 seconds.
            duration = _num(p1)
            if duration is None:
                continue
            emit(index, when, ["Afternight Flash", round(duration, 6), "#FF0000"])

    return handled, sorted(groups.items()), [], []
