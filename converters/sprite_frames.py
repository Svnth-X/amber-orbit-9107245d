"""Pack source character frames into bounded sheets without running mod scripts."""

import math
import re

from PIL import Image


def character(sheet_path, frames, animations, destination, artifacts, encode):
    definitions = {}
    selected = []
    indices = {}
    for animation in animations:
        if not isinstance(animation, dict) or not animation.get("anim"):
            continue
        prefix = str(animation.get("name") or "").casefold()
        matching = [frame for frame in frames if str(frame.get("name") or "").casefold().startswith(prefix)]
        matching.sort(key=lambda frame: [int(value) if value.isdigit() else value
                                        for value in re.split(r"(\d+)", frame.get("name", ""))])
        requested = animation.get("indices")
        if isinstance(requested, list) and requested:
            matching = [matching[index] for index in requested
                        if isinstance(index, int) and 0 <= index < len(matching)]
        if not matching:
            continue
        sequence = []
        for frame in matching:
            name = frame.get("name")
            if name not in indices:
                indices[name] = len(selected) + 1
                selected.append(frame)
            sequence.append(indices[name])
        definitions[animation["anim"]] = {
            "frames": sequence, "fps": max(0, float(animation.get("fps", 24))),
            "loop": animation.get("loop") is True, "offsets": animation.get("offsets", [0, 0]),
        }
    if not selected:
        return {}
    width = max(int(float(frame.get("frameWidth") or frame.get("width"))) for frame in selected)
    height = max(int(float(frame.get("frameHeight") or frame.get("height"))) for frame in selected)
    ratio = min(1, 512 / max(width, height))
    cell_w, cell_h = max(1, round(width * ratio)), max(1, round(height * ratio))
    cols, rows = 1024 // cell_w, 1024 // cell_h
    capacity = cols * rows
    pages, metadata = [], []
    with Image.open(sheet_path) as source:
        for page_index in range(math.ceil(len(selected) / capacity)):
            page = Image.new("RGBA", (cols * cell_w, rows * cell_h))
            for local, frame in enumerate(selected[page_index * capacity:(page_index + 1) * capacity]):
                x, y, w, h = (int(float(frame.get(key))) for key in ("x", "y", "width", "height"))
                if not (0 <= x < x + w <= source.width and 0 <= y < y + h <= source.height):
                    raise ValueError(f"Invalid sprite frame {frame.get('name')}")
                crop = source.crop((x, y, x + w, y + h)).convert("RGBA")
                if frame.get("rotated") == "true":
                    crop = crop.rotate(90, expand=True)
                canvas = Image.new("RGBA", (width, height))
                canvas.paste(crop, (-int(float(frame.get("frameX", 0))), -int(float(frame.get("frameY", 0)))))
                canvas = canvas.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                left, top = local % cols * cell_w, local // cols * cell_h
                page.paste(canvas, (left, top))
                metadata.append({"page": page_index + 1, "rect": [left, top, cell_w, cell_h]})
            path = f"{destination}/page_{page_index:03d}.png"
            artifacts[path] = encode(page)
            pages.append(path)
    return {"pages": pages, "frames": metadata, "animations": definitions,
            "width": width, "height": height, "pixelScale": ratio}
