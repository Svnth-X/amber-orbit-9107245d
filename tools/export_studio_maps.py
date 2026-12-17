"""Export the saved Studio map library without rebuilding or changing the place."""

import argparse
import base64
import copy
import hashlib
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET


def name(instance):
    return instance.findtext("Properties/string[@name='Name']", "")


def attributes(instance):
    raw = base64.b64decode(instance.findtext("Properties/BinaryString[@name='AttributesSerialize']", ""))
    if not raw:
        return {}
    offset = 0

    def unpack(fmt):
        nonlocal offset
        values = struct.unpack_from("<" + fmt, raw, offset)
        offset += struct.calcsize("<" + fmt)
        return values[0] if len(values) == 1 else list(values)

    def text():
        nonlocal offset
        length = unpack("I")
        value = raw[offset:offset + length].decode("utf-8")
        offset += length
        return value

    result = {}
    for _ in range(unpack("I")):
        key, kind = text(), unpack("B")
        if kind == 2:
            value = text()
        elif kind == 3:
            value = bool(unpack("B"))
        elif kind == 6:
            value = unpack("d")
        elif kind in (15, 17):
            value = {"color" if kind == 15 else "vector": unpack("fff")}
        else:
            raise ValueError(f"Unsupported attribute type {kind} on {name(instance)}.{key}")
        result[key] = value
    if offset != len(raw):
        raise ValueError(f"Trailing attribute data on {name(instance)}")
    return result


def export_maps(place_path, index_path, output):
    source = place_path.read_bytes()
    root = ET.fromstring(source)
    players = [obj for obj in root.iter("Item") if name(obj) == "PFNStagePlayer"]
    if len(players) != 1:
        raise ValueError("Expected exactly one PFNStagePlayer")
    player = players[0]
    maps = next(obj for obj in player.findall("Item") if name(obj) == "StageMaps")
    library = next(obj for obj in player.findall("Item") if name(obj) == "Rehearsal")
    track_rows = [json.loads(obj.findtext("Properties/string[@name='Value']")) for obj in library.findall("Item")]
    tracks = {track["id"]: track for track in track_rows}
    if not tracks or len(tracks) != len(track_rows):
        raise ValueError("Expected a nonempty rehearsal library with unique chart IDs")
    index_bytes = index_path.read_bytes()
    index = json.loads(index_bytes)
    if not isinstance(index, list) or not index:
        raise ValueError("Expected a nonempty map routing index")
    chart_ids = ["/".join(row[key] for key in ("packId", "songId", "difficultyId")) for row in index]
    if len(chart_ids) != len(set(chart_ids)):
        raise ValueError("Duplicate chart IDs in map routing index")
    if set(chart_ids) != set(tracks):
        raise ValueError("Map routing index must cover exactly the saved rehearsal charts")
    models = {name(obj): obj for obj in maps.findall("Item")}
    if len(models) != len(maps.findall("Item")):
        raise ValueError("Duplicate map names")
    for row in index:
        track = tracks["/".join(row[key] for key in ("packId", "songId", "difficultyId"))]
        if (row["map"], row["changes"]) != (track["scene"]["room"], track["scene"]["changes"]):
            raise ValueError(f"Studio routing differs from index: {track['id']}")
        for target in [row["map"], *(change["map"] for change in row["changes"])]:
            if target not in models:
                raise ValueError(f"Missing map {target}")
    look = next((obj for obj in player.findall("Item") if name(obj) == "StageLook"), None)
    if look is None:
        raise ValueError("Missing authored StageLook implementation")
    source_code = look.findtext("Properties/ProtectedString[@name='Source']") or look.findtext("Properties/string[@name='Source']")
    if not source_code:
        raise ValueError("Missing authored StageLook source")
    exported = []
    prepared = []
    for map_name, model in sorted(models.items()):
        if not re.fullmatch(r"[\w-]+", map_name, re.ASCII) or model.get("class") != "Model":
            raise ValueError(f"Invalid map model: {map_name}")
        objects = list(model.iter("Item"))
        classes = {obj.get("class") for obj in objects}
        if classes - {"Model", "Folder", "Part", "PointLight"}:
            raise ValueError(f"Unexpected map contents in {map_name}: {classes}")
        referents = {obj.get("referent") for obj in objects}
        for ref in model.iter("Ref"):
            if ref.text not in referents | {"null", "nil", None}:
                raise ValueError(f"External instance reference in {map_name}: {ref.text}")
        for obj in objects:
            if obj.get("class") == "Part" and obj.findtext("Properties/bool[@name='Anchored']") != "true":
                raise ValueError(f"Unanchored scenery in {map_name}: {name(obj)}")
        document = ET.Element("roblox", version="4")
        document.append(copy.deepcopy(model))
        shared = root.find("SharedStrings")
        used = {node.text for node in model.iter("SharedString")}
        if used:
            strings = ET.SubElement(document, "SharedStrings")
            for entry in shared if shared is not None else []:
                if entry.get("md5") in used:
                    strings.append(copy.deepcopy(entry))
                    used.remove(entry.get("md5"))
            if used:
                raise ValueError(f"Missing shared strings in {map_name}")
        for element in document.iter():
            if element.text is not None and not element.text.strip():
                element.text = None
            element.tail = None
        data = ET.tostring(document, encoding="utf-8")
        prepared.append((f"{map_name}.rbxmx", data))
        exported.append({"name": map_name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                         "parts": sum(obj.get("class") == "Part" for obj in objects),
                         "lights": sum(obj.get("class") == "PointLight" for obj in objects),
                         "attributes": attributes(model)})
    report = {"source": str(place_path.resolve()), "sourceSha256": hashlib.sha256(source).hexdigest(),
              "mapCount": len(exported), "profileCount": sum(m["attributes"].get("ProfileVersion") == 3 for m in exported),
              "palettes": sorted({m["attributes"]["Grade"] for m in exported if m["attributes"].get("ProfileVersion") == 3}),
               "charts": len(index), "mapChanges": sum(len(row["changes"]) for row in index), "maps": exported}
    report_text = json.dumps(report, indent=2, allow_nan=False) + "\n"
    output.mkdir(parents=True, exist_ok=True)
    for filename, data in prepared:
        (output / filename).write_bytes(data)
    (output / "index.json").write_bytes(index_bytes)
    (output / "StageLook.studio.luau").write_text(source_code, encoding="utf-8")
    (output / "export-report.json").write_text(report_text, encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("place", type=Path)
    parser.add_argument("--index", type=Path, default=Path("build/StageMaps/index.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = export_maps(args.place, args.index, args.output)
    print(json.dumps({key: value for key, value in report.items() if key != "maps"}, indent=2))


if __name__ == "__main__":
    main()
