"""Bind reviewed note behavior to converted rows without evaluating mod scripts."""

from __future__ import annotations

import hashlib
import io
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

from PIL import Image

if __package__:
    from . import stage_scenes, yen_effects
else:
    import stage_scenes, yen_effects


NOCTURNAL_CHART = "505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a"
CUSTARD_IMAGE = "Assets/Notes/CustardNote.png"
CUSTARD_PNG = "4a81dc511ddb8661d8b017fc1fcbae3cc534e6973bd2b0d8b0bcf5682152ab72"
CUSTARD_XML = "65ab80a08b80aeb1325e2b447d3ebb1e14b00399e848e261f09c7ddb85dd0b84"

_CHARTS = {
    "nocturnal-protocol": {NOCTURNAL_CHART},
    "mesmerized": {"c7119ae2f60f9364c33879cd24934e4784c526d770f6ac3c14b1ffee4782b998"},
    "blueballed": {
        "8e7da24a4c3778b56c787029b57ec436e1f220b1e40a0a945477cba8afba5108",
        "649fd558651b9b108a3e3a11602e40d1ba6137cd0186c1b2013774929fb993b1",
        "08a10594dc0a2a88f38d30a491845cd70533869e01c8e07061432fc4b0d6c8f5",
    },
    "asylum": {"30ded999fa318bd7d4ecd945a89b7cff1028f9a91afc1d7a0cc099118fa68f22"},
    "am2-00": {"5955dfa3cdd96f4362672aef0923652304105564aebb2028b905abe7c7c87725"},
    "deadair70l": {"4c96dca5a987711e33135b6fa026e75e392878046ba76b001fb964f2c42c3d0a"},
    "sholyfuckimgonnashum": {"a66249d9f3abe2a830ba5e050ff2e296658bdaa415fe6ccde110800ae234b108"},
}

_HANDLERS = {
    "nocturnal-protocol": [
        ("custom_notetypes/CustardNote.lua", stage_scenes.CUSTARD, {
            "CustardNote": {"kind": "collect", "side": "player", "headsOnly": True, "scale": 0.7,
                            "noAnimation": True, "isSustainNote": False, "feedbackMs": 2000},
        }),
    ],
    "mesmerized": [
        ("custom_notetypes/SwicthYtrolled.lua", "ad58fe18c5af9ebb31983525515dec68189031a341f0db40face2bd03dd8f068", {
            "SwicthYtrolled": {"kind": "motion", "side": "both", "offsetY": -360, "angle": -360,
                               "returnMs": 950, "rate": 6, "maxRatio": 1,
                               "holdReturnMs": 850, "holdPolicy": "followHead"},
        }),
        ("custom_notetypes/GoFasttrolled.lua", "36bc91ea08fd84fc3d1824f1c390218368e4a8d569b019906ca2b7764b78bc02", {
            "GoFasttrolled": {"kind": "motion", "side": "both", "offsetY": 4160, "angle": 0,
                              "returnMs": 900, "rate": 10, "maxRatio": 4,
                              "holdReturnMs": 1000, "holdPolicy": "followHead"},
        }),
    ],
    "blueballed": [
        ("custom_notetypes/alt2.lua", "407d8e3ee58e4ca18d0bc3ea149af9a9a144f514b3d143f5eb5dbd7b90264b3b", {
            "alt2": {"kind": "singer", "side": "opponent", "singer": "dad", "animSuffix": "-alt2",
                     "headsOnly": False, "force": True},
        }),
    ],
    "asylum": [
        ("data/asylum/script.hx", yen_effects.H_ASYLUM_SCRIPT_HX, {
            name: {"kind": "singer", "side": "player", "singer": singer, "cameraOffset": offset,
                   "noAnimation": True, "noMissAnimation": True, "headsOnly": False,
                   "holdPolicy": "preferHoldAnimation"}
            for name, singer, offset in (("GF Sing", "coppa", [150, -150]), ("GRIM Sing", "grim", [-400, 0]),
                                         ("Kokorate Sing", "kokorate", [-350, 0]))
        }),
    ],
    "am2-00": [
        ("data/am2-00/script.lua", "62f2d5d3c96dec9803af74d49ab717d5741aca55eb40f75186093b69a8b6a29d", {
            "No Animation": {"kind": "singer", "side": "opponent", "singer": "Yellow", "idleMs": 500,
                             "alpha": 0.3, "headsOnly": False},
            "GF Sing": {"kind": "appearance", "side": "opponent", "alpha": 0.3, "headsOnly": False},
        }),
    ],
    "deadair70l": [
        ("data/deadair70L/notes script.lua", "a6548fd4d3b49efb5df8c37a796e8fb18e4d7ef7f74e3f5bf270b3494997d621", {
            "No Animation": {"kind": "appearance", "side": "player", "alpha": 1, "headsOnly": False},
        }),
    ],
    "sholyfuckimgonnashum": [
        ("data/sholyfuckimgonnashum/JJ.lua", "b0f1ef9cd07596efa85c0316c4ffc0e4ddafade421b7c80021096229c99a6777", {
            "No Animation": {"kind": "singer", "side": "opponent", "singer": "JJ", "headsOnly": False},
        }),
    ],
}


def _rows(chart):
    for section in chart["song"]["notes"]:
        for row in section["sectionNotes"]:
            player = (row[1] < 4) == section["mustHitSection"]
            yield row[3] if len(row) > 3 else None, player, row


def note_inventory(chart: dict) -> list[dict]:
    """Count heads and positive lengths before native stacking or sustain expansion."""
    by_type = {}
    for name, player, row in _rows(chart):
        if name not in by_type:
            by_type[name] = {"type": name, "heads": 0, "playerHeads": 0, "opponentHeads": 0, "holds": 0}
        entry = by_type[name]
        entry["heads"] += 1
        entry["playerHeads" if player else "opponentHeads"] += 1
        entry["holds"] += int(row[2] > 0)
    return list(by_type.values())


def _reviewed_file(root, relative, digest, sources, warnings):
    path = root / relative
    if path.is_file() and sources.add(path)["sha256"] == digest:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest:
            return data
    warnings.append({"code": "gimmick-source-unreviewed", "source": relative,
                     "message": f"Missing or changed {relative}. Skipped its note rules."})
    return None


def _custard_head(png: bytes, xml: bytes) -> Image.Image:
    # The XML names a nonexistent custardnote.png. The script loads images/custard.png.
    atlas = ET.fromstring(xml)
    frames = []
    for color in ("purple", "blue", "green", "red"):
        frame, = atlas.findall(f"SubTexture[@name='{color}0000']")
        frames.append(tuple(int(frame.attrib[key]) for key in
                            ("x", "y", "width", "height", "frameX", "frameY", "frameWidth", "frameHeight")))
    if len(set(frames)) != 1:
        raise ValueError("Custard directions no longer share one frame")
    x, y, w, h, dx, dy, width, height = frames[0]
    with Image.open(io.BytesIO(png)) as sheet:
        if not (0 <= x < x + w <= sheet.width and 0 <= y < y + h <= sheet.height):
            raise ValueError("Custard head lies outside its atlas")
        crop = sheet.crop((x, y, x + w, y + h)).convert("RGBA")
    # The leftmost column overhangs the 152 px canvas by one transparent pixel.
    box = crop.getbbox()
    if not box or not (dx <= box[0] and dy <= box[1] and box[2] <= dx + width and box[3] <= dy + height):
        raise ValueError("Missing or clipped Custard head")
    canvas = Image.new("RGBA", (width, height))
    canvas.paste(crop, (-dx, -dy))
    return canvas


def _stage_custard(root, chart, sources, artifacts, warnings):
    targets = [[row[0], row[1] % 4] for name, player, row in _rows(chart)
               if name == "CustardNote" and player and row[2] == 0]
    if len(targets) != 10 or len({tuple(target) for target in targets}) != 10:
        warnings.append({"code": "custard-targets", "message": "Expected ten distinct player taps for CustardNote."})
        return None
    png = _reviewed_file(root, "images/custard.png", CUSTARD_PNG, sources, warnings)
    xml = _reviewed_file(root, "images/custard.xml", CUSTARD_XML, sources, warnings)
    if png is None or xml is None:
        return None
    head = _custard_head(png, xml)
    image = stage_scenes._png(head)
    if CUSTARD_IMAGE in artifacts and artifacts[CUSTARD_IMAGE] != image:
        raise ValueError(f"Conflicting note asset at {CUSTARD_IMAGE}")
    artifacts[CUSTARD_IMAGE] = image
    return {"headImage": CUSTARD_IMAGE, "headWidth": head.width, "headHeight": head.height,
            "headSha256": hashlib.sha256(image).hexdigest(), "targets": sorted(targets)}


def stage_gimmicks(source_path: Path, chart: dict, source_sha256: str, sources, artifacts: dict,
                   warnings: list) -> dict:
    """Return gameplay.gimmicks keyed by the exact fourth field of the converted rows."""
    song_id = chart["song"]["song"]
    if song_id not in _CHARTS:
        return {}
    inventory = {entry["type"]: entry for entry in note_inventory(chart)}
    result = {}
    for relative, digest, rules in _HANDLERS[song_id]:
        names = [name for name in rules if name in inventory]
        if not names:
            continue
        if source_sha256 not in _CHARTS[song_id]:
            warnings.append({"code": "gimmick-chart-unreviewed", "message": f"Skipped note rules for changed {song_id} chart."})
            return {}
        if _reviewed_file(source_path, relative, digest, sources, warnings) is None:
            continue
        for name in names:
            rule = {**inventory[name], **deepcopy(rules[name]), "sourceSha256": digest}
            if name == "CustardNote":
                if rule["heads"] != 10:
                    warnings.append({"code": "custard-targets", "message": "Expected exactly ten CustardNote rows."})
                    continue
                head = _stage_custard(source_path, chart, sources, artifacts, warnings)
                if head is None:
                    continue
                rule.update(head)
            elif rule["kind"] == "motion" and rule["holds"]:
                warnings.append({"code": "gimmick-hold-motion", "noteType": name, "holds": rule["holds"],
                                 "message": f"{name} multiplies by the math.cos function in its sustain return. "
                                            "Keep the tail with its head and preserve the charted duration."})
            result[name] = rule
    return result
