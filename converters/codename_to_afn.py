"""Offline Codename/Psych -> Project: Afternight importer.

    python converters/codename_to_afn.py convert PACK --output build/ImportedMod --id fnfmodtest

The pfn-mod/1 manifest uses paths relative to the output directory. Audio is
copied byte for byte. Supplied scripts are read as data only. Selected packs
include stage layers and cutscene cues. A chart has no engine format markers.
Camera turns and supported effects use the native song clock. Only remaining
local events use pfnEvents. The report retains the full source event list.

Public APIs: convert_chart(data, metadata, ...) -> (chart, report), and
convert_pack(source, output, mod_id, ...) -> manifest. Both raise
ImportValidationError for invalid or unsupported input. Stage-enabled releases
use Pillow for their visual assets.
"""

from __future__ import annotations

import argparse
import bisect
import configparser
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import sys
import tempfile
import unicodedata
import zlib
from collections import Counter, defaultdict
from typing import Any, NamedTuple

if __name__ == "__main__" and not __package__:
    import cutscene_convert, gimmick_notes, psych_shortpacks, recording_gaps, stahen_effects, yen_effects, yerman_effects, stage_scenes
else:
    from converters import cutscene_convert, gimmick_notes, psych_shortpacks, recording_gaps, stahen_effects, yen_effects, yerman_effects, stage_scenes


SCHEMA = "pfn-mod/1"
CONVERTER = "codename_to_afn.py"
CONVERTER_VERSION = "1.9.0"
OWNERSHIP_FILE = ".pfn-codename-import.json"
SCRIPT_EXTENSIONS = {".hx", ".hxs", ".hscript", ".lua", ".stahen"}
# Recognize only the exact camera behaviours reviewed in these packs. A file
# named cam.lua or camera.hx in an unrelated pack must not change its camera.
GUMBALLS_CAMERA_SHA256 = "c064bd6326746c7777a66e1b3dc2c31358f82413933da3e3b39f25a34b0c2378"
FRENEMY_CENTER_SHA256 = "76d178eac3e9482b379d40b58ec51609f1bc6696b0c0ae2f484106e350bdeb27"
PIBBY_EVENTS_SHA256 = stage_scenes.PIBBY_EVENTS
PIBBY_INTRO_SHA256 = "181051ed487492456fa7ef08816c04ad73815f6e62c579bc5abd4624c9f58d24"
GAMEOVERSE_EFFECTS_SHA256 = "354e862275ceb765216e2b6667ee919eb862b97b7f8d931d641214622c823d56"
GAME_GUARDIANS_NORMAL_SHA256 = "48a12b9be8c57aaa2b9f16eb2405afe783100825d7764775bbbbd54b2a4328d4"
STAGE_FLASH_HANDLERS = {
    "c3d340502f17568723b16e14ba217372c9d943eae64d0cc45f96631e25f7c7c0",  # Game Guardians
    "e71d9e0573c77ac1104c298cf321739806b9c6eba0b2960997c60470e328ec24",  # Yen
}
MIKU_STAGE_FLASH_SHA256 = "6a34bfb22f9a8b45b30cc967850a33e534e7d19b12a93d8523722605011262e6"
SHELIXIR_INTRO_SHA256 = "9b7b4c148108e6e4b42de36bf54a35c52bb671e75d87195d22fbf354488b64d6"
MIKU_RECORDING_SHA256 = "2644bb8a74d323de00af01c7d68c7847bbb5a592981c52f5f7cb7571a3a64593"
MESMERIZED_STAGE_SHA256 = "f3110daf84aabeace9ffdb6017b55cf3fb336dca544628bf2293b322fc2abb68"
MESMERIZED_DANCE_SHA256 = "22c4c226add334124b75b3a8ad3f4c3436ad603622c6e4d922b73b34e68d100c"
YEN_TRAIL_SHA256 = "8ed090027e624f8910ecf18a0cc4ce61e83bd47a8f0a6756d2b26833a4559b44"
STAGE_ZOOM_FIXES = {
    MESMERIZED_STAGE_SHA256: 0.9,
    "7dc440648ef945a538f1c1298664a740b2eb80389be3f5d8decab0b63c1aa689": 0.5,
    "9e0f42c9b383ad632e6b2510d63993968d2b470bf560018fc54a524ccbe84ddc": 0.5,
}
SINGLE_RECORDINGS = {
    "stalker-a-idol-miku-mix": MIKU_RECORDING_SHA256,
    "detras-del-palo": "060c012e910191916be5a27ab157ce19437e967b77a3ba03df7bcfeae2198490",
    "reflejo": "3fd1d177ffbc3c0cf9a6d7f4b14e2bd86e890c8fe3cc80bd5343a683d20efd8d",
    "deadair70l": "b0953ce7ad421c050c41ad9f43279a1218c6c205191e12936e6719b40e8541b4",
    "faith": "0cd0e8ee7c39cdf623eccba40c93678e141a1727c4e76f5fb40f77a5b714bcb3",
    "love-flower": "818baa769df6914677256901a832cf66f9b537f3e39294f0100d2df3cf1d24cc",
    "not-triple-times": "c9e140433294fb4bd468c5d68127a62614de769e22a01541548888be57a3936e",
    "sum-dubstep-with-beep": "fe8e97cbda949031397ba5bb65e7acf179626012a17c885f6f2368ea8a148858",
}
MIKU_SWITCH_SHA256 = "1005aa207288f19d6120071aa698ae3e094df95bc84127fa8fa8114060fed939"
CUSTOM_HANDLERS = {
    "Cam Boom Speed": "8b450fa6fdc8d6c0eba55507929328d1ecb2884063204a0285f37cc1d0ae4ec5",
    "Cam Zoom Tween": "21d52482fed318b2eb7a793120d3cfe21336c98bb40edb518afb17a1698384e3",
    "Custom Flash": "c01884e10a639a38c101935592b097980687d20bcc922cade756189913b02340",
    "IntroMusic": "2dce53c99b3272b7b99c815b3a8b22916fc2bb6c81f933083521877de47a818d",
    "Kaboom": "274e0a920de1add6ade242cb6d379055f880a5f14313d3d3511f1d68ed9e90e1",
    "TooSlowFlashinShit": stage_scenes.STATIC,
    "BlackScreen": "1f5c058403f3018eaaad08aa054b4bc3364194b1ae89698029ec48543a774348",
    "CamSwing": "e382bd4034235ad20b39cbd5c24fc80b3a93990e291d27837db68c78dce38a87",
    "CharSwing": "f4a5e2663ad063145e15d77db418e5b175c4fa46128a23a6b0d07b95b8ea4153",
    "PopUp": "721c9d28658a86e41990c6929d31fc81e3f723ff6b353800cbed9064687c00e4",
    "Screamers": "aa15a1c33a2de4c21861ee7d06a2e971afcc72af3b6c25817536b22aaf5ed7af",
    "Tinky": "5a3925b2f25e596b36805f3fd31b4293b3c3d88064d71c2a8818bb76f8209d0e",
    "TinkyScreamer": "7ab420449e5819577929add5c254a9b44880c219e330cd1b3572d9dbddee6896",
    "CamBoomSpeed": "cfdc6c6aa20dfa407fd2e8f516c89d5c332d28d38044a8b1bc0047bca848bac1",
    "Camera Switch": "fe715992fac2d4de56fd6206b2fbba28372eb09faa742ff64fe605dff8d4e7fe",
    "Cinematics (With HUD)": "4a8ee2b7a1354ec776685b2d20a140961cc077d4761864ecde3892791bce8dbb",
    "Hide_HealthBar": "3946a93b54c3447a30c340e8d5f6f83caa196379902e3c03455ee6bc84b99dd5",
    "HUD Bounce": "a296f03c063bf0dc141859fcb4af4eb927800f6bc688c8a8d84d614340ed67f7",
    "NewBounceHUD": "f2d0906983baa5302c60d4fd36d756c2bc2d7e3fd7521732cf24b79e212d36c6",
}
MOTION_EVENTS = {"Cam Boom Speed", "CamBoomSpeed", "Kaboom", "HUD Bounce", "NewBounceHUD",
                 "CamSwing", "CharSwing", "Screamers"}
MEDIA_HANDLERS = {
    "playVideo": "f0a359276bc6cd5b656c46570ca24c8852e88165b70f2264b8e65c4e87a1baec",
    "foto": "6272778568e20300bfbae1f9de59ceacc27fa1986a9d7d9ac7b397538513cabc",
    "Play Sound": "09f99abeb3c8e96d343898408a19f6f76a18dc1dc4481393e4fc5ba4adfc11e9",
}
PSYCH_EFFECTS = {
    "Add Camera Zoom": "Add Camera Zoom", "Set Cam Zoom": "Set Camera Zoom",
    "Set Camera Zoom": "Set Camera Zoom", "Set HUD Zoom": "Set HUD Zoom",
    "Change Scroll Speed": "Change Scroll Speed", "Screen Shake": "Screen Shake",
    "Camera Shake": "Camera Shake", "HUD Shake": "HUD Shake", "Hey!": "Hey!",
    "Play Animation": "Play Animation", "Philly Glow": "Blammed Lights", "Blammed Lights": "Blammed Lights",
    "Flash Camera": "Afternight Flash", "flash": "Afternight Flash",
    "Camera zoom with tween": "Codename Camera Zoom", "NEW Add Camera Zoom": "Add Camera Zoom",
    "Cam Speed": "Set Property", "Cinematics": "Afternight Bars Underlay",
    "ModchartBounce": "Set Property", "Set Property": "Afternight Fade Underlay",
}
PSYCH_CAMERA = {"Duet Cam", "Cam Both", "Camera Follow Pos", "camera_target", "camera tween"}
PSYCH_APPROXIMATIONS = {
    "Philly Glow": "Uses Blammed Lights for the stage lighting effect.",
    "Camera Follow Pos": "Forced stage coordinates hold the center camera until released.",
    "camera tween": "Absolute XY shots use center framing. Named targets retain their timing and easing.",
    "NEW Add Camera Zoom": "Game and HUD zoom pulses approximate the source shader.",
    "ModchartBounce": "The HUD bounces on each beat. Separate icon motion depends on the active HUD.",
    "Cinematics": "Underlay bars and a HUD fade keep the note lanes visible.",
    "Set Property": "Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.",
    "Camera Switch": "The stage fades to black. The Miku version also fades the HUD.",
    "BlackScreen": "The native underlay approximates the source layer below the health bar and uses native easing.",
    "Cinematics (With HUD)": "Underlay bars follow the source height and duration. The original bar color is omitted.",
    "Hide_HealthBar": "Hides the HUD as a group.",
    "IntroMusic": "Shows the credit text as a timed subtitle.",
    "TooSlowFlashinShit": "A half-opacity dark pulse follows each static toggle. The pack supplies no buzz sound.",
    "Cam Boom Speed": "Uses the beat pulses. The extra pulse conditional on live zoom is omitted.",
    "Kaboom": "Samples the alternating tilt and offsets on each beat and resets them on release.",
    "CamSwing": "Samples the stage's sine rotation at eight updates per second.",
    "CharSwing": "Tilts the stage in place of the separate characters and forest sprites.",
    "Screamers": "Dark pulses mark the beat changes between random images.",
    "TinkyScreamer": "A 50 ms underlay flash marks the image cue.",
    "Tinky": "A zoom pulse marks the growing sprite.",
    "PopUp": "A one-second underlay flash marks the fading sprite.",
    "HUD Bounce": "Samples the alternating back-out tilt. The HUD zoom follows the original beat strength.",
    "NewBounceHUD": "Samples the half-beat vertical tweens on both the note lanes and the HUD.",
    "ahha": "Source animation and retriggers use a centered overlay with the source stage zoom; stage-camera following is not reproduced.",
}
PSYCH_LOCAL = {
    "Frenemy Song Credit": "Per-song paper art with artist, charter and coder credits.",
    "Change Character": "Health icon only, subject to available character and icon assets.",
    "minecraftChat": "Local chat overlay.", "clearChat": "Clear the local chat overlay.",
    "Image Flash": "White flash approximation without the source sprite.",
    "Bluescreen": "Blue overlay.", "creditsMC": "Local now-playing text.",
    "Alt Idle Animation": "Source sprites select the requested idle; 3D avatars require a matching idle track.",
    "onBeat": "Restarts idle tracks on each beat while enabled; singing and action tracks keep playing.",
    "Toggle Trail": "Five tinted 3D afterimages sampled every 50 ms approximate the source sprite trail; additive blending is unavailable.",
}
CODENAME_EFFECTS = {
    "Camera Modulo Change": "Codename Camera Bop", "Add Camera Zoom": "Add Camera Zoom",
    "Play Animation": "Codename Play Animation", "Scroll Speed Change": "Codename Scroll Speed Change",
    "Camera Zoom": "Codename Camera Zoom",
}
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
}


class _PsychRelease(NamedTuple):
    folder: str
    song_id: str
    title: str
    song_title: str
    artist: str = "Unknown artist"
    cover: str | None = None
    shared_icons: tuple[str, ...] = ()
    chart: str | None = None


# Some releases bundle unrelated songs. Select the named mod and its chart directory.
ONESHOTS = (
    _PsychRelease("mods/Pibby Rescript", "blueballed", "Pibby Rescripted", "Blueballed", "Juno",
                  "images/freeplay/albumRoll/volumeCBF.png", ("bf", "face")),
    _PsychRelease("bin/mods/GameOverse", "game-guardians", "FNF x Gameoverse", "Game Guardians", "JabaNSL"),
    _PsychRelease(".", "stalker-a-idol-miku-mix", "Miku x Slenderfan", "Stalker-a-Idol (Miku Mix)", "Jaxxestapillado",
                  chart="data/Stalker-a-Idol-miku-mix/Stalker-a-Idol-miku-mix-hard.json"),
    _PsychRelease("Nocturnal Protocol (Fan Recreation)", "nocturnal-protocol", "Nocturnal Protocol (Fan Recreation)",
                  "Nocturnal Protocol", "Sanco The Fox", "pack.png", chart="data/nocturnal-protocol/nocturnal-protocol-hard.json"),
    _PsychRelease("Mesmerized", "mesmerized", "Mesmerized", "Mesmerized", chart="data/Mesmerized/mesmerized-mesmerized.json"),
)


class _Collection(NamedTuple):
    key: str
    title: str
    folder: str
    marker: str
    audio: str = "songs"


COLLECTIONS = (
    _Collection("aire", "Aire Muerto", "AIREMUERTOHOTFIX/mods/AIRE MUERTO", "weeks/airemuerto.json"),
    _Collection("otherfloor", "Otherfloor", "bin/mods/otropiso april fools", "weeks/weekteto.json"),
    _Collection("simpgirl", "Simpgirl Stahen Redmix", "SIMPGIRL STAHEN REDMIX V1/assets", "weeks/maquaisbetter.json"),
    _Collection("bweswees", "Vs bweswees", ".", "data/Scream/scream-hard.json"),
    _Collection("yen", "17 Yen", "assets/shared", "data/17-tax/17-tax-buck.json", "../songs"),
    _Collection("yerman", "Yeah Man", "mods", "weeks/weekman.json"),
)
KORA_SONGS = {"da pulse fox", "love flower", "not triple times", "sum dubstep with beep"}


class ImportValidationError(ValueError):
    """The source cannot be faithfully converted, or an output is not owned."""


def _fail(where: str, message: str) -> None:
    raise ImportValidationError(f"{where}: {message}")


def _number(value: Any, where: str, *, positive: bool = False, minimum: int | None = None) -> Any:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(where, "expected a finite number")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        _fail(where, "expected a finite number")
    if positive and value <= 0:
        _fail(where, "must be greater than zero")
    if minimum is not None and value < minimum:
        _fail(where, f"must be at least {minimum}")
    return value


def _integer(value: Any, where: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        _fail(where, f"expected an integer in {minimum}..{maximum}")
    return value


def _text(value: Any, where: str, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        _fail(where, "expected a nonempty string" if not empty else "expected a string")
    return value


def _object(value: Any, where: str) -> dict:
    if not isinstance(value, dict):
        _fail(where, "expected a JSON object")
    return value


def _array(value: Any, where: str) -> list:
    if not isinstance(value, list):
        _fail(where, "expected a JSON array")
    return value


def _validate_tree(value: Any, where: str) -> None:
    """Check even ignored fields/unknown event params for non-JSON/nonfinite values."""
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeError:
            _fail(where, "string contains invalid Unicode")
        return
    if isinstance(value, (int, float)):
        _number(value, where)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _validate_tree(child, f"{where}[{index}]")
    elif isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                _fail(where, "object keys must be strings")
            _validate_tree(key, where)
            _validate_tree(child, f"{where}.{key}")
    else:
        _fail(where, "expected JSON data")


def _unique_keys(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("JSON", f"duplicate object key {key!r}")
        result[key] = value
    return result


def _json_bytes(value: Any, *, compact: bool = False) -> bytes:
    layout = {"separators": (",", ":")} if compact else {"indent": 2}
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, **layout) + "\n").encode("utf-8")


def _read_json(path: Path) -> dict | list:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
        _validate_tree(data, str(path))
        return data
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ImportValidationError(f"{path}: invalid JSON: {exc}") from exc


def slugify(value: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    if not slug or slug in WINDOWS_RESERVED:
        _fail(value, "cannot form a portable song/difficulty id")
    return slug


def _bpm_parameter(params: list, where: str) -> int | float:
    if not params:
        _fail(where, "BPM Change requires params[0]")
    bpm = params[0]
    if isinstance(bpm, str):
        try:
            bpm = float(bpm)
        except ValueError:
            _fail(where, "BPM Change params[0] must be a positive finite number")
    return _number(bpm, f"{where}.params[0]", positive=True)


def _event_report(events: list[dict], deliveries: dict[str, Counter], *, psych: bool,
                  stage_calls: bool = False) -> list[dict]:
    groups: dict[str, list] = defaultdict(list)
    for event in events:
        groups[event["name"]].append(event)
    report = []
    for name, items in sorted(groups.items()):
        row: dict[str, Any] = {"name": name, "count": len(items), "preserved": True}
        routes = deliveries[name]
        row["deliveries"] = dict(routes)
        if name == "HScript Call" and not psych:
            callbacks = defaultdict(list)
            for item in items:
                call = str(item["params"][0]) if item["params"] else "<missing>"
                callbacks[call].append(item)
            calls = []
            supported_total = 0
            for call, callback_items in sorted(callbacks.items()):
                supported = sum(_supported_script_call(item["params"]) for item in callback_items)
                supported_total += supported
                calls.append({"name": call, "count": len(callback_items), "noopCount": 0 if stage_calls else supported,
                              "portedCount": supported if stage_calls else 0,
                              "unsupportedCount": len(callback_items) - supported,
                              "status": ("partial-port" if stage_calls else "counted-noop") if supported else "unsupported"})
            row.update(status=("partial-port" if stage_calls else "counted-noop") if supported_total == len(items) else
                       "partial-port" if supported_total else "unsupported",
                       delivery="pfnEvents", portTarget="local-runtime",
                        reason=("Reviewed crowd beat modes, burst art, gun sound and 3D opponent return; original tank-character animations require a matching rig."
                                if stage_calls else "The loader counts known callbacks without executing their stage scripts."),
                       calls=calls)
        elif "song.camEvents" in routes or "song.events" in routes or "bpmChanges" in routes:
            status = "partial-port" if routes["unsupported"] or routes["pfnEvents"] or name in PSYCH_APPROXIMATIONS else "native"
            row.update(status=status, delivery=" + ".join(key for key in routes if key != "unsupported"))
            if name == "Play Animation":
                row["reason"] = "Playback requires a compatible animation on the selected character."
            elif name in PSYCH_APPROXIMATIONS:
                row["reason"] = PSYCH_APPROXIMATIONS[name]
        elif psych and name == "Play Animation" and routes["pfnEvents"]:
            row.update(status="partial-port" if routes["unsupported"] else "supported-port",
                       delivery="pfnEvents", portTarget="local-runtime",
                       reason="Routes to the imported sprite animation on the local song clock.")
        elif psych and name in PSYCH_LOCAL and routes["pfnEvents"]:
            row.update(status="partial-port" if name in {"Change Character", "Image Flash", "Alt Idle Animation", "onBeat", "Toggle Trail"} else "supported-port",
                       delivery="pfnEvents", portTarget="local-runtime", reason=PSYCH_LOCAL[name])
        elif routes["ignored"] and name.strip():
            row.update(status="ignored", delivery="report", reason="The supplied handler compares the event name case-sensitively and ignores this spelling.")
        elif not name.strip():
            row.update(status="ignored", delivery="report", reason="Blank source event.")
        else:
            row.update(status="unsupported", delivery="report" if routes["unsupported"] else "pfnEvents",
                       reason="No supported translation for this event or its parameters.")
        report.append(row)
    return report


def _supported_script_call(params: list) -> bool:
    return len(params) == 2 and isinstance(params[0], str) and isinstance(params[1], str) and (
        (params[0] == "beatSwitch" and params[1] in {"0", "1", "2", "3", "4"})
        or (params[0] == "tankShoot" and params[1] == "")
    )


def _psych_beat_property(params: list, state: dict) -> list | None:
    prop, value = (params + ["", ""])[:2]
    updated = dict(state)
    if prop == "camZooming":
        if type(value) is not bool and value not in ("true", "false"):
            return None
        updated["enabled"] = value is True or value == "true"
    elif prop == "beatsPerZoom":
        beats = _numeric_arg(value)
        if beats is None or beats < 1 or beats % 1 or not math.isfinite(beats * 4):
            return None
        updated["beats"] = beats
    elif prop == "camZoomingMult":
        multiplier = _numeric_arg(value)
        if multiplier is None or not 0 <= multiplier <= 10:
            return None
        updated["multiplier"] = multiplier
    else:
        return None
    state.update(updated)
    return ["Codename Camera Bop", [state["beats"],
            state["multiplier"] if state["enabled"] else 0], ""]


def _merge_events(embedded: list[dict], external: list[dict]) -> tuple[list[dict], list[dict]]:
    """Match copies across files one for one. Keep intentional stacks within either file."""
    def key(event: dict) -> tuple:
        return event["time"], event["name"], json.dumps(event["params"], sort_keys=True, allow_nan=False)

    available = Counter(map(key, embedded))
    events = list(embedded)
    copies = []
    for event in external:
        identity = key(event)
        if available[identity]:
            available[identity] -= 1
            copies.append(event)
        else:
            events.append(event)
    events.sort(key=lambda event: event["time"])
    return events, copies


def _numeric_arg(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _camera_turns(cues: dict, dropped: list | None = None) -> list[dict]:
    # The native camera queue sorts only by time. Resolve simultaneous targets
    # here, then avoid restarting the pan on an unchanged subject and offset.
    turns = []
    for time, cue in sorted(cues.items()):
        if turns and (turns[-1]["Target"], turns[-1].get("Position")) == (cue["Target"], cue.get("Position")):
            if dropped is not None:
                dropped.append(time)
            continue
        turns.append({"StrumTime": time, **cue})
    return turns


def _line_target(value: Any, line_types: list[int]) -> int | None:
    index = _numeric_arg(value)
    if index is None or not index.is_integer() or not 0 <= index < len(line_types):
        return None
    return line_types[int(index)] if index < 2 else 2


def _codename_camera(params: list, line_types: list[int], bpm: float, linear_pan: bool) -> dict | None:
    target = _line_target(params[0], line_types) if params else None
    if target is None:
        return None
    cue = {"Target": target}
    if linear_pan:
        # Gumballs' camera.hx uses one second. The native duration is in steps.
        cue.update(Duration=bpm / 15, Easing="Linear", EasingDirection="InOut")
    elif len(params) > 1 and params[1] is False:
        cue["Easing"] = "Instant"
    elif len(params) > 3 and params[3] and str(params[3]).lower() != "classic":
        ease = str(params[3]).lower()
        styles = {"expo": "Exponential", "circ": "Circular"}
        direction = str(params[4] or "InOut").lower() if len(params) > 4 else "inout"
        steps = _numeric_arg(params[2]) if params[2] is not None else 4
        cue.update(Easing=styles.get(ease, ease.capitalize()), Duration=steps if steps and steps > 0 else 4,
                   EasingDirection={"in": "In", "out": "Out"}.get(direction, "InOut"))
    if len(params) > 5:
        x = _numeric_arg(params[5]) or 0
        y = (_numeric_arg(params[6]) or 0) if len(params) > 6 else 0
        if x or y:
            cue["Position"] = {"X": x, "Y": y}
    return cue


class _PsychSection(NamedTuple):
    time: float
    step: float
    bpm: float
    target: int


def _section_at(sections: list[_PsychSection], time: float) -> _PsychSection:
    index = bisect.bisect_right(sections, round(time, 3), key=lambda s: s.time)
    return sections[max(0, index - 1)]


def _step_ms(sections: list[_PsychSection], step: float) -> float:
    index = bisect.bisect_right(sections, step, key=lambda s: s.step)
    section = sections[max(0, index - 1)]
    return round(section.time + (step - section.step) * 15000 / section.bpm, 3)


def _psych_ease(value: str) -> tuple[str, str] | None:
    if not value or value.lower() == "linear":
        return "linear", ""
    match = re.fullmatch(r"(expo|sine|quad|cubic|quart|quint|circ|back|bounce|elastic)(InOut|In|Out)", value)
    return match.groups() if match else None


def _psych_pan(params: list, bpm: float) -> dict | None:
    target, motion = (params + ["", ""])[:2]
    target = str(target).strip().lower()
    subject = {"dad": 0, "bf": 1, "gf": 2, "all": 2}.get(target)
    if subject is None:
        xy = target.split(",")
        if len(xy) != 2 or any(_numeric_arg(v) is None for v in xy):
            return None
        subject = 2
    # The third parameter controls the 2D follow speed, independent of the tween.
    args = [v.strip() for v in str(motion).split(",")]
    ease = _psych_ease(args[0])
    seconds = _numeric_arg(args[1]) if len(args) > 1 else None
    if not ease or seconds is None or seconds < 0:
        return None
    if seconds == 0:
        return {"Target": subject, "Easing": "Instant"}
    style, direction = ease
    return {"Target": subject, "Duration": seconds * bpm / 15,
            "Easing": {"expo": "Exponential", "circ": "Circular"}.get(style, style.capitalize()),
            "EasingDirection": direction or "InOut"}


def _psych_camera(sections: list[_PsychSection], controls: list[dict], fixed_center: bool,
                  stage_zoom: float, effects: dict, *, pan_report: dict | None = None) -> list[dict]:
    """Track section ownership through temporary overrides, including silent sections."""
    if fixed_center:
        if pan_report is not None:
            pan_report.setdefault("superseded", []).extend(controls)
        return [{"StrumTime": 0, "Target": 2}]
    boundaries = {s.time: (i, s.target) for i, s in enumerate(sections)}
    commands = defaultdict(list)
    for event in controls:
        commands[round(event["time"], 3)].append(event)
    cues = {}
    held = None
    reset_at = None
    zoom_override = False
    offsets = {target: {"X": 0, "Y": 0} for target in (0, 1, 2)}
    held_position = None
    for time in sorted(boundaries.keys() | commands.keys()):
        zoom = None
        pan = None
        pan_source = None
        speed = None
        if time in boundaries:
            index, target = boundaries[time]
            if reset_at is not None and index >= reset_at:
                held, reset_at = None, None
                if zoom_override:
                    zoom, zoom_override = 1, False
        def discard_pan():
            nonlocal pan, pan_source
            if pan_source is not None:
                if pan_report is not None:
                    pan_report.setdefault("superseded", []).append(pan_source)
                pan, pan_source = None, None

        for event in commands[time]:
            name = event["name"]
            first, second = (event["params"] + ["", ""])[:2]
            if name == "camera_offset":
                offsets[first][second] = event["params"][2]
                continue
            if name != "camera_target":
                held_position = None
            reset_at = None
            amount = None
            if name == "Duet Cam":
                discard_pan()
                held = 2 if held is None or second not in ("", None) else None
                amount = _numeric_arg(first) if held is not None else None
            elif name == "Cam Both":
                discard_pan()
                held = 2
                reset_at = index + max(1, math.ceil(_numeric_arg(first) or 1))
                amount = _numeric_arg(second)
            elif name == "camera_target":
                # The source releases its override on *any* other token (x, u, ...).
                held = {"dad": 0, "bf": 1, "gf": 2, "all": 2}.get(str(first).strip().lower())
                held_position = None
                if held is not None and "position" in event:
                    held_position = {axis: offsets[held][axis] + event["position"].get(axis, 0)
                                     for axis in ("X", "Y")}
                if "pan" in event:
                    discard_pan()
                    pan = dict(event["pan"])
                    pan_source = event
                    speed = 1
                elif second == "snap":
                    discard_pan()
                    pan = {"Target": target if held is None else held, "Easing": "Instant"}
                    pan_source = event
                else:
                    # A speed-only target confirms its subject. Keep a same-time
                    # tween to that subject; a conflicting or released target
                    # must not inherit the tween's pan.
                    if pan is not None and held != pan["Target"]:
                        discard_pan()
                    speed = _numeric_arg(second)
            elif name == "camera tween":
                discard_pan()
                pan = event["pan"]
                pan_source = event
                held = pan["Target"]
                speed = 1  # Afternight multiplies the tween's elapsed time by cameraSpeed.
            else:  # Psych's absolute 2D coordinates have no stage-independent 3D equivalent.
                discard_pan()
                held = 2 if _numeric_arg(first) is not None or _numeric_arg(second) is not None else None
            if amount is not None and amount > 0:
                zoom, zoom_override = amount / stage_zoom, True
            elif zoom_override:
                zoom, zoom_override = 1, False
        if zoom is not None:
            effects[time].append(["Set Camera Zoom", zoom, 0])
        if speed is not None and speed > 0:
            effects[time].append(["Set Property", "camGame.cameraSpeed", speed])
        cue = dict(pan) if pan else {"Target": target if held is None else held}
        position = held_position if held is not None and held_position is not None else offsets[cue["Target"]]
        if any(position.values()):
            cue["Position"] = dict(position)
        cues[time] = cue
        if pan_report is not None and pan_source is not None:
            pan_report.setdefault("owners", {})[time] = pan_source
    dropped: list = []
    turns = _camera_turns(cues, dropped)
    if pan_report is not None:
        owners = pan_report.get("owners", {})
        pan_report["dropped"] = [owners[time] for time in dropped if time in owners]
        pan_report.setdefault("superseded", [])
    return turns


def _psych_effect(name: str, params: list, stage_zoom: float, bpm: float) -> list | None:
    # Psych handlers receive two scalar values, even when one is empty.
    a, b = (params + ["", ""])[:2]
    a, b = ("" if v is None else str(v).strip() for v in (a, b))
    if name == "Play Animation":
        if not a:
            return None
        b = {"1": "bf", "boyfriend": "bf", "bf": "bf", "2": "gf", "girlfriend": "gf",
             "gf": "gf"}.get(b.casefold(), "dad")
    elif name in {"Set Cam Zoom", "Set Camera Zoom", "Set HUD Zoom"}:
        zoom = _numeric_arg(a)
        if zoom is None or zoom <= 0:
            return None
        # The mod stores its 2D stage's absolute zoom. The default solo view is 1.
        a = zoom / stage_zoom if name == "Set Cam Zoom" else zoom
        b = max(0, _numeric_arg(b) or 0)
    elif name == "Camera zoom with tween":
        # The reviewed handler consumes the first two comma-separated numbers.
        args = b.split(",")
        duration = _numeric_arg(args[0])
        zoom = _numeric_arg(args[1]) if len(args) > 1 else None
        ease = _psych_ease(a)
        if not ease or duration is None or duration < 0 or zoom is None or zoom <= 0:
            return None
        a = [duration > 0, zoom / stage_zoom, "camGame", duration * bpm / 15, *ease, "direct", False]
        b = ""
    elif name == "NEW Add Camera Zoom":
        amount = _numeric_arg(a)
        if amount is None:
            return None
        a = b = amount
    elif name == "Cam Speed":
        speed = _numeric_arg(a)
        if speed is None or speed <= 0:
            return None
        a, b = "camGame.cameraSpeed", speed
    elif name == "Set Property":
        # Never forward a mod-supplied property path to the player.
        if a != "camGame.alpha" or b not in ("0", "1"):
            return None
        a, b = 0, 1 - int(b)
    elif name == "Cinematics":
        if a != "1" and b != "2":
            return None
        # 120 pixels at each edge of a 720-pixel stage, expressed as total percent.
        a, b = 0 if b == "2" else 100 / 3, 0.5
    elif name in {"Flash Camera", "flash"}:
        a, b = max(0, _numeric_arg(a) or 0.5), "#FFFFFF"
    elif name == "Philly Glow":
        b = ""
    return [PSYCH_EFFECTS[name], a, b]


def _custom_effect(name: str, a: str, b: str, stage_zoom: float, bpm: float, scripts: set[str]) -> list[list]:
    x, y = _numeric_arg(a), _numeric_arg(b)
    if name == "Cam Zoom Tween" and x and x > 0 and y is not None and y >= 0:
        return [["Codename Camera Zoom", [y > 0, x / stage_zoom, "camGame", y * bpm / 15, "quad", "InOut", "direct", False], ""]]
    if name == "Custom Flash" and b == "1" and x and x > 0:
        return [["Afternight Flash", x, "#FFFFFF"]]
    if name == "IntroMusic":
        return [["Afternight Subtitles", a, ""]]
    if name == "TooSlowFlashinShit" and a in ("", "destroy"):
        return [["Afternight Fade Underlay", 0, 0 if a == "destroy" else 0.5]]
    if name == "Camera Switch" and b in ("on", "off") and x is not None and x >= 0:
        group = [["Afternight Fade Underlay", x, int(b == "off")]]
        if MIKU_SWITCH_SHA256 in scripts:
            group.append(["Afternight Game Fade", b == "on", x])
        return group
    if name == "Cinematics (With HUD)" and x is not None and x >= 0 and y is not None and 0 <= y <= 360:
        return [["Afternight Bars Underlay", y * 100 / 360, x]]
    if name == "Hide_HealthBar" and a in ("", "Normal"):
        return [["Afternight HUD Fade", a == "Normal", 0]]
    if name == "BlackScreen" and a in ("on", "off", "") and y is not None and y >= 0:
        return [["Afternight Fade Underlay", y, int(a == "on")]]
    if name == "TinkyScreamer" and a == "on":
        return [["Afternight Flash Underlay", 0.05, "#000000"]]
    if name == "Tinky" and a == "on":
        return [["Add Camera Zoom", 0.15, 0]]
    if name == "PopUp" and a in ("tinky", "dipsy", "lala", "po"):
        return [["Afternight Flash Underlay", 1, "#000000"]]
    return []


def _codename_effect(name: str, params: list, line_types: list[int]) -> list | None:
    # Codename handlers take their entire parameter array as Value1.
    args = list(params)
    if name == "Play Animation":
        target = _line_target(args[0], line_types) if args else None
        if target is None or len(args) < 2 or not isinstance(args[1], str) or not args[1]:
            return None
        args[0] = target
    elif name == "Camera Modulo Change":
        interval = _numeric_arg(args[0]) if args else None
        if interval is None or interval <= 0:
            return None
        unit = str(args[2]).upper() if len(args) > 2 else "BEAT"
        args[0] = interval * {"STEP": 0.25, "MEASURE": 4, "BAR": 4}.get(unit, 1)
    elif name == "Add Camera Zoom":
        amount = _numeric_arg(args[0]) if args else None
        if amount is None:
            return None
        return [name, 0, amount] if len(args) > 1 and args[1] == "camHUD" else [name, amount, 0]
    elif name in {"Scroll Speed Change", "Camera Zoom"}:
        if len(args) < 2 or _numeric_arg(args[1]) is None or float(args[1]) <= 0:
            return None
        args[1] = float(args[1])
        if name == "Scroll Speed Change":
            if args[0] is False:
                args[2:3] = [0]
        else:
            defaults = [False, 1, "camGame", 0, "linear", "InOut", "direct", False]
            args += defaults[len(args):]
            args[3] = max(0, _numeric_arg(args[3]) or 0)
            if not args[3] or args[4] == "CLASSIC":
                args[0] = False
    return [CODENAME_EFFECTS[name], args, ""]


def _beats_between(sections: list[_PsychSection], start: float, stop: float) -> range:
    section = _section_at(sections, start)
    step = section.step + (start - section.time) * section.bpm / 15000
    end = _section_at(sections, stop)
    end_step = end.step + (stop - end.time) * end.bpm / 15000
    if not math.isfinite(end_step) or end_step - step > 4096:
        _fail("motion", "expected an interval of at most 1024 beats")
    return range(math.ceil(step / 4 - 0.00001), math.ceil(end_step / 4 - 0.00001))


def _hud_offset(group: list, axis: str, value: float) -> None:
    # The note lanes follow camGame's position, but rotate with camHUD.
    for camera in ("camHUD", "camGame"):
        group.append(["Set Property", f"{camera}.{axis}", round(value, 3)])


def _hud_bounce(sections: list[_PsychSection], start: float, stop: float, effects: dict) -> None:
    """Sample Gameoverse's 15 px bounce and alternating half-degree tilt."""
    beats = _beats_between(sections, start, stop)
    angle = 0.0
    for beat in beats:
        target_angle = -0.5 if (beat - beats.start) % 2 == 0 else 0.5
        for sample in range(1, 8):
            time = _step_ms(sections, beat * 4 + sample / 2)
            if time >= round(stop, 3):
                break
            t = max(0, sample - 2) / 6
            y = 1 - math.cos(sample * math.pi / 4) if sample < 2 else 1 - math.sin(t * math.pi / 2)
            _hud_offset(effects[time], "y", 15 * y)
            if t > 0:
                effects[time].append(["Set Property", "camHUD.angle", round(angle + (target_angle - angle) * t, 3)])
        angle = target_angle
        boundary = _step_ms(sections, (beat + 1) * 4)
        if boundary < round(stop, 3):
            _hud_offset(effects[boundary], "y", 0)
            effects[boundary].append(["Set Property", "camHUD.angle", angle])
    _hud_offset(effects[stop], "y", 0)
    effects[stop].append(["Set Property", "camHUD.angle", 0])


def _motion_settings(name: str, a: str, b: str) -> tuple | None:
    """An empty tuple stops a motion. Invalid settings leave its current state alone."""
    x, y = _numeric_arg(a), _numeric_arg(b)
    if name in {"Cam Boom Speed", "CamBoomSpeed", "Kaboom"}:
        if (a, b) == ("", "") or y == 0 or x == 0:
            return ()
        if x and 0 < x <= 1024 and y and 0 < y <= 10:
            return x, y
    elif name == "HUD Bounce":
        if not a:
            return ()
        if b == "" or (y and 0 < y <= 10):
            return (y or 1,)
    elif name == "NewBounceHUD":
        if y == 2 or x == 1:
            return () if y == 2 else (1,)
    elif a in ("on", "off"):
        return (1,) if a == "on" else ()
    return None


def _motion_interval(name: str, settings: tuple, start: float, stop: float, sections: list[_PsychSection],
                     effects: dict, *, reset: bool, elapsed: float = 0) -> None:
    beats = _beats_between(sections, start, stop)
    if name == "CamSwing":
        if stop - start > 1024000:
            _fail(name, "swing interval exceeds 8192 samples")
        for i in range(math.ceil((stop - start) / 125)):
            phase = 1 + (elapsed + i * 125) * 0.0008
            effects[start + i * 125].append(["Set Property", "camGame.angle", round(math.sin(phase), 3)])
    else:
        for beat in beats:
            ms = _step_ms(sections, beat * 4)
            if round(start, 3) == ms:
                ms = start
            if name in {"Cam Boom Speed", "CamBoomSpeed"}:
                divisor, intensity = settings
                if beat % divisor == 0:
                    effects[ms].append(["Add Camera Zoom", 0.015 * intensity, 0.03 * intensity])
                continue
            if name == "Screamers":
                effects[ms].append(["Afternight Flash Underlay", 0.15, "#000000"])
                continue
            sign = 1 if beat % 2 == 0 else -1
            if name == "HUD Bounce":
                effects[ms].append(["Add Camera Zoom", 0, (0.03 if sign == 1 else 0.01) * settings[0]])
            samples = 4 if name == "Kaboom" else 6
            for sample in range(samples):
                phase = sample / samples
                time = _step_ms(sections, (beat + phase) * 4) if sample else ms
                if round(time, 3) >= round(stop, 3):
                    break
                group = effects[time]
                if name == "CharSwing":
                    direction = 1 if (beat - beats.start) % 2 == 0 else -1
                    angle = direction * (10 * phase ** 4 - 5)
                    group.append(["Set Property", "camGame.angle", round(angle, 3)])
                elif name == "HUD Bounce":
                    # The backOut tween lasts 0.8 seconds and restarts on every beat.
                    t = min(1, (time - ms) / 800) - 1
                    angle = -2 * sign * settings[0] * (2.70158 * t ** 3 + 1.70158 * t ** 2)
                    group.append(["Set Property", "camHUD.angle", round(angle, 3)])
                else:
                    # stepCrochet is in milliseconds. Each vertical tween takes two steps.
                    low = -10 if name == "NewBounceHUD" else -6 * settings[1]
                    high = 3 if name == "NewBounceHUD" else 0
                    previous = 0 if beat == beats.start else high
                    arc = math.sqrt(max(0, 1 - (1 - min(1, 2 * phase)) ** 2))
                    y = (previous + (low - previous) * arc if phase < 0.5 else
                         high + (low - high) * math.cos((phase - 0.5) * math.pi))
                    _hud_offset(group, "y", y)
                    if name == "Kaboom":
                        base, peak = settings
                        angle = sign * (peak + (base - peak) * arc)
                        _hud_offset(group, "angle", angle)
                        _hud_offset(group, "x", sign * base * (1 - 2 * phase) if beat != beats.start else -sign * base * phase)
    if reset:
        if name in {"CamSwing", "CharSwing"}:
            effects[stop].append(["Set Property", "camGame.angle", 0])
        elif name == "HUD Bounce":
            effects[stop].append(["Set Property", "camHUD.angle", 0])
        elif name == "NewBounceHUD":
            _hud_offset(effects[stop], "y", 0)
        elif name == "Kaboom":
            for axis in ("x", "y", "angle"):
                _hud_offset(effects[stop], axis, 0)


def _compile_events(events: list[dict], *, sections: list[_PsychSection] | None = None, stage_zoom: float = 1,
                    fixed_center: bool = False, line_types: list[int] | None = None,
                    bpm: float = 0, linear_pan: bool = False, scripted_effects: list | None = None,
                    scripts: set[str] | None = None, handled: set[int] | None = None,
                    camera_controls: list | None = None, position_origin: tuple[int, int] | None = None,
                    sprite_animations: bool = False, rendered_zoom: list | None = None) -> tuple[dict, list, list]:
    psych = sections is not None
    scripts = scripts or set()
    reviewed = {name for name, digest in CUSTOM_HANDLERS.items() if digest in scripts}
    if MIKU_SWITCH_SHA256 in scripts or "514f5c2a1ce807c39acd14df19c6fe0dc6ff75258706137eb9307744687adcad" in scripts:
        reviewed.add("Camera Switch")
    effects = defaultdict(list)
    deliveries = defaultdict(Counter)
    local_events = []
    controls = list(camera_controls or [])
    if PIBBY_INTRO_SHA256 in scripts:
        # Intro.lua releases the camera with its showNotes timer two seconds after playback starts.
        controls.extend([{"time": 0, "name": "camera_target", "params": ["all", ""]},
                         {"time": 2000, "name": "camera_target", "params": ["", ""]}])
    cues = {}
    camera_owners: dict = {}
    source_controls: set[int] = set()

    def own_camera_cue(cue_time, name, index):
        # A later cue at the same timestamp supersedes the earlier source
        # event (last wins); move its delivery from native to superseded.
        previous = camera_owners.get(cue_time)
        if previous is not None:
            deliveries[previous[1]]["song.camEvents"] -= 1
            deliveries[previous[1]]["superseded"] += 1
        camera_owners[cue_time] = (index, name)

    bounce_start = None
    motions = defaultdict(list)
    black_tweens = {}
    for time, effect in scripted_effects or []:
        if effect[0] in {"PFN Player Alpha", "PFN HUD Alpha"}:
            local_events.append({"time": time, "name": effect[0], "params": effect[1:]})
        else:
            effects[time].append(effect)
    beat_properties = {"enabled": True, "beats": 4, "multiplier": 1}
    zoom_inputs = Counter((cue["time"], cue["op"]) for cue in rendered_zoom or [] if cue["op"] != "intro")
    if not psych:
        cues[0] = {"Target": 2 if position_origin else line_types[0]}
        camera_owners[0] = None
    for index, event in enumerate(events):
        time, name, params = event["time"], event["name"], event["params"]
        routes = deliveries[name]
        if handled and index in handled:
            if name == "" and params and isinstance(params[0], str) and zoom_inputs[round(time, 3), params[0]]:
                zoom_inputs[round(time, 3), params[0]] -= 1
                routes["renderedZoom"] += 1
            elif name == "HUD bye bye" and yerman_effects.H_HUD_BYE in scripts:
                routes["pfnEvents"] += 1
            elif name == "" and params and params[0] == "fadeHUD" and any(
                    item["name"] == "PFN Player Alpha" and item["time"] == round(time, 3) for item in local_events):
                routes["pfnEvents"] += 1
            else:
                routes["song.camEvents" if any(c["time"] == time for c in controls) else "song.events"] += 1
        elif name == "PFN HUD Alpha" or (name == "HUD bye bye" and yerman_effects.H_HUD_BYE in scripts):
            # Only the reviewed adapter can emit a camera multiplier.
            routes["unsupported"] += 1
        elif not name.strip():
            routes["ignored"] += 1
        elif not psych and name == "BPM Change":
            bpm = _bpm_parameter(params, name)
            routes["bpmChanges"] += 1
        elif not psych and name == "Camera Position" and position_origin and len(params) >= 7:
            x, y = map(_numeric_arg, params[:2])
            if x is None or y is None or params[6] is not False:
                routes["unsupported"] += 1
                continue
            dx, dy = x - position_origin[0], y - position_origin[1]
            cue = _codename_camera([2, *params[2:6], dx, dy], [0, 1, 2], bpm, False)
            own_camera_cue(time, name, index)
            cues[time] = cue
            routes["song.camEvents"] += 1
        elif not psych and name == "Camera Flash" and len(params) == 4:
            reverse, color, steps, camera = params
            if type(color) != int or _numeric_arg(steps) is None or float(steps) < 0 or camera not in ("camGame", "camHUD"):
                routes["unsupported"] += 1
                continue
            seconds = float(steps) * 15 / bpm
            kind = "Afternight Flash" if camera == "camHUD" else "Afternight Flash Underlay"
            if reverse:
                kind += " Reverse"
            effects[time].append([kind, seconds, f"#{color & 0xFFFFFF:06X}"])
            routes["song.events"] += 1
        elif not psych and name == "Camera Movement":
            cue = _codename_camera(params, line_types, bpm, linear_pan)
            if cue is None:
                routes["unsupported"] += 1
            else:
                own_camera_cue(time, name, index)
                cues[time] = cue
                routes["song.camEvents"] += 1
        elif psych and name in PSYCH_CAMERA:
            if name == "camera tween":
                pan = _psych_pan(params, _section_at(sections, time).bpm)
                if pan is None:
                    routes["unsupported"] += 1
                    continue
                event = {**event, "pan": pan}
            controls.append(event)
            source_controls.add(id(event))
            routes["song.camEvents"] += 1
        elif psych and name == "ModchartBounce":
            mode = str(params[0]).strip().lower() if params else ""
            if mode == "on" and bounce_start is None:
                bounce_start = time
            elif mode == "off" and bounce_start is not None:
                _hud_bounce(sections, bounce_start, time, effects)
                routes["song.events"] += 2
                bounce_start = None
            else:
                routes["unsupported"] += 1
        elif psych and name == "CInematics (with HUD)" and "Cinematics (With HUD)" in reviewed:
            routes["ignored"] += 1
        elif psych and name in {"onBeat", "Toggle Trail"}:
            required_hash = MESMERIZED_DANCE_SHA256 if name == "onBeat" else YEN_TRAIL_SHA256
            a, b = (params + ["", ""])[:2]
            valid = a in ("true", "false", "") if name == "onBeat" else all(
                v == "" or _numeric_arg(v) is not None for v in (a, b))
            if required_hash in scripts and valid:
                local_events.append({**event, "name": "PFN Beat Idle" if name == "onBeat" else "PFN Character Trail"})
                routes["pfnEvents"] += 1
            else:
                routes["unsupported"] += 1
        elif psych and name == "Set Property" and params and params[0] == "camZoomingDecay":
            decay = _numeric_arg(params[1]) if len(params) > 1 else None
            if decay is None or not 0 <= decay <= 10:
                routes["unsupported"] += 1
            else:
                effects[time].extend([["Set Property", f"{camera}.zoomSpeed", decay]
                                      for camera in ("camGame", "camHUD")])
                routes["song.events"] += 1
        elif psych and name == "Set Property" and params and params[0] in {"camZooming", "beatsPerZoom", "camZoomingMult"}:
            effect = _psych_beat_property(params, beat_properties)
            if effect is None:
                routes["unsupported"] += 1
            else:
                effects[time].append(effect)
                routes["song.events"] += 1
        elif not psych and name == "HScript Call" and stage_scenes.FIREBRAND_STAGE in scripts and _supported_script_call(params):
            local_events.append({**event, "name": "PFN Stage Call"})
            routes["pfnEvents"] += 1
        elif psych and name in reviewed:
            a, b = ("" if v is None else str(v) for v in (params + ["", ""])[:2])
            if name in MOTION_EVENTS:
                settings = _motion_settings(name, a, b)
                if settings is None:
                    routes["unsupported"] += 1
                else:
                    motions[name].append((time, settings))
                continue
            group = _custom_effect(name, a, b, stage_zoom, _section_at(sections, time).bpm, scripts)
            if group:
                if name == "BlackScreen" and group[0][1] > 0:
                    # The source reuses one tween tag per direction. Instant sets have no tag.
                    key = (time, group[0][2])
                    if key in black_tweens:
                        black_tweens[key][1] = group[0][1]
                        routes["superseded"] += 1
                        continue
                    black_tweens[key] = group[0]
                effects[time].extend(group)
                if name == "IntroMusic":
                    effects[time + 3000].append(["Afternight Subtitles", "", ""])
                routes["song.events"] += 1
            else:
                routes["unsupported"] += 1
        elif psych and sprite_animations and name == "Play Animation":
            effect = _psych_effect(name, params, stage_zoom, _section_at(sections, time).bpm)
            if effect is None:
                routes["unsupported"] += 1
            else:
                local_events.append({**event, "params": effect[1:]})
                routes["pfnEvents"] += 1
        elif psych and name == "Flash Camera" and (STAGE_FLASH_HANDLERS & scripts or MIKU_STAGE_FLASH_SHA256 in scripts):
            seconds = _numeric_arg(params[0]) if params else None
            if seconds is None or seconds <= 0 or (MIKU_STAGE_FLASH_SHA256 in scripts and params[1:2] != ["1"]):
                routes["unsupported"] += 1
            else:
                effects[time].append(["Afternight Flash Underlay", seconds, "#FFFFFF"])
                routes["song.events"] += 1
        elif name in (PSYCH_EFFECTS if psych else CODENAME_EFFECTS):
            effect = (_psych_effect(name, params, stage_zoom, _section_at(sections, time).bpm) if psych else
                      _codename_effect(name, params, line_types))
            if effect is None:
                routes["unsupported"] += 1
            else:
                effects[time].append(effect)
                if psych and name == "Cinematics":
                    effects[time].append(["Afternight HUD Fade", effect[1] == 0, 0.25])
                routes["song.events"] += 1
        else:
            local_events.append(event)
            routes["pfnEvents"] += 1
    if bounce_start is not None:
        deliveries["ModchartBounce"]["unsupported"] += 1
    for name, changes in motions.items():
        elapsed = 0
        for i, (start, settings) in enumerate(changes):
            if settings:
                if i + 1 == len(changes):
                    deliveries[name]["unsupported"] += 1
                    continue
                stop, following = changes[i + 1]
                _motion_interval(name, settings, start, stop, sections, effects, reset=not following, elapsed=elapsed)
                elapsed += stop - start
            deliveries[name]["song.events"] += 1
    if psych:
        pan_report: dict = {"superseded": [], "owners": {}, "dropped": []}
        turns = _psych_camera(sections, controls, fixed_center, stage_zoom, effects, pan_report=pan_report)
        for control in pan_report["superseded"]:
            if id(control) in source_controls:
                deliveries[control["name"]]["song.camEvents"] -= 1
                deliveries[control["name"]]["superseded"] += 1
        for control in pan_report["dropped"]:
            if id(control) in source_controls:
                deliveries[control["name"]]["song.camEvents"] -= 1
                deliveries[control["name"]]["coalesced"] += 1
    elif position_origin:
        # A second tween to the same destination interrupts the first at its current position.
        turns = [{"StrumTime": time, **cue} for time, cue in sorted(cues.items())]
    else:
        dropped_times: list = []
        turns = _camera_turns(cues, dropped_times)
        for dropped_time in dropped_times:
            owner = camera_owners.get(dropped_time)
            if owner is not None:
                deliveries[owner[1]]["song.camEvents"] -= 1
                deliveries[owner[1]]["coalesced"] += 1
    for counter in deliveries.values():
        for key in [key for key, value in counter.items() if not value]:
            del counter[key]
    native = {"camEvents": turns, "events": [[time, group] for time, group in sorted(effects.items())]}
    report = _event_report(events, deliveries, psych=psych, stage_calls=stage_scenes.FIREBRAND_STAGE in scripts)
    if handled:
        adapted = {events[i]["name"] for i in handled}
        for row in report:
            if row["name"] in adapted:
                row.update(status="partial-port", reason="Uses a reviewed adaptation of the source handler.")
                if row["name"] == "HUD bye bye":
                    row.update(delivery="pfnEvents + song.events", portTarget="local-runtime",
                               reason="The chart pairs a quadIn multiplier for both note banks with native HUD widget actions.")
                elif "renderedZoom" in row["deliveries"]:
                    row.update(delivery=" + ".join(row["deliveries"]), portTarget="local-runtime",
                               reason="The song clock drives transient zoom and cancellation independently of camera defaults.")
    return native, local_events, report


def _duplicate_report(notes: list[list], events: list[dict]) -> dict:
    note_times: dict[Any, list] = defaultdict(list)
    note_lanes: dict[tuple, list] = defaultdict(list)
    event_times: dict[Any, list] = defaultdict(list)
    exact_events: dict[str, list] = defaultdict(list)
    for index, note in enumerate(notes):
        note_times[note[0]].append(note[1])
        note_lanes[(note[0], note[1])].append(index)
    for index, event in enumerate(events):
        event_times[event["time"]].append(event["name"])
        key = json.dumps(event, sort_keys=True, ensure_ascii=False, allow_nan=False)
        exact_events[key].append(index)
    return {
        "policy": "Source events preserved in report. Cross-file copies play once. Simultaneous chords and stacked notes are reported separately.",
        "noteTimestamps": [{"time": time, "count": len(lanes), "lanes": lanes}
                           for time, lanes in sorted(note_times.items()) if len(lanes) > 1],
        "noteLanes": [{"time": key[0], "lane": key[1], "count": len(indices), "indices": indices}
                      for key, indices in sorted(note_lanes.items()) if len(indices) > 1],
        "eventTimestamps": [{"time": time, "count": len(names), "names": names}
                            for time, names in sorted(event_times.items()) if len(names) > 1],
        "exactEvents": [{"event": json.loads(key), "count": len(indices), "indices": indices}
                        for key, indices in sorted(exact_events.items()) if len(indices) > 1],
    }


def _sections(notes: list[list], events: list[dict], bpm: Any, measure: Any,
              changes: list[dict]) -> tuple[list[dict], float]:
    # Derived sections use the last tempo at a shared timestamp. Every original
    # event and every BPM-map entry is still retained in the chart and report.
    tempos: dict[Any, Any] = {0: bpm}
    for change in changes:
        tempos[change["startTime"]] = change["bpm"]
    points = sorted(tempos.items())
    starts = [point[0] for point in points]
    end_ms = max([0] + [note[0] + note[2] for note in notes] + [event["time"] for event in events])
    _number(end_ms, "chart end time", minimum=0)
    result = []
    for index, (start, tempo) in enumerate(points):
        if index + 1 < len(points):
            duration = points[index + 1][0] - start
            beats = duration * (tempo / 60000)
        else:
            needed_beats = (end_ms - start) * (tempo / 60000)
            _number(needed_beats, "section duration", minimum=0)
            measures = needed_beats / measure
            _number(measures, "section measure count", minimum=0)
            beats = (math.floor(measures) + 1) * measure
            duration = beats * (60000 / tempo)
        _number(beats, "sectionBeats", positive=True)
        _number(duration, "section duration in milliseconds", positive=True)
        section = {"mustHitSection": False, "sectionBeats": beats, "sectionNotes": [],
                   "changeBPM": tempo != (bpm if index == 0 else points[index - 1][1]), "bpm": tempo}
        result.append(section)
    for note in notes:
        result[bisect.bisect_right(starts, note[0]) - 1]["sectionNotes"].append(note)
    duration_ms = points[-1][0] + duration
    _number(duration_ms, "total section duration in milliseconds", positive=True)
    return result, duration_ms


def convert_chart(data: dict, metadata: dict, *, song_id: str | None = None,
                  title: str | None = None, source: str = "<chart>",
                  extra_events: list | None = None, linear_pan: bool = False,
                  position_origin: tuple[int, int] | None = None,
                  script_hashes: set[str] | None = None,
                  opponent_icon: str | None = None) -> tuple[dict, dict]:
    """Convert one chart without I/O. metadata is the required sibling meta.json.

    Only the first two strumlines are playable (one type 0 and one type 1,
    either order). Additional lines must be empty. Normal type-0 notes map to
    native "" note types. Other note types fail explicitly rather than losing
    their gameplay semantics. Notes at equal times are ordered by lane; ties
    within a lane and events at equal times keep their original order.
    """
    _object(data, source)
    _object(metadata, f"{source} metadata")
    _validate_tree(data, source)
    _validate_tree(metadata, f"{source} metadata")
    if data.get("codenameChart") is not True:
        _fail(source, "expected codenameChart=true")
    if "bpm" not in metadata:
        _fail(f"{source} meta.json", "missing required bpm; the chart root is not a BPM fallback")
    source_bpm = _number(metadata["bpm"], f"{source} meta.json.bpm", positive=True)
    measure = _number(metadata.get("beatsPerMeasure", 4), f"{source} beatsPerMeasure", positive=True)
    if _integer(metadata.get("stepsPerBeat", 4), f"{source} stepsPerBeat", 1, 64) != 4:
        _fail(source, "only stepsPerBeat=4 is supported")
    speed = _number(data.get("scrollSpeed", 1), f"{source} scrollSpeed", positive=True)
    song_id = song_id or slugify(str(metadata.get("name", "song")))
    title = _text(title if title is not None else metadata.get("displayName", song_id), f"{source} title")
    lines = _array(data.get("strumLines"), f"{source} strumLines")
    if len(lines) < 2:
        _fail(source, "requires two playable 4-key strumlines")
    note_types = _array(data.get("noteTypes", []), f"{source} noteTypes")
    for index, name in enumerate(note_types):
        _text(name, f"{source} noteTypes[{index}]")
    notes = []
    summaries = []
    primary_types = []
    warnings = []
    for index, line in enumerate(lines):
        where = f"{source} strumLines[{index}]"
        _object(line, where)
        kind = _integer(line.get("type"), f"{where}.type", 0, 2)
        if _integer(line.get("keyCount", 4), f"{where}.keyCount", 1, 64) != 4:
            _fail(where, "only a two-side 4-key layout is supported")
        source_notes = _array(line.get("notes"), f"{where}.notes")
        characters = _array(line.get("characters", []), f"{where}.characters")
        for character in characters:
            _text(character, f"{where}.characters")
        suffix = _text(line.get("vocalsSuffix", ""), f"{where}.vocalsSuffix", empty=True)
        if index < 2:
            if kind not in (0, 1):
                _fail(where, "the first two strumlines must be opponent (0) and player (1)")
            primary_types.append(kind)
        elif source_notes:
            _fail(where, "extra nonempty strumlines are unsupported; no notes were discarded")
        summaries.append({"index": index, "type": kind, "keyCount": 4,
                          "role": ("opponent" if kind == 0 else "player") if index < 2 else "extra-empty",
                          "characters": characters, "vocalsSuffix": suffix, "noteCount": len(source_notes)})
        for note_index, note in enumerate(source_notes):
            location = f"{where}.notes[{note_index}]"
            _object(note, location)
            time = _number(note.get("time"), f"{location}.time", minimum=0)
            lane = _integer(note.get("id"), f"{location}.id (lane)", 0, 3)
            sustain = _number(note.get("sLen"), f"{location}.sLen", minimum=0)
            if _integer(note.get("type"), f"{location}.type", 0, 2**31 - 1) != 0:
                _fail(location, "custom note types require an explicit gameplay port; only type 0 is supported")
            _number(time + sustain, f"{location} sustain end", minimum=0)
            notes.append([time, lane + (4 if kind == 1 else 0), sustain, ""])
        if line.get("scrollSpeed") is not None:
            _number(line["scrollSpeed"], f"{where}.scrollSpeed", positive=True)
        if index < 2 and line.get("scrollSpeed") is not None and line["scrollSpeed"] != speed:
            warnings.append({"code": "per-strum-scroll-speed", "strumLine": index,
                             "message": "Native chart uses the chart-wide scrollSpeed; per-strum speed is not ported.",
                             "value": line["scrollSpeed"]})
    if sorted(primary_types) != [0, 1]:
        _fail(source, "requires exactly one opponent and one player in the first two strumlines")
    notes.sort(key=lambda note: (note[0], note[1]))
    raw = []
    source_events = _array(data.get("events", []), f"{source} events")
    embedded_count = len(source_events)
    if extra_events is not None:
        _array(extra_events, f"{source} external events")
        _validate_tree(extra_events, f"{source} external events")
        source_events = source_events + extra_events
    for index, event in enumerate(source_events):
        where = f"{source} events[{index}]"
        _object(event, where)
        raw.append({"time": _number(event.get("time"), f"{where}.time", minimum=0),
                    "name": _text(event.get("name"), f"{where}.name"),
                    "params": _array(event.get("params"), f"{where}.params")})
    events, copies = _merge_events(raw[:embedded_count], raw[embedded_count:])
    changes = [{"startTime": event["time"], "bpm": _bpm_parameter(event["params"], source)}
               for event in events if event["name"] == "BPM Change"]
    bpm = source_bpm
    for change in changes:
        if change["startTime"] == 0:
            bpm = change["bpm"]
    sections, duration = _sections(notes, events, bpm, measure, changes)
    native, local, event_report = _compile_events(events, bpm=bpm, linear_pan=linear_pan,
                                                   position_origin=position_origin,
                                                   scripts=script_hashes,
                                                  line_types=[line["type"] for line in lines])
    chart = {
        "song": {"song": song_id, "title": title, "bpm": bpm, "speed": speed,
                 "keyCount": 4, "playerKeyCount": 4, "players": 2,
                 "notes": sections, **native},
        "sliderVelocities": [{"startTime": 0, "multiplier": 1}],
        "pfnEvents": local,
    }
    if measure != 4:
        chart["song"]["timeSignature"] = f"{measure:g}/4"
    if changes:
        chart["bpmChanges"] = changes
    duplicates = _duplicate_report(notes, raw)
    duplicates["crossFileCopies"] = copies
    if duplicates["noteLanes"]:
        warnings.append({"code": "stacked-notes", "message": "Same-lane simultaneous notes were preserved; native Afternight may coalesce them."})
    if duplicates["exactEvents"]:
        warnings.append({"code": "duplicate-events", "message": "See sourceEvents for all copies. Identical camera turns are combined for playback."})
    superseded = sum((row.get("deliveries") or {}).get("superseded", 0) for row in event_report)
    if superseded:
        warnings.append({"code": "camera-superseded", "message": f"{superseded} camera event(s) were superseded by a later event at the same timestamp; see eventReport deliveries."})
    coalesced = sum((row.get("deliveries") or {}).get("coalesced", 0) for row in event_report)
    if coalesced:
        warnings.append({"code": "camera-coalesced", "message": f"{coalesced} camera event(s) repeated the current target and offset and were combined for playback; see eventReport deliveries."})
    if any(count > 1 for count in Counter(change["startTime"] for change in changes).values()):
        warnings.append({"code": "simultaneous-bpm-changes", "message": "All BPM events are preserved; the last event at a timestamp sets the following section tempo."})
    if "bpm" in data and data["bpm"] != source_bpm:
        warnings.append({"code": "root-bpm-ignored", "message": "Sibling meta.json supplies the initial BPM; chart-root bpm differs."})
    if data.get("meta"):
        warnings.append({"code": "embedded-meta", "message": "Sibling meta.json is authoritative; embedded chart metadata is not applied."})
    if note_types:
        warnings.append({"code": "unused-note-types", "message": "Declared custom note type definitions are not ported; all charted notes are type 0.", "names": note_types})
    health_sections = []
    health_time, health_step = 0, 0
    for section in sections:
        health_sections.append(_PsychSection(health_time, health_step, section["bpm"], 0))
        health_step += section["sectionBeats"] * 4
        health_time += section["sectionBeats"] * 60000 / section["bpm"]
    report = {
        "source": source, "sourceBpm": source_bpm, "effectiveBpm": bpm,
        "stats": {"opponentNotes": sum(note[1] < 4 for note in notes),
                  "playerNotes": sum(note[1] >= 4 for note in notes),
                  "holds": sum(note[2] > 0 for note in notes),
                  "lastNoteMs": max((note[0] for note in notes), default=0),
                  "lastSustainEndMs": max((note[0] + note[2] for note in notes), default=0),
                  "durationMs": duration, "events": len(events), "cameraCues": len(native["camEvents"]),
                  "nativeEffects": sum(len(group) for _, group in native["events"]),
                  "duplicateTimestampGroups": len(duplicates["noteTimestamps"]),
                  "stackedNoteGroups": len(duplicates["noteLanes"])},
        "eventReport": event_report, "sourceEvents": raw, "duplicates": duplicates,
        "sourceStrumLines": summaries, "warnings": warnings,
        "gameplay": {"health": stage_scenes.health_program(chart["song"], script_hashes or set(),
                      lambda step: _step_ms(health_sections, step), opponent_icon=opponent_icon)},
    }
    return chart, report


def _is_link(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _Sources:
    def __init__(self, root: Path):
        self.root = root
        self.files: dict[str, dict] = {}

    def add(self, path: Path) -> dict:
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root) or _is_link(path):
            _fail(str(path), "source files must be ordinary files inside the pack")
        if not path.is_file():
            _fail(str(path), "required source file is missing")
        name = path.relative_to(self.root).as_posix()
        if name not in self.files:
            self.files[name] = {"path": name, "bytes": path.stat().st_size, "sha256": _sha256(path)}
        return self.files[name]

    def json(self, path: Path) -> dict | list:
        entry = self.add(path)
        data = _read_json(path)
        if _sha256(path) != entry["sha256"]:
            _fail(str(path), "source changed while being read; retry from a stable pack")
        return data


def _pack_metadata(source: Path, sources: _Sources) -> dict:
    result = {"title": source.name, "version": "1", "author": "Unknown artist"}
    ini_path = source / "data" / "config" / "modpack.ini"
    if ini_path.is_file():
        sources.add(ini_path)
        parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
        try:
            parser.read_string(ini_path.read_text(encoding="utf-8-sig"))
        except (configparser.Error, UnicodeError) as exc:
            raise ImportValidationError(f"{ini_path}: invalid mod metadata: {exc}") from exc
        if parser.has_section("Common"):
            for key, dest in (("NAME", "title"), ("VERSION", "version"), ("AUTHOR", "author"),
                              ("DESCRIPTION", "description"), ("ICON", "icon")):
                value = parser.get("Common", key, fallback="").strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                if value:
                    result[dest] = value
    return result


def _audio_for_song(song_dir: Path, metadata: dict, lines: list[dict], song_id: str,
                    difficulty_id: str, sources: _Sources, artifacts: dict,
                    warnings: list) -> list[dict]:
    audio_dir = song_dir / "song"
    if not audio_dir.is_dir():
        _fail(str(audio_dir), "required audio directory is missing")
    candidates = {}
    for path in sorted(audio_dir.iterdir(), key=lambda entry: entry.name.casefold()):
        if path.is_file() and path.suffix.casefold() == ".ogg":
            key = path.name.casefold()
            if key in candidates:
                _fail(str(audio_dir), "audio filenames collide when compared without case")
            candidates[key] = path
    inst_suffix = _text(metadata.get("instSuffix", ""), f"{song_dir.name} instSuffix", empty=True)
    inst_key = f"Inst{inst_suffix}.ogg".casefold()
    if inst_key not in candidates:
        _fail(str(audio_dir), f"missing required instrumental Inst{inst_suffix}.ogg")
    selected: dict[str, str] = {inst_key: "instrumental"}
    voices = {name: path for name, path in candidates.items() if name.startswith("voices")}
    needs_voices = metadata.get("needsVoices", True)
    if type(needs_voices) is not bool:
        _fail(str(song_dir), "needsVoices must be a boolean")
    global_suffix = _text(metadata.get("vocalsSuffix", ""), f"{song_dir.name} vocalsSuffix", empty=True)
    explicit = [(line, line.get("vocalsSuffix", "")) for line in lines[:2]]
    nonempty_suffixes = [(line, suffix) for line, suffix in explicit if suffix]
    if not needs_voices:
        pass
    elif nonempty_suffixes:
        for line, suffix in explicit:
            key = f"Voices{suffix}{global_suffix}.ogg".casefold()
            if key not in candidates:
                if needs_voices:
                    _fail(str(audio_dir), f"missing explicitly referenced vocal stem Voices{suffix}{global_suffix}.ogg")
                continue
            role = "player-vocals" if line["type"] == 1 else "opponent-vocals"
            selected[key] = "vocals" if key in selected else role
    elif f"Voices{global_suffix}.ogg".casefold() in voices:
        selected[f"Voices{global_suffix}.ogg".casefold()] = "vocals"
    else:
        for key, path in voices.items():
            suffix = path.stem[6:].lstrip("-_").casefold()
            roles = set()
            for line in lines[:2]:
                aliases = {str(character).casefold() for character in line.get("characters", [])}
                aliases |= {"bf", "boyfriend", "player"} if line["type"] == 1 else {"opp", "opponent", "dad"}
                if suffix in aliases:
                    roles.add("player-vocals" if line["type"] == 1 else "opponent-vocals")
            selected[key] = next(iter(roles)) if len(roles) == 1 else "vocals"
            if len(roles) != 1:
                warnings.append({"code": "unassigned-vocal-stem", "message": f"{path.name} is retained as shared vocals; no unique side binding was found."})
    if needs_voices and len(selected) == 1:
        if sources.add(candidates[inst_key])["sha256"] != SINGLE_RECORDINGS.get(song_id):
            _fail(str(audio_dir), "meta.json requires voices but no vocal stems were found")
        warnings.append({"code": "single-recording", "message": "The release ships only Inst.ogg for this song."})
    volume = _number(metadata.get("volume", 1), f"{song_dir.name} audio volume", minimum=0)
    result = []
    for key, role in sorted(selected.items(), key=lambda item: (item[1] != "instrumental", item[0])):
        path = candidates[key]
        entry = sources.add(path)
        destination = f"Audio/{song_id}/{path.name}"
        existing = artifacts.get(destination)
        if existing is not None and existing[1]["sha256"] != entry["sha256"]:
            destination = f"Audio/{song_id}/{difficulty_id}/{path.name}"
            if destination in artifacts and artifacts[destination][1]["sha256"] != entry["sha256"]:
                _fail(str(path), "difficulty audio path collides with different source bytes")
        artifacts[destination] = (path, entry)
        result.append({"name": path.stem, "path": destination, "role": role, "volume": volume,
                       "sha256": entry["sha256"], "bytes": entry["bytes"]})
    ignored = sorted(path.name for key, path in candidates.items() if key not in selected)
    if ignored:
        warnings.append({"code": "unselected-audio", "message": "Audio not referenced by these chart/metadata bindings was not installed.", "files": ignored})
    return result


def _safe_output_name(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts and "\\" not in name and ":" not in name and path.as_posix() == name


def _png_size_from_bytes(data: bytes) -> tuple[int, int] | None:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return (width, height) if width > 0 and height > 0 else None


def _png_size(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as handle:
            header = handle.read(24)
    except OSError:
        return None
    return _png_size_from_bytes(header)


def _read_png_rgba(data: bytes) -> tuple[int, int, bytearray] | None:
    # Psych icons often use an indexed palette with a transparent background.
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos = 8
    width = height = 0
    color_type = -1
    bit_depth = 0
    interlace = 0
    idat = bytearray()
    palette = alpha = b""
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR" and len(chunk) >= 13:
            width, height = struct.unpack(">II", chunk[:8])
            bit_depth, color_type, _comp, _filt, interlace = chunk[8:13]
        elif kind == b"IDAT":
            idat.extend(chunk)
        elif kind == b"PLTE":
            palette = chunk
        elif kind == b"tRNS":
            alpha = chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    if width <= 0 or height <= 0 or bit_depth != 8 or interlace != 0 or color_type not in (2, 3, 4, 6):
        return None
    channels = {2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error:
        return None
    stride = width * channels
    if len(raw) < (stride + 1) * height:
        return None
    out = bytearray(width * height * 4)
    prev = bytearray(stride)
    src = 0
    for y in range(height):
        filt = raw[src]
        src += 1
        row = bytearray(raw[src:src + stride])
        src += stride
        if filt == 1:
            for x in range(channels, stride):
                row[x] = (row[x] + row[x - channels]) & 0xFF
        elif filt == 2:
            for x in range(stride):
                row[x] = (row[x] + prev[x]) & 0xFF
        elif filt == 3:
            for x in range(stride):
                left = row[x - channels] if x >= channels else 0
                row[x] = (row[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif filt == 4:
            for x in range(stride):
                a = row[x - channels] if x >= channels else 0
                b = prev[x]
                c = prev[x - channels] if x >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[x] = (row[x] + pred) & 0xFF
        elif filt != 0:
            return None
        prev = row
        if channels == 4:
            out[y * stride:(y + 1) * stride] = row
        elif channels == 2:
            for x in range(width):
                gray, opacity = row[2 * x:2 * x + 2]
                d = (y * width + x) * 4
                out[d:d + 4] = bytes((gray, gray, gray, opacity))
        elif channels == 1:
            for x, index in enumerate(row):
                pos = 3 * index
                if pos + 3 > len(palette):
                    return None
                d = (y * width + x) * 4
                out[d:d + 3] = palette[pos:pos + 3]
                out[d + 3] = alpha[index] if index < len(alpha) else 255
        else:
            for x in range(width):
                s = x * 3
                d = (y * width + x) * 4
                out[d:d + 3] = row[s:s + 3]
                out[d + 3] = 255
    return width, height, out


def _write_png_rgba(width: int, height: int, pixels: bytes) -> bytes:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def _psych_icon_frame(path: Path) -> bytes | None:
    """Center the neutral half of a Psych health strip on the player's 150 px icon canvas."""
    size = _png_size(path)
    if not size or size[0] > 2048 or size[1] > 1024:
        _fail(str(path), "expected a two-frame Psych health icon")
    decoded = _read_png_rgba(path.read_bytes())
    if not decoded:
        _fail(str(path), "could not read the Psych health icon")
    width, height, pixels = decoded
    # Some packs deliberately supply a transparent placeholder for hidden characters.
    if not any(pixels[3::4]):
        return None
    if width % 2:
        _fail(str(path), "expected a two-frame Psych health icon")
    visible = [(x, y) for y in range(height) for x in range(width // 2) if pixels[(y * width + x) * 4 + 3]]
    if not visible:
        _fail(str(path), "first icon frame is empty")
    xs, ys = zip(*visible)
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) + 1 - x0, max(ys) + 1 - y0
    factor = min(1, 150 / max(w, h))
    dest_w, dest_h = max(1, round(w * factor)), max(1, round(h * factor))
    canvas = bytearray(150 * 150 * 4)
    for y in range(dest_h):
        for x in range(dest_w):
            src = ((y0 + y * h // dest_h) * width + x0 + x * w // dest_w) * 4
            dst = (((150 - dest_h) // 2 + y) * 150 + (150 - dest_w) // 2 + x) * 4
            canvas[dst:dst + 4] = pixels[src:src + 4]
    return _write_png_rgba(150, 150, canvas)


def _crop_icon_frames(atlas_png: bytes, atlas_xml_text: str) -> dict[str, bytes]:
    decoded = _read_png_rgba(atlas_png)
    if decoded is None:
        return {}
    atlas_w, atlas_h, pixels = decoded
    frames: dict[str, bytes] = {}
    for match in re.finditer(r'<SubTexture\s+[^>]*name="(?P<name>[^"]+)"[^>]*>', atlas_xml_text):
        tag = match.group(0)
        name = match.group("name")
        if not name.endswith("0001"):
            continue
        prefix = name[:-4]
        if prefix in frames:
            continue
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        try:
            x, y, w, h = (int(attrs[k]) for k in ("x", "y", "width", "height"))
            frame_w = int(attrs.get("frameWidth", w))
            frame_h = int(attrs.get("frameHeight", h))
            frame_x = int(attrs.get("frameX", 0))
            frame_y = int(attrs.get("frameY", 0))
        except (KeyError, ValueError):
            continue
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > atlas_w or y + h > atlas_h or frame_w <= 0 or frame_h <= 0:
            continue
        canvas = bytearray(frame_w * frame_h * 4)
        rotated = "rotated=\"true\"" in tag
        for row in range(h):
            for col in range(w):
                if rotated:
                    # Sparrow packs rotated frames rotated 90 degrees in the
                    # atlas; map stored pixels back to logical orientation.
                    lx, ly = row, (w - 1 - col)
                else:
                    lx, ly = col, row
                # frameX/frameY are usually <= 0 (trim offsets): logical pixel
                # (lx,ly) lands at (lx-frameX, ly-frameY) on the canvas.
                dst_x = lx - frame_x
                dst_y = ly - frame_y
                if 0 <= dst_x < frame_w and 0 <= dst_y < frame_h:
                    s = ((y + row) * atlas_w + (x + col)) * 4
                    d = (dst_y * frame_w + dst_x) * 4
                    canvas[d:d + 4] = pixels[s:s + 4]
        frames[prefix] = _write_png_rgba(frame_w, frame_h, bytes(canvas))
    return frames


def _afternight_countdown_xml(text: str) -> str:
    # Afternight's countdown sprite selects frames by the prefixes
    # "3"/"2"/"1"/"Go"; the pack's countdown-gf atlas uses
    # "three"/"two"/"one"/"go". Rename the SubTexture prefixes only.
    replacements = (("three", "3"), ("two", "2"), ("one", "1"), ("go", "Go"))
    for old, new in replacements:
        text = text.replace(f'name="{old}', f'name="{new}')
    return text


def _lua_unescape(value: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": "\r"}.get(m.group(1), m.group(1)), value)


def _frenemy_credit_tables(script_path: Path) -> dict[str, dict[str, str]]:
    """Read the per-song credit tables from the Frenemy event script as data."""
    text = script_path.read_text(encoding="utf-8-sig", errors="replace")
    credits: dict[str, dict[str, str]] = {}
    for variable, key in (("artistCredit", "artists"), ("charterCredit", "charters"), ("coderCredit", "coders")):
        match = re.search(r"\b" + re.escape(variable) + r"\s*=\s*\{", text)
        if match is None:
            continue
        end = text.find("}", match.end())
        if end < 0:
            continue
        body = text[match.end():end]
        for entry in re.finditer(r'\[\s*"([^"]+)"\s*\]\s*=\s*"((?:[^"\\]|\\.)*)"', body):
            song = entry.group(1).strip().casefold()
            credits.setdefault(song, {})[key] = _lua_unescape(entry.group(2))
    return credits


def _cached_clip(video: Path, cache: Path) -> tuple[dict, Path, dict]:
    recipe = _sha256(Path(cutscene_convert.__file__))
    original = _sha256(video)
    directory = cache / recipe / original
    index = directory / "files.json"
    if not index.is_file():
        directory.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory.parent) as work:
            staged = Path(work) / "converted"
            clip, manifest, _ = cutscene_convert.convert_video(video, staged)
            if _sha256(video) != original or _sha256(Path(cutscene_convert.__file__)) != recipe:
                _fail(str(video), "video or conversion settings changed while encoding")
            names = [*clip["pages"], clip["audio"], manifest.relative_to(staged).as_posix()]
            (staged / "files.json").write_bytes(_json_bytes({name: _sha256(staged / name) for name in names}))
            staged.rename(directory)
    hashes = _read_json(index)
    clip = _read_json(directory / "cutscene/cutscene.json")
    names = [*clip["pages"], clip["audio"], "cutscene/cutscene.json"]
    if (set(names) != set(hashes) or any(not re.fullmatch(r"cutscene/(?:page_\d+\.png|audio\.ogg|cutscene\.json)", name)
                                        or _is_link(directory / name) or _sha256(directory / name) != hashes[name]
                                        for name in names)):
        _fail(str(directory), "cached cutscene integrity check failed")
    return clip, directory, hashes


def _attach_converted_cutscenes(catalog: list[dict], artifacts: dict, warnings: list[dict],
                                cache: Path | None = None) -> None:
    """Convert each referenced MP4 once into bounded PNG pages + OGG audio."""
    converted: dict[str, str] = {}
    used_names: set[str] = set()
    for song in catalog:
        for difficulty in song.get("difficulties", []):
            scene = difficulty.get("scene")
            if not isinstance(scene, dict):
                continue
            for cue in scene.get("cues", []):
                if not isinstance(cue, dict) or cue.get("kind") != "video":
                    continue
                source_rel = cue.get("path")
                if not isinstance(source_rel, str) or not source_rel:
                    continue
                if source_rel in converted:
                    cue["cutscene"] = converted[source_rel]
                    continue
                entry = artifacts.get(source_rel)
                source_file = entry[0] if isinstance(entry, tuple) and len(entry) == 2 else None
                if source_file is None or not Path(source_file).is_file():
                    warnings.append({"code": "missing-video", "message": f"Video cue {source_rel} has no source file to convert."})
                    continue
                stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(source_rel).stem).strip("_") or "clip"
                name, suffix = stem, 2
                while name.casefold() in used_names:
                    name = f"{stem}-{suffix}"
                    suffix += 1
                used_names.add(name.casefold())
                folder = f"Assets/Cutscenes/{name}"
                with tempfile.TemporaryDirectory(prefix="pfn-cutscene-") as work:
                    work_root = Path(work)
                    try:
                        if cache is None:
                            clip, _, _ = cutscene_convert.convert_video(source_file, work_root)
                        else:
                            clip, work_root, hashes = _cached_clip(source_file, cache)
                    except Exception as exc:
                        _fail(str(source_file), f"cutscene conversion failed: {exc}")
                    raw_pages = list(clip["pages"])
                    for path in [*raw_pages, clip["audio"]]:
                        file = work_root / path
                        artifacts[f"{folder}/{PurePosixPath(path).name}"] = (
                            file.read_bytes() if cache is None else (file, {"sha256": hashes[path]}))
                    audio_name = PurePosixPath(clip["audio"]).name
                    clip["pages"] = [f"{folder}/{PurePosixPath(page).name}" for page in raw_pages]
                    clip["audio"] = f"{folder}/{audio_name}"
                    clip["source"] = source_rel
                    manifest_rel = f"{folder}/cutscene.json"
                    artifacts[manifest_rel] = _json_bytes(clip)
                converted[source_rel] = manifest_rel
                cue["cutscene"] = manifest_rel


# Resource directories with reviewed skip scripts; activation is checked per difficulty.
COUNTDOWN_SKIP_SCRIPTS = {
    "aire": {"*": "scripts/camGameWhite.lua"},
    "otherfloor": {"chickensandwich": "data/chickensandwich/SkipCountdown.lua"},
    "yen": {
        "asylum": "data/asylum/scripts/ui.hx",
        "deadair70l": "data/deadair70L/script.lua",
        "furdevil": "data/furdevil/Middle.hx",
        "mens-finale": "data/mens-finale/script.hx",
        "raevejagt": "data/raevejagt/script.lua",
        "raevejagt-remix": "data/raevejagt-remix/script.lua",
        "sebone-conditioning": "data/sebone-conditioning/scripts/scream.lua",
    },
    "yerman": {
        "12am": "stages/12am.hx",
        "contrast": "data/contrast/contrast.lua",
        "crypwalk": "stages/crypbg3.lua",
        "dogshi": "stages/secter0.lua",
        "faith": "data/faith/faith.lua",
        "hope": "data/hope/hope.lua",
        "mono": "stages/chromabg.lua",
        "nova": "stages/novabg.hx",
        "salesday": "stages/cgbg.hx",
        "yuh": "stages/fuegobg.lua",
        "yuno": "data/yuno/yuno.lua",
    },
    "frenemy": {
        "shatan": "data/Shatan/shatanScript.lua",
        "shatanr": "data/Shatanr/shatanScript.lua",
        "shelixir": "data/shelixir/script.lua",
        "shelixirr": "data/shelixirr/script.lua",
    },
    "blueballed": {"*": "data/blueballed/Intro.lua"},
    "game-guardians": {"*": "data/game-guardians/countdown.lua"},
    "stalker-a-idol-miku-mix": {"*": "data/Stalker-a-Idol-miku-mix/skipCountdown.lua"},
}
COUNTDOWN_SKIP_SHA256 = {
    "scripts/camGameWhite.lua": "8640319d00affd9ec73780aed56caa1db97d6c3611fad42a8827ac7b4df65e5c",
    "data/chickensandwich/SkipCountdown.lua": "f866eef3cd065e8959c630c2285834deb53360d071b17e85353a12a904aaf9ab",
    "data/asylum/scripts/ui.hx": "21c05d60b6ccf99c528c47e1e8ee67d3d49cf383626fb426615ae0368ed3f3e1",
    "data/deadair70L/script.lua": "00cf24256e9b0af9042e4645b9558ed55f07489a3b7ad8ff9b436d3364e8ae0c",
    "data/furdevil/Middle.hx": "492ed95b37481a622f3af675385e784fbd254f49e1cdd06c3d231f841f80baa9",
    "data/mens-finale/script.hx": "9f80029dedca903b5ef97522572ba5aa5b3cd48f00fb6cb7383e9ee308cf0485",
    "data/raevejagt/script.lua": "fcc998dd069c7dcc369f3b71a27997688416c35c1fabd9b9791972abc87b539b",
    "data/raevejagt-remix/script.lua": "bc0f12bf6225a4cf09e9b4cbb58d8eea41094d940c021c8c8dce583d0021530b",
    "data/sebone-conditioning/scripts/scream.lua": "e2935c23017ffea76115bbdb29d607f366f8f659e5d6a05fd1a5c21616ab6de1",
    "stages/12am.hx": "5e99ed9d8334cd6d90f71cf8f38656f7888d73c89c6af8492d90f5c06bb01307",
    "data/contrast/contrast.lua": "b886b4a5ff81a6d4dfb826fbb663cb54271a45da1a83c4b10ba725960cc2e9b6",
    "stages/crypbg3.lua": "2409ea9f3011ff09c166b1e8bd6fb3155ca076f047096de875a4b3f7aa6e7c16",
    "stages/secter0.lua": "f11abcfbb4183e75c0ef85e9bde672419baf531d0027e9a988d80a5d034e39d3",
    "data/faith/faith.lua": "42c37e4cc56bd9ef75032fe88879ed89fde0f41399b8b32e283baf39c1b58def",
    "data/hope/hope.lua": "d810646f7f100a2190e7beb5a54e18cf551c69e923417b368b955a9aa0420455",
    "stages/chromabg.lua": "23e00323bd74cf7eabed636a1a3d8dd12cffcd1ef54f7dc23483a1869f7c7103",
    "stages/novabg.hx": "91e307a1b78a95a589843399d6b4f89272de423a5bdd497f64c8625a2c2a938d",
    "stages/cgbg.hx": "9c6e8874d649b7f97d74796fc0bef4e8c2bc668c44aa94672849aa2e7df4904a",
    "stages/fuegobg.lua": "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f",
    "data/yuno/yuno.lua": "1f3384d37f7dcfba49b15e05ad3fa9a6e53be401c4fcb2c5dc632d261a9c8082",
    "data/Shatan/shatanScript.lua": "dcef85b6e992225fc190627791656967ca117594528a48fb88039d0b1cc48575",
    "data/Shatanr/shatanScript.lua": "dcef85b6e992225fc190627791656967ca117594528a48fb88039d0b1cc48575",
    "data/shelixir/script.lua": "9b7b4c148108e6e4b42de36bf54a35c52bb671e75d87195d22fbf354488b64d6",
    "data/shelixirr/script.lua": "9b7b4c148108e6e4b42de36bf54a35c52bb671e75d87195d22fbf354488b64d6",
    "data/blueballed/Intro.lua": "181051ed487492456fa7ef08816c04ad73815f6e62c579bc5abd4624c9f58d24",
    "data/game-guardians/countdown.lua": "0f50576f18764e897355230ae7c10b0653615bb7e247cfedf3a1f886272094bf",
    "data/Stalker-a-Idol-miku-mix/skipCountdown.lua": "1f94f3153c41c37920b5a11c774c3eba7d1a82091798d438d7065e06d8bde012",
}
COUNTDOWN_STEP_FILES = (("three", None), ("two", "ready.png"), ("one", "set.png"), ("go", "go.png"))
COUNTDOWN_SOUND_FILES = (("three", "intro3.ogg"), ("two", "intro2.ogg"),
                         ("one", "intro1.ogg"), ("go", "introgo.ogg"))


def _walk_dirs_with_files(base: Path, names: tuple[str, ...]) -> list[Path]:
    wanted = {name.casefold() for name in names}
    found: list[Path] = []
    for directory, _subdirs, files in os.walk(base):
        if wanted <= {name.casefold() for name in files}:
            found.append(Path(directory))
    return found


def _pick_countdown_dir(base: Path, names: tuple[str, ...], *, images: bool) -> Path | None:
    best: tuple[int, str, Path] | None = None
    for directory in _walk_dirs_with_files(base, names):
        rel = directory.relative_to(base)
        parts = [part.casefold() for part in rel.parts]
        score = 0
        if images:
            if len(parts) >= 2 and parts[-2:] == ["images", "game"]:
                score += 100
            elif parts and parts[-1] == "images":
                score += 90
            elif "images" in parts:
                score += 20
            if "shared" in parts:
                score += 15
            # Pixel stage UI art is a variant, not the pack default countdown.
            if "stages" in parts or "ui" in parts:
                score -= 60
        else:
            if parts and parts[-1] == "sounds":
                score += 90
            elif len(parts) >= 2 and parts[-2] == "sounds":
                score += 40
            if "shared" in parts:
                score += 15
        score -= len(parts)
        key = (-score, rel.as_posix().casefold())
        if best is None or key < (best[0], best[1]):
            best = (-score, rel.as_posix().casefold(), directory)
    return best[2] if best is not None else None


def _file_ci(directory: Path, name: str) -> Path | None:
    wanted = name.casefold()
    for child in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
        if child.is_file() and child.name.casefold() == wanted:
            return child
    return None


def _stage_static_countdown(search_root: Path, artifacts: dict, sources: _Sources) -> dict | None:
    """Stage ready/set/go art + intro1/2/3/Go sounds as Afternight countdown steps."""
    image_dir = _pick_countdown_dir(search_root, tuple(name for _, name in COUNTDOWN_STEP_FILES if name), images=True)
    sound_dir = _pick_countdown_dir(search_root, tuple(name for _, name in COUNTDOWN_SOUND_FILES), images=False)
    if image_dir is None or sound_dir is None:
        return None
    step_paths: dict[str, Path] = {}
    for label, filename in COUNTDOWN_STEP_FILES:
        if filename is None:
            continue
        path = _file_ci(image_dir, filename)
        if path is None:
            return None
        step_paths[label] = path
    sound_paths: dict[str, Path] = {}
    for label, filename in COUNTDOWN_SOUND_FILES:
        path = _file_ci(sound_dir, filename)
        if path is None:
            return None
        sound_paths[label] = path
    # Psych's first beat is sound-only; Ready, Set and Go occupy the next three.
    steps: dict[str, str] = {"three": ""}
    for label, path in step_paths.items():
        destination = f"Assets/Countdown/steps/{label}.png"
        entry = sources.add(path)
        artifacts[destination] = (path, entry)
        steps[label] = destination
    sounds: dict[str, str] = {}
    for label in ("three", "two", "one", "go"):
        path = sound_paths[label]
        destination = f"Assets/Countdown/sounds/{path.name.casefold()}"
        artifacts[destination] = (path, sources.add(path))
        sounds[label] = destination
    return {
        "source": "mod-assets",
        "steps": steps,
        "sounds": sounds,
        "scale": 0.45,
        "note": "Pack ready/set/go art and intro3/intro2/intro1/introGo sounds staged as Afternight countdown steps.",
    }


def _apply_countdown_metadata(catalog: list[dict], search_root: Path, artifacts: dict,
                              sources: _Sources, *, skip_key: str | None,
                              source_root: Path | None = None, difficulty_bindings: dict | None = None) -> dict | None:
    countdown = _stage_static_countdown(search_root, artifacts, sources)
    skip_map = COUNTDOWN_SKIP_SCRIPTS.get(skip_key or "", {})
    for song in catalog:
        for difficulty in song.get("difficulties", []):
            binding = (difficulty_bindings or {}).get(difficulty.get("chart"), {})
            resource = str(binding.get("resource") or "").casefold()
            reason = skip_map.get(resource) or skip_map.get("*")
            difficulty["countdown"] = {"skip": False, "source": "source-default"}
            if not reason:
                continue
            expected = COUNTDOWN_SKIP_SHA256.get(reason)
            script_rel = (source_root / reason).relative_to(sources.root).as_posix() if source_root else ""
            actual = sources.files.get(script_rel, {}).get("sha256")
            hashes = binding.get("hashes", set())
            verified = expected is not None and actual == expected and expected in hashes
            if skip_key == "yen" and resource == "sebone-conditioning":
                dispatcher = "73dbfe2784163f547cec037d74408d25fb611e469866fa1417811f9f15c4cfc1"
                verified = (verified and difficulty.get("id") == "buck" and dispatcher in hashes
                            and yen_effects.CHART_SEBONE_BUCK in hashes)
            if verified:
                difficulty["countdown"] = {"skip": True, "source": reason, "sourceSha256": expected}
            else:
                difficulty.setdefault("warnings", []).append({"code": "countdown-source-unreviewed",
                    "source": reason, "message": "Countdown skip omitted: applicable reviewed source binding was not verified."})
    return countdown


def _aire_sprite_presentation(source_path: Path, song_id: str, character: str,
                              artifacts: dict, sources: _Sources, warnings: list[dict]) -> dict | None:
    """Export the source animation frames and idle fallback for Aire Muerto."""
    import xml.etree.ElementTree as ET
    from PIL import Image

    if not character:
        return None
    chars_dir = source_path / "characters"
    char_file = next((path for path in sorted(chars_dir.glob("*.json"))
                      if path.stem.casefold() == character.casefold()), None)
    if char_file is None or not char_file.is_file():
        warnings.append({"code": "missing-sprite-character", "message": f"No character JSON for {character}."})
        return None
    char_data = sources.json(char_file)
    if not isinstance(char_data, dict):
        return None
    image_rel = char_data.get("image")
    if not isinstance(image_rel, str) or not image_rel:
        image_rel = f"characters/{character.lower()}"
    png_path = source_path / "images" / f"{image_rel}.png"
    xml_path = png_path.with_suffix(".xml")
    if not png_path.is_file() or not xml_path.is_file():
        # Windows packs often disagree on capitalization between JSON and files.
        image_dir = source_path / "images" / Path(image_rel).parent
        wanted = Path(image_rel).name.casefold()
        if image_dir.is_dir():
            by_lower = {child.name.casefold(): child for child in image_dir.iterdir() if child.is_file()}
            if wanted + ".png" in by_lower and wanted + ".xml" in by_lower:
                png_path, xml_path = by_lower[wanted + ".png"], by_lower[wanted + ".xml"]
    if not png_path.is_file() or not xml_path.is_file():
        warnings.append({"code": "missing-sprite-sheet", "message": f"Missing sprite sheet for {character}."})
        return None
    sources.add(png_path)
    sources.add(xml_path)
    root = ET.fromstring(xml_path.read_bytes())
    frames = root.findall("SubTexture")
    if not frames:
        warnings.append({"code": "missing-sprite-frame", "message": f"No frames in {xml_path.name}."})
        return None
    animations = char_data.get("animations") if isinstance(char_data.get("animations"), list) else []
    prefix = ""
    for animation in animations:
        if isinstance(animation, dict) and animation.get("anim") == "idle":
            prefix = str(animation.get("name") or "")
            if prefix:
                break
    if not prefix:
        for animation in animations:
            if isinstance(animation, dict) and "idle" in str(animation.get("name") or "").casefold():
                prefix = str(animation.get("name") or "")
                if prefix:
                    break
    prefix_cf = prefix.casefold()
    chosen = next((frame for frame in frames
                   if prefix_cf and str(frame.get("name") or "").casefold().startswith(prefix_cf)), frames[0])
    try:
        x, y, w, h = (int(float(chosen.get(key))) for key in ("x", "y", "width", "height"))
        fw = int(float(chosen.get("frameWidth") or w))
        fh = int(float(chosen.get("frameHeight") or h))
        fx = int(float(chosen.get("frameX") or 0))
        fy = int(float(chosen.get("frameY") or 0))
        if w <= 0 or h <= 0 or fw <= 0 or fh <= 0 or fw > 1024 or fh > 1024:
            raise ValueError("invalid frame bounds")
        with Image.open(png_path) as sheet:
            cell = sheet.crop((x, y, x + w, y + h)).convert("RGBA")
            if chosen.get("rotated") == "true":
                cell = cell.rotate(90, expand=True)
            canvas = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
            canvas.paste(cell, (-fx, -fy), cell)
    except Exception as exc:
        warnings.append({"code": "sprite-frame-failed", "message": f"Could not crop sprite for {character}: {exc}"})
        return None
    destination = f"Assets/Sprites/{song_id}.png"
    artifacts[destination] = stage_scenes._png(canvas)
    if __package__:
        from .sprite_frames import character as pack_character
    else:
        from converters.sprite_frames import character as pack_character
    animation_data = pack_character(png_path, frames, animations, f"Assets/Sprites/{song_id}",
                                    artifacts, stage_scenes._png)
    try:
        character_scale = float(char_data.get("scale", 1))
    except (TypeError, ValueError):
        character_scale = 1.0
    try:
        sing_duration = float(char_data.get("sing_duration"))
    except (TypeError, ValueError):
        sing_duration = None
    if sing_duration is not None and (not math.isfinite(sing_duration) or sing_duration < 0):
        sing_duration = None
    height_fraction = max(0.25, min(0.9, fh * character_scale * 0.6 / 720.0))
    result = {
        **animation_data,
        "path": destination,
        "character": character,
        "side": "R",
        "width": animation_data.get("width", fw),
        "height": animation_data.get("height", fh),
        "heightFraction": round(height_fraction, 4),
        "x": 0.5,
        "y": 0.5,
    }
    if sing_duration is not None:
        result["singDuration"] = sing_duration
    return result


def _validate_owned_output(output: Path, mod_id: str) -> None:
    if not output.is_dir() or _is_link(output):
        _fail(str(output), "replace requires an ordinary importer-owned directory")
    for path in output.rglob("*"):
        if _is_link(path):
            _fail(str(path), "refusing to replace output containing links")
    marker = output / OWNERSHIP_FILE
    if not marker.is_file():
        _fail(str(output), f"not importer-owned: missing {OWNERSHIP_FILE}")
    ownership = _object(_read_json(marker), str(marker))
    if (ownership.get("schema") != "pfn-import-output/1" or ownership.get("generator") != CONVERTER
            or ownership.get("modId") != mod_id):
        _fail(str(output), "ownership record does not match this converter and mod id")
    expected = {}
    for entry in _array(ownership.get("files"), str(marker)):
        _object(entry, str(marker))
        name = entry.get("path")
        if not isinstance(name, str) or not _safe_output_name(name) or name == OWNERSHIP_FILE or name in expected:
            _fail(str(marker), "invalid owned file path")
        expected[name] = entry
    if not {"manifest.json", "import-report.json"} <= expected.keys():
        _fail(str(marker), "incomplete ownership record")
    actual = {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file()}
    if actual != set(expected) | {OWNERSHIP_FILE}:
        _fail(str(output), "generated files were added or removed; refusing to replace user changes")
    directories = set()
    for name in expected:
        directories.update(parent.as_posix() for parent in PurePosixPath(name).parents if parent.as_posix() != ".")
    actual_dirs = {path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_dir()}
    if actual_dirs != directories:
        _fail(str(output), "output contains unowned directories")
    for name, entry in expected.items():
        path = output / name
        if path.stat().st_size != entry.get("bytes") or _sha256(path) != entry.get("sha256"):
            _fail(str(path), "generated file was modified; refusing to replace user changes")


def _write_output(output: Path, artifacts: dict, mod_id: str, *, replace: bool) -> None:
    if output.exists():
        if not replace:
            _fail(str(output), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output, mod_id)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.import-", dir=output.parent))
    backup = None
    try:
        owned = []
        for name, content in sorted(artifacts.items()):
            if not _safe_output_name(name):
                _fail(name, "invalid output path")
            destination = staging / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                with destination.open("xb") as handle:
                    handle.write(content)
            else:
                source, provenance = content
                shutil.copyfile(source, destination)
                if _sha256(destination) != provenance["sha256"]:
                    _fail(str(source), "source changed during copying; the previous output was preserved")
            owned.append({"path": name, "sha256": _sha256(destination), "bytes": destination.stat().st_size})
        (staging / OWNERSHIP_FILE).write_bytes(_json_bytes({"schema": "pfn-import-output/1", "generator": CONVERTER,
                                                          "modId": mod_id, "files": owned}))
        if output.exists():
            if not replace:
                _fail(str(output), "output appeared during import; refusing to overwrite it")
            _validate_owned_output(output, mod_id)
            backup = Path(tempfile.mkdtemp(prefix=f".{output.name}.previous-", dir=output.parent))
            backup.rmdir()
            output.rename(backup)
        staging.rename(output)
    except BaseException:
        if backup is not None and backup.exists() and not output.exists():
            backup.rename(output)
        raise
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    if backup is not None:
        shutil.rmtree(backup)


def _psych_song(data: Any) -> dict | None:
    """Psych 1.x can save SwagSong directly, with a string in the song field."""
    if not isinstance(data, dict):
        return None
    nested = data.get("song")
    if isinstance(nested, dict):
        return nested
    if isinstance(nested, str) and isinstance(data.get("notes"), list):
        return data
    return None


def _psych_v1(song: dict) -> bool:
    return str(song.get("format", "")).startswith("psych_v1")


def _scripted_effects(sections: list[_PsychSection], scripts: set[str]) -> list:
    """Schedule the reviewed step/beat callbacks as data, without running Lua."""
    effects = []
    if SHELIXIR_INTRO_SHA256 in scripts:
        effects.append((0, ["Afternight Fade", 8, 0]))
    if GAMEOVERSE_EFFECTS_SHA256 in scripts:
        layer = "Afternight Fade" if GAME_GUARDIANS_NORMAL_SHA256 in scripts else "Afternight Fade Underlay"
        effects.extend([(0, [layer, 9, 0]), (_step_ms(sections, 2256), [layer, 0.1, 1])])
    if stage_scenes.SHATAN in scripts:
        effects.extend([(0, ["Afternight HUD Fade", False, 0]), (0, ["Afternight Fade Underlay", 0, 1]),
                        (_step_ms(sections, 272), ["Afternight HUD Fade", True, 0]),
                        (_step_ms(sections, 400), ["Afternight Fade Underlay", 0, 0]),
                        (_step_ms(sections, 1020), ["Afternight Fade Underlay", 0, 1]),
                        (_step_ms(sections, 1024), ["Afternight Fade Underlay", 0, 0]),
                        (_step_ms(sections, 1532), ["Afternight Flash Underlay", 1, "#000000"])])
    if PIBBY_EVENTS_SHA256 in scripts:
        # Step ranges from events.lua. The 'notes' callback in bfbg.lua also
        # pulses the game and HUD. Each range tests the global beat number.
        intervals = [
            (0, 160, 8, 0), (160, 288, 4, 2), (288, 319, 1, 0), (416, 540, 8, 0),
            (540, 672, 4, 2), (800, 928, 2, 1), (928, 1184, 4, 2), (1184, 1305, 1, 0),
            (1440, 1552, 4, 0), (1568, 1824, 2, 1), (1824, 1952, 1, 0), (2208, 2448, 4, 2),
            (2596, 2688, 4, 2), (2724, 2957, 1, 0), (2976, 3232, 2, 1),
        ]
        for start, stop, period, phase in intervals:
            for step in range(start, stop, 4):
                if step // 4 % period == phase:
                    effects.append((_step_ms(sections, step), ["Add Camera Zoom", 0.05, 0.05]))
        effects.append((_step_ms(sections, 2463), ["Afternight Flash Underlay", 0.5, "#000000"]))
        for step in (2464, 2528, 2600, 2656):
            effects.append((_step_ms(sections, step), ["Screen Shake", "0.2,0.01", "0,0"]))
        effects.append((_step_ms(sections, 3304), ["Afternight Fade Underlay", 2, 1]))
    return effects


def _psych_events(raw_events: Any, where: str) -> list[dict]:
    events: list[dict] = []
    for index, item in enumerate(_array(raw_events, where)):
        location = f"{where}[{index}]"
        if isinstance(item, dict) and "name" in item:
            events.append({"time": _number(item.get("time"), f"{location}.time", minimum=0),
                           "name": _text(item.get("name"), f"{location}.name", empty=True),
                           "params": _array(item.get("params", []), f"{location}.params")})
            continue
        pair = _array(item, location)
        if len(pair) < 2:
            _fail(location, "Psych event entries must be [time, [[name, v1, v2], ...]]")
        time = _number(pair[0], f"{location}[0]", minimum=0)
        for inner_index, inner in enumerate(_array(pair[1], f"{location}[1]")):
            values = _array(inner, f"{location}[1][{inner_index}]")
            if not values:
                _fail(f"{location}[1][{inner_index}]", "Psych event requires a name")
            events.append({"time": time,
                           "name": _text(values[0], f"{location}[1][{inner_index}][0]", empty=True),
                           "params": list(values[1:])})
    events.sort(key=lambda event: event["time"])
    return events


def _media_cues(events: list[dict], sections: list[_PsychSection], scripts: set[str]) -> list[dict]:
    """Keep media on its own clock track so a sound cue never becomes a vocal stem."""
    cues = []
    screamers = None
    for event in events:
        name, time = event["name"], event["time"]
        if MEDIA_HANDLERS.get(name, CUSTOM_HANDLERS.get(name)) not in scripts:
            continue
        a, b = (str(v) for v in (event["params"] + ["", ""])[:2])
        cue = {"name": name, "time": time}
        if name == "Play Sound" and a in {"intro3", "intro2", "intro1", "introGo"}:
            volume = _numeric_arg(b)
            if volume is not None and 0 <= volume <= 1:
                cues.append({**cue, "source": f"sounds/{a}.ogg", "volume": volume})
        elif name == "playVideo" and a == "miku":
            cues.append({**cue, "source": "videos/miku.mp4", "end": time + 13020})
        elif name == "foto" and a == "foto" and _numeric_arg(b) == 10:
            cues.append({**cue, "source": "images/foto.png", "end": time + 10000})
        elif name == "TinkyScreamer" and a == "on":
            cues.append({**cue, "source": "images/dropimages/image3.png", "end": time + 50})
        elif name == "Tinky" and a == "on":
            cues.append({**cue, "source": "images/tinky.png", "end": time + 600})
        elif name == "PopUp" and a in {"tinky", "dipsy", "lala", "po"}:
            cues.append({**cue, "source": f"images/pop-ups/{a}.png", "end": time + 1000})
        elif name == "Screamers":
            if a == "on":
                screamers = time
            elif a == "off" and screamers is not None:
                # Cycle through all five images so scrubbing to a beat always shows the same one.
                for i, beat in enumerate(_beats_between(sections, screamers, time)):
                    cues.append({"name": name, "time": _step_ms(sections, beat * 4),
                                 "end": min(time, _step_ms(sections, beat * 4 + 4)),
                                 "source": f"images/dropimages/image{i % 5 + 1}.png"})
                screamers = None
    return sorted(cues, key=lambda item: item["time"])


def _psych_health_updates(rules: dict, scripts: set[str], step_ms) -> None:
    health = rules["health"]
    if stage_scenes.SHATAN in scripts:
        source = stage_scenes.SHATAN
        health["updateDrain"] = {
            "sourceSha256": source, "unit": "perSourceUpdate", "amount": .0003, "stopThreshold": .05,
            "startMs": step_ms(515), "endMs": step_ms(1532),
        }
        health["stepReset"] = {
            "sourceSha256": source, "unit": "stepAssignment", "value": 1,
            "windows": [[step_ms(step), step_ms(step + 1)] for step in (400, 1024)],
        }
        health["beatAssignment"] = {
            "sourceSha256": source, "unit": "perBeat", "minimum": .5, "maximum": 1.5,
            "startMs": step_ms(1293), "endMs": step_ms(1530),
            "windows": [[step_ms(step), step_ms(step + 1)] for step in range(1296, 1530, 4)],
        }
        # A crossing timer would also reset health after jumping over the entire step.
        rules.pop("resetHealth", None)
        handled = {"source-update-frequency-drain", "source-beat-random-health", "source-equality-step-resets"}
        remaining = [key for key in health.pop("unhandled", []) if key not in handled]
        if remaining:
            health["unhandled"] = remaining
    if yen_effects.H_FURDEVIL in scripts:
        health["gainGate"] = {
            "sourceSha256": yen_effects.H_FURDEVIL, "unit": "perSourceUpdate", "stopThreshold": .2,
            "domain": [[step_ms(528), True], [step_ms(1040), False], [step_ms(1488), True]],
        }


def convert_psych_chart(data: dict, events_data: Any = None, *, song_id: str | None = None,
                        title: str | None = None, source: str = "<psych-chart>",
                        stage_zoom: float = 1, fixed_center: bool = False,
                        script_hashes: set[str] | None = None, collection: str = "") -> tuple[dict, dict]:
    """Convert one Psych Engine chart (data/<song>/<song>.json) without I/O.

    Translate absolute Psych 1.x lanes to section-relative lanes, normalize
    section durations (sectionBeats/lengthInSteps), translate
    changeBPM sections into the native bpmChanges map, and schedule turns
    and effects from the chart and optional sibling events.json.
    """
    _object(data, source)
    _validate_tree(data, source)
    song_obj = _object(_psych_song(data), f"{source} song")
    absolute_lanes = _psych_v1(song_obj)
    _number(stage_zoom, f"{source} stage.defaultZoom", positive=True)
    bpm = _number(song_obj.get("bpm"), f"{source} song.bpm", positive=True)
    speed = _number(song_obj.get("speed", 2.5), f"{source} song.speed", positive=True)
    song_id = song_id or slugify(str(song_obj.get("song", "song")))
    title = _text(title if title is not None else song_obj.get("song", song_id), f"{source} title")
    player1 = _text(song_obj.get("player1", ""), f"{source} song.player1", empty=True)
    player2 = _text(song_obj.get("player2", ""), f"{source} song.player2", empty=True)

    embedded = _psych_events(song_obj.get("events") or [], f"{source} song.events")
    external_events = []
    if events_data is not None:
        _validate_tree(events_data, f"{source} events")
        external = events_data
        if isinstance(external, dict):
            external_song = external.get("song")
            external = external_song.get("events") if isinstance(external_song, dict) else external.get("events")
        external_events = _psych_events(external, f"{source} events")

    sections_in = _array(song_obj.get("notes"), f"{source} song.notes")
    if not sections_in:
        _fail(source, "Psych chart has no sections")
    out_sections: list[dict] = []
    section_targets = []
    changes: list[dict] = []
    all_rows: list[list] = []
    warnings: list[dict] = []
    current_bpm = bpm
    effective_bpm = bpm
    start_ms = 0.0
    start_step = 0.0
    opponent_notes = 0
    player_notes = 0
    holds = 0
    last_note_ms: Any = 0
    last_sustain_end: Any = 0
    for index, section in enumerate(sections_in):
        where = f"{source} song.notes[{index}]"
        _object(section, where)
        if section.get("sectionBeats") is not None:
            beats = _number(section.get("sectionBeats"), f"{where}.sectionBeats", positive=True)
        elif section.get("lengthInSteps") is not None:
            beats = _number(section.get("lengthInSteps"), f"{where}.lengthInSteps", positive=True) / 4
            _number(beats, f"{where}.sectionBeats", positive=True)
        else:
            beats = 4
        change_flag = section.get("changeBPM") is True
        if change_flag:
            new_bpm = _number(section.get("bpm"), f"{where}.bpm", positive=True)
            if new_bpm != current_bpm:
                changes.append({"startTime": round(start_ms, 3), "bpm": new_bpm})
                if start_ms == 0:
                    effective_bpm = new_bpm
                current_bpm = new_bpm
        must_hit = section.get("mustHitSection") is True
        target = 2 if section.get("gfSection") is True else int(must_hit)
        section_targets.append(_PsychSection(round(start_ms, 3), start_step, current_bpm, target))
        rows: list[list] = []
        for row_index, row in enumerate(_array(section.get("sectionNotes", []), f"{where}.sectionNotes")):
            row_where = f"{where}.sectionNotes[{row_index}]"
            values = _array(row, row_where)
            if len(values) < 3:
                _fail(row_where, "Psych note rows must be [time, lane, sustainMs, optionalType]")
            time = _number(values[0], f"{row_where}[0]", minimum=0)
            lane = _integer(values[1], f"{row_where}[1] (lane)", -1, 7)
            if lane == -1:
                # Psych's older format carries events in the note rows.
                embedded.append({"time": time, "name": _text(values[2], f"{row_where}[2]", empty=True),
                                 "params": values[3:5]})
                continue
            # Psych 1.x always assigns lanes 0..3 to BF. Afternight assigns
            # them to the section owner. Flip banks only in opponent sections.
            if absolute_lanes and not must_hit:
                lane ^= 4
            sustain = _number(values[2], f"{row_where}[2]", minimum=0)
            _number(time + sustain, f"{row_where} sustain end", minimum=0)
            out_row: list = [time, lane, sustain]
            if len(values) > 3 and values[3] is not None:
                out_row.append(_text(values[3], f"{row_where}[3]", empty=True) if isinstance(values[3], str)
                               else str(values[3]))
            rows.append(out_row)
            all_rows.append(out_row)
            is_opponent = (not must_hit and lane < 4) or (must_hit and lane >= 4)
            if is_opponent:
                opponent_notes += 1
            else:
                player_notes += 1
            if sustain > 0:
                holds += 1
            last_note_ms = max(last_note_ms, time)
            last_sustain_end = max(last_sustain_end, time + sustain)
        out_section: dict[str, Any] = {"mustHitSection": must_hit, "sectionBeats": beats,
                                       "sectionNotes": rows, "changeBPM": change_flag, "bpm": current_bpm}
        if isinstance(section.get("altAnim"), bool):
            out_section["altAnim"] = section["altAnim"]
        if isinstance(section.get("gfSection"), bool):
            out_section["gfSection"] = section["gfSection"]
        if type(section.get("typeOfSection")) is int and (not absolute_lanes or section["typeOfSection"] != 0):
            out_section["typeOfSection"] = section["typeOfSection"]
        out_sections.append(out_section)
        start_ms += beats * (60000 / current_bpm)
        start_step += beats * 4
    duration_ms = start_ms
    _number(duration_ms, "total section duration in milliseconds", positive=True)
    events, copies = _merge_events(embedded, external_events)
    scripts = script_hashes or set()
    scripted = _scripted_effects(section_targets, scripts)
    if PIBBY_INTRO_SHA256 in scripts:
        scripted.append((0, ["Set Camera Zoom", 0.8, 0]))
    handled, controls, scene_cues = set(), [], []
    rendered_zoom = []
    if collection:
        adapter = {"yen": yen_effects, "yerman": yerman_effects,
                   "simpgirl": stahen_effects}.get(collection, psych_shortpacks)
        options = {"split_hud": True} if adapter is yerman_effects else {}
        # Only charts with an existing alpha update callback can own a rendered zoom track.
        if adapter is yerman_effects and any(
                (e["name"] == "HUD bye bye" and yerman_effects.H_HUD_BYE in scripts)
                or (e["name"] == "" and e["params"][:1] == ["fadeHUD"] and yerman_effects.H_FUEGOBG in scripts)
                for e in events):
            options["rendered_zoom"] = rendered_zoom
        handled, extra, controls, scene_cues = adapter.compile_track(
            song_obj, events, scripts, stage_zoom, lambda step: _step_ms(section_targets, step), **options)
        for time, group in extra:
            # Native sorting can reverse the two fades used to approximate Sweet Business's opening flash.
            if (time == 0 and adapter is yen_effects and {yen_effects.H_SWEET_HX, yen_effects.CHART_SWEET_BUCK} <= scripts
                    and group == [["Afternight Fade Underlay", 0, 1], ["Afternight Fade Underlay", 10, 0]]):
                group = [["Afternight Flash Underlay", 10, "#000000"]]
            scripted.extend((time, action) for action in group)
    native, local, event_report = _compile_events(events, sections=section_targets, fixed_center=fixed_center,
                                                  stage_zoom=stage_zoom, scripted_effects=scripted,
                                                  scripts=scripts, handled=handled, camera_controls=controls,
                                                  sprite_animations=collection == "aire", rendered_zoom=rendered_zoom)
    if collection in ("otherfloor", "bweswees"):
        native["camEvents"] = psych_shortpacks.directional_camera(native["camEvents"], out_sections, scripts)
    chart: dict[str, Any] = {
        "song": {"song": song_id, "title": title, "bpm": effective_bpm, "speed": speed,
                 "keyCount": 4, "playerKeyCount": 4, "players": 2,
                 "notes": out_sections, **native},
        "sliderVelocities": [{"startTime": 0, "multiplier": 1}],
        "pfnEvents": local,
    }
    if rendered_zoom:
        chart["renderedZoom"] = rendered_zoom
    composer = song_obj.get("composer")
    if isinstance(composer, str) and composer.strip():
        chart["song"]["composer"] = composer
    if changes:
        chart["bpmChanges"] = changes
    raw = embedded + external_events
    duplicates = _duplicate_report(all_rows, raw)
    duplicates["crossFileCopies"] = copies
    if duplicates["noteLanes"]:
        warnings.append({"code": "stacked-notes", "message": "Same-lane simultaneous notes were preserved; native Afternight may coalesce them."})
    if copies:
        warnings.append({"code": "shared-events", "count": len(copies),
                         "message": "Matching events from the chart and events.json are scheduled once."})
    if any(count > 1 for count in Counter(change["startTime"] for change in changes).values()):
        warnings.append({"code": "simultaneous-bpm-changes", "message": "All BPM changes are preserved; the last at a timestamp sets the following tempo."})
    summaries = [
        {"index": 0, "type": 0, "keyCount": 4, "role": "opponent",
         "characters": [player2] if player2 else [], "vocalsSuffix": "", "noteCount": opponent_notes},
        {"index": 1, "type": 1, "keyCount": 4, "role": "player",
         "characters": [player1] if player1 else [], "vocalsSuffix": "", "noteCount": player_notes},
    ]
    report = {
        "source": source, "sourceBpm": bpm, "effectiveBpm": effective_bpm,
        "mediaCues": _media_cues(events, section_targets, scripts),
        "sourceLaneMode": "absolute-player-first" if absolute_lanes else "section-relative",
        "scriptedEffects": len(scripted),
        "stats": {"opponentNotes": opponent_notes, "playerNotes": player_notes, "holds": holds,
                  "lastNoteMs": last_note_ms, "lastSustainEndMs": last_sustain_end,
                  "durationMs": duration_ms, "events": len(events), "cameraCues": len(native["camEvents"]),
                  "nativeEffects": sum(len(group) for _, group in native["events"]),
                  "duplicateTimestampGroups": len(duplicates["noteTimestamps"]),
                  "stackedNoteGroups": len(duplicates["noteLanes"])},
        "eventReport": event_report, "sourceEvents": raw, "duplicates": duplicates,
        "camera": {"fixedCenter": fixed_center, "stageZoom": stage_zoom},
        "sourceStrumLines": summaries, "warnings": warnings,
    }
    def step_ms(step):
        return _step_ms(section_targets, step)

    report["stageChanges"] = stage_scenes.stage_changes(scripts, step_ms, events)
    report["sceneCues"] = scene_cues + stage_scenes.extra_cues(scripts, step_ms, events, duration_ms,
                                                            stage_zoom=stage_zoom)
    report["mergedEvents"] = events
    report["gameplay"] = stage_scenes.gameplay(song_obj, scripts, step_ms)
    _psych_health_updates(report["gameplay"], scripts, step_ms)
    if collection == "simpgirl" and song_obj.get("song", "").casefold() == "bullshit" and stahen_effects.RULE in scripts:
        warnings.append({"code": "stage-silhouette-unported",
                         "message": "Sections 40/56/72/88 tint characters and tween the stage backdrop; notes and HUD stay visible. These stage effects are not yet ported."})
    return chart, report


def _is_psych_pack(source_path: Path) -> bool:
    data_dir = source_path / "data"
    if not data_dir.is_dir():
        return False
    for chart_path in sorted(data_dir.glob("*/*.json")):
        if chart_path.name.casefold() == "events.json":
            continue
        try:
            data = _read_json(chart_path)
        except Exception:
            continue
        song = _psych_song(data)
        if isinstance(song, dict) and isinstance(song.get("notes"), list):
            return True
    return False


def _psych_audio_for_song(audio_dir: Path, song_obj: dict, song_id: str, difficulty_id: str,
                          sources: _Sources, artifacts: dict, warnings: list) -> list[dict]:
    if not audio_dir.is_dir():
        _fail(str(audio_dir), "required Psych audio directory is missing")
    ext_priority = {".ogg": 0, ".mp3": 1, ".wav": 2, ".flac": 3}
    by_stem: dict[str, Path] = {}
    for path in sorted(audio_dir.iterdir(), key=lambda entry: entry.name.casefold()):
        if not path.is_file() or path.suffix.casefold() not in ext_priority:
            continue
        stem = path.stem.casefold()
        current = by_stem.get(stem)
        if current is None or ext_priority[path.suffix.casefold()] < ext_priority[current.suffix.casefold()]:
            if current is not None and current != path:
                warnings.append({"code": "unselected-audio", "message": f"Duplicate audio stem {path.stem!r}; kept {path.name}, ignored {current.name}."})
            by_stem[stem] = path
        else:
            warnings.append({"code": "unselected-audio", "message": f"Duplicate audio stem {path.stem!r}; kept {current.name}, ignored {path.name}."})
    inst_path = next((by_stem[s] for s in sorted(by_stem) if s.startswith("inst")), None)
    if inst_path is None:
        _fail(str(audio_dir), "missing required instrumental (Inst.*) audio")
    selected: dict[str, str] = {inst_path.stem.casefold(): "instrumental"}
    player1 = str(song_obj.get("player1", "")).casefold()
    player2 = str(song_obj.get("player2", "")).casefold()
    player_aliases = {player1, "bf", "boyfriend", "player"} - {""}
    opponent_aliases = {player2, "opponent", "opp", "enemy", "dad"} - {""}
    for stem, path in sorted(by_stem.items()):
        if not stem.startswith("voices"):
            continue
        if stem == "voiceswasted" or (stem == "voices" and {"voices-opponent", "voices-player"} <= by_stem.keys()):
            warnings.append({"code": "alternate-vocals", "message": f"Excluded alternate mix {path.name} to avoid doubled vocals."})
            continue
        suffix = stem[len("voices"):].strip("-_")
        if stem == "voices":
            role = "vocals"
        elif suffix in player_aliases or "player" in suffix:
            role = "player-vocals"
        elif suffix in opponent_aliases or "opponent" in suffix or suffix == "opp":
            role = "opponent-vocals"
        else:
            role = "vocals"
            warnings.append({"code": "unassigned-vocal-stem", "message": f"{path.name} is retained as shared vocals; no unique side binding was found."})
        selected[stem] = role
    needs_voices = song_obj.get("needsVoices", True) is not False
    if needs_voices and len(selected) == 1:
        if sources.add(inst_path)["sha256"] != SINGLE_RECORDINGS.get(song_id):
            _fail(str(audio_dir), "chart needs voices but no vocal stems were found")
        warnings.append({"code": "single-recording", "message": "The chart requests vocals. The release supplies only the verified instrumental."})
    result: list[dict] = []
    for stem, role in sorted(selected.items(), key=lambda item: (item[1] != "instrumental", item[0])):
        path = by_stem[stem]
        entry = sources.add(path)
        destination = f"Audio/{song_id}/{path.name}"
        existing = artifacts.get(destination)
        if existing is not None and existing[1]["sha256"] != entry["sha256"]:
            destination = f"Audio/{song_id}/{difficulty_id}/{path.name}"
            if destination in artifacts and artifacts[destination][1]["sha256"] != entry["sha256"]:
                _fail(str(path), "difficulty audio path collides with different source bytes")
        artifacts[destination] = (path, entry)
        result.append({"name": path.stem, "path": destination, "role": role, "volume": 1,
                       "sha256": entry["sha256"], "bytes": entry["bytes"]})
    return result


def _psych_healthicon(source_path: Path, sources: _Sources, character: str,
                      warnings: list[dict] | None = None) -> str:
    if not character:
        return ""
    chars_dir = source_path / "characters"
    if not chars_dir.is_dir():
        return ""
    wanted = f"{character}.json".casefold()
    for path in chars_dir.iterdir():
        if path.is_file() and path.name.casefold() == wanted:
            entry = sources.add(path)
            try:
                data = _object(sources.json(path), str(path))
            except ImportValidationError as exc:
                raw = path.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                if digest != entry["sha256"]:
                    _fail(str(path), "source changed while being read; retry from a stable pack")
                value = ""
                if digest == "64110dd5551a7bb1b657c5fc28d0b20f7a71f1810f545906401e6aed98aeb639":
                    # Only this reviewed file's root scalar survives malformed nested animation metadata.
                    pairs = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=list)
                    values = [value for key, value in pairs if key == "healthicon"]
                    if values == ["cryp"]:
                        value = values[0]
                if warnings is not None:
                    warning = {"code": "recovered-character-healthicon" if value else "invalid-character-healthicon",
                               "source": path.relative_to(sources.root).as_posix(), "sha256": digest,
                               "message": (f"Recovered only the reviewed root healthicon {value!r}; character JSON remains invalid: {exc}"
                                           if value else f"Character healthicon was not read from invalid JSON: {exc}")}
                    if warning not in warnings:
                        warnings.append(warning)
                return value
            value = data.get("healthicon")
            return _text(value, f"{path} healthicon", empty=True) if isinstance(value, str) else ""
    return ""


def _stage_psych_icons(source_path: Path, sources: _Sources, artifacts: dict, warnings: list[dict], *,
                       framed: bool = False, collection: bool = False,
                       shared_icons: tuple[str, ...] = ()) -> tuple[dict[str, str], dict[str, tuple[int, int]]]:
    icons_map: dict[str, str] = {}
    icon_sizes: dict[str, tuple[int, int]] = {}
    icon_files = sorted((source_path / "images" / "icons").glob("*.png"), key=lambda p: p.name.casefold())
    shared = sources.root / "assets" / "shared" / "images" / "icons"
    icon_files.extend(shared / f"icon-{key}.png" for key in shared_icons)
    seen: set[str] = set()
    for icon_file in icon_files:
        key = re.sub(r"^icon[-_]", "", icon_file.stem, flags=re.IGNORECASE)
        if key.casefold() in seen or not icon_file.is_file():
            continue
        seen.add(key.casefold())
        destination = f"Assets/Icons/{key}.png"
        if framed or collection:
            sources.add(icon_file)
            frame = stage_scenes.icon(icon_file) if collection else _psych_icon_frame(icon_file)
            if frame is None:
                warnings.append({"code": "transparent-icon", "message": f"{icon_file.name} contains no visible pixels."})
                continue
            artifacts[destination] = frame
            icon_sizes[destination] = (150, 150)
        else:
            artifacts[destination] = (icon_file, sources.add(icon_file))
            size = _png_size(icon_file)
            if size is not None:
                icon_sizes[destination] = size
        icons_map[key] = destination
    return icons_map, icon_sizes


def _convert_psych_pack(root: Path, output_path: Path, mod_id: str, *, replace: bool = False,
                        title: str | None = None, version: str | None = None,
                        release: _PsychRelease | None = None, collection: _Collection | None = None,
                        clip_cache: Path | None = None) -> dict:
    if output_path.exists():
        if not replace:
            _fail(str(output_path), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output_path, mod_id)
    sources = _Sources(root)
    source_path = root / collection.folder if collection else root / release.folder if release else root
    pack_key = collection.key if collection else ""
    single_chart = source_path / release.chart if release and release.chart else None
    pack_title = source_path.name
    pack_version = "1"
    pack_author = "Unknown artist"
    pack_description: str | None = None
    pack_json = source_path / "pack.json"
    if pack_json.is_file():
        pack_data = _object(sources.json(pack_json), str(pack_json))
        if isinstance(pack_data.get("name"), str) and pack_data["name"]:
            pack_title = pack_data["name"]
        if isinstance(pack_data.get("version"), str) and pack_data["version"]:
            pack_version = pack_data["version"]
        if isinstance(pack_data.get("author"), str) and pack_data["author"]:
            pack_author = pack_data["author"]
        if isinstance(pack_data.get("description"), str) and pack_data["description"]:
            pack_description = pack_data["description"]
    if collection:
        pack_title = collection.title
        if pack_description == "Description":
            pack_description = None
    if release:
        pack_title = release.title
        pack_author = release.artist
        credits = source_path / "data" / "credits.txt"
        if credits.is_file():
            sources.add(credits)
        if pack_description == "Description":
            pack_description = None
    artifacts: dict[str, Any] = {}
    reports: list[dict] = []
    catalog: list[dict] = []
    countdown_bindings: dict[str, dict] = {}
    warnings: list[dict] = [
        {"code": "scripts-not-executed", "message": "Scripts are inventoried and hashed only. Arbitrary Lua/HScript behavior is not imported or executed."},
        {"code": "psych-format", "message": "The song clock drives camera turns and native effects. The report lists the source events, merged copies and local ports."},
        {"code": "visual-assets-not-imported", "message": "Stages, full character rigs, dialogue, shaders and countdown presentation are omitted. Stage zoom metadata and local healthbar icons are used when available."},
        {"code": "local-only", "message": "Paths refer to local files; this import performs no uploads, publishing, network calls, or score submission."},
    ]
    frenemy = pack_title == "FRENEMY ECHOES OF THE PAST 2.8"
    if collection or release or frenemy:
        warnings[2] = {"code": "stage-adaptation", "message": "Studio uses the supplied art and a timed storyboard. Original shaders and full rigs are omitted."}
    frenemy_credits: dict[str, dict[str, str]] = {}
    credit_template_dest: str | None = None
    if frenemy:
        credit_script = source_path / "custom_events" / "Frenemy Song Credit.lua"
        if credit_script.is_file():
            frenemy_credits = _frenemy_credit_tables(credit_script)
        template = source_path / "images" / "frenemy" / "credits" / "papertemplate.png"
        if template.is_file():
            credit_template_dest = "Assets/Credits/papertemplate.png"
            artifacts[credit_template_dest] = (template, sources.add(template))
    songs_path = (source_path / (collection.audio if collection else "songs")).resolve()
    if not songs_path.is_relative_to(root):
        _fail(str(songs_path), "audio directory must be inside the release")
    audio_dirs = {p.name.casefold(): p for p in songs_path.iterdir() if p.is_dir()} if songs_path.is_dir() else {}
    shared_icons = release.shared_icons if release else ("face",) if pack_key == "yerman" else ()
    icons_map, icon_sizes = _stage_psych_icons(source_path, sources, artifacts, warnings,
                                              framed=bool(release), collection=bool(collection),
                                              shared_icons=shared_icons)
    lower_icons = {name.casefold(): dest for name, dest in icons_map.items()}
    data_dir = source_path / "data"
    data_dirs = {p.name.casefold(): p for p in data_dir.iterdir() if p.is_dir()}
    handler_hashes = {sources.add(path)["sha256"] for folder in (source_path / "custom_events", source_path / "scripts")
                      for path in folder.glob("*") if path.suffix.lower() in SCRIPT_EXTENSIONS and path.is_file()}
    if release and release.song_id == "nocturnal-protocol":
        note_script = source_path / "custom_notetypes/CustardNote.lua"
        if note_script.is_file():
            handler_hashes.add(sources.add(note_script)["sha256"])
    stage_dir = source_path / "stages"
    if pack_key == "simpgirl":
        stage_dir = source_path / "stahenenginegames/sundaynightredemption/stages"
        handler_hashes.update(sources.add(p)["sha256"] for p in source_path.rglob("*.stahen") if p.parent != stage_dir)
    song_ids: set[str] = set()
    for base, song_data_dir in sorted(data_dirs.items()):
        if release and base != release.song_id:
            continue
        chart_files: list[Path] = []
        # Base chart first so song title/icon/audio come from the normal chart,
        # not a variant sitting next to it.
        ordered_paths = [single_chart] if single_chart else sorted(
            song_data_dir.glob("*.json"), key=lambda p: (p.stem.casefold() != base, p.name.casefold()))
        for path in ordered_paths:
            if path.name.casefold() == "events.json":
                continue
            parsed = sources.json(path)
            parsed_song = _psych_song(parsed)
            if isinstance(parsed_song, dict) and isinstance(parsed_song.get("notes"), list):
                chart_files.append(path)
        if not chart_files:
            warnings.append({"code": "directory-without-charts", "song": song_data_dir.name,
                             "message": "No Psych chart JSON was found; this directory was not treated as a song."})
            continue
        song_id = slugify(base)
        if song_id in song_ids:
            _fail(str(song_data_dir), f"song id collision after slug normalization: {song_id}")
        song_ids.add(song_id)
        difficulties: list[dict] = []
        difficulty_ids: set[str] = set()
        song_title: str | None = None
        song_bpm: Any = None
        song_stage = ""
        song_icon_name = ""
        song_icon_dest: str | None = None
        for chart_path in chart_files:
            stem = chart_path.stem
            if stem.casefold() == base:
                difficulty_id = "normal"
            elif stem.casefold().startswith(base + "-"):
                difficulty_id = slugify(stem[len(base) + 1:]) or "normal"
            else:
                difficulty_id = slugify(stem)
            if difficulty_id in difficulty_ids:
                _fail(str(chart_path), f"difficulty id collision: {difficulty_id}")
            difficulty_ids.add(difficulty_id)
            chart_json = sources.json(chart_path)
            song_obj = _object(_psych_song(chart_json), f"{chart_path} song")
            relative_chart = chart_path.relative_to(root).as_posix()
            # Psych resolves audio and external events using SONG.song. Some
            # alternate difficulties are filed under the base song but point
            # to a completely different recording, tempo and event sequence.
            declared = str(song_obj.get("song", "")).strip().casefold()
            resource_key = next((key for key in (declared, declared.replace(" ", "-"), declared.replace("'", "").replace(" ", "-"), base)
                                 if key in audio_dirs), None)
            if resource_key is None:
                warnings.append({"code": "psych-no-audio", "song": song_data_dir.name, "chart": relative_chart,
                                 "message": "No matching songs/ audio folder. Skipped this difficulty."})
                continue
            audio_dir = audio_dirs[resource_key]
            resource_dir = data_dirs.get(resource_key, song_data_dir)
            events_path = resource_dir / "events.json"
            events_data = sources.json(events_path) if events_path.is_file() else None
            sibling_events_path = song_data_dir / "events.json"
            if sibling_events_path.is_file() and sibling_events_path.resolve() != events_path.resolve():
                # Declared-song resolution wins (see above); never inject the
                # chart-folder file, which may belong to another recording.
                try:
                    sibling_data = sources.json(sibling_events_path)
                    sibling_external = sibling_data
                    if isinstance(sibling_external, dict):
                        sibling_song = sibling_external.get("song")
                        sibling_external = sibling_song.get("events") if isinstance(sibling_song, dict) else sibling_external.get("events")
                    sibling_count = len(_psych_events(sibling_external, f"{sibling_events_path} events"))
                    count_text = f"{sibling_count} events"
                except ImportValidationError:
                    count_text = "an unknown number of events"
                warnings.append({"code": "unloaded-sibling-events", "song": song_data_dir.name, "chart": relative_chart,
                                 "message": (f"Chart-folder events.json ({count_text}) was not loaded; external events resolve "
                                             f"by declared song to {events_path.relative_to(root).as_posix()}.")})
            script_hashes = handler_hashes | {sources.add(path)["sha256"] for folder in (resource_dir, resource_dir / "scripts")
                                              for path in folder.glob("*") if path.is_file() and path.suffix.lower() in SCRIPT_EXTENSIONS}
            script_hashes.add(sources.add(chart_path)["sha256"])
            if events_data is not None:
                script_hashes.add(sources.add(events_path)["sha256"])
            fixed_center = FRENEMY_CENTER_SHA256 in script_hashes
            stage = song_obj.get("stage")
            stage_zoom = 1
            if isinstance(stage, str) and stage and _safe_output_name(stage):
                stage_path = stage_dir / f"{stage}.json"
                for ext in sorted(SCRIPT_EXTENSIONS):
                    script = stage_dir / f"{stage}{ext}"
                    if script.is_file():
                        script_hashes.add(sources.add(script)["sha256"])
                if stage_path.is_file():
                    digest = sources.add(stage_path)["sha256"]
                    if digest in STAGE_ZOOM_FIXES:
                        stage_data = {"defaultZoom": STAGE_ZOOM_FIXES[digest]}
                        warnings.append({"code": "stage-json", "message": f"Used the reviewed zoom {stage_data['defaultZoom']} from malformed {stage_path.name}."})
                    else:
                        stage_data = sources.json(stage_path)
                    zoom = _numeric_arg(stage_data.get("defaultZoom")) if isinstance(stage_data, dict) else None
                    if zoom is not None and zoom > 0:
                        stage_zoom = zoom
            chart, report = convert_psych_chart(chart_json, events_data, song_id=song_id, source=relative_chart,
                                               title=release.song_title if release else None,
                                               stage_zoom=stage_zoom, fixed_center=fixed_center,
                                               script_hashes=script_hashes, collection=pack_key)
            rules = gimmick_notes.stage_gimmicks(source_path, chart, sources.files[relative_chart]["sha256"],
                                                sources, artifacts, report["warnings"])
            if rules:
                report["gameplay"]["gimmicks"] = rules
            report["noteInventory"] = gimmick_notes.note_inventory(chart)
            report["audioFolder"] = audio_dir.relative_to(root).as_posix()
            report["eventsFile"] = events_path.relative_to(root).as_posix() if events_data is not None else None
            audio = _psych_audio_for_song(audio_dir, song_obj, slugify(resource_key), difficulty_id,
                                          sources, artifacts, report["warnings"])
            media = []
            for cue in report["mediaCues"]:
                path = source_path / cue["source"]
                if not path.is_file():
                    report["warnings"].append({"code": "missing-event-media", "message": f"Missing {cue['source']}"})
                    continue
                dest = f"Assets/Events/{cue['source']}"
                artifacts[dest] = (path, sources.add(path))
                media.append({**cue, "path": dest})
            chart_name = f"Charts/{song_id}.{difficulty_id}.json"
            countdown_bindings[chart_name] = {"resource": resource_key, "hashes": script_hashes}
            player1 = _text(song_obj.get("player1", ""), f"{chart_path} player1", empty=True)
            player2 = _text(song_obj.get("player2", ""), f"{chart_path} player2", empty=True)

            def _resolve_icon(character: str) -> tuple[str, str | None]:
                declared = _psych_healthicon(source_path, sources, character, report["warnings"])
                name = declared or character
                candidates: list[str] = []
                for candidate in (declared, character):
                    if candidate:
                        candidates.append(candidate)
                        for prefix in ("icon-", "icon_"):
                            if candidate.casefold().startswith(prefix):
                                candidates.append(candidate[len(prefix):])
                destination = next((lower_icons[c.casefold()] for c in candidates if c.casefold() in lower_icons), None)
                if declared and destination is None:
                    warning = {"code": "missing-character-icon", "character": character, "icon": declared,
                               "message": f"No supplied icon file resolved for declared healthicon {declared!r}."}
                    if warning not in report["warnings"]:
                        report["warnings"].append(warning)
                return name, destination

            healthicon = _psych_healthicon(source_path, sources, player2, report["warnings"])
            icon_name_used, icon_dest = _resolve_icon(player2)
            if not healthicon:
                # preserve original fallback name shape when no char json healthicon exists
                icon_name_used = player2

            swap_icons: dict[str, dict[str, Any]] = {}
            for ev in chart.get("pfnEvents", []):
                if ev.get("name") != "Change Character":
                    continue
                params = ev.get("params", [])
                if not isinstance(params, list) or len(params) < 2:
                    continue
                target = _text(params[1], f"{chart_path} Change Character target", empty=True)
                if not target or target.casefold() in swap_icons:
                    continue
                declared = _psych_healthicon(source_path, sources, target, report["warnings"])
                icon_name, dest = _resolve_icon(target)
                if not declared and not dest:
                    # no source-declared mapping and no genuine icon file: leave unresolved
                    continue
                entry: dict[str, Any] = {"character": target, "icon": icon_name}
                if dest is not None:
                    entry["iconPath"] = dest
                    if dest in icon_sizes:
                        entry["iconWidth"], entry["iconHeight"] = icon_sizes[dest]
                swap_icons[target.casefold()] = entry

            if single_chart and not icon_dest:
                icon_name_used = ""
                for row in report["eventReport"]:
                    if row["name"] == "Change Character" and not lower_icons:
                        row.update(status="unsupported", reason="All characters use the same transparent health icon.")
            difficulty: dict[str, Any] = {
                "id": difficulty_id, "name": difficulty_id.title() if release or collection else difficulty_id,
                "chart": chart_name, "audio": audio,
                "stats": report["stats"], "stage": str(song_obj.get("stage", "")) if isinstance(song_obj.get("stage", ""), str) else "",
                "gameplay": report["gameplay"],
                "bpm": chart["song"]["bpm"], "sourceBpm": report["sourceBpm"],
                "eventReport": report["eventReport"], "sourceStrumLines": report["sourceStrumLines"],
                "sourceChars": [{"side": "L", "characters": [player2] if player2 else []},
                                {"side": "R", "characters": [player1] if player1 else []}],
                "source": relative_chart,
                "sourceSha256": sources.files[relative_chart]["sha256"], "warnings": report["warnings"],
            }
            difficulty["title"] = chart["song"]["title"]
            difficulty["artist"] = chart["song"].get("composer", pack_author)
            if "composer" in chart["song"]:
                difficulty["composer"] = chart["song"]["composer"]
            if media:
                difficulty["mediaCues"] = media
            if collection or release or frenemy:
                scene_key = release.song_id if release else pack_key or "frenemy"

                def make_set(stage, cues):
                    return stage_scenes.build(scene_key, source_path, song_id, stage, cues,
                                              artifacts, sources, report["warnings"])

                scene = make_set(difficulty["stage"], report["sceneCues"])
                for cue in media:
                    kind = "sound" if cue["name"] == "Play Sound" else "video" if cue["name"] == "playVideo" else "image"
                    visual = {**cue, "kind": kind}
                    if kind == "sound":
                        visual["end"] = max(report["stats"]["durationMs"], cue["time"] + 1)
                    if cue["name"] == "Screamers":
                        visual.update(opacity=.3, motion=True)
                    elif cue["name"] in ("TinkyScreamer", "PopUp", "Tinky"):
                        visual["motion"] = True
                    scene["cues"].append(visual)
                scene["cues"].sort(key=lambda c: c["time"])
                if report["stageChanges"]:
                    scene["changes"] = report["stageChanges"]
                    targets = dict.fromkeys(c["stage"] for c in scene["changes"])
                    scene["sets"] = {k: make_set(k, []) for k in targets if k != difficulty["stage"].casefold()}
                difficulty["scene"] = scene
            merged_events = report.pop("mergedEvents")
            scene = difficulty.get("scene", {})
            routed_indices = {cue["sourceEventIndex"] for cue in scene.get("cues", []) if "sourceEventIndex" in cue}
            routed_media = Counter((cue["name"], cue["time"]) for cue in scene.get("cues", []) if "name" in cue)
            scene_deliveries = Counter()
            source_noops = Counter()
            omitted_characters = Counter()
            for index, event in enumerate(merged_events):
                key = (event["name"], event["time"])
                staged = index in routed_indices
                if not staged and routed_media[key]:
                    routed_media[key] -= 1
                    staged = True
                if staged:
                    scene_deliveries[event["name"]] += 1
                    if event in chart["pfnEvents"]:
                        chart["pfnEvents"].remove(event)
                elif pack_key == "yerman" and stage_scenes.H_CRYPBG3_STAGE in script_hashes and {
                    "angela": stage_scenes.H_ANGELA_EVENT,
                    "unangela": stage_scenes.H_UNANGELA_EVENT,
                }.get(event["name"]) in script_hashes:
                    omitted_characters[event["name"]] += 1
                    if event in chart["pfnEvents"]:
                        chart["pfnEvents"].remove(event)
                elif pack_key == "yerman" and event["name"] == "Health Bar Transition":
                    handler = source_path / "custom_events/Health Bar Transition.lua"
                    if handler.is_file() and handler.read_bytes() == b"":
                        sources.add(handler)
                        source_noops[event["name"]] += 1
                        if event in chart["pfnEvents"]:
                            chart["pfnEvents"].remove(event)
            for row in report["eventReport"]:
                name = row["name"]
                count = scene_deliveries[name] or source_noops[name] or omitted_characters[name]
                if not count:
                    continue
                route = "scene.cues" if scene_deliveries[name] else "ignored" if omitted_characters[name] else "source-noop"
                routes = Counter(row["deliveries"])
                remaining = count
                for previous_route in ("pfnEvents", "unsupported"):
                    moved = min(routes[previous_route], remaining)
                    routes[previous_route] -= moved
                    remaining -= moved
                routes[route] += count - remaining
                row["deliveries"] = {key: value for key, value in routes.items() if value}
                row["delivery"] = " + ".join(key for key in row["deliveries"] if key != "unsupported")
                row["portTarget"] = "local-runtime"
                if route == "ignored":
                    row.update(status="ignored", delivery="report", portTarget="report",
                               reason="Character sprite overlays are intentionally omitted; this pack uses 3D avatars. Aire Muerto is the only character-sprite exception.")
                elif route == "source-noop":
                    row.update(status="source-noop", reason="The supplied Health Bar Transition.lua is empty; the source has no effect to play.")
                else:
                    row["status"] = "partial-port" if routes["unsupported"] or routes["pfnEvents"] or name in PSYCH_APPROXIMATIONS else "supported-port"
                    row["reason"] = "Source media is staged on the song clock; runtime playback still requires verification."
                    if name in PSYCH_APPROXIMATIONS:
                        row["reason"] += " " + PSYCH_APPROXIMATIONS[name]
                    row["previewMedia"] = any(cue["name"] == name for cue in media)
            for row in report["eventReport"]:
                if row["name"] == "CamZoom Change" and row["status"] == "unsupported" and yerman_effects.H_SONG_CONTRAST in script_hashes:
                    row["reason"] = "The song resets zoom on every update; the relative delta is transient, and an empty amount errors in the source. No sustained delta is emitted."
                elif row["name"] == "zoom out" and pack_key == "yerman":
                    row["reason"] = "No handler for this event was found in the supplied Yerman pack."
                elif row["status"] == "unsupported" and any(cue["name"] == row["name"] for cue in media):
                    row.update(status="preview-only", previewMedia=True, reason="The offline preview plays this media cue; no runtime scene cue was staged.")
            chart_bytes = _json_bytes(chart, compact=bool(release or collection) or _psych_v1(song_obj))
            artifacts[chart_name] = chart_bytes
            difficulty["sha256"] = hashlib.sha256(chart_bytes).hexdigest()
            if icon_name_used:
                difficulty["icon"] = icon_name_used
            if icon_dest is not None:
                difficulty["iconPath"] = icon_dest
                if icon_dest in icon_sizes:
                    difficulty["iconWidth"], difficulty["iconHeight"] = icon_sizes[icon_dest]
            if swap_icons:
                difficulty["swapIcons"] = list(swap_icons.values())
            if not difficulties:
                song_title = chart["song"]["title"]
                song_bpm = chart["song"]["bpm"]
                song_stage = difficulty["stage"]
                song_icon_name = icon_name_used
                song_icon_dest = icon_dest
            difficulties.append(difficulty)
            recording_gaps.annotate_recording(difficulty, chart, report, artifacts)
            report.update(song=song_id, difficulty=difficulty_id, chart=chart_name)
            reports.append(report)
        if not difficulties:
            continue
        song: dict[str, Any] = {"id": song_id, "title": song_title or song_data_dir.name, "artist": pack_author,
                                "bpm": song_bpm, "sourceBpm": song_bpm, "stage": song_stage, "stageImported": "scene" in difficulties[0],
                                "sourceName": song_data_dir.name, "sourceMetadata": difficulties[0]["source"],
                                "difficulties": difficulties, "audio": difficulties[0]["audio"]}
        artists = {difficulty["artist"] for difficulty in difficulties}
        if len(artists) == 1:
            song["artist"] = next(iter(artists))
        if song_icon_name:
            song["icon"] = song_icon_name
        if song_icon_dest is not None:
            song["iconPath"] = song_icon_dest
            if song_icon_dest in icon_sizes:
                song["iconWidth"], song["iconHeight"] = icon_sizes[song_icon_dest]
        if frenemy:
            credit_key = song_id.casefold()
            credit: dict[str, Any] = dict(frenemy_credits.get(credit_key, {}))
            paper = source_path / "images" / "frenemy" / "credits" / f"{credit_key}-paper.png"
            if paper.is_file():
                destination = f"Assets/Credits/{credit_key}-paper.png"
                artifacts[destination] = (paper, sources.add(paper))
                credit["paper"] = destination
            elif credit_template_dest is not None:
                credit["paper"] = credit_template_dest
            if credit:
                song["credits"] = credit
        if pack_key == "aire":
            player1 = ""
            source_chars = difficulties[0].get("sourceChars", [])
            for entry in source_chars:
                if isinstance(entry, dict) and entry.get("side") == "R":
                    chars = entry.get("characters")
                    if isinstance(chars, list) and chars:
                        player1 = str(chars[0])
                        break
            sprite = _aire_sprite_presentation(source_path, song_id, player1, artifacts, sources, warnings)
            if sprite is not None:
                song["presentation"] = {
                    "mode": "sprite-black",
                    "background": "#000000",
                    "hideCharacters": True,
                    "sprites": [sprite],
                }
        catalog.append(song)
    if not catalog:
        _fail(str(source_path), "no importable Psych songs (chart plus matching audio) were found")
    _attach_converted_cutscenes(catalog, artifacts, warnings, clip_cache)
    countdown_skip_key = "frenemy" if frenemy else (collection.key if collection else (release.song_id if release else ""))
    countdown_manifest = _apply_countdown_metadata(
        catalog, root, artifacts, sources, skip_key=countdown_skip_key or None,
        source_root=source_path, difficulty_bindings=countdown_bindings
    )
    scripts = []
    for path in sorted((path for path in source_path.rglob("*") if path.is_file() and path.suffix.casefold() in SCRIPT_EXTENSIONS), key=lambda path: path.relative_to(source_path).as_posix()):
        scripts.append({**sources.add(path), "status": "not-executed", "imported": False})
    mapped = {event["name"] for chart_report in reports for event in chart_report["eventReport"]
              if event["deliveries"].keys() & {"song.camEvents", "song.events"}}
    native_events = sorted(PSYCH_EFFECTS.keys() | PSYCH_CAMERA | mapped)
    manifest: dict[str, Any] = {"schema": SCHEMA, "id": mod_id,
                                "title": _text(title if title is not None else pack_title, "mod title"),
                                "version": _text(version if version is not None else pack_version, "mod version"),
                                "artist": pack_author, "songs": catalog, "scripts": scripts,
                                "report": "import-report.json", "warnings": warnings,
                                "offsetPolicy": {"chartTimes": "milliseconds", "audioStartMs": 0, "afnOffset": "absent"},
                                "eventPolicy": {"native": ["BPM Change (via sections)", "Section camera turns", *native_events],
                                                "supportedPorts": sorted(PSYCH_LOCAL), "supportedScriptCalls": {},
                                                "portedByConverter": native_events,
                                                "unknown": "preserved and reported unsupported"},
                                "provenance": {"sourceFormat": "PsychEngine", "sourcePack": root.name,
                                               "converter": CONVERTER, "converterVersion": CONVERTER_VERSION}}
    if pack_description:
        manifest["description"] = pack_description
    if countdown_manifest is not None:
        manifest["countdown"] = countdown_manifest
    if credit_template_dest is not None:
        manifest["credits"] = {"paperTemplate": credit_template_dest}
    if icons_map:
        manifest["icons"] = icons_map
    # Character name -> healthicon key, for runtime Change Character icon swaps.
    character_icons: dict[str, str] = {}
    chars_dir = source_path / "characters"
    if chars_dir.is_dir():
        for char_file in sorted(chars_dir.glob("*.json"), key=lambda p: p.name.casefold()):
            key = _psych_healthicon(source_path, sources, char_file.stem, warnings)
            if key:
                stripped = re.sub(r"^icon[-_]", "", key, flags=re.IGNORECASE)
                if key.casefold() not in lower_icons and stripped.casefold() in lower_icons:
                    key = stripped
                if (single_chart or collection) and key.casefold() not in lower_icons:
                    continue
                character_icons[char_file.stem.casefold()] = key
    if character_icons:
        manifest["characterIcons"] = character_icons
    pack_icon = source_path / (release.cover if release and release.cover else "pack.png")
    if collection and not pack_icon.is_file():
        cover = next((song["iconPath"] for song in catalog if song.get("iconPath")), None)
        if cover:
            manifest["icon"] = cover
    elif release and catalog[0].get("iconPath") and (not release.cover or not pack_icon.is_file()):
        manifest["icon"] = catalog[0]["iconPath"]
    elif pack_icon.is_file():
        artifacts["Assets/icon.png"] = (pack_icon, sources.add(pack_icon))
        manifest["icon"] = "Assets/icon.png"
    provenance_files = [sources.files[name] for name in sorted(sources.files)]
    manifest["provenance"]["files"] = provenance_files
    manifest["provenance"]["sha256"] = hashlib.sha256(_json_bytes(provenance_files)).hexdigest()
    artifacts["manifest.json"] = _json_bytes(manifest)
    artifacts["import-report.json"] = _json_bytes({"schema": "pfn-import-report/1", "modId": mod_id,
                                                   "charts": reports, "warnings": warnings,
                                                   "summary": {"songs": len(catalog), "charts": len(reports), "scriptsNotExecuted": len(scripts),
                                                               "opponentNotes": sum(row["stats"]["opponentNotes"] for row in reports),
                                                               "playerNotes": sum(row["stats"]["playerNotes"] for row in reports)}})
    _write_output(output_path, artifacts, mod_id, replace=replace)
    return manifest


def _codename_health_opponent_icon(source_path: Path, sources: _Sources,
                                  chart: dict, hashes: set[str]) -> str | None:
    if stage_scenes.H_FNF_DRAIN not in hashes:
        return None
    opponents = [line for line in chart.get("strumLines", []) if line.get("type") == 0]
    characters = opponents[0].get("characters", []) if opponents else []
    if not characters or not isinstance(characters[0], str):
        _fail("source health", "FNF drain requires the original opponent character XML")
    relative = f"data/characters/{characters[0]}.xml"
    if not _safe_output_name(relative):
        _fail("source health", "opponent character XML must be inside the source pack")
    path = source_path / relative
    entry = sources.add(path)
    root = stage_scenes._xml(path, sources)
    if _sha256(path) != entry["sha256"]:
        _fail(str(path), "source changed while being read; retry from a stable pack")
    return root.get("icon", "")


def convert_pack(source: str | Path, output: str | Path, mod_id: str, *, replace: bool = False,
                 title: str | None = None, version: str | None = None, clip_cache: Path | None = None) -> dict:
    """Build an import transactionally; --replace accepts only verified own output."""
    if not isinstance(mod_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", mod_id) or mod_id in WINDOWS_RESERVED:
        _fail("mod id", "use a portable lowercase id containing letters, digits, '-' or '_'")
    source_path = Path(source).expanduser()
    output_path = Path(output).expanduser()
    if _is_link(source_path) or _is_link(output_path):
        _fail("paths", "source and output must not be links")
    source_path = source_path.resolve()
    output_path = output_path.resolve()
    if source_path == output_path or source_path.is_relative_to(output_path) or output_path.is_relative_to(source_path):
        _fail("paths", "source and output must not overlap; input files are never overwritten")
    if clip_cache is not None:
        clip_cache = clip_cache.resolve()
        if any(clip_cache.is_relative_to(p) or p.is_relative_to(clip_cache) for p in (source_path, output_path)):
            _fail("paths", "cutscene cache must be separate from the source and pack")
    for collection in COLLECTIONS:
        folder = source_path / collection.folder
        if (folder / collection.marker).is_file():
            if _is_link(folder) or not folder.resolve().is_relative_to(source_path):
                _fail(str(folder), "expected a mod directory inside the release")
            return _convert_psych_pack(source_path, output_path, mod_id, replace=replace, title=title,
                                       version=version, collection=collection, clip_cache=clip_cache)
    for release in ONESHOTS:
        folder = source_path / release.folder
        marker = release.chart or f"data/{release.song_id}/{release.song_id}.json"
        if release.chart and source_path.name.casefold() == folder.name.casefold() and (source_path / marker).is_file():
            folder = source_path
            release = release._replace(folder=".")
        if (folder / marker).is_file():
            if not folder.resolve().is_relative_to(source_path) or _is_link(folder):
                _fail(str(folder), "expected a mod directory inside the release")
            return _convert_psych_pack(source_path, output_path, mod_id, replace=replace, title=title,
                                       version=version, release=release, clip_cache=clip_cache)
    if _is_psych_pack(source_path):
        return _convert_psych_pack(source_path, output_path, mod_id, replace=replace, title=title, version=version,
                                   clip_cache=clip_cache)
    kora = (source_path / "assets/data/stages/kora we.xml").is_file()
    if kora:
        assets = source_path / "assets"
        if _is_link(assets):
            _fail(str(assets), "expected an ordinary assets folder")
        source_path = assets
    songs_path = source_path / "songs"
    if not songs_path.is_dir():
        _fail(str(source_path), "expected a Codename pack root containing songs/")
    for path in source_path.rglob("*"):
        if _is_link(path):
            _fail(str(path), "linked source files/directories are unsupported")
    if output_path.exists():
        if not replace:
            _fail(str(output_path), "output already exists; use --replace only for an unchanged importer-owned output")
        _validate_owned_output(output_path, mod_id)
    sources = _Sources(source_path)
    pack_meta = _pack_metadata(source_path, sources)
    if kora:
        pack_meta["title"] = "Vs Kora"
        roster = source_path / "data/config/freeplaySonglist.txt"
        sources.add(roster)
        if {s.strip().casefold() for s in roster.read_text("utf-8-sig").splitlines() if s.strip()} != KORA_SONGS:
            _fail(str(roster), "unexpected Vs Kora freeplay song list")
        sources.add(source_path / "data/stages/kora we.xml")
    artifacts: dict[str, Any] = {}
    reports = []
    catalog = []
    warnings = [
        {"code": "scripts-not-executed", "message": "Scripts are inventoried and hashed only. Arbitrary Haxe/HScript/Lua behavior is not imported or executed."},
        {"code": "visual-assets-not-imported", "message": "Stages, full character rigs, dialogue, and shaders are not installed; stage/character names are provenance only. Song healthbar icons and the countdown-gf atlas/sounds are imported as local assets."},
        {"code": "runtime-events-required", "message": "The song clock drives camera turns and native effects. Stage callbacks in pfnEvents are counted without running any pack scripts."},
        {"code": "local-only", "message": "Paths refer to local files; this import performs no uploads, publishing, network calls, or score submission."},
    ]
    camera_path = songs_path / "camera.hx"
    if kora:
        warnings[1] = {"code": "stage-adaptation", "message": "Studio layers the four supplied Kora sprites. Positions use (700, 500) as the camera origin."}
    linear_pan = camera_path.is_file() and sources.add(camera_path)["sha256"] == GUMBALLS_CAMERA_SHA256
    global_script_hashes = {sources.add(path)["sha256"] for path in songs_path.iterdir()
                            if path.is_file() and path.suffix.casefold() in SCRIPT_EXTENSIONS}
    if linear_pan:
        warnings[1] = {"code": "stage-adaptation", "message": "Rehearsal uses scenery layers from the stage XML. Performers are excluded."}
    song_ids = set()
    for song_dir in sorted((path for path in songs_path.iterdir() if path.is_dir()), key=lambda path: path.name.casefold()):
        if kora and song_dir.name.casefold() not in KORA_SONGS:
            continue
        charts_dir = song_dir / "charts"
        if not charts_dir.is_dir():
            warnings.append({"code": "directory-without-charts", "song": song_dir.name, "message": "No charts/ directory; this directory was not treated as a song."})
            continue
        chart_paths = sorted((path for path in charts_dir.iterdir() if path.is_file() and path.suffix.casefold() == ".json"), key=lambda path: path.name.casefold())
        if not chart_paths:
            _fail(str(charts_dir), "no difficulty JSON charts were found")
        metadata_path = song_dir / "meta.json"
        metadata = _object(sources.json(metadata_path), str(metadata_path))
        if "bpm" not in metadata:
            _fail(str(metadata_path), "missing required bpm")
        bpm = _number(metadata["bpm"], f"{metadata_path}.bpm", positive=True)
        song_id = slugify(song_dir.name)
        if song_id in song_ids:
            _fail(str(song_dir), f"song id collision after slug normalization: {song_id}")
        song_ids.add(song_id)
        song_title = _text(metadata.get("displayName", metadata.get("name", song_dir.name)), f"{song_dir.name} title")
        artist = _text(metadata.get("artist", pack_meta["author"]), f"{song_dir.name} artist")
        song = {"id": song_id, "title": song_title, "artist": artist, "bpm": bpm, "sourceBpm": bpm,
                "stage": "", "stageImported": False, "sourceName": song_dir.name,
                "sourceMetadata": metadata_path.relative_to(source_path).as_posix(),
                "difficulties": [], "audio": []}
        external_events = None
        events_path = song_dir / "events.json"
        if events_path.is_file():
            external_data = sources.json(events_path)
            external_events = _array(external_data.get("events") if isinstance(external_data, dict) else external_data, str(events_path))
        difficulty_ids = set()
        for chart_path in chart_paths:
            difficulty_id = slugify(chart_path.stem)
            if difficulty_id in difficulty_ids:
                _fail(str(chart_path), f"difficulty id collision: {difficulty_id}")
            difficulty_ids.add(difficulty_id)
            source_chart = _object(sources.json(chart_path), str(chart_path))
            relative_chart = chart_path.relative_to(source_path).as_posix()
            stage = _text(source_chart.get("stage", ""), f"{relative_chart} stage", empty=True)
            stage_script = source_path / "data/stages/tank.hx"
            script_hashes = set(global_script_hashes)
            if stage == "tank" and stage_script.is_file():
                script_hashes.add(sources.add(stage_script)["sha256"])
            health_opponent_icon = _codename_health_opponent_icon(source_path, sources, source_chart, script_hashes)
            chart, report = convert_chart(source_chart, metadata, song_id=song_id, title=song_title,
                                          position_origin=(700, 500) if kora else None,
                                          source=relative_chart, extra_events=external_events, linear_pan=linear_pan,
                                          script_hashes=script_hashes, opponent_icon=health_opponent_icon)
            if not song["difficulties"]:
                song["stage"] = stage
                song["bpm"] = chart["song"]["bpm"]
            audio = _audio_for_song(song_dir, metadata, source_chart["strumLines"], song_id,
                                    difficulty_id,
                                    sources, artifacts, report["warnings"])
            chart_name = f"Charts/{song_id}.{difficulty_id}.json"
            chart_bytes = _json_bytes(chart, compact=kora)
            artifacts[chart_name] = chart_bytes
            difficulty = {"id": difficulty_id, "name": chart_path.stem, "chart": chart_name,
                          "audio": audio, "stats": report["stats"], "stage": stage, "gameplay": report["gameplay"],
                          "bpm": chart["song"]["bpm"], "sourceBpm": bpm,
                          "eventReport": report["eventReport"], "sourceStrumLines": report["sourceStrumLines"],
                          "sourceChars": [{"side": ("L" if line["type"] == 0 else "R") if index < 2 else "GF",
                                           "characters": line.get("characters", [])}
                                          for index, line in enumerate(source_chart["strumLines"])],
                          "source": relative_chart, "sha256": hashlib.sha256(chart_bytes).hexdigest(),
                          "sourceSha256": sources.files[relative_chart]["sha256"], "warnings": report["warnings"]}
            song["difficulties"].append(difficulty)
            if kora:
                difficulty["name"] = difficulty_id.title()
                difficulty["scene"] = stage_scenes.build("kora", source_path, song_id, stage, [], artifacts,
                                                        sources, report["warnings"])
                song["stageImported"] = True
            elif linear_pan and stage in stage_scenes.GUMBALL_LAYERS and (source_path / "data/stages" / f"{stage}.xml").is_file():
                difficulty["scene"] = stage_scenes.gumball_scene(source_path, stage, artifacts, sources, report["sourceEvents"])
                song["stageImported"] = True
            if "icon" in metadata:
                song["icon"] = difficulty["icon"] = _text(metadata["icon"], f"{metadata_path} icon")
            if not song["audio"]:
                song["audio"] = audio
            report["noteInventory"] = gimmick_notes.note_inventory(chart)
            recording_gaps.annotate_recording(difficulty, chart, report, artifacts)
            report.update(song=song_id, difficulty=difficulty_id, chart=chart_name)
            reports.append(report)
        declared = metadata.get("difficulties")
        if declared is not None:
            declared_ids = {slugify(_text(item, str(metadata_path))) for item in _array(declared, str(metadata_path))}
            if declared_ids != difficulty_ids:
                warnings.append({"code": "difficulty-metadata-mismatch", "song": song_id,
                                 "message": "Catalog uses actual chart files; metadata difficulty declarations differ.",
                                 "declared": sorted(declared_ids), "found": sorted(difficulty_ids)})
        catalog.append(song)
    if not catalog:
        _fail(str(songs_path), "no importable songs were found")
    scripts = []
    for path in sorted((path for path in source_path.rglob("*") if path.is_file() and path.suffix.casefold() in SCRIPT_EXTENSIONS), key=lambda path: path.relative_to(source_path).as_posix()):
        scripts.append({**sources.add(path), "status": "not-executed", "imported": False})
    manifest = {"schema": SCHEMA, "id": mod_id,
                "title": _text(title if title is not None else pack_meta["title"], "mod title"),
                "version": _text(version if version is not None else pack_meta["version"], "mod version"),
                "artist": pack_meta["author"], "songs": catalog, "scripts": scripts,
                "report": "import-report.json", "warnings": warnings,
                "offsetPolicy": {"chartTimes": "milliseconds", "audioStartMs": 0, "afnOffset": "absent"},
                "eventPolicy": {"native": ["BPM Change", "Camera Movement", *sorted(CODENAME_EFFECTS)],
                                "supportedPorts": [], "supportedScriptCalls": {},
                                "countedNoops": {"beatSwitch": ["0", "1", "2", "3", "4"], "tankShoot": [""]},
                                "portedByConverter": ["Camera Movement", *sorted(CODENAME_EFFECTS)],
                                "unknown": "preserved and reported unsupported"},
                "provenance": {"sourceFormat": "Codename", "sourcePack": source_path.name,
                               "converter": CONVERTER, "converterVersion": CONVERTER_VERSION}}
    if pack_meta.get("description"):
        manifest["description"] = pack_meta["description"]
    if kora:
        for field in ("native", "portedByConverter"):
            manifest["eventPolicy"][field].extend(["Camera Position", "Camera Flash"])
        icon_path = source_path / "images/icons/kora pendeja/icon.png"
        if icon_path.is_file():
            sources.add(icon_path)
            frame = stage_scenes.icon(icon_path)
            if frame:
                dest = "Assets/Icons/kora.png"
                artifacts[dest] = frame
                manifest.update(icon=dest, icons={"kora pendeja": dest})
                for song in catalog:
                    for item in [song, *song["difficulties"]]:
                        item.update(iconPath=dest, iconWidth=150, iconHeight=150)
    icon_name = pack_meta.get("icon", "icon.png").replace("\\", "/")
    if not _safe_output_name(icon_name):
        _fail("pack icon", "expected a relative path inside the source pack")
    icon_path = source_path / icon_name
    if icon_path.is_file():
        destination = f"Assets/icon{icon_path.suffix.lower()}"
        artifacts[destination] = (icon_path, sources.add(icon_path))
        manifest["icon"] = destination
    # Character head icons from the UI/icons atlas (the images/UI/healthbars
    # PNGs are bar frames, not heads). Crop each character's first frame to a
    # standalone PNG; the loader picks per song by metadata icon, then by
    # opponent character name.
    icons_atlas_png = source_path / "images" / "UI" / "icons.png"
    icons_atlas_xml = source_path / "images" / "UI" / "icons.xml"
    icon_sizes: dict[str, tuple[int, int]] = {}
    if icons_atlas_png.is_file() and icons_atlas_xml.is_file():
        atlas_entry = sources.add(icons_atlas_png)
        sources.add(icons_atlas_xml)
        try:
            atlas_xml_text = icons_atlas_xml.read_text(encoding="utf-8", errors="strict")
            cropped_icons = _crop_icon_frames(icons_atlas_png.read_bytes(), atlas_xml_text)
        except (OSError, UnicodeDecodeError):
            cropped_icons = {}
        icons_map: dict[str, str] = {}
        for stem in sorted(cropped_icons, key=str.casefold):
            destination = f"Assets/Icons/{stem}.png"
            artifacts[destination] = cropped_icons[stem]
            icons_map[stem] = destination
            icon_sizes[destination] = _png_size_from_bytes(cropped_icons[stem]) or (150, 150)
        _ = atlas_entry
        if icons_map:
            manifest["icons"] = icons_map
            lower_icons = {name.casefold(): dest for name, dest in icons_map.items()}
            for song in catalog:
                candidates: list[str] = []
                if isinstance(song.get("icon"), str):
                    candidates.append(song["icon"])
                for difficulty in song.get("difficulties", []):
                    for side_entry in difficulty.get("sourceChars", []):
                        if side_entry.get("side") == "L":
                            characters = side_entry.get("characters", [])
                            if characters:
                                candidates.append(str(characters[0]))
                    break
                resolved = next((lower_icons[c.casefold()] for c in candidates if c.casefold() in lower_icons), None)
                if resolved is not None:
                    song["iconPath"] = resolved
                    if resolved in icon_sizes:
                        song["iconWidth"], song["iconHeight"] = icon_sizes[resolved]
                    for difficulty in song.get("difficulties", []):
                        difficulty["iconPath"] = resolved
                        if resolved in icon_sizes:
                            difficulty["iconWidth"], difficulty["iconHeight"] = icon_sizes[resolved]
    # Pack countdown art/sounds (e.g. Kora ready/set/go + intro sounds) and
    # per-song skip overrides sourced from scripts.
    codename_countdown = _apply_countdown_metadata(
        catalog, source_path, artifacts, sources,
        skip_key="kora" if kora else None,
    )
    if codename_countdown is not None:
        manifest["countdown"] = codename_countdown
    # Countdown-gf presentation (atlas + sounds). The pack's HScript is not
    # executed; only its already-authored atlas frames and sounds are copied,
    # with SubTexture prefixes remapped for Afternight's countdown sprite.
    countdown_png = source_path / "images" / "characters" / "countdown" / "gf.png"
    countdown_xml = source_path / "images" / "characters" / "countdown" / "gf.xml"
    countdown_sounds = source_path / "sounds" / "countdon"
    sound_files = {label: countdown_sounds / filename for label, filename in
                   (("three", "3.ogg"), ("two", "2.ogg"), ("one", "1.ogg"), ("go", "go.ogg"))}
    if "countdown" not in manifest and countdown_png.is_file() and countdown_xml.is_file() and all(p.is_file() for p in sound_files.values()):
        artifacts["Assets/Countdown/gf.png"] = (countdown_png, sources.add(countdown_png))
        artifacts["Assets/Countdown/gf.xml"] = (countdown_xml, sources.add(countdown_xml))
        xml_text = countdown_xml.read_text(encoding="utf-8", errors="strict")
        artifacts["Assets/Countdown/gf-afternight.xml"] = _afternight_countdown_xml(xml_text).encode("utf-8")
        cropped_steps = _crop_icon_frames(countdown_png.read_bytes(), xml_text)
        # The go animation starts still holding the "1" sign (go0001); use a
        # later frame where the GO! sign is actually up for the static step.
        go_match = re.search(r'<SubTexture\s+[^>]*name="go0005"[^>]*/>', xml_text)
        if go_match:
            go_tag = go_match.group(0).replace('name="go0005"', 'name="go0001"')
            go_cropped = _crop_icon_frames(countdown_png.read_bytes(), go_tag)
            if "go" in go_cropped:
                cropped_steps["go"] = go_cropped["go"]
        countdown_manifest: dict[str, Any] = {
            "atlas": "Assets/Countdown/gf.png",
            "xml": "Assets/Countdown/gf.xml",
            "afternightXml": "Assets/Countdown/gf-afternight.xml",
            "sounds": {},
            "note": "countdownStuff.hx was not executed; its gf atlas/sounds are presented through Afternight's countdown steps.",
        }
        for label, sound_path in sound_files.items():
            destination = f"Assets/Countdown/sounds/{sound_path.name}"
            artifacts[destination] = (sound_path, sources.add(sound_path))
            countdown_manifest["sounds"][label] = destination
        # Capture every step into one bigger same-size box without moving
        # the characters: pad each full frame by a uniform margin into a
        # common canvas larger than the biggest frame. Every step PNG ends
        # up identical in dimensions, and each frame's pixels stay exactly
        # where they were in the source frame relative to one another.
        decoded_steps: dict[str, tuple[int, int, bytearray]] = {}
        for label, data in cropped_steps.items():
            dec = _read_png_rgba(data)
            if dec is not None:
                decoded_steps[label] = dec
        if decoded_steps:
            pad = 96
            common_w = max(w for w, _h, _p in decoded_steps.values()) + pad * 2
            common_h = max(h for _w, h, _p in decoded_steps.values()) + pad * 2
            for label, (w, h, pixels) in decoded_steps.items():
                canvas = bytearray(common_w * common_h * 4)
                for row in range(h):
                    src = row * w * 4
                    dst = ((row + pad) * common_w + pad) * 4
                    canvas[dst:dst + w * 4] = pixels[src:src + w * 4]
                cropped_steps[label] = _write_png_rgba(common_w, common_h, bytes(canvas))
        steps_map: dict[str, str] = {}
        for label in ("three", "two", "one", "go"):
            if label in cropped_steps:
                destination = f"Assets/Countdown/steps/{label}.png"
                artifacts[destination] = cropped_steps[label]
                steps_map[label] = destination
        if steps_map:
            countdown_manifest["steps"] = steps_map
        manifest["countdown"] = countdown_manifest
    provenance_files = [sources.files[name] for name in sorted(sources.files)]
    manifest["provenance"]["files"] = provenance_files
    manifest["provenance"]["sha256"] = hashlib.sha256(_json_bytes(provenance_files)).hexdigest()
    artifacts["manifest.json"] = _json_bytes(manifest)
    artifacts["import-report.json"] = _json_bytes({"schema": "pfn-import-report/1", "modId": mod_id,
                                                  "charts": reports, "warnings": warnings,
                                                  "summary": {"songs": len(catalog), "charts": len(reports), "scriptsNotExecuted": len(scripts),
                                                              "opponentNotes": sum(row["stats"]["opponentNotes"] for row in reports),
                                                              "playerNotes": sum(row["stats"]["playerNotes"] for row in reports)}})
    _write_output(output_path, artifacts, mod_id, replace=replace)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    convert = commands.add_parser("convert", help="convert a Codename or Psych pack without running its scripts")
    convert.add_argument("pack", type=Path)
    convert.add_argument("--output", type=Path, required=True)
    convert.add_argument("--id", dest="mod_id", required=True)
    convert.add_argument("--title")
    convert.add_argument("--version")
    convert.add_argument("--replace", action="store_true", help="replace only verified, unchanged output owned by this importer")
    args = parser.parse_args(argv)
    try:
        manifest = convert_pack(args.pack, args.output, args.mod_id, replace=args.replace,
                                title=args.title, version=args.version)
    except (ImportValidationError, OSError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 2
    chart_count = sum(len(song["difficulties"]) for song in manifest["songs"])
    print(f"Imported {len(manifest['songs'])} songs / {chart_count} charts to {args.output}")
    print(f"Manifest: {args.output / 'manifest.json'} ({SCHEMA}); review {args.output / 'import-report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
