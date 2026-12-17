"""Yerman (Psych) chart effects -> Afternight native events, camera controls and media cues.

Pure Python, no I/O. Reviewed against the supplied pack's custom_events,
per-song data scripts, stage scripts and top-level scripts; every behaviour
is gated on the SHA-256 of the exact script file that implements it.
Standard Psych events that the main converter already translates are left
unconsumed, except the few this pack's scripts intercept.
"""

import math

H_CAM_BOOM = "8b450fa6fdc8d6c0eba55507929328d1ecb2884063204a0285f37cc1d0ae4ec5"
H_CAMZOOM_CHANGE = "8b925d5ad038d7d6ef71ed39534b3c26cc12a5c40340748e79f47dbf5b430e89"
H_CAMERA_FLASH = "62d1a54f4b419ab037be55ff5b8e5dbe36359f7b5858bd1f325d0fa2c5612195"
H_DAME = "2355dfab26c54ff2eb28210b9868483735eb3a8ccdc81f72609251a02b20a058"
H_FLASH_WHITE = "3d56620694b0ebc7b1437a037f77db0a5b81e8375ba3ac683a589c8b3ceca5ba"
H_HUD_BYE = "ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b"
H_PLAY_VIDEO = "dea3f1328fe6e691577f670828356a759b07a77254cada7285450d8c9639363a"
H_ZOOM_CAMERA = "4d7ecc5a9eba0f821032112b85821ab271a46310130b8504622290677c76708c"
H_CAMERA_LUA = "097ed8bad027a124359317e29bd53d533efaa207100f7066aafcbdaf2593b6da"
H_SONG_CONTRAST = "b886b4a5ff81a6d4dfb826fbb663cb54271a45da1a83c4b10ba725960cc2e9b6"
H_SONG_DEVILKID = "600909bd3200079d8279489f4abcefebe5ca0196209778b79f9f719488f5f0e5"
H_SONG_DOGSHI = "ca262d5b87293f84ed02e43fef05d27bff32fb65cc7d152940e6616671961dac"
H_SONG_FAITH = "42c37e4cc56bd9ef75032fe88879ed89fde0f41399b8b32e283baf39c1b58def"
H_SONG_HOPE = "d810646f7f100a2190e7beb5a54e18cf551c69e923417b368b955a9aa0420455"
H_SONG_PAINT = "4f345039ead771a3ddc3ff6a74a020ca9c30c9221f57c5ad543cd3dc47036c2d"
H_STAGE_12AM = "5e99ed9d8334cd6d90f71cf8f38656f7888d73c89c6af8492d90f5c06bb01307"
H_STAGE_64 = "6c1f74d523960b65fdc9281cddc9f6face73d03c5692401488059c7acf2569ca"
H_CHROMABG = "23e00323bd74cf7eabed636a1a3d8dd12cffcd1ef54f7dc23483a1869f7c7103"
H_IZZBG = "9d30087e6a523049a541e0bdafeebb83bf6519f5e8bcd1180f009d19bfaec746"
H_NOVABG = "91e307a1b78a95a589843399d6b4f89272de423a5bdd497f64c8625a2c2a938d"
H_YEAHPLAZA = "455467ad294846f27bf4cba88610aaed79fe5ac3dbe1a8ce8aa6c26eaee52523"
H_JOSEE = "ed6cc3dff962f4ea4107798c55a307a4a4234fca6ba0b130f63b1f2a8ae0f1ab"
H_IDIOBG = "11347ddc8de8d0386ea9c9fb3a015074b4a4ca0639a06aa110248b55aa242cd0"
H_CRYP_HX = "d269efd3ee7ec51601cabeb4af9b13f851b5bfb19d9b84cf8654592ce90019d1"
H_CGBG_HX = "9c6e8874d649b7f97d74796fc0bef4e8c2bc668c44aa94672849aa2e7df4904a"
H_SPEEDZ_HX = "87a370e048a8b37d1b5238400d793fc2e48e48dc54faf47750fb440fff6050d5"
H_FUEGOBG = "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f"
H_SLITHER = "753bcd985005fe7138bbf9507bb89f10aa783d2766894f224e68a3b05cb03d34"
H_SECTER0 = "f11abcfbb4183e75c0ef85e9bde672419baf531d0027e9a988d80a5d034e39d3"
H_FABSBG = "9dc90c0b7bf6336ffdf4dddb1ac3925685bd248c8efb89ef10139b382fbcf680"
H_WINGZBG = "d14a0bf28bc0acc266722839157f525d4fd5949465dd3b71a3a17f7f4afc81d3"
H_BOEBG = "8643cea00f6be3afe0a37dbffbce38906e386f1dda6ac9273719e83361f12813"
H_KIDPLACEHOLDER = "440aeb184b53e12218dab2c79e8e16bd3a6e9e5442da9d9f6731d40cbe0f2251"
H_OLIVVBG = "0f3a11274aee8ffa4b5edf01a685e8d4a3e496a11f41a08a1de239237c9f6b21"
H_CHROMOKOPIA_SCRIPT = "e7322f18f576f29c6a64a542410f7dd9914aa39b1a2062320d5dff626fb22473"
H_SONG_12AM = "e9eb8c982fdaffb5ed48c23bbacc8556f5d2ae7e63250d5ba450ac12e79149f5"
CHART_12AM = "afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5"
CHART_BL3H = "b21042df9f2a01345a3dfcb7260413c28f5e7370758dcb6038dbb661d82a1d20"
CHART_YUH = "7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf"
MIDNIGHT_BEATS_PER_ZOOM = 999999999999999999

# filename -> (canonical filename, duration ms) for every video in videos/
VIDEOS = {
    name.lower(): (name, ms) for name, ms in {
        "chromokopia.mp4": 84887, "crypwalkcutscene.mp4": 28629, "hopeintro.mp4": 7500,
        "idi.mp4": 19072, "morado_cutscene.mp4": 8292, "salesday.mp4": 25920,
        "testyeah_Scene_1_2.mp4": 9375, "Yeahjoseecutscene1.mp4": 9300,
        "YUHSTORYBOARD.mp4": 14605}.items()}

# onUpdate scripts that force defaultCamZoom from mustHitSection: hash -> (bf, dad)
SECTION_ZOOM_SET = {
    H_SONG_CONTRAST: (0.75, 0.55), H_SONG_DEVILKID: (0.6, 0.67),
    H_SECTER0: (0.75, 0.6), H_FABSBG: (0.45, 0.5), H_WINGZBG: (0.7, 0.65),
    H_BOEBG: (0.7, 0.56), H_KIDPLACEHOLDER: (0.65, 0.56), H_OLIVVBG: (0.6, 0.45),
}
IZZY_MOMENTS = ((664, 672), (696, 704))  # steps where izzybg forces the dad zoom


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _str(value):
    return "" if value is None else str(value).strip()


def _r(value, digits=6):
    return round(float(value), digits)


def compile_track(song: dict, events: list[dict], hashes: set[str], zoom: float, step_ms, *,
                  split_hud: bool = False, rendered_zoom: list[dict] | None = None) -> tuple[set[int], list, list, list]:
    """Pass a rendered_zoom sink only when the player owns current zoom independently of defaults."""
    hashes = hashes or set()
    stage_zoom = _num(zoom)
    if stage_zoom is None or stage_zoom <= 0:
        stage_zoom = 1.0
    song = song if isinstance(song, dict) else {}
    events = events if isinstance(events, list) else []
    midnight = {H_STAGE_12AM, CHART_12AM} <= hashes and song.get("bpm") == 98 and stage_zoom == 0.3
    bl3h = {H_JOSEE, CHART_BL3H} <= hashes and song.get("bpm") == 103 and stage_zoom == 0.5
    yuh = {H_FUEGOBG, CHART_YUH} <= hashes and song.get("bpm") == 135 and stage_zoom == 0.6

    def sms(step):
        try:
            value = _num(step_ms(step))
        except Exception:
            return None
        return _r(value, 3) if value is not None else None

    sections = []  # (start_step, must_hit, gf_section)
    notes = []     # (time, lane, must_hit, gf_section)
    total_steps = 0.0
    for section in song.get("notes") or []:
        if not isinstance(section, dict):
            continue
        beats = _num(section.get("sectionBeats"))
        if beats is None or beats <= 0:
            length = _num(section.get("lengthInSteps"))
            beats = length / 4 if length and length > 0 else 4.0
        must_hit = section.get("mustHitSection") is True
        gf_section = section.get("gfSection") is True
        sections.append((total_steps, must_hit, gf_section))
        for row in section.get("sectionNotes") or []:
            if isinstance(row, (list, tuple)) and len(row) >= 3:
                lane = _num(row[1])
                when = _num(row[0])
                sustain = _num(row[2]) or 0
                if lane is not None and lane >= 0 and when is not None:
                    notes.append((when, int(lane), must_hit, gf_section, when + sustain))
        total_steps += beats * 4

    def step_at(ms):
        lo, hi = 0.0, max(total_steps, 1.0)
        for _ in range(64):
            probe = sms(hi)
            if probe is None or probe >= ms or hi > total_steps + 100000:
                break
            hi = hi * 2 + 16
        for _ in range(48):
            mid = (lo + hi) / 2
            value = sms(mid)
            if value is None:
                break
            if value < ms:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def ms_per_step(step):
        a, b = sms(step), sms(step + 1)
        return b - a if a is not None and b is not None and b > a else 125.0

    def steps_for(seconds, step):
        return max(1, int(round(seconds * 1000 / ms_per_step(step)))) if seconds > 0 else 0

    def beat_ms(ms):
        step = step_at(ms)
        a, b = sms(step), sms(step + 4)
        return b - a if a is not None and b is not None and b > a else 500.0

    end_ms = sms(total_steps) or 0.0
    for event in events:
        when = _num(event.get("time")) if isinstance(event, dict) else None
        if when is not None:
            end_ms = max(end_ms, when)
    for note in notes:
        end_ms = max(end_ms, note[4])

    def section_at_step(step):
        found = (False, False)
        for start, must_hit, gf_section in sections:
            if step >= start - 1e-6:
                found = (must_hit, gf_section)
            else:
                break
        return found

    def must_hit_at(ms):
        return section_at_step(step_at(ms))[0] if sections else False

    consumed = set()
    extra = {}
    controls = []
    cues = []

    def emit(when, *native):
        if when is None:
            return
        when = _r(when, 3)
        group = extra.setdefault(when, [])
        for event in native:
            if event not in group:
                group.append(event)

    def control(when, target):
        if when is not None:
            controls.append({"time": _r(when, 3), "name": "camera_target", "params": [target, ""]})

    def cue(when, duration_ms, path, **extra_keys):
        if when is None:
            return
        item = {"time": _r(when, 3), "end": _r(when + duration_ms, 3), "kind": "video", "path": "videos/" + path}
        item.update(extra_keys)
        cues.append(item)

    def zoom_tween(to_abs, seconds, step, style="quad", direction="InOut", cam="camGame", to_ratio=None):
        ratio = to_ratio if to_ratio is not None else to_abs / stage_zoom
        # These two constant-tempo recordings specify seconds, including fractional steps.
        steps = seconds * song["bpm"] / 15 if midnight or bl3h else steps_for(seconds, step)
        return ["Codename Camera Zoom",
                [True, _r(ratio), cam, steps, style, direction, "direct", False], ""]

    def set_zoom(when, abs_zoom):
        if abs_zoom and abs_zoom > 0:
            emit(when, ["Set Camera Zoom", _r(abs_zoom / stage_zoom), 0])

    current_zoom = stage_zoom  # tracked absolute defaultCamZoom

    spec_kind = spec_hash = None
    spec_bf = spec_dad = None
    if H_IZZBG in hashes:
        spec_kind, spec_hash = "izzy", H_IZZBG
    else:
        for digest, pair in SECTION_ZOOM_SET.items():
            if digest in hashes:
                spec_kind, spec_hash, (spec_bf, spec_dad) = "set", digest, pair
                break
        if spec_kind is None and H_SLITHER in hashes:
            spec_kind, spec_hash, spec_bf, spec_dad = "tween", H_SLITHER, 0.44, 0.52

    # izzybgcamera multiplier timeline (izzybg.lua)
    izzy_timeline = []
    if spec_kind == "izzy":
        for event in events:
            if isinstance(event, dict) and event.get("name") == "izzybgcamera":
                when, mult = _num(event.get("time")), _num((event.get("params") or [""])[0]
                                                           if event.get("params") else "")
                if when is not None and mult is not None and 0 < mult <= 4:
                    izzy_timeline.append((when, mult))

    def izzy_mult_at(ms):
        result = 1.0
        for when, mult in izzy_timeline:
            if when <= ms:
                result = mult
        return result

    def izzy_value(ms, step):
        mult = izzy_mult_at(ms)
        in_moment = any(lo <= step < hi for lo, hi in IZZY_MOMENTS)
        return 0.6 * mult if in_moment or not must_hit_at(ms) else 0.45 * mult

    def at_step(step, *native):
        if step <= total_steps + 1e-6:
            emit(sms(step), *native)

    if H_STAGE_64 in hashes and abs(1.2 - current_zoom) > 1e-9:
        set_zoom(0, 1.2)
        current_zoom = 1.2

    if spec_kind == "set":
        for index, (start_step, must_hit, _gf) in enumerate(sections):
            value = spec_bf if must_hit else spec_dad
            if index == 0 and spec_hash == H_SONG_CONTRAST and H_CHROMABG in hashes:
                current_zoom = value  # the chromabg step-1 tween owns the intro
                continue
            if abs(value - current_zoom) > 1e-9:
                set_zoom(sms(start_step), value)
            current_zoom = value
    elif spec_kind == "izzy":
        for start_step, _must, _gf in sections:
            when = sms(start_step)
            if when is None:
                continue
            value = izzy_value(when, start_step)
            if abs(value - current_zoom) > 1e-9:
                set_zoom(when, value)
            current_zoom = value
        for lo, hi in IZZY_MOMENTS:  # white "moment" flashes + forced dad zoom
            for step in (lo,):
                when = sms(step)
                if when is not None and step <= total_steps:
                    emit(when, ["Afternight Flash Underlay", 0.2, "#FFFFFF"])
                    set_zoom(when, 0.6 * izzy_mult_at(when))
        when = sms(976)
        if when is not None and 976 <= total_steps:
            emit(when, ["Afternight Fade Underlay", 0.01, 1], ["Afternight HUD Fade", False, 0])
    elif spec_kind == "tween":  # slitherbg onMoveCamera
        previous = None
        for start_step, must_hit, gf_section in sections:
            target = 2 if gf_section else int(must_hit)
            if target == 2 or target == previous:
                continue
            previous = target
            value = spec_bf if target == 1 else spec_dad
            emit(sms(start_step), zoom_tween(value, 0.7, start_step, "quad", "Out"))

    if H_STAGE_12AM in hashes:
        emit(0, ["Afternight Fade Underlay", 10, 0])
        if midnight and H_SONG_12AM in hashes:
            emit(0, ["Codename Camera Bop", [MIDNIGHT_BEATS_PER_ZOOM, 1], ""])
        if midnight and rendered_zoom is not None:
            rendered_zoom.append({"time": 0, "op": "intro", "sourceSha256": H_STAGE_12AM,
                                  "start": _r(0.15 / stage_zoom), "target": _r((stage_zoom + 0.1) / stage_zoom),
                                  "returnToDefault": True, "secondsPerLeg": 10, "ease": "cubeInOut"})
        else:
            emit(0, ["Set Camera Zoom", _r(0.15 / stage_zoom), 0],
                 zoom_tween(stage_zoom + 0.1, 10, 0, "cube", "InOut"))
            if end_ms > 10000:
                emit(10000, zoom_tween(stage_zoom, 10, step_at(10000), "cube", "InOut"))

    if H_CHROMABG in hashes:
        at_step(1, ["Afternight Fade Underlay", 12, 0], zoom_tween(0.55, 15, 1))
        at_step(736, ["Afternight Fade Underlay", 0.01, 1], ["Afternight HUD Fade", False, 0])

    if H_SONG_FAITH in hashes or H_SONG_HOPE in hashes:
        set_zoom(0, 1.2)
        at_step(1, ["Afternight Fade Underlay", 10, 0], zoom_tween(0.4, 10, 1))
        at_step(1532, ["Afternight Fade Underlay", 0.01, 1])

    if H_SONG_DOGSHI in hashes:
        at_step(1, ["Afternight Fade Underlay", 12.5, 0], zoom_tween(1.1, 11, 1))
        at_step(784, ["Afternight Fade Underlay", 0.01, 1])
        at_step(800, ["Afternight Fade Underlay", 0.01, 0])
        at_step(1024, zoom_tween(5.0, 3, 1024), ["Afternight Fade Underlay", 1, 1])

    if H_NOVABG in hashes:
        set_zoom(0, stage_zoom + 1)
        emit(1000, ["Afternight Fade Underlay", 3, 0])
        emit(2000, zoom_tween(stage_zoom + 0.1, 19, step_at(2000)))
        for step in (258, 290, 322, 386, 448, 514):
            at_step(step, ["Afternight Flash Underlay", 0.3, "#000000"])

    if H_YEAHPLAZA in hashes:
        control(0, "all")
        set_zoom(0, 1.0)
        at_step(1, zoom_tween(0.4, 20, 1, "quint", "InOut"))
        release = sms(132)
        if release is not None:
            control(release, "")
            emit(release, ["Set Camera Zoom", 1, 0])

    if H_SLITHER in hashes:
        at_step(1, ["Afternight Bars Underlay", _r(100 * 100 / 360), 2])
        at_step(66, ["Afternight Bars Underlay", 0, 1.5])

    if H_JOSEE in hashes and end_ms > 9300:
        emit(9300, ["Add Camera Zoom", _r(0.3 / stage_zoom), 0],
             ["Afternight Flash Underlay" if bl3h else "Afternight Flash", 0.5, "#FFFFFF"])

    if H_IDIOBG in hashes:
        emit(0, ["Afternight HUD Fade", False, 0])
        if end_ms > 9213:
            emit(9213, ["Afternight HUD Fade", True, 0.7],
                 ["Add Camera Zoom", _r(0.2 / stage_zoom), 0])

    if H_CGBG_HX in hashes:
        cue(0, VIDEOS["salesday.mp4"][1], "salesday.mp4", preRoll=True, postRoll=1000)
    if H_SPEEDZ_HX in hashes:
        cue(0, VIDEOS["hopeintro.mp4"][1], "hopeintro.mp4", preRoll=True, postRoll=1000)
    if H_CRYP_HX in hashes:
        cue(0, VIDEOS["crypwalkcutscene.mp4"][1], "crypwalkcutscene.mp4", muted=True)
    if H_IDIOBG in hashes:
        cue(0, 9213, "morado_cutscene.mp4", rate=0.9)
    if H_JOSEE in hashes:
        cue(0, VIDEOS["Yeahjoseecutscene1.mp4".lower()][1], "Yeahjoseecutscene1.mp4", muted=True)
    if H_FUEGOBG in hashes:
        cue(0, VIDEOS["YUHSTORYBOARD.mp4".lower()][1], "YUHSTORYBOARD.mp4", muted=True)
    if H_NOVABG in hashes:
        when = sms(450)
        if when is not None and 450 <= total_steps:
            cue(when, VIDEOS["testyeah_scene_1_2.mp4"][1], "testyeah_Scene_1_2.mp4", muted=True)
    if H_CHROMOKOPIA_SCRIPT in hashes:
        when = sms(128)
        if when is not None and 128 <= total_steps:
            cue(when, VIDEOS["chromokopia.mp4"][1], "chromokopia.mp4",
                muted=True, opacity=0.4, fadeIn=5000, composition="background")

    boom_changes = []
    if H_CAM_BOOM in hashes:
        for index, event in enumerate(events):
            if not isinstance(event, dict) or event.get("name") != "Cam Boom Speed":
                continue
            when = _num(event.get("time"))
            params = event.get("params") or []
            a, b = _str(params[0]) if params else "", _str(params[1]) if len(params) > 1 else ""
            x, y = _num(a), _num(b)
            if when is None:
                continue
            if (a, b) == ("", "") or y == 0 or x == 0:
                boom_changes.append((when, None))
                consumed.add(index)
            elif x and 0 < x <= 1024 and y and 0 < y <= 10:
                boom_changes.append((when, (x, y)))
                consumed.add(index)
        for pos, (start, settings) in enumerate(boom_changes):
            if not settings:
                continue
            stop = boom_changes[pos + 1][0] if pos + 1 < len(boom_changes) else end_ms
            divisor, intensity = settings
            beat = math.ceil(step_at(start) / 4 - 1e-4)
            for _ in range(8192):
                when = sms(beat * 4)
                if when is None or when >= stop or when > end_ms:
                    break
                ratio = beat / divisor
                if abs(ratio - round(ratio)) < 1e-6:
                    emit(when, ["Add Camera Zoom", _r(0.015 * intensity), _r(0.03 * intensity)])
                beat += 1

    hud_zoom = 1.0  # camHUD.zoom track for fuegobg testZoom
    active_test = None
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        when = _num(event.get("time"))
        name = _str(event.get("name"))
        params = event.get("params") or []
        a = _str(params[0]) if params else ""
        b = _str(params[1]) if len(params) > 1 else ""
        if when is None:
            continue

        if name == "Cam Boom Speed":
            continue  # handled above (valid settings consumed there)

        elif event.get("name") == "HUD bye bye" and H_HUD_BYE in hashes:
            alpha, duration = _num(a), _num(b)
            if alpha is not None and 0 <= alpha <= 1 and duration is not None and 0 <= duration * 1000 < math.inf:
                if split_hud:
                    # Game Alpha writes absolute receptor alpha and loses native dimming on restore.
                    emit(when, ["PFN HUD Alpha", _r(alpha), _r(duration), "quadIn", H_HUD_BYE])
                if alpha in (0, 1):
                    emit(when, ["Afternight HUD Fade", alpha == 1, _r(duration)])
                else:
                    target = "Afternight HUD Alpha" if split_hud else "Afternight Game Alpha"
                    emit(when, [target, _r(alpha), _r(duration)])
                consumed.add(index)

        elif event.get("name") == "CamZoom Change" and H_CAMZOOM_CHANGE in hashes:
            if spec_kind in ("set", "izzy") or len(params) < 2 or params[0] not in ("add", "sub"):
                continue
            amount = _num(b) if b.isascii() and "_" not in b else None
            if amount is None:
                continue
            new_zoom = current_zoom + (amount if params[0] == "add" else -amount)
            if new_zoom > 0.05 and math.isfinite(new_zoom / stage_zoom):
                set_zoom(when, new_zoom)
                current_zoom = new_zoom
                consumed.add(index)

        elif name == "Zoom Camera" and H_ZOOM_CAMERA in hashes and spec_kind not in ("set", "izzy"):
            value = _num(a)
            if value is not None and value > 0.05:
                set_zoom(when, value)
                current_zoom = value
                consumed.add(index)

        elif name == "Camera Flash" and H_CAMERA_FLASH in hashes:
            color = a.replace("#", "")
            duration = _num(b)
            if len(color) == 6 and all(c in "0123456789abcdefABCDEF" for c in color) \
                    and duration is not None and duration >= 0:
                emit(when, ["Afternight Flash", _r(duration), "#" + color.upper()])
                consumed.add(index)

        elif name == "Flash White" and H_FLASH_WHITE in hashes:
            emit(when, ["Afternight Flash", 1, "#FFFFFF"])
            consumed.add(index)

        elif name == "Dame Tu Cosita" and H_DAME in hashes:
            if b:
                emit(when, ["Play Animation", b, "dad" if a.lower() == "dad" else "bf"])
                consumed.add(index)

        elif name == "izzybgcamera" and spec_kind == "izzy":
            mult = _num(a)
            if mult is not None and 0 < mult <= 4:
                izzy_timeline.append((when, mult))
                value = izzy_value(when, step_at(when))
                set_zoom(when, value)
                current_zoom = value
                consumed.add(index)

        elif name == "playVideo" and H_PLAY_VIDEO in hashes:
            filename = a.replace("\\", "/").rsplit("/", 1)[-1]
            if filename and not filename.lower().endswith(".mp4"):
                filename += ".mp4"
            known = VIDEOS.get(filename.lower())
            if known:
                cue(when, known[1], known[0])
                consumed.add(index)

        elif name == "Play Animation" and H_CHROMABG in hashes \
                and a.lower() == "bluetooth" and b.lower() == "dad":
            emit(when, ["Play Animation", "bluetooth", "dad"], ["Play Animation", "talk", "gf"])
            consumed.add(index)

        elif (midnight and H_SONG_12AM in hashes and name == "Set Property"
              and a == "camZooming" and b in ("true", "false")):
            # Toggling camZooming does not undo the song's creation-time beatsPerZoom.
            emit(when, ["Codename Camera Bop", [MIDNIGHT_BEATS_PER_ZOOM, int(b == "true")], ""])
            consumed.add(index)

        elif name == "Set Property" and H_SONG_PAINT in hashes:
            value = _num(b)
            if a == "black_.alpha" and value is not None and 0 <= value <= 1:
                emit(when, ["Afternight Fade Underlay", 0, _r(value)])
                consumed.add(index)
            elif a == "defaultCamZoom" and value is not None and value > 0.05 \
                    and spec_kind not in ("set", "izzy"):
                set_zoom(when, value)
                current_zoom = value
                consumed.add(index)
            elif a in ("camGame.visible", "camHUD.visible") and b.lower() in ("true", "false"):
                visible = b.lower() == "true"
                if a == "camGame.visible":
                    emit(when, ["Afternight Fade Underlay", 0.01, 0 if visible else 1])
                else:
                    emit(when, ["Afternight HUD Fade", visible, 0])
                consumed.add(index)

        elif name == "":
            if a == "setQ" and H_SONG_PAINT in hashes:
                value = _num(b)
                if value is not None and value > 0.05:
                    set_zoom(when, value)
                    current_zoom = value
                    consumed.add(index)
            elif a == "combakc" and H_SONG_PAINT in hashes:
                emit(when, ["Afternight Fade Underlay", 0.75, 0])
                consumed.add(index)
            elif a == "fadeHUD" and H_FUEGOBG in hashes:
                emit(0, ["PFN Player Alpha", 0, 0, "sineOut", H_FUEGOBG])
                emit(when, ["PFN Player Alpha", 1, _r(beat_ms(when) * 2 / 1000), "sineOut", H_FUEGOBG])
                consumed.add(index)
            elif a == "zoomIn" and H_FUEGOBG in hashes:
                beat = beat_ms(when)
                control(when, "dad")
                control(when + beat, "")
                emit(when, ["Codename Camera Zoom",
                            [True, _r((stage_zoom + 0.2) / stage_zoom), "camGame", 4,
                              "circ", "InOut", "direct", False, _r(0.625 / stage_zoom)], ""])
                current_zoom = 0.625
                consumed.add(index)
            elif yuh and rendered_zoom is not None and a in ("testZoom", "killTest"):
                cue = {"time": _r(when, 3), "op": a, "sourceSha256": H_FUEGOBG}
                # A cancelled cubeOut keeps its original slope until the interruption.
                if active_test and cue["time"] < active_test["time"] + active_test["seconds"] * 1000:
                    active_test["cancelAt"] = cue["time"]
                active_test = None
                if a == "testZoom":
                    cue.update(target=_r(0.6525 / stage_zoom), hudDelta=_r(0.6525 / 50),
                               seconds=15 / song["bpm"], ease="cubeOut", suspendBop=True)
                    active_test = cue
                rendered_zoom.append(cue)
                consumed.add(index)
            elif a == "testZoom" and H_FUEGOBG in hashes:
                hud_zoom += 0.6525 / 50
                emit(when,
                     ["Codename Camera Zoom", [True, _r(0.6525 / stage_zoom), "camGame", 1, "cube", "Out", "direct", False], ""],
                     ["Codename Camera Zoom", [True, _r(hud_zoom), "camHUD", 1, "cube", "Out", "direct", False], ""])
                consumed.add(index)
            elif a == "killTest" and H_FUEGOBG in hashes:
                consumed.add(index)  # The native-only route has no rendered tween handle.
            elif a == "weener" and H_SONG_HOPE in hashes:
                emit(when, ["Afternight Fade Underlay", 0.01, 1], ["Afternight HUD Fade", False, 0])
                consumed.add(index)
            elif a == "jump" and H_JOSEE in hashes:
                step = step_at(when)
                control(when, "dad")
                control(when + 850, "")
                emit(when, zoom_tween(stage_zoom + 0.1, 0.5, step, "circ", "InOut"))
                emit(_r(when, 3) + 500, zoom_tween(stage_zoom, 0.2, step + 4, "circ", "InOut"))
                consumed.add(index)

    if H_CAMERA_LUA in hashes and H_CHROMABG in hashes and notes:
        absolute = max(note[1] for note in notes) >= 4
        last_angle = 0.0
        for when, lane, must_hit, gf_section, _end in sorted(notes):
            if gf_section:
                continue
            direction = lane - 4 if lane >= 4 else lane
            if absolute and ((lane >= 4) != must_hit):
                continue
            if direction == 0:
                angle = 0.5
            elif direction == 3:
                angle = -0.5
            elif direction in (1, 2):
                angle = 0.0
            else:
                continue
            if angle != last_angle:
                emit(when, ["Set Property", "camGame.angle", angle],
                     ["Set Property", "camHUD.angle", angle])
                last_angle = angle

    controls.sort(key=lambda item: item["time"])
    cues.sort(key=lambda item: item["time"])
    return consumed, [(when, group) for when, group in sorted(extra.items()) if group], controls, cues
