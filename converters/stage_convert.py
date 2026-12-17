"""Export the Game Guardians scenery and a still preview of each variant."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re

from PIL import Image, ImageOps

if __package__:
    from . import stage_scenes
else:
    import stage_scenes


DEFAULT_SOURCE = Path.home() / "Desktop/Referencesandmods/(Zipped) Mods/extracted/FNF x Gameoverse/bin"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "build/pilot"
MAX_SIDE = 1024
CHARACTERS = {"stage2/bola", "stage2/flappers", "stage2/dino", "stage2/dad4"}
VISIBILITY = re.compile(r"""setProperty\(\s*['"](\w+)\.visible['"]\s*,\s*(true|false)\s*\)\s*;?""")


def _visibility(body: str, expected: str) -> set[str]:
    names = set()
    for line in body.splitlines():
        if not line.strip():
            continue
        assignment = VISIBILITY.fullmatch(line.strip())
        if not assignment or assignment[2] != expected:
            raise ValueError(f"Unexpected stage visibility instruction: {line.strip()}")
        names.add(assignment[1])
    return names


def _beat_ms(chart: dict, beat: int) -> float:
    bpm = chart["bpm"]
    elapsed = 0.0
    for section in chart["notes"]:
        if section.get("changeBPM") is True:
            bpm = section["bpm"]
        beats = section["sectionBeats"]
        if not (0 < bpm < math.inf and 0 < beats < math.inf):
            raise ValueError("Invalid tempo or section length")
        elapsed += min(beat, beats) * 60000 / bpm
        if beat <= beats:
            return round(elapsed, 3)
        beat -= beats
    raise ValueError("Stage change falls outside the chart")


def _timeline(mod: Path, stage: dict) -> tuple[set[str], float]:
    song = mod / "data/game-guardians"
    initial = (mod / "stages/stage2.lua").read_text(encoding="utf-8-sig").strip()
    swap = (song / "fondo.lua").read_text(encoding="utf-8-sig").strip()
    create = re.fullmatch(r"function\s+onCreate\(\)\s+(.+?)\s+end", initial, re.S)
    reveal = re.fullmatch(
        r"function\s+onBeatHit\(\)\s+if\s+curBeat\s*==\s*(\d+)\s+then\s+(.+?)\s+end\s+end", swap, re.S
    )
    if not create or not reveal:
        raise ValueError("Expected onCreate and a single onBeatHit visibility change")
    hidden = _visibility(create[1], "false")
    names = {prop.get("name") for prop in stage["objects"]}
    if not hidden or hidden != _visibility(reveal[2], "true") or not hidden <= names:
        raise ValueError("Unexpected stage2 visibility rules")
    chart = json.loads((song / "game-guardians.json").read_bytes())
    if chart.get("stage") != "stage2":
        raise ValueError("Expected Game Guardians to use stage2")
    return hidden, _beat_ms(chart, int(reveal[1]))


def _grid(width: int, height: int, count: int) -> tuple[int, int, int, int]:
    def fit(columns):
        rows = math.ceil(count / columns)
        return min(1, (MAX_SIDE // columns) / width, (MAX_SIDE // rows) / height)

    columns = max(range(1, count + 1), key=fit)
    scale = fit(columns)
    return max(1, round(width * scale)), max(1, round(height * scale)), columns, math.ceil(count / columns)


def _sheet(source: Image.Image, path: Path, prop: dict) -> tuple[Image.Image, tuple, list, int]:
    animation, = prop["animations"]
    if (animation["anim"] != prop["firstAnimation"] or not animation["loop"]
            or animation.get("indices") or animation.get("offsets")):
        raise ValueError(f"Unsupported animation in {path.name}")
    atlas = stage_scenes._xml(path.with_suffix(".xml"), set())
    frames = [entry for entry in atlas.findall("SubTexture")
              if entry.get("name", "").startswith(animation["name"])]
    frames.sort(key=lambda entry: entry.get("name"))
    count = len(frames)
    if not 1 <= count <= 256:
        raise ValueError(f"Invalid frame count in {path.name}")
    width, height = (int(frames[0].get(key)) for key in ("frameWidth", "frameHeight"))
    if min(width, height) <= 0 or width * height > 16_000_000:
        raise ValueError(f"Invalid frame canvas in {path.name}")
    cell_w, cell_h, columns, rows = _grid(width, height, count)
    sheet = Image.new("RGBA", (columns * cell_w, rows * cell_h))
    for index, entry in enumerate(frames):
        tile = stage_scenes._frame(source, entry)
        left, top = (-int(entry.get(key, "0")) for key in ("frameX", "frameY"))
        if (int(entry.get("frameWidth")) != width or int(entry.get("frameHeight")) != height
                or left < 0 or top < 0 or left + tile.width > width or top + tile.height > height):
            raise ValueError(f"Invalid trim for {entry.get('name')} in {path.name}")
        canvas = Image.new("RGBA", (width, height))
        canvas.paste(tile, (left, top))
        sheet.paste(canvas.resize((cell_w, cell_h), Image.Resampling.LANCZOS),
                    (index % columns * cell_w, index // columns * cell_h))
    return sheet, (width, height), [cell_w, cell_h, columns, count], animation["fps"]


def _layer(mod: Path, output: Path, prop: dict, depth: int) -> dict:
    match = re.fullmatch(r"stage2/([\w ]+)", prop["image"])
    if not match or prop["type"] not in ("sprite", "animatedSprite"):
        raise ValueError(f"Unsupported stage object {prop['name']}")
    if prop["angle"] or prop["flipY"] or prop["color"] != "FFFFFF":
        raise ValueError(f"Unsupported transform on {prop['name']}")
    path = mod / "images" / (prop["image"] + ".png")
    filename = match.group(1).replace(" ", "_") + ".png"
    with Image.open(path) as source:
        if prop["type"] == "animatedSprite":
            image, (width, height), sheet, fps = _sheet(source, path, prop)
        else:
            width, height = source.size
            image = source.convert("RGBA")
            image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
            sheet, fps = None, 0
    image.save(output / filename)
    return {
        "name": prop["name"], "image": f"stage/{filename}", "x": prop["x"], "y": prop["y"],
        "w": width * prop["scale"][0], "h": height * prop["scale"][1], "z": depth,
        "scroll": prop["scroll"], "alpha": prop["alpha"], "flipX": prop["flipX"],
        "sheet": sheet, "fps": fps,
    }


def _preview(root: Path, layers: list[dict], zoom: float) -> Image.Image:
    view = Image.new("RGBA", (1024, 576), "black")
    scale = zoom * view.width / 1280
    center_x, center_y = 998, 584
    for layer in sorted(layers, key=lambda item: item["z"]):
        with Image.open(root / layer["image"]) as image:
            if layer["sheet"]:
                frame_w, frame_h = layer["sheet"][:2]
                image = image.crop((0, 0, frame_w, frame_h))
            size = (max(1, round(layer["w"] * scale)), max(1, round(layer["h"] * scale)))
            tile = image.resize(size, Image.Resampling.LANCZOS)
        if layer["flipX"]:
            tile = ImageOps.mirror(tile)
        if layer["alpha"] != 1:
            tile.putalpha(tile.getchannel("A").point(lambda value: value * layer["alpha"]))
        scroll_x, scroll_y = layer["scroll"]
        left = view.width / 2 + (layer["x"] - 640 - (center_x - 640) * scroll_x) * scale
        top = view.height / 2 + (layer["y"] - 360 - (center_y - 360) * scroll_y) * scale
        view.alpha_composite(tile, (round(left), round(top)))
    return view.convert("RGB")


def convert_stage(source: Path, output_root: Path) -> dict:
    mod = source / "mods/GameOverse"
    stage = json.loads((mod / "stages/stage2.json").read_bytes())
    hidden, change_ms = _timeline(mod, stage)
    output = output_root / "stage"
    if output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Keep stage output outside the source mod")
    output.mkdir(parents=True, exist_ok=True)
    layers = [_layer(mod, output, prop, depth)
              for depth, prop in enumerate(stage["objects"], start=1)
              if prop.get("image") and prop["image"] not in CHARACTERS]
    variants = {"stage2": [layer for layer in layers if layer["name"] not in hidden], "guardianred": layers}
    changes = [{"timeMs": change_ms, "variant": "guardianred"}]
    manifest = {"version": 1, "zoom": stage["defaultZoom"], "variants": variants, "changes": changes}
    for name, visible in variants.items():
        _preview(output_root, visible, manifest["zoom"]).save(output / f"preview_{name}.png")
    (output / "stage.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=DEFAULT_SOURCE, help="Gameoverse bin directory")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT, help="Pilot pack directory")
    args = parser.parse_args()
    manifest = convert_stage(args.source, args.output_root)
    for name, layers in manifest["variants"].items():
        print(f"{name} has {len(layers)} layers")
    print(args.output_root / "stage/stage.json")


if __name__ == "__main__":
    main()
