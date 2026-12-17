"""Yen (Psych) chart effects -> Afternight native events, camera cues and media cues.

Pure data translation: supplied scripts are never executed. Every
nonstandard behaviour is gated on the SHA256 of the exact reviewed file
(shared custom event / global script, this song's data script, or the
matching stage script) being present in ``hashes``.
"""

import math
import re

# Shared files: custom_events/ and scripts/
H_ADD_DEFAULT_ZOOM = "47b079ca614bc479a8dacce1b8517a49529d56434587ea7dd6bab844ea02d791"
H_BLACK_SCREEN = "78e1f15a0e2bfb3ae27efd98c1d85bc4cff60f25f3025469ff6fc4cacfea9415"
H_CAMERA_ANGLE = "907e1d5ed8ed8abda0c0be4fa9e4498455b5468e23df6a1f9fa994b36cde76f5"
H_CINEMATICS_HUD = "3e304133a4f62d65c18a996f888ecd7e9738e0804fc3572f418cc707822348aa"
H_HIDE_HUD = "0e6f38b11c3066dbd59ce997291ef370b8e0faefb555b0d554b28f972091ca24"
H_LYRICS = "89a4fe2bfd7281c538685311d65f5bea11e5c2bea484dcc4fb305f8b8878078a"
H_SET_CAM_TARGET = "12ac843224cef38482da3f1f0a0925b16d1fba93cc5d3664197b87a10d04e16e"
H_SET_CAM_ZOOM = "c2cbc0ef4ba63b81851c241b1b29c5f28fc8fb3862ddefee4d0c5f769189fcb0"
H_TILT_CAMERA = "483951e526be2314dab73637c30cb1fb2c87ac8ef4ccb8b968b148116ea23cdc"
H_UWU = "7ead7c462ff94773aa8643debf40a2a00d31f29376bf96d91e7d38361f630c67"
H_WARNING = "e47c6f8ad7a03814aa74ba24da344e13621a1771afb974ab4b744c643c12ebd2"
H_EVENTS_HX = "ad188df2c981352b57568175abf82af4e9b9ce6ccfd189e2309fe4c85725e9ee"

# Per-song data scripts.
H_17TAX_REPOINTRO = "49563efb5da0d5b2591e61039747cf9ae40a7f6fb647c43470d634b22ffa1a87"
H_17TAX_SCRIPT = "34bf2c38bcd2f221b8f98be0d191e467c53c4bb42cd580da40a1a4f3a0da63bd"
H_AFRO = "95e04ec22339c6fd320c2f4257a4647ec15f20f38e50f742faeadaa9fc25ba04"
H_ASYLUM_INTRO = "81ee01bdd1d143345f27f9d384e6e5e82d8537705f88f03ab2b9996139656456"
H_ASYLUM_SCRIPT_HX = "2801dedc4576ee7a1b1734c3587ee693023bacc61fdbd991ef1e1ac3c245ccf9"
H_ASYLUM_SCRIPT_LUA = "15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287"
H_DEADAIR = "00cf24256e9b0af9042e4645b9558ed55f07489a3b7ad8ff9b436d3364e8ae0c"
H_FRIEDRICE_HX = "792bafa13b64c375b75845cbfcbe70f1f6702821dd5fc4d91806dabc7e2af1ae"
H_FRIEDRICE_LUA = "5b9b8d9b2e4d3477b508fe00bc7e7e489d5eb129c0016dc2354c578df5986ac6"
H_FURDEVIL_MIDDLE = "492ed95b37481a622f3af675385e784fbd254f49e1cdd06c3d231f841f80baa9"
H_FURDEVIL = "722cf445ae5eae9377eebbd426a82f9253ff2af9a227b7d4214e43bafddcb878"
H_JCRISIS_SUB = "8e28b4990fd1cc441155498e6b1e7a6f0c2be0c5cd5ac590344cd0dd44775ddf"
H_MENS_HX = "9f80029dedca903b5ef97522572ba5aa5b3cd48f00fb6cb7383e9ee308cf0485"
H_PAO = "84785e01df3eb7582c40f2231bc04507d53264ae69583e0ece2a294c68b6fedb"
H_PAO_OLD = "4b1c677835d5116c01d766299ed50bdc95b444d341f4c5d44fb1580a0a5e3e07"
H_RAEVEJAGT = "fcc998dd069c7dcc369f3b71a27997688416c35c1fabd9b9791972abc87b539b"
H_RAEVEJAGT_REMIX = "bc0f12bf6225a4cf09e9b4cbb58d8eea41094d940c021c8c8dce583d0021530b"
H_SEBONE_SCREAM = "e2935c23017ffea76115bbdb29d607f366f8f659e5d6a05fd1a5c21616ab6de1"
H_SEBONE_OLD = "4495a8c5683b17d5818aea158664f5c8428638b9ba05803a01e41c8a21157a16"
H_SWEET_HX = "bf6d082226b99b58a522f0b8b9f44edea642d75602fc6959db34ad8d171471fa"
H_SWEET_KAWAII = "ca4600ecfa50a12fddbba7d3e8b7179cf758da5e52899167cdc26b18516c9703"

# Exact chart SHA256s, for folders shared by a Buck and an Old/Remix chart.
CHART_FRIEDRICE_BUCK = "e29c8b3ecc1421cd9fa934c5e5f10d542d8dba6b5cf437e4a2dc5b8f432166cf"
CHART_PAO_BUCK = "ae5d1cdb6e0f73435cf66c1169d75ef843ff4095f4bf8212c9d647368827407d"
CHART_PAO_OLD = "16499745c3fe22f0b6f2e61ec0b5fe843729540f0b9174346aba64092f3a48cc"
CHART_RAEVEJAGT_BUCK = "1a2bb5197e0e091106a9978f08054f2906845e67e66c58e26f8daa603e93a803"
CHART_RAEVEJAGT_REMIX = "13c3268dd015256acd9342c2472d08518d759cbc712883f9452a43ae348e76a7"
CHART_SEBONE_BUCK = "4c22bc09a1cb02aa1b6735339eaed0bae7be99eeca2dd7ded8c784b45cb70acd"
CHART_SEBONE_OLD = "3771923c0c809ed3472051af2e87ac865d1f568a2203b901460bc29a872243f5"
CHART_SWEET_BUCK = "e5717a09320e73e341dc7887cf69e537359a27b0a8f925ce0f2cf6b81d311f30"
CHART_SWEET_OLD = "8dd9686ef35085db68550412c573ca989bac7b10dc21c318e64630a073cc0e2d"

# Stage scripts.
H_MENS_STAGE = "06c66e6fa5828ffa8bc2ac4fb2e8344b32ffdaa1b41ee81d9bf99376ebcbc037"
H_NULLBG_STAGE = "cfe68601c2caee2d5eccb8e40f8d599a40bd950821e91c050d7ddc202a05143d"

_JCRISIS_SUBS = (
    "I assure you.", "You can't beat me.", "You can't beat",
    "The guy you're stacking the deck against every day.", "Opportunities only come to",
    "Those who actually act.", "Yep.", "Thats all.", "Well done.", "(claps)",
)

_EASE_RE = re.compile(
    r"(expo|sine|quad|cubic|cube|quart|quint|circ|back|bounce|elastic)(inout|in|out)",
    re.IGNORECASE,
)


def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def _str(value):
    return "" if value is None else str(value)


def _clamp(value, low, high):
    return max(low, min(high, value))


def _ease(text):
    text = _str(text).strip()
    if not text or text.lower() == "linear":
        return "linear", "InOut"
    match = _EASE_RE.fullmatch(text)
    if not match:
        return "linear", "InOut"
    style = "cubic" if match.group(1).lower() == "cube" else match.group(1).lower()
    return style, match.group(2).capitalize() if match.group(2).lower() != "inout" else "InOut"


def compile_track(song: dict, events: list[dict], hashes: set[str], zoom: float, step_ms) -> tuple[set[int], list, list, list]:
    song = song if isinstance(song, dict) else {}
    events = list(events) if isinstance(events, (list, tuple)) else []
    seen = {str(h).lower() for h in (hashes or ()) if isinstance(h, str)}

    def has(digest):
        return digest in seen

    stage_zoom = _num(zoom)
    if stage_zoom is None or stage_zoom <= 0:
        stage_zoom = 1.0
    # friedrice/script.lua forces an absolute 0.2 zoom for the Buck chart.
    cur_zoom = 0.2 if has(H_FRIEDRICE_LUA) and has(CHART_FRIEDRICE_BUCK) else stage_zoom

    extra = {}
    camera = []
    cues = []

    def add(time, *native):
        if time is None:
            return
        t = _num(time)
        if t is None or t < 0:
            return
        extra.setdefault(round(t, 3), []).extend(native)

    def cam(time, target):
        t = _num(time)
        if t is not None and t >= 0:
            camera.append({"time": round(t, 3), "name": "camera_target", "params": [target, ""]})

    def S(step):
        if step_ms is None:
            return None
        try:
            t = _num(step_ms(step))
        except Exception:
            return None
        return round(t, 3) if t is not None and t >= 0 else None

    def cue_image(start, end, path):
        if start is None:
            return None
        if end is None or end <= start:
            end = start + 1000
        item = {"time": round(float(start), 3), "end": round(float(end), 3),
                "kind": "image", "path": path}
        cues.append(item)
        return item

    # Chart extent and section layout (for bounded generation + section zooms).
    sections = song.get("notes") if isinstance(song.get("notes"), list) else []
    sec_beats = []          # sectionBeats value covering each beat
    section_starts = []     # (start_beat, start_step, must_hit)
    end_ms = 0.0
    cum_beat = 0
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        sb = _num(sec.get("sectionBeats"))
        count = int(round(sb)) if sb and sb > 0 else 4
        count = count if count > 0 else 4
        section_starts.append((cum_beat, cum_beat * 4, bool(sec.get("mustHitSection"))))
        sec_beats.extend([sb if sb and sb > 0 else 4] * min(count, 4096))
        cum_beat += count
        for note in sec.get("sectionNotes") or []:
            if isinstance(note, (list, tuple)) and len(note) >= 2:
                nt = _num(note[0])
                sus = _num(note[2]) if len(note) > 2 else None
                if nt is not None:
                    end_ms = max(end_ms, nt + (sus or 0))
    for ev in events:
        if isinstance(ev, dict):
            et = _num(ev.get("time"))
            if et is not None:
                end_ms = max(end_ms, et)
    last_step_t = S(cum_beat * 4) if cum_beat else None
    if last_step_t is not None:
        end_ms = max(end_ms, last_step_t)
    if end_ms <= 0:
        end_ms = 60000

    consumed = set()
    black_on = False
    warning_on = False
    warning_start = None
    hiding = False
    uwu_black = False
    cam_angle = 0.0
    sub_idx = 0
    zoom_pulses = []        # (time, "modulo"|"mult", value), from scripts/Events.hx
    trans_time = None
    fire_cue = None
    mens_cue = None

    def tilt(time, frm, to, dur, decay=False):
        nonlocal cam_angle
        if dur is None or dur <= 0:
            add(time, ["Set Property", "camGame.offset.rotation.z", round(to, 3)])
            cam_angle = to
            return
        steps = max(1, min(64, math.ceil(dur * 1000 / 125)))
        for i in range(steps + 1):
            u = i / steps
            if decay:
                angle = frm * (1 - u) ** 4
            else:
                angle = frm + (to - frm) * (1 - (1 - u) ** 4)  # quartOut
            add(time + dur * 1000 * u, ["Set Property", "camGame.offset.rotation.z", round(angle, 3)])
        cam_angle = to

    if has(H_FRIEDRICE_LUA) and has(CHART_FRIEDRICE_BUCK):
        add(0, ["Codename Camera Zoom", [False, round(0.2 / stage_zoom, 6),
                                       "camGame", 0, "linear", "InOut", "direct", False], ""])

    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            continue
        time = _num(ev.get("time"))
        if time is None:
            continue
        params = ev.get("params") if isinstance(ev.get("params"), (list, tuple)) else []
        v1 = _str(params[0]) if len(params) > 0 else ""
        v2 = _str(params[1]) if len(params) > 1 else ""
        name = _str(ev.get("name"))

        if name == "":
            a, b = v1.strip().lower(), v2.strip()
            if has(H_EVENTS_HX) and a == "usefull add camera zoom":
                val = _num(b)
                if val is not None:
                    zoom_pulses.append((time, "modulo", int(val)))
                    consumed.add(idx)
                continue
            if has(H_EVENTS_HX) and a == "change camera zooming mult":
                val = _num(b)
                if val is not None:
                    zoom_pulses.append((time, "mult", val))
                    consumed.add(idx)
                continue
            if has(H_EVENTS_HX) and a == "flash camera":
                val = _num(b)
                if val is not None:
                    add(time, ["Afternight Flash", round(_clamp(val, 0, 1), 4), "#FFFFFF"])
                    consumed.add(idx)
                continue
            if has(H_MENS_HX) and a == "change sinema offset":
                val = _num(b)
                if val is not None:
                    pct = round(_clamp(val, 0, 360) * 100 / 360, 3)
                    add(time, ["Afternight Bars Underlay", pct, 0.5])
                    consumed.add(idx)
                continue
            if has(H_MENS_HX) and a == "mens event":
                sub = b.lower()
                if sub == "amakunai":
                    add(time, ["Afternight Subtitles", "It's not that easy.", ""])
                    fire_cue = {"playbackOrigin": round(time, 3)}
                elif sub == "amakunaicancel":
                    add(time, ["Afternight Fade Underlay", 0, 0],
                        ["Afternight Flash Underlay", 10, "#000000"],
                        ["Afternight HUD Fade", True, 5],
                        ["Afternight Subtitles", "", ""])
                elif sub == "trans":
                    if has(H_MENS_STAGE):
                        add(time, ["Afternight Flash Underlay", 2, "#FF0000"],
                            ["Afternight Flash Underlay", 1, "#FFFFFF"],
                            ["Set Camera Zoom", 1, 0])
                        trans_time = time
                elif sub == "katenaitte":
                    add(time, ["Afternight Subtitles", "You can't beat me.", ""])
                elif sub == "katenaittecancel":
                    add(time, ["Afternight Subtitles", "", ""])
                elif sub == "yen":
                    if fire_cue is not None:
                        fire_cue.update({"time": round(time, 3), "end": round(end_ms, 3),
                                         "kind": "video", "path": "videos/fire.mp4",
                                         "loop": True, "opacity": 0.5, "fadeIn": 10000,
                                         "composition": "background"})
                        cues.append(fire_cue)
                elif sub == "oo":
                    if fire_cue is not None and "time" in fire_cue and time > fire_cue["time"]:
                        fire_cue["end"] = round(time, 3)
                    add(time, ["Afternight Fade Underlay", 0, 1],
                        ["Afternight HUD Fade", False, 0],
                        ["PFN Player Alpha", 0, 0, "linearStagger", H_MENS_HX])
                elif sub == "tenannte":
                    add(time, ["Afternight Subtitles", "No one's coming to help you.", ""])
                elif sub == "start mens video":
                    add(time, ["Afternight Subtitles", "", ""])
                    mens_cue = {"time": round(time, 3), "end": round(time + 22649.984, 3),
                                 "kind": "video", "path": "videos/mens.mp4"}
                    cues.append(mens_cue)
                elif sub == "notedetekita":
                    add(time, ["Afternight HUD Fade", True, 1],
                        ["PFN Player Alpha", 1, 1, "linearStagger", H_MENS_HX])
                elif sub == "falling":
                    # The source restores camGame.alpha before the flash and the fast fire loop.
                    add(time, ["Afternight Fade Underlay", 0, 0], ["Afternight Flash Underlay", 1, "#FFFFFF"])
                    if fire_cue is not None:
                        origin = fire_cue["playbackOrigin"]
                        fire_cue = {"time": round(time, 3), "end": round(end_ms, 3),
                                    "kind": "video", "path": "videos/fire.mp4",
                                    "playbackOrigin": time - (time - origin) / 5,
                                    "rate": 5, "loop": True, "opacity": 0.25,
                                    "composition": "background"}
                        cues.append(fire_cue)
                elif sub == "cache":
                    add(time, ["Afternight Fade Underlay", 0.5, 1])
                elif sub == "uo":
                    add(time, ["Afternight Fade Underlay", 0, 1])
                elif sub == "dokodakoko":
                    add(time, ["Afternight Fade Underlay", 0, 0],
                        ["Afternight Flash Underlay", 2, "#FFFFFF"])
                elif sub == "emo":
                    if fire_cue is not None and "time" in fire_cue and time > fire_cue["time"]:
                        fire_cue["end"] = round(time + 5000, 3)
                        fire_cue["fadeOut"] = 5000
                    continue  # Other HUD/actor changes remain unported.
                elif sub == "17":
                    continue  # stage sprites leave: no native form
                else:
                    continue
                consumed.add(idx)
                continue
            continue

        if name == "Asylum Chat" and has("21c05d60b6ccf99c528c47e1e8ee67d3d49cf383626fb426615ae0368ed3f3e1"):
            add(time, ["Afternight Subtitles", re.sub(r"\{[a-z]+\}", "", v1), ""])
            stop = time + 3000
            if not any(time < e["time"] <= stop and e["name"] == "Asylum Chat" for e in events):
                add(stop, ["Afternight Subtitles", "", ""])
            consumed.add(idx)
        elif name == "Add Default Camera Zoom" and has(H_ADD_DEFAULT_ZOOM):
            val = _num(v1)
            if val is None:
                continue
            cur_zoom = val if v2.strip().lower() == "true" else cur_zoom + val
            if cur_zoom > 0:
                add(time, ["Set Camera Zoom", round(cur_zoom / stage_zoom, 6), 0])
                consumed.add(idx)
        elif name == "Set Camera Zoom" and has(H_SET_CAM_ZOOM):
            parts = v1.split(",")
            val = _num(parts[0])
            if val is None or val <= 0:
                continue
            mode = parts[1] if len(parts) > 1 else ""
            target = val * stage_zoom if mode == "stage" else val
            if not v2.strip():
                add(time, ["Set Camera Zoom", round(target / stage_zoom, 6), 0])
            else:
                tp = v2.split(",")
                dur = _num(tp[0])
                if dur is None or dur < 0:
                    continue
                ease_token = tp[1].strip() if len(tp) > 1 else "linear"
                if len(tp) > 1 and ease_token.lower() != "linear" and not _EASE_RE.fullmatch(ease_token):
                    continue
                if dur == 0:
                    add(time, ["Set Camera Zoom", round(target / stage_zoom, 6), 0])
                else:
                    style, direction = _ease(ease_token)
                    dur = int(dur) if float(dur).is_integer() else dur
                    add(time, ["Codename Camera Zoom",
                               [True, round(target / stage_zoom, 6), "camGame", dur,
                                 "cube" if style == "cubic" else style, direction, "direct", False], ""])
            cur_zoom = target
            consumed.add(idx)
        elif name == "Set Camera Target" and has(H_SET_CAM_TARGET):
            body = v1.strip()
            if not body:
                cam(time, "")
            else:
                parts = [part.strip() for part in body.split(",")]
                head = parts[0].lower()
                target = {"bf": "bf", "boyfriend": "bf", "0": "bf",
                          "dad": "dad", "opponent": "dad", "1": "dad",
                          "gf": "all", "girlfriend": "all", "2": "all"}.get(head)
                offsets = [_num(value) for value in parts[1:]]
                if target is None or len(offsets) > 2 or any(value is None for value in offsets):
                    continue
                control = {"time": round(time, 3), "name": "camera_target", "params": [target, ""],
                           "position": dict(zip(("X", "Y"), offsets))}
                if v2.strip():
                    tween = [part.strip() for part in v2.split(",")]
                    duration = _num(tween[0])
                    ease = tween[1] if len(tween) > 1 else "linear"
                    if duration is None or duration < 0 or len(tween) > 2 or (
                            ease.lower() != "linear" and not _EASE_RE.fullmatch(ease)):
                        continue
                    style, direction = _ease(ease)
                    control["pan"] = {"Target": {"dad": 0, "bf": 1, "all": 2}[target],
                                      "Duration": duration,
                                      "Easing": {"expo": "Exponential", "circ": "Circular"}.get(style, style.capitalize()),
                                      "EasingDirection": direction}
                    if duration == 0:
                        control["pan"] = {"Target": control["pan"]["Target"], "Easing": "Instant"}
                camera.append(control)
            consumed.add(idx)
        elif name == "camera angle bro" and has(H_CAMERA_ANGLE):
            angle, dur = _num(v1), _num(v2)
            if angle is None or dur is None:
                continue
            tilt(time, cam_angle, angle, dur)
            consumed.add(idx)
        elif name == "Tilt Camera" and has(H_TILT_CAMERA):
            angle = _num(v1)
            if angle is None:
                continue
            dur = _num(v2)
            tilt(time, angle, 0.0, dur if dur is not None else 1, decay=True)
            consumed.add(idx)
        elif name == "Cinematics (With HUD)" and has(H_CINEMATICS_HUD):
            speed, dist = _num(v1), _num(v2)
            if speed is None or dist is None or speed < 0:
                continue
            pct = 0 if dist <= 0 else round(min(dist, 360) * 100 / 360, 3)
            add(time, ["Afternight Bars Underlay", pct, speed])
            consumed.add(idx)
        elif name == "Black Screen" and has(H_BLACK_SCREEN):
            black_on = not black_on
            add(time, ["Afternight Fade Underlay", 0, 1 if black_on else 0])
            consumed.add(idx)
        elif name == "WARNING" and has(H_WARNING):
            warning_on = not warning_on
            if warning_on:
                warning_start = time
            else:
                cue_image(warning_start, time, "images/game/WARNING.png")
                warning_start = None
            consumed.add(idx)
        elif name == "hide hud" and has(H_HIDE_HUD):
            hiding = not hiding
            dur = _num(v1)
            add(time, ["Afternight HUD Fade", not hiding, _clamp(dur, 0, 30) if dur is not None else 0])
            consumed.add(idx)
        elif name == "Usefull Add Camera Zoom" and has(H_EVENTS_HX):
            val = _num(v1)
            if val is not None:
                zoom_pulses.append((time, "modulo", int(val)))
                consumed.add(idx)
        elif name == "Change Camera Zooming Mult" and has(H_EVENTS_HX):
            val = _num(v1)
            if val is not None:
                zoom_pulses.append((time, "mult", val))
                consumed.add(idx)
        elif name == "Lyrics" and has(H_LYRICS):
            add(time, ["Afternight Subtitles", v1, ""])
            consumed.add(idx)
        elif name == "uwu" and has(H_UWU):
            if v1.strip() == "sb2" and v2.strip() == "black":
                uwu_black = not uwu_black
                add(time, ["Afternight Fade Underlay", 0, 1 if uwu_black else 0])
                consumed.add(idx)
            elif v1.strip() == "sb2" and v2.strip() == "flash":
                add(time, ["Afternight Flash Underlay", 1, "#FFFFFF"])
                consumed.add(idx)
        elif name == "sub" and has(H_JCRISIS_SUB):
            if v1.strip() == "n":
                add(time, ["Afternight Subtitles", "", ""])
                consumed.add(idx)
            elif sub_idx < len(_JCRISIS_SUBS):
                add(time, ["Afternight Subtitles", "George: " + _JCRISIS_SUBS[sub_idx], ""])
                sub_idx += 1
                consumed.add(idx)
        elif name == "Set Property":
            val = _num(v2)
            if v1.strip() == "defaultCamZoom" and val is not None and val > 0:
                cur_zoom = val
                add(time, ["Set Camera Zoom", round(val / stage_zoom, 6), 0])
                consumed.add(idx)
            elif v1.strip() == "cameraSpeed" and val is not None and val > 0:
                add(time, ["Set Property", "camGame.cameraSpeed", val])
                consumed.add(idx)
            elif val is not None and abs(val) <= 10000 and re.fullmatch(
                    r"(opponent|boyfriend|girlfriend)CameraOffset\[[01]\]", v1.strip()):
                match = re.fullmatch(r"(opponent|boyfriend|girlfriend)CameraOffset\[([01])\]", v1.strip())
                camera.append({"time": round(time, 3), "name": "camera_offset", "params": [
                    {"opponent": 0, "boyfriend": 1, "girlfriend": 2}[match[1]],
                    "X" if match[2] == "0" else "Y", val]})
                consumed.add(idx)
        # Everything else (standard Psych events, Toggle Trail, Flash Camera,
        # offsets, character/shader/animation work) is left for the caller.

    if warning_on and warning_start is not None:
        cue_image(warning_start, end_ms, "images/game/WARNING.png")

    # scripts/Events.hx beat pulses: +0.075*mult game / +0.015*mult HUD on
    # modulo beats (modulo != 4), post-beat counter resets on sectionBeats change.
    if zoom_pulses and has(H_EVENTS_HX):
        modulo, mult = 4, 1.0
        post, prev_beats = 0, 4
        ptr = 0
        for beat in range(8192):
            t = S(beat * 4)
            if t is None or t > end_ms + 1:
                break
            while ptr < len(zoom_pulses) and zoom_pulses[ptr][0] <= t + 0.001:
                _, kind, val = zoom_pulses[ptr]
                if kind == "modulo":
                    modulo = val
                else:
                    mult = val
                ptr += 1
            sb = sec_beats[beat] if beat < len(sec_beats) else 4
            if sb != prev_beats:
                post = 0
                prev_beats = sb
            post += 1
            if modulo > 0 and modulo != 4 and post % modulo == 0 and mult:
                add(t, ["Add Camera Zoom", round(0.075 * mult, 4), round(0.015 * mult, 4)])


    if has(H_AFRO):
        cues.append({"time": 0, "end": 2883, "kind": "video",
                     "path": "videos/ahuro.mp4", "preRoll": True})
        add(0, ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])
        add(S(28), ["Afternight Fade Underlay", 0, 0], ["Add Camera Zoom", 0.2, 0],
            ["Afternight Flash Underlay", 0.5, "#FFFFFF"])
        add(S(32), ["Afternight HUD Fade", True, 0.25],
            ["Set Camera Zoom", round((stage_zoom - 0.1) / stage_zoom, 6), 0])

    if has(H_17TAX_REPOINTRO):
        add(0, ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])
        add(4500, ["Afternight Fade Underlay", 1, 0])
        add(S(48), ["Afternight HUD Fade", True, 1])
    if has(H_17TAX_SCRIPT):
        add(S(1056), ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])

    if has(H_ASYLUM_INTRO):
        texts = [
            (0, "Hello. Today, new information\nrelating to the 10 hour burstman\nhas surfaced."),
            (60, "A camera has been found in a\npark not too far away from\nThunderstorm."),
            (104, "The footage shows an unknown\namount of people attempting to\nhunt down the 10 hour burstman."),
            (152, "Viewer discretion is heavily advised,\nas many will find this recording disturbing."),
            (204, "The following footage has been provided."),
        ]
        for step, text in texts:
            add(S(step), ["Afternight Subtitles", text, ""])
        add(S(224), ["Afternight Subtitles", "", ""])
        for i, step in enumerate((0, 60, 104)):
            cue_image(S(step), S((60, 104, 204)[i]), f"images/stages/asylum/{i + 1}.png")
        add(0, ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])
        t60, t63 = S(240), S(252)
        if t60 is not None and t63 is not None:
            add(t60, ["Afternight Fade Underlay", round((t63 - t60) / 1000, 3), 0])
        for step in (240, 244, 248, 252):
            add(S(step), ["Add Camera Zoom", 0.025, 0])
        add(S(256), ["Afternight HUD Fade", True, 0.5])

    if has(H_ASYLUM_SCRIPT_HX):
        add(S(1648), ["Afternight Flash Underlay", 1, "#FF0000"])
        for step, text in ((2176, "WELCOME"), (2180, "WELCOME TO"), (2182, "WELCOME TO THE"),
                           (2184, "WELCOME TO THE END"), (2188, "WELCOME TO THE END GAME!")):
            add(S(step), ["Afternight Subtitles", text, ""])
        add(S(2192), ["Afternight Subtitles", "", ""], ["Afternight Flash Underlay", 1, "#FFFFFF"])
        add(S(2508), ["Afternight Fade Underlay", 0, 1],
            ["Afternight Subtitles", "41 6C 6C", ""])
        for step, text in ((2509, "66 6F 72"), (2510, "6D 79"),
                           (2511, "74 68 6F 75 67 68 74 73")):
            add(S(step), ["Afternight Subtitles", text, ""])
        add(S(2512), ["Afternight Fade Underlay", 0, 0], ["Afternight Subtitles", "", ""])

    if has(H_ASYLUM_SCRIPT_LUA):
        add(S(3728), ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0],
            ["Afternight Subtitles", "ASYLUM", ""])

    if has(H_DEADAIR):
        for a, b in ((348, 352), (476, 480)):
            ta, tb = S(a), S(b)
            dur = round((tb - ta) / 1000, 3) if ta is not None and tb is not None else 0.5
            add(ta, ["Afternight Flash Underlay", dur, "#DF0101"])

    if has(H_FRIEDRICE_HX) and has(CHART_FRIEDRICE_BUCK):
        add(S(52), ["Afternight Flash Underlay", 0.5, "#FFFFFF"])
    if has(H_FRIEDRICE_LUA) and has(CHART_FRIEDRICE_BUCK):
        # Native timestamp sorting can reverse equal-time fades and cancel the reveal.
        add(0, ["Afternight HUD Fade", False, 0], ["Afternight Fade Underlay", 0, 1])
        add(S(1), ["Afternight Fade Underlay", 8, 0],
             ["Afternight HUD Fade", True, 0])
        for step, show in ((920, False), (922, True), (924, False), (926, True), (927, False)):
            add(S(step), ["Afternight HUD Fade", show, 0])
        add(S(952), ["Afternight HUD Fade", True, 1])
        add(S(992), ["Afternight HUD Fade", True, 0],
            ["Afternight Flash Underlay", 0.5, "#FFFFFF"])

    if has(H_FURDEVIL):
        add(0, ["Afternight Fade Underlay", 0, 1])
        add(S(1), ["Afternight Fade Underlay", 4, 0])
        cue_image(S(1), S(45), "images/game/collab.png")
        for step, target in ((776, "bf"), (784, ""), (1456, "dad"), (1488, ""),
                             (1608, "bf"), (1616, ""), (1880, "bf"), (1888, "")):
            cam(S(step), target)
        add(S(1896), ["Afternight Fade Underlay", 0, 1])
    if has(H_FURDEVIL_MIDDLE):
        add(0, ["Afternight HUD Fade", False, 0])
        add(1000, ["Afternight HUD Fade", True, 3])

    if has(H_MENS_HX):
        add(0, ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])
    if has(H_MENS_STAGE) and trans_time is not None:
        last = 1.0
        for start_beat, start_step, must_hit in section_starts:
            t = S(start_step)
            if t is None or t < trans_time:
                continue
            target = 0.4 if start_beat >= 488 else (0.45 if must_hit else 0.35)
            ratio = round(target / stage_zoom, 6)
            if ratio != last:
                add(t, ["Set Camera Zoom", ratio, 0])
                last = ratio

    if has(H_NULLBG_STAGE):
        ratio = round(0.6 / stage_zoom, 6)
        if abs(ratio - 1) > 1e-9:
            add(S(1020), ["Set Camera Zoom", ratio, 0])

    if has(H_PAO) and has(CHART_PAO_BUCK):
        cam(S(396), "dad")
        cam(S(400), "")
        cam(S(656), "dad")
        add(S(656), ["Afternight HUD Fade", False, 1], ["Afternight Fade Underlay", 1, 1])
        cue_image(S(668), end_ms, "images/stages/laranjoBG/junpscare.png")
    if has(H_PAO_OLD) and has(CHART_PAO_OLD):
        add(S(541), ["Afternight Fade Underlay", 0, 1])
        cue_image(S(541), end_ms, "images/stages/laranjoBG/junpscare.png")

    if has(H_RAEVEJAGT) and has(CHART_RAEVEJAGT_BUCK):
        cues.append({"time": 0, "end": 10433, "kind": "video",
                     "path": "videos/raevejagt_intro.mp4", "preRoll": True})
        add(0, ["Afternight HUD Fade", False, 0])
        add(S(1), ["Afternight HUD Fade", True, 0])
        add(S(120), ["Afternight Subtitles", "[ RAEVEJAGT ]\nCassu ft.Honebana", ""])
        add(S(128), ["Afternight Subtitles", "", ""], ["Afternight Flash Underlay", 1, "#FFFFFF"])
        add(S(896), ["Afternight Fade Underlay", 10, 0.8])
        add(S(1150), ["Afternight Fade Underlay", 0.2, 0])
    if has(H_RAEVEJAGT_REMIX) and has(CHART_RAEVEJAGT_REMIX):
        cues.append({"time": 0, "end": 9536, "kind": "video",
                     "path": "videos/raevejagt_remix.mp4", "preRoll": True})
        add(0, ["Afternight Fade Underlay", 0, 1],
            ["Set Camera Zoom", round(0.3 / stage_zoom, 6), 0])
        add(S(1), ["Afternight Fade Underlay", 0, 0])
        add(S(122), ["Afternight Subtitles", "[ RAEVEJAGT-REMIX ]\nRemix by Honebana", ""],
            ["Set Camera Zoom", round(0.5 / stage_zoom, 6), 0])
        add(S(128), ["Afternight Subtitles", "", ""], ["Afternight Flash Underlay", 1, "#FFFFFF"])
        add(S(1408), ["Afternight Fade Underlay", 0, 1], ["Afternight HUD Fade", False, 0])

    if has(H_SEBONE_SCREAM) and has(CHART_SEBONE_BUCK):
        bars = round(80 * 100 / 360, 3)
        for step in (264, 648, 1800):
            add(S(step), ["Afternight Bars Underlay", bars, 1.5])
        for step in (392, 1416):
            add(S(step), ["Afternight Bars Underlay", 0, 1.5])
        for step, dur, alpha in ((256, 0.2, 1), (264, 0, 0), (896, 0, 1), (904, 0, 0),
                                 (1400, 0, 1), (1416, 0, 0), (1792, 0, 1), (1800, 0, 0),
                                 (2040, 1.15, 1), (2056, 10, 1)):
            add(S(step), ["Afternight Fade Underlay", dur, alpha])
        for step in (264, 648, 904, 1416, 1800, 2056):
            add(S(step), ["Afternight Flash Underlay", 0.8, "#FFFFFF"])
        for step, target in ((196, "dad"), (200, ""), (1540, "dad"), (1544, ""),
                             (1664, "dad"), (1672, "")):
            cam(S(step), target)

    if has(H_SEBONE_OLD) and has(CHART_SEBONE_OLD):
        add(S(1723), ["Afternight HUD Fade", False, 0.25])

    if has(H_SWEET_HX) and has(CHART_SWEET_BUCK):
        add(0, ["Afternight Fade Underlay", 0, 1], ["Afternight Fade Underlay", 10, 0])
    if has(H_SWEET_KAWAII) and has(CHART_SWEET_OLD) and "old" in _str(song.get("song")).lower():
        last_ratio = None
        for step, target in ((544, 1.0), (565, 0.8), (568, 0.8)):
            ratio = round(target / stage_zoom, 6)
            if ratio != last_ratio:
                add(S(step), ["Set Camera Zoom", ratio, 0])
                last_ratio = ratio

    extra_list = [(t, extra[t]) for t in sorted(extra)]
    camera.sort(key=lambda c: c["time"])
    cues.sort(key=lambda c: c["time"])
    return consumed, extra_list, camera, cues
