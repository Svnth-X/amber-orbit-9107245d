"""Verify the song library and assemble a local Studio rehearsal place."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import xml.etree.ElementTree as ET

from mutagen import File
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
sys.path.insert(0, str(ROOT))
from converters.codename_to_afn import convert_pack
from converters.chart_timing import rehearsal_timing
from converters.yen_effects import H_MENS_HX
from converters.yerman_effects import CHART_12AM, CHART_YUH, H_FUEGOBG, H_HUD_BYE, H_STAGE_12AM
from tools.preview_cameras import pack_file, preview_media
from tools.stage_rooms import export_map, room_name, item, rehearsal_lobby, check_map_destination

PACKS = {
    "Bweswees": "Vs bweswees", "AireMuerto": "airemuertohotfix", "Otherfloor": "otherfloor",
    "Kora": "Vs Kora", "Simpgirl": "simpgirl", "Yen": "yen", "Yerman": "yerman",
    "Gumballs": ROOT / "FNFModTest (Uses Codename Engine)", "Frenemy": "frenemy update possibly",
    "Pibby": "Pibby Rescript (PC)", "Gameoverse": "FNF x Gameoverse", "Miku": "Miku x Slenderfan",
    "Nocturnal": "nocturnal_protocol_fan_recreation_1_", "Mesmerized": "mesmerized",
}
PACK_IDS = {"Gumballs": "fnfmodtest", "Pibby": "pibby-rescripted", "Miku": "miku-slenderfan",
            "Nocturnal": "nocturnal-protocol"}

# The supplied Memory Card recording ends before the last 180 charted notes.
SHORT_RECORDING = ("f4004ac0896847c60f7d26dd03f4afed77038396e2c3b674054b053ce7b4dfb6",
                   "37b5ed15340d184e51c20ed9c6a05169574b6e99435e42c53b2ca40643887fb0")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rows(song, absolute=False):
    if "strumLines" in song:
        return Counter((n["time"], l["type"], n["id"], n["sLen"], "") for l in song["strumLines"] for n in l["notes"])
    notes = Counter()
    for section in song["notes"]:
        for time, lane, length, *tail in section["sectionNotes"]:
            if lane < 0:
                continue
            player = lane < 4 if absolute else ((lane < 4) == bool(section.get("mustHitSection")))
            notes[time, int(player), lane % 4, length, str(tail[0]) if tail and tail[0] is not None else ""] += 1
    return notes


def verify(source, pack, manifest):
    files = {a["sha256"]: a for a in manifest["provenance"]["files"]}
    verified_media = set()
    verified_cutscenes = set()
    audio = set()
    totals = Counter(songs=len(manifest["songs"]))
    late, late_notes, late_media = {}, {}, {}
    for song in manifest["songs"]:
        presentation = song.get("presentation")
        if isinstance(presentation, dict):
            for sprite in presentation.get("sprites", []):
                sprite_path = pack_file(pack, sprite["path"])
                with Image.open(sprite_path) as image:
                    image.verify()
                totals["spriteSongs"] += 1
        for diff in song["difficulties"]:
            path = pack_file(pack, diff["chart"])
            raw = pack_file(source, diff["source"])
            assert digest(raw) == diff["sourceSha256"] and digest(path) == diff["sha256"], path
            original = json.loads(raw.read_bytes())
            if isinstance(original.get("song"), dict):
                original = original["song"]
            data = json.loads(path.read_bytes())
            out = data["song"]
            notes = rows(out)
            assert rows(original, original.get("format", "").startswith("psych_v1")) == notes, path
            for stem in diff["audio"]:
                if stem["path"] not in audio:
                    assert digest(pack_file(pack, stem["path"])) == digest(pack_file(source, files[stem["sha256"]]["path"])) == stem["sha256"]
                    audio.add(stem["path"])
            inst = pack_file(pack, diff["audio"][0]["path"])
            duration = File(inst).info.length * 1000
            outside = sum(n for (t, _, _, length, _), n in notes.items() if t >= duration or t + length > duration + 1)
            if outside:
                if (diff["sourceSha256"], diff["audio"][0]["sha256"]) != SHORT_RECORDING or outside != 180:
                    raise ValueError(f"{path} has {outside} notes beyond the recording")
                late_notes[diff["chart"]] = outside
            turns = out["camEvents"]
            assert turns and turns[0]["StrumTime"] == 0
            assert all(a["StrumTime"] < b["StrumTime"] for a, b in zip(turns, turns[1:])), path
            assert all(len(e) == 3 and isinstance(e[0], str) for t, group in out["events"] for e in group), path
            beyond = sum(t["StrumTime"] >= duration for t in turns) + sum(len(g) for t, g in out["events"] if t >= duration)
            if beyond:
                late[diff["chart"]] = beyond
            scene = diff["scene"]
            for cue in scene["cues"]:
                if not 0 <= cue["time"] < cue["end"] or cue["kind"] not in ("image", "video", "sound"):
                    raise ValueError(f"Invalid cue in {path}: {cue}")
                if not cue.get("preRoll") and cue["time"] >= duration:
                    late_media.setdefault(diff["chart"], []).append({"path": cue["path"], "startMs": cue["time"],
                                                                     "recordingMs": round(duration, 3)})
                if cue.get("cutscene"):
                    cutscene_rel = cue["cutscene"]
                    if cutscene_rel not in verified_cutscenes:
                        clip = json.loads(pack_file(pack, cutscene_rel).read_bytes())
                        if clip.get("version") != 1 or min(clip["fps"], clip["durationMs"], clip["frameCount"],
                                                          clip["cols"], clip["rows"], *clip["frameSize"]) <= 0:
                            raise ValueError(f"Invalid cutscene manifest {cutscene_rel}")
                        cells = clip["cols"] * clip["rows"]
                        if len(clip["pages"]) != (clip["frameCount"] + cells - 1) // cells:
                            raise ValueError(f"Incomplete cutscene pages in {cutscene_rel}")
                        for page_rel in [*clip["pages"], clip["audio"]]:
                            page = pack_file(pack, page_rel)
                            if page.suffix.lower() == ".png":
                                with Image.open(page) as image:
                                    if max(image.size) > 1024:
                                        raise ValueError(f"Cutscene image exceeds 1024 pixels: {page}")
                                    image.verify()
                            elif page.stat().st_size <= 0:
                                raise ValueError(f"Empty cutscene audio: {page}")
                        verified_cutscenes.add(cutscene_rel)
                if cue["path"] in verified_media:
                    continue
                asset = pack_file(pack, cue["path"])
                if cue["kind"] == "image":
                    with Image.open(asset) as image:
                        if "sheet" in cue:
                            w, h, cols, count = cue["sheet"]
                            if image.size != (cols*w, ((count+cols-1)//cols)*h):
                                raise ValueError(f"Invalid frame grid in {asset}")
                        image.verify()
                else:
                    entry = files.get(digest(asset))
                    if not entry or digest(pack_file(source, entry["path"])) != entry["sha256"]:
                        raise ValueError(f"Media differs from the supplied file: {asset}")
                verified_media.add(cue["path"])
                if cue["kind"] == "video":
                    totals["cutsceneCues"] += 1
            totals.update(charts=1, notes=notes.total(), holds=sum(n for (_, _, _, length, _), n in notes.items() if length),
                          camera=len(turns), effects=sum(len(g) for _, g in out["events"]),
                          swaps=len(diff["scene"].get("changes", [])), media=len(diff["scene"]["cues"]),
                          videos=sum(c["kind"] == "video" for c in diff["scene"]["cues"]))
    countdowns = [manifest.get("countdown"), *(song.get("countdown") for song in manifest["songs"])]
    for countdown in countdowns:
        if not isinstance(countdown, dict):
            continue
        for group in ("steps", "sounds"):
            for key, rel in countdown.get(group, {}).items():
                if group == "steps" and key == "three" and rel == "":
                    continue
                if not pack_file(pack, rel).is_file():
                    raise ValueError(f"Missing countdown asset: {rel}")
                totals["countdownAssets"] += 1
    totals["cutscenes"] = len(verified_cutscenes)
    return {**totals, "audioFiles": len(audio), "mediaFiles": len(verified_media),
            "trailingCues": late, "notesBeyondRecording": late_notes, "mediaBeyondRecording": late_media,
            "missingAudio": [w["song"] for w in manifest["warnings"] if w["code"] == "psych-no-audio"]}


def install_asset(path: Path, content: Path | None):
    ext = path.suffix.lower()
    if ext not in (".ogg", ".mp4", ".png"):
        raise ValueError(f"Unexpected asset {path}")
    key = digest(path)
    category = "sounds" if ext == ".ogg" else "textures"
    relative = Path(category) / "PFNStageRehearsal" / (key[:24] + ext)
    if content is not None:
        target = content / relative
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            with path.open("rb") as f, target.open("xb") as g:
                shutil.copyfileobj(f, g)
        if digest(target) != key:
            raise ValueError(f"Different bytes at {target}")
    return "rbxasset://" + relative.as_posix()


def pilot_media(content: Path | None):
    root = BUILD / "pilot"
    cutscene = json.loads((root / "cutscene/cutscene.json").read_bytes())
    if cutscene.get("version") != 1 or min(cutscene["fps"], cutscene["durationMs"], cutscene["frameCount"],
                                            cutscene["cols"], cutscene["rows"], *cutscene["frameSize"]) <= 0:
        raise ValueError("Invalid pilot cutscene manifest")
    cells = cutscene["cols"] * cutscene["rows"]
    if len(cutscene["pages"]) != (cutscene["frameCount"] + cells - 1) // cells:
        raise ValueError("Incomplete pilot cutscene pages")
    paths = set(cutscene["pages"])
    paths.add(cutscene["audio"])
    assets, sizes = {}, {}
    for relative in sorted(paths):
        path = pack_file(root, relative)
        if path.suffix == ".png":
            with Image.open(path) as image:
                if max(image.size) > 1024:
                    raise ValueError(f"Pilot image exceeds 1024 pixels: {relative}")
                sizes[relative] = list(image.size)
        assets[relative] = install_asset(path, content)
    return {"cutscene": cutscene, "assets": assets, "sizes": sizes}


def read_clip(pack, cue):
    clip = json.loads(pack_file(pack, cue["cutscene"]).read_bytes())
    if (clip["version"] != 1 or clip["source"] != cue["path"]
            or min(clip["fps"], clip["durationMs"], clip["cols"], clip["rows"], clip["frameCount"], *clip["frameSize"]) <= 0):
        raise ValueError(f"Invalid converted clip {cue['path']}")
    cells = clip["cols"] * clip["rows"]
    if len(clip["pages"]) != (clip["frameCount"] + cells - 1) // cells:
        raise ValueError(f"Incomplete converted clip {cue['path']}")
    return clip


def converted_pilot(pack, cue, asset):
    clip = read_clip(pack, cue)
    assets = {rel: asset(pack_file(pack, rel)) for rel in [*clip["pages"], clip["audio"]]}
    return {"cutscene": clip, "assets": assets}


def media_cue(pack, cue, asset):
    if cue["kind"] != "video":
        return {**cue, "path": asset(pack_file(pack, cue["path"]))}
    clip = read_clip(pack, cue)
    clip["pages"] = [asset(pack_file(pack, rel)) for rel in clip["pages"]]
    audio = clip.pop("audio")
    if not cue.get("muted"):
        clip["audio"] = asset(pack_file(pack, audio))
    return {**cue, "clip": clip}


def attach_pilot(tracks, content, *, refresh=False):
    for track in tracks:
        if track["id"].startswith("gameoverse/game-guardians/") and (refresh or not track.get("pilot")):
            track["pilot"] = pilot_media(content)


def export_sets(pack, song, diff, rooms, definitions, content, map_output=None):
    scene = diff["scene"]
    base = diff["stage"].casefold()
    names = {}
    for key, art in {base: scene, **scene.get("sets", {})}.items():
        name = room_name(key, song["id"] if key == base else "")
        paths = {layer["path"]: pack_file(pack, layer["path"]) for layer in art["layers"]}
        definition = (art["color"], art["layers"], paths)
        if name in rooms and definitions[name] != definition:
            raise ValueError(f"Conflicting artwork for {name} in {song['id']}")
        if name not in rooms:
            definitions[name] = definition
            rooms[name] = export_map(name, art, paths, BUILD, lambda p: install_asset(p, content), output=map_output)
        names[key] = name
    changes = [{"time": c["time"], "map": names[c["stage"]]} for c in scene.get("changes", [])]
    if any(a["time"] >= b["time"] for a, b in zip(changes, changes[1:])):
        raise ValueError(f"Unordered map changes for {song['id']}")
    return {"room": names[base], "changes": changes}


def studio_clip(path: Path, playback_rate: float = 1):
    # Studio needs H.264 and a zero start timestamp. Keep the pre-song dialogue track.
    if not math.isfinite(playback_rate) or playback_rate <= 0:
        raise ValueError(f"Invalid video playback rate: {playback_rate}")
    if path.name not in ("fire.mp4", "chromokopia.mp4", "gameGuardiansCutscene.mp4") and playback_rate == 1:
        return path
    folder = BUILD / "studio-clips"
    folder.mkdir(exist_ok=True)
    source_hash = digest(path)
    clip_hash = source_hash if playback_rate == 1 else hashlib.sha256(
        f"{source_hash}:playback-rate:{playback_rate:.9g}".encode("ascii")).hexdigest()
    target = folder / f"{clip_hash[:24]}.mp4"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=folder) as work:
            temp = Path(work) / target.name
            if path.name == "gameGuardiansCutscene.mp4":
                sound = ["-map", "0:a:0", "-c:a", "aac"]
            elif playback_rate != 1:
                sound = ["-map", "0:a:0?", "-af", f"atempo={playback_rate:.9g}", "-c:a", "aac"]
            else:
                sound = ["-an"]
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", *sound,
                            "-vf", f"setpts=PTS-STARTPTS,setpts=PTS/{playback_rate:.9g},scale=-2:720,fps=30",
                            "-c:v", "libx264", "-profile:v", "main",
                            "-bf", "0", "-g", "30", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", str(temp)], check=True)
            temp.replace(target)
    return target


def arrow_texture(source, name, content):
    folder = source / PACKS["Simpgirl"] / "SIMPGIRL STAHEN REDMIX V1/assets/images"
    if name == "custard":
        folder = source / PACKS["Nocturnal"] / "Nocturnal Protocol (Fan Recreation)/images"
    elif name != "NOTE_assets":
        folder = source / PACKS["AireMuerto"] / "AIREMUERTOHOTFIX/mods/AIRE MUERTO/images"
    frames = ET.parse(folder / f"{name}.xml").getroot().findall("SubTexture")
    sheet = Image.new("RGBA", (384, 192))
    with Image.open(folder / f"{name}.png") as src:
        for i, prefix in enumerate(("arrowLEFT", "arrowDOWN", "arrowUP", "arrowRIGHT", "purple", "blue", "green", "red")):
            if name == "custard" and i < 4:
                continue
            frame = next(f for f in frames if f.get("name").startswith(prefix) and f.get("name")[len(prefix):].isdigit())
            x, y, w, h = (int(frame.get(k)) for k in ("x", "y", "width", "height"))
            cell = src.crop((x, y, x+w, y+h)).convert("RGBA")
            sheet.alpha_composite(ImageOps.pad(cell, (96, 96)), ((i%4)*96, (i//4)*96))
    output = BUILD / "stage-arrows" / f"{name}.png"
    output.parent.mkdir(exist_ok=True)
    sheet.save(output)
    return install_asset(output, content)


def stage_rules(manifest, diff, chart):
    rules = dict(diff.get("gameplay", {}))
    rules.update(rehearsal_timing(chart, manifest.get("provenance", {}).get("sourceFormat")))
    hashes = {script["sha256"] for script in manifest["scripts"]}
    if chart.get("renderedZoom"):
        expected = {CHART_12AM: (H_STAGE_12AM, {"intro"}), CHART_YUH: (H_FUEGOBG, {"testZoom", "killTest"})}
        source, operations = expected.get(diff.get("sourceSha256"), (None, set()))
        last = -1
        for cue in chart["renderedZoom"]:
            if (source not in hashes or cue["sourceSha256"] != source or cue["op"] not in operations
                    or not 0 <= cue["time"] < float("inf") or cue["time"] < last):
                raise ValueError("Unverified rendered camera movement")
            last = cue["time"]
        rules["renderedZoom"] = chart["renderedZoom"]
    if diff["stage"] == "verbbg" and H_HUD_BYE in hashes:
        rules["hudQuadIn"] = True
    for event in chart.get("pfnEvents", []):
        if event["name"] == "PFN HUD Alpha":
            alpha, seconds, ease, source = event["params"]
            if (source != H_HUD_BYE or source not in hashes or ease != "quadIn"
                    or not 0 <= alpha <= 1 or not 0 <= seconds < float("inf")):
                raise ValueError("Invalid HUD alpha cue")
            rules.setdefault("hudAlpha", []).append([event["time"], alpha, seconds * 1000])
            continue
        if event["name"] != "PFN Player Alpha":
            continue
        alpha, seconds, ease, source = event["params"]
        if (source == H_MENS_HX and source in hashes and ease == "linearStagger"
                and (alpha, seconds) in ((0, 0), (1, 1))):
            rules.setdefault("staggerAlpha", []).append([event["time"], alpha, seconds * 1000])
            continue
        if (source != H_FUEGOBG or source not in hashes or ease != "sineOut"
                or not 0 <= alpha <= 1 or not 0 <= seconds < float("inf")):
            raise ValueError("Invalid player alpha cue")
        rules.setdefault("playerAlpha", []).append([event["time"], alpha, seconds * 1000])
    if diff["stage"] == "tank" and any(a["sha256"] == "801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b"
                                        for a in manifest["scripts"]):
        lights = [[0, 0, 0]]
        for event in chart["pfnEvents"]:
            params = event["params"]
            if event["name"] not in ("PFN Stage Call", "HScript Call") or len(params) != 2 or params[0] != "beatSwitch" or params[1] not in ("0","1","2","3","4"):
                continue
            t = event["time"]
            start, beat, bpm = 0, 0, chart["song"]["bpm"]
            for change in chart.get("bpmChanges", []):
                if change["startTime"] > t:
                    break
                beat += (change["startTime"]-start)*bpm/60000
                start, bpm = change["startTime"], change["bpm"]
            lights.append([t, int(params[1]), int(beat+(t-start)*bpm/60000)])
        rules["beatLights"] = lights
    return rules


def rehearsal_notes(rules, pack, asset):
    images = {}
    for name, rule in rules.get("gimmicks", {}).items():
        if "headImage" not in rule:
            continue
        path = pack_file(pack, rule["headImage"])
        if digest(path) != rule["headSha256"]:
            raise ValueError(f"Special note image changed for {name}")
        images[name] = asset(path)
    return images


def unmixed_cues(diff):
    # preview_media already includes these one-shots in the recording.
    mixed = [event for event in diff.get("mediaCues", []) if event["name"] == "Play Sound"]
    for cue in diff["scene"]["cues"]:
        if cue["kind"] == "sound":
            match = next((event for event in mixed if event["time"] == cue["time"]
                          and event["path"] == cue["path"]
                          and event.get("volume", 1) == cue.get("volume", 1)), None)
            if match:
                mixed.remove(match)
                continue
        yield cue


def check_player_destination(path):
    path = Path(path)
    if not path.is_file():
        return
    if path.suffix.casefold() == ".luau":
        source = path.read_text(encoding="utf-8")
        # The generated standalone player can use an optional StageLook child in Studio.
        player = ADAPTER + "\n" + (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf8") + "\n"
        authored = "StageLook" in source.removesuffix(player)
    else:
        root = ET.parse(path).getroot()
        authored = any(entry.findtext("Properties/string[@name='Name']") == "StageLook"
                       or entry.findtext("Properties/BinaryString[@name='AttributesSerialize']")
                       for entry in root.iter("Item"))
    if authored:
        raise ValueError(
            f"Refusing to replace the authored player in {path}. The legacy builder does not "
            "preserve StageLook and serialized attributes. Retain the saved Studio place and use "
            "tools/export_studio_maps.py for its map library."
        )


def check_legacy_rooms(rooms):
    for name, room in rooms.items():
        if any(entry.findtext("Properties/BinaryString[@name='AttributesSerialize']")
               for entry in room.model.iter("Item")):
            raise ValueError(f"The legacy player cannot preserve authored attributes in map {name}")
        groups = [entry for entry in room.model if entry.get("class") == "Folder"
                  and entry.findtext("Properties/string[@name='Name']") in ("Scenery", "Anchors")]
        if any(entry is not room.model and entry.get("class") in ("Model", "Folder") and entry not in groups
               for entry in room.model.iter("Item")):
            raise ValueError(f"The legacy player cannot preserve nested scenery in map {name}")
        for group in groups:
            for part in group.findall("Item"):
                if part.get("class") != "Part":
                    raise ValueError(
                        f"The legacy player cannot preserve {part.get('class')} scenery in map {name}"
                    )
                if any(child.get("class") not in ("Decal", "PointLight") for child in part.findall("Item")):
                    raise ValueError(f"The legacy player cannot preserve child objects under {name}")


def make_place(tracks, rooms, output, player_output=None):
    check_player_destination(output)
    if player_output:
        check_player_destination(player_output)
    check_legacy_rooms(rooms)
    place = ET.Element("roblox", version="4")
    item(place, "Workspace", "Workspace").append(rehearsal_lobby())
    scripts = item(item(place, "StarterPlayer", "StarterPlayer"), "StarterPlayerScripts", "StarterPlayerScripts")
    code = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf8")
    player = item(scripts, "LocalScript", "PFNStagePlayer", Source=code)
    item(player, "StringValue", "StartChart", Value="")
    folder = item(player, "Folder", "Rehearsal")
    maps = item(player, "Folder", "StageMaps")
    for room in rooms.values():
        maps.append(room.model)
    for index, track in enumerate(tracks, 1):
        item(folder, "StringValue", f"Track{index}", Value=json.dumps(track, ensure_ascii=True, separators=(",", ":"), allow_nan=False))
    if player_output:
        model = ET.Element("roblox", version="4")
        model.append(player)
        ET.ElementTree(model).write(player_output, encoding="utf-8")
    ET.ElementTree(place).write(output, encoding="utf-8")


def _num(value):
    number = float(value)
    return str(int(number)) if number.is_integer() else f"{number:.7g}"


def room_data(model):
    rows = []
    for folder in ("Scenery", "Anchors"):
        group = next(c for c in model if c.findtext("Properties/string[@name='Name']") == folder)
        for part in group.findall("Item"):
            if part.get("class") != "Part":
                raise ValueError(f"The legacy player cannot preserve {part.get('class')} scenery")
            props = {p.get("name"): p for p in part.find("Properties")}
            size = [float(props["size"].findtext(k)) for k in "XYZ"]
            frame = [float(props["CFrame"].findtext(k)) for k in
                     ("X", "Y", "Z", "R00", "R01", "R02", "R10", "R11", "R12", "R20", "R21", "R22")]
            rgb = int(props["Color3uint8"].text) & 0xFFFFFF
            fields = [props["Name"].text, folder, size, frame, rgb >> 16, (rgb >> 8) & 255, rgb & 255,
                      int(props["Material"].text), int(props["shape"].text),
                      props["Anchored"].text == "true", props["CanCollide"].text == "true",
                      props["CanQuery"].text == "true",
                      float(props["Transparency"].text) if "Transparency" in props else 0]
            decal = next((d for d in part if d.get("class") == "Decal"), None)
            light = next((d for d in part if d.get("class") == "PointLight"), None)
            if decal is not None:
                texture = (decal.findtext("Properties/Content[@name='Texture']/url")
                           or decal.findtext("Properties/Content[@name='TextureContent']/uri"))
                if not texture:
                    raise ValueError(f"Missing stage texture in {fields[0]}")
                fields.append(texture)
            if light is not None:
                if decal is None:
                    fields.append(None)
                lp = {p.get("name"): p for p in light.find("Properties")}
                color = lp["Color"]
                fields.append([float(lp["Brightness"].text), float(lp["Range"].text),
                               *(round(float(color.findtext(k)) * 255) for k in "RGB"),
                               lp.get("Enabled").text == "true" if lp.get("Enabled") is not None else True])
            rows.append(fields)
    return rows


def _lua(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return _num(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    return "{" + ",".join(_lua(v) for v in value) + "}"


ADAPTER = """
local MATERIALS, SHAPES = {}, {}
for _, item in Enum.Material:GetEnumItems() do MATERIALS[item.Value] = item end
for _, item in Enum.PartType:GetEnumItems() do SHAPES[item.Value] = item end

local function buildRoom(name, parts)
    local model = Instance.new("Model")
    model.Name = name
    local scenery = Instance.new("Folder")
    scenery.Name = "Scenery"
    local anchors = Instance.new("Folder")
    anchors.Name = "Anchors"
    local origin
    for _, d in parts do
        local p = Instance.new("Part")
        p.Name = d[1]
        p.Size = Vector3.new(d[3][1], d[3][2], d[3][3])
        local c = d[4]
        p.CFrame = CFrame.new(c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9], c[10], c[11], c[12])
        p.Color = Color3.fromRGB(d[5], d[6], d[7])
        p.Material = MATERIALS[d[8]] or Enum.Material.SmoothPlastic
        p.Shape = SHAPES[d[9]] or Enum.PartType.Block
        p.Anchored = d[10]
        p.CanCollide = d[11]
        p.CanQuery = d[12]
        p.CanTouch = false
        p.CastShadow = false
        p.TopSurface = Enum.SurfaceType.Smooth
        p.BottomSurface = Enum.SurfaceType.Smooth
        p.Transparency = d[13] or 0
        if d[14] then
            local decal = Instance.new("Decal")
            decal.Name = "StageArt"
            decal.Face = Enum.NormalId.Back
            decal.Texture = d[14]
            decal.Parent = p
        end
        if d[15] then
            local lamp = Instance.new("PointLight")
            lamp.Name = "Glow"
            lamp.Brightness = d[15][1]
            lamp.Range = d[15][2]
            lamp.Color = Color3.fromRGB(d[15][3], d[15][4], d[15][5])
            lamp.Enabled = d[15][6] ~= false
            lamp.Parent = p
        end
        p.Parent = if d[2] == "Anchors" then anchors else scenery
        if d[1] == "Origin" then origin = p end
    end
    scenery.Parent = model
    anchors.Parent = model
    model.PrimaryPart = origin
    return model
end

local library = Instance.new("Folder")
library.Name = "Rehearsal"
for i, track in TRACKS do
    local value = Instance.new("StringValue")
    value.Name = "Track" .. i
    value.Value = track
    value.Parent = library
end
library.Parent = script
local maps = Instance.new("Folder")
maps.Name = "StageMaps"
for name, parts in ROOMS do
    local model = buildRoom(name, parts)
    model.Parent = maps
end
maps.Parent = script
local startChart = Instance.new("StringValue")
startChart.Name = "StartChart"
startChart.Value = ""
startChart.Parent = script
"""


def emit_luau(tracks, rooms, output):
    check_player_destination(output)
    check_legacy_rooms(rooms)
    # One standalone LocalScript: maps, charts and effects travel inside it.
    lines = ["-- PFNStagePlayer: local stage and chart player for your own Roblox place.",
             "-- Generated by tools/stage_rehearsal.py. Uses only the embedded maps, charts and effects.",
             "local TRACKS = {"]
    for track in tracks:
        payload = json.dumps(track, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        if "]==]" in payload:
            raise ValueError("Track data contains the long string terminator")
        lines.append(f"[==[{payload}]==],")
    lines.append("}")
    lines.append("local ROOMS = {")
    for name, room in rooms.items():
        rows = ",".join(_lua(row) for row in room_data(room.model))
        lines.append(f"[{json.dumps(name)}]={{{rows}}},")
    lines.append("}")
    lines.append(ADAPTER)
    lines.append((ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf8"))
    output.write_text("\n".join(lines) + "\n", encoding="utf8")
    return output.stat().st_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Parent of the extracted releases")
    parser.add_argument("--convert", nargs="*", choices=PACKS, help="Rebuild all or the named packs under build/rehearsal-packs")
    parser.add_argument("--studio", type=Path, help="RobloxStudioBeta.exe to use for local media")
    parser.add_argument("--maps", action="store_true", help="Export the stage library without installing Studio media")
    parser.add_argument("--map-output", type=Path, help="Empty destination for legacy preview maps; never overwrites an existing library")
    parser.add_argument("--output", type=Path, default=BUILD / "StageRehearsal.rbxlx")
    parser.add_argument("--refresh-pilot", action="store_true", help="Update the existing Studio place with the pilot exports")
    args = parser.parse_args()
    if args.studio and (args.studio.name != "RobloxStudioBeta.exe" or not args.studio.is_file()):
        parser.error("--studio expects an installed RobloxStudioBeta.exe")
    map_output = args.map_output if args.map_output is not None else BUILD / "StageMaps"
    try:
        if args.refresh_pilot:
            for target in (args.output, args.output.with_name("PFNStagePlayer.rbxmx"),
                           args.output.with_name("PFNStagePlayer.luau")):
                check_player_destination(target)
        elif args.studio or args.maps:
            check_map_destination(map_output)
            if args.studio:
                for target in (args.output, args.output.with_name("PFNStagePlayer.rbxmx"),
                               args.output.with_name("PFNStagePlayer.luau")):
                    check_player_destination(target)
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))
    if args.refresh_pilot:
        if not args.studio:
            parser.error("--refresh-pilot requires --studio")
        place = ET.parse(args.output)
        player = next(entry for entry in place.iter("Item") if entry.get("class") == "LocalScript"
                      and entry.findtext("Properties/string[@name='Name']") == "PFNStagePlayer")
        source_property = player.find("Properties/ProtectedString[@name='Source']")
        if source_property is None:
            source_property = player.find("Properties/string[@name='Source']")
        if source_property is None:
            parser.error("The saved rehearsal player has no Source property")
        entries = [entry for entry in player.iter("Item") if entry.get("class") == "StringValue"
                   and entry.findtext("Properties/string[@name='Name']", "").startswith("Track")]
        tracks = [json.loads(entry.findtext("Properties/string[@name='Value']")) for entry in entries]
        rooms = {entry.findtext("Properties/string[@name='Name']"): SimpleNamespace(model=entry)
                 for folder in player if folder.get("class") == "Folder"
                 and folder.findtext("Properties/string[@name='Name']") == "StageMaps"
                 for entry in folder if entry.get("class") == "Model"}
        try:
            check_legacy_rooms(rooms)
        except ValueError as error:
            parser.error(str(error))
        attach_pilot(tracks, args.studio.parent / "content", refresh=True)
        source_property.text = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf8")
        for entry, track in zip(entries, tracks):
            entry.find("Properties/string[@name='Value']").text = json.dumps(track, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        place.write(args.output, encoding="utf-8")
        model = ET.Element("roblox", version="4")
        model.append(player)
        ET.ElementTree(model).write(args.output.with_name("PFNStagePlayer.rbxmx"), encoding="utf-8")
        emit_luau(tracks, rooms, args.output.with_name("PFNStagePlayer.luau"))
        print(f"Updated pilot media in {args.output}; retained {len(tracks)} charts and {len(rooms)} maps")
        return
    tracks, report, rooms, definitions, index = [], {}, {}, {}, []
    content = args.studio.parent / "content" if args.studio else None
    arrows = {}
    for name, release in PACKS.items():
        source = args.source / release
        folder = "ImportedMod" if name == "Gumballs" else f"{name}Import"
        pack = BUILD / "rehearsal-packs" / folder
        if args.convert is not None and (not args.convert or name in args.convert):
            convert_pack(source, pack, PACK_IDS.get(name, name.lower()), replace=True)
        elif not pack.exists():
            pack = BUILD / folder
        manifest = json.loads((pack / "manifest.json").read_bytes())
        if any("scene" not in d for s in manifest["songs"] for d in s["difficulties"]):
            parser.error(f"{name} lacks a stage. Rebuild with --convert {name}.")
        stats = verify(source / "assets" if name == "Kora" else source, pack, manifest)
        print(name, {k: v for k, v in stats.items() if type(v) == int}, flush=True)
        report[name] = stats
        if not (args.studio or args.maps):
            continue
        assets = {}
        for song in manifest["songs"]:
            for diff in song["difficulties"]:
                visual = export_sets(pack, song, diff, rooms, definitions, content, map_output)
                chart = json.loads(pack_file(pack, diff["chart"]).read_bytes())
                out = chart["song"]
                index.append({"pack": manifest["title"], "song": out["title"], "difficulty": diff["name"],
                              "map": visual["room"], "changes": visual["changes"],
                              "packId": manifest["id"], "songId": song["id"], "difficultyId": diff["id"]})
                if not args.studio:
                    continue
                inst = pack_file(pack, diff["audio"][0]["path"])
                music, _, _ = preview_media(pack, diff, inst)
                cues = []
                pilot = None
                for original in unmixed_cues(diff):
                    entry = dict(original)
                    if entry.get("cutscene"):
                        if song["id"] == "game-guardians" and entry.get("preRoll"):
                            pilot = converted_pilot(pack, entry, lambda file: install_asset(file, content))
                            cues.append(entry)
                        else:
                            cues.append(media_cue(pack, entry, lambda file: install_asset(file, content)))
                        continue
                    path = pack_file(pack, entry["path"])
                    rate = entry.get("rate", 0.9 if path.name == "morado_cutscene.mp4" else 1) if entry["kind"] == "video" else 1
                    key = (path, rate)
                    if key not in assets:
                        assets[key] = install_asset(studio_clip(path, rate), content)
                    entry["path"] = assets[key]
                    if entry["kind"] == "video":
                        entry.pop("rate", None)
                    if path.name == "fire.mp4":
                        entry.update(loop=True)
                    cues.append(entry)
                skin = {"detras-del-palo": "ddpnotes", "lagrimas-de-sangre": "lagrimasnotes", "reflejo": "reflejonotes",
                        "se-busca": "sebuscanotes"}.get(song["id"], "NOTE_assets")
                if skin not in arrows:
                    arrows[skin] = arrow_texture(args.source, skin, content)
                rules = stage_rules(manifest, diff, chart)
                if rules.get("custard") and "custard" not in arrows:
                    arrows["custard"] = arrow_texture(args.source, "custard", content)
                tracks.append({"id": f"{manifest['id']}/{song['id']}/{diff['id']}",
                               "name": out["title"], "pack": manifest["title"], "difficulty": diff["name"],
                               "pilot": pilot,
                               "composer": diff.get("composer"), "lateHeads": diff["stats"].get("headsBeyondRecording", 0),
                               "noteImages": rehearsal_notes(rules, pack, lambda file: install_asset(file, content)),
                               "skin": arrows[skin], "single": name == "AireMuerto" or rules.get("centered", False),
                               "custardSkin": arrows.get("custard") if rules.get("custard") else None,
                               "audio": install_asset(music, content), "scene": {**visual, "cues": cues},
                               "bpm": out["bpm"], "tempo": chart.get("bpmChanges", []), "speed": out["speed"],
                               "gameplay": rules, "camera": out["camEvents"], "events": out["events"],
                               "notes": sorted([t, side, lane, hold, kind] for t, side, lane, hold, kind in rows(out).elements())})
    (BUILD / "stage-verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    if index:
        (map_output / "index.json").write_text(json.dumps(index, indent=2) + "\n",encoding="utf8")
        print(f"Exported {len(rooms)} maps, {sum(room.count for room in rooms.values())} parts")
    if tracks:
        attach_pilot(tracks, content)
        make_place(tracks, rooms, args.output, args.output.with_name("PFNStagePlayer.rbxmx"))
        print(f"Wrote {len(tracks)} charts to {args.output}")
        size = emit_luau(tracks, rooms, args.output.with_name("PFNStagePlayer.luau"))
        print(f"Wrote standalone PFNStagePlayer.luau ({size} bytes)")


if __name__ == "__main__":
    main()
