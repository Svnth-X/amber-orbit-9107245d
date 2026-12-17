"""Build layered stage art and cinematic cue sheets from the supplied releases."""

from __future__ import annotations

import io
import math
from pathlib import PurePosixPath
import xml.etree.ElementTree as ET

if __package__:
    from . import sprite_frames, yen_effects, yerman_effects
else:
    import sprite_frames, yen_effects, yerman_effects

PIBBY_EVENTS = "733cc927454892e05fb953e3abd2b460218336dcdaa97d3d87de773b854bc551"
FIREBRAND_STAGE = "801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b"
FOREST = "0df560baab849f9678978ae7818aa4957f0eb6daf5942f5c33dcfbedd199e56f"
CUSTARD = "f1908b5994ad38c5b3ff522ac29a0cbc6395d45a34a5946e30de8236e91bb240"
SHATAN = "dcef85b6e992225fc190627791656967ca117594528a48fb88039d0b1cc48575"
STATIC = "5847df7663fb018e70db2ba42a55468aacac0e4554f942946ff268439f77c9b2"
H_AHHA_EVENT = "20ff3105a0a2efd6fb4771f0048366cc736a8cd05cbbabf92a460cca2ae09bb3"
H_SPEEDZ_STAGE = "edba9a3a8cd4f9d43299f921187d430b4580ef2464acf088f73fc824adad7c7b"
H_ANGELA_EVENT = "462570c6bd4aba1ee79cc163468e906172898e4da8ff272ac7217e1aae64c26c"
H_UNANGELA_EVENT = "5b35720e395d638fcff5edd498b3f4ca18e571438f4c715f12d27057219dc681"
H_CRYPBG3_STAGE = "2409ea9f3011ff09c166b1e8bd6fb3155ca076f047096de875a4b3f7aa6e7c16"
HIDE_LEFT = {
    FOREST, yerman_effects.H_IZZBG,
    "aa389c1331b2e3a02e60585e85461290e8e7a9d5632c24b529c25c31d1181314",
    "28c6ffd781a7e5da4a9937370c0651fcdf9572246609c28f74968605d2da6171",
    "f6f36f1bfad7f777948992f13835815739868af9a0a60fee8f73839dc654d16b",
    "1f3384d37f7dcfba49b15e05ad3fa9a6e53be401c4fcb2c5dc632d261a9c8082",
    H_CRYPBG3_STAGE,
}


H_FNF_DRAIN = "30ee72db1bc4ede0b939e9ab1a5eaa4031d54c0b50dda5b0114088111bc7487c"
H_FRENEMY_DRAIN = "8543e90af96a93f9edb1682b31f3942e0b1c1d68be578dc3654e15a53dc3a0e5"
H_GUARDIANS_DRAIN = "5a2f0d77f08a6f4a736203cb810510a44c98ca04eb727bfbe3c385c81a4168c7"
H_NOCTURNAL_DRAIN = "d729a616cdb00143d2f44e417ad214d702238f66226ee2f829425ec8ce802bea"
H_SEBONE_DRAIN = "e2935c23017ffea76115bbdb29d607f366f8f659e5d6a05fd1a5c21616ab6de1"
H_JCRISIS_MISS = "8e28b4990fd1cc441155498e6b1e7a6f0c2be0c5cd5ac590344cd0dd44775ddf"
H_SIMPGIRL_DRAIN = "4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5"


def health_program(song, hashes, step_ms, *, opponent_icon=None):
    program = {"version": 1, "opponentHit": [], "noteMiss": []}
    if opponent_icon is not None:
        program["sourceOpponentIcon"] = opponent_icon

    def hit(source, rows, threshold=None, **selectors):
        handler = {"sourceSha256": source, "unit": "perHit", "amounts": rows, **selectors}
        if threshold is not None:
            handler["stopThreshold"] = threshold
        program["opponentHit"].append(handler)

    if H_FNF_DRAIN in hashes:
        hit(H_FNF_DRAIN, [[0, .03]], .2, excludeOpponentIcon="sans")
    if H_FRENEMY_DRAIN in hashes:
        hit(H_FRENEMY_DRAIN, [[0, .01]], .05)
    if H_GUARDIANS_DRAIN in hashes:
        hit(H_GUARDIANS_DRAIN, [[0, .01]], .2)
    if H_NOCTURNAL_DRAIN in hashes:
        hit(H_NOCTURNAL_DRAIN, [[0, .019]], .25, headsOnly=True)
    if yen_effects.H_FURDEVIL in hashes:
        hit(yen_effects.H_FURDEVIL, [[step_ms(s), a] for s, a in
            [(0, .007), (528, 0), (1040, .007), (1296, .025), (1424, .007), (1488, 0)]], .1)
    if SHATAN in hashes:
        hit(SHATAN, [[step_ms(400), .015], [step_ms(516), 0]], .05, excludeNoteType="No Animation")
        hit(SHATAN, [[step_ms(515), .0045]], .05, excludeNoteType="No Animation")
        program["unhandled"] = ["source-update-frequency-drain", "source-beat-random-health",
                                "source-equality-step-resets"]
    for source, amount, threshold in [
        ("395bab4405c14971d1912907ec030d9a9287d0d9d36c818130d12faf91920797", .016, .15),
        (H_SIMPGIRL_DRAIN, .01, .1),
    ]:
        if source in hashes and not (source == H_SIMPGIRL_DRAIN and song.get("song") == "Fanfire"):
            hit(source, [[0, amount]], threshold)
    asylum = "15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287"
    if asylum in hashes:
        sections = song.get("notes", [])
        starts, step = [], 0
        for section in sections:
            starts.append(step)
            beats = section.get("sectionBeats")
            step += float(beats) * 4 if beats is not None else float(section.get("lengthInSteps", 16))
        # Section damage and beat damage are independent source conditions.
        hit(asylum, [[0, .00425], [step_ms(2176), 0]], headsOnly=True)
        if len(starts) > 136:
            hit(asylum, [[step_ms(starts[136]), .05],
                        [step_ms(starts[137] if len(starts) > 137 else step), 0]], headsOnly=True)
        if len(starts) > 137:
            hit(asylum, [[step_ms(starts[137]), .007]], headsOnly=True)
    if H_SEBONE_DRAIN in hashes:
        hit(H_SEBONE_DRAIN, [[step_ms(1416), .05], [step_ms(1528), 0]], .1)
    if H_JCRISIS_MISS in hashes:
        program["noteMiss"].append({"sourceSha256": H_JCRISIS_MISS, "unit": "perHit", "amount": .5})
    return program


def gameplay(song, hashes, step_ms):
    rules = {"health": health_program(song, hashes, step_ms)}
    if hashes & HIDE_LEFT:
        rules["hideOpponent"] = True
    if hashes & {yen_effects.H_FURDEVIL_MIDDLE, "1ec628c30fd01c316af7416964dbfa94cd0d13eb3ec3fbbb12122e862d00c4bf"}:
        rules["centered"] = True
    if CUSTARD in hashes:
        rules["custard"] = {"goal": 10, "heal": 0.23, "ending": step_ms(1248)}
    if yen_effects.H_FURDEVIL in hashes:
        rules["drain"] = [[step_ms(step), amount, 0.1] for step, amount in
                          [(0, .007), (528, 0), (1040, .007), (1296, .025), (1424, .007), (1488, 0)]]
        rules["gainLimit"] = [[step_ms(step), amount] for step, amount in [(528, .2), (1040, 2), (1488, .2)]]
    if SHATAN in hashes:
        rules["drain"] = [[step_ms(400), .015, .05], [step_ms(515), .0195, .05], [step_ms(516), .0045, .05]]
        rules["resetHealth"] = [step_ms(400), step_ms(1024)]
        rules["laneShake"] = [[step_ms(step), amount] for step, amount in [(1,2), (1024,3), (1296,5), (1536,0)]]
    if "395bab4405c14971d1912907ec030d9a9287d0d9d36c818130d12faf91920797" in hashes:
        rules["drain"] = [[0, 0.016, 0.15]]
    if "4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5" in hashes:
        rules["drain"] = [[0, 0.01, 0.1]]
        rules["lightPulse"] = True
    if "47ab453326f7663f07794da16dac9b519d829fcdb9efa278e4f4bfcc99d75570" in hashes:
        rules["spaceHeal"] = 0.1
    if "15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287" in hashes:
        rules["drain"] = [[0, 0.00425, 0], [step_ms(2176), 0.05, 0], [step_ms(2192), 0.007, 0]]
    if "3d5a7015f1e2ba1050078b0fd19f06d044aa8c3284169a29afcb547e2a61c454" in hashes:
        rules["laneWave"] = [step_ms(384), step_ms(512), 10, 0.25]
    return rules


def _png(image):
    out = io.BytesIO()
    image.save(out, format="PNG", compress_level=3)
    return out.getvalue()


def icon(path):
    from PIL import Image, ImageOps

    with Image.open(path) as src:
        if src.width > 2048 or src.height > 1024:
            raise ValueError(f"Unexpected icon dimensions in {path}")
        cell = src.convert("RGBA").crop((0, 0, src.width // 2 if src.width > src.height else src.width, src.height))
    box = cell.getbbox()
    if box:
        return _png(ImageOps.pad(cell.crop(box), (150, 150), method=Image.Resampling.LANCZOS))


# A string fills the camera. Tuples give a layer's left, top, width and height as fractions of the stage.
LAYERS = {
    "satan": [("satancarpet", 0.28, 0.76, 0.44, 0.16), ("satanlight", 0.35, 0.20, 0.30, 0.68),
              ("satanlightbulb", 0.47, -0.02, 0.06, 0.25)],
    "aub": ["aub"], "crip": ["crip"], "crunch": ["1crun"], "jeff": ["hallway"],
    "rer": ["1r"], "rafg": ["1rafg"], "dombedroom": ["shwardance/back"],
    "back": ["mes/back"], "m": ["M"],
    "forest": ["dayforest/forest"], **{f"forest{i}": [f"dayforest/forest{i}"] for i in range(2, 6)},
    "stage2": ["stage2/cielo", ("stage2/nubes", 0.22, 0.04, 0.76, 0.36),
               ("stage2/ciudad", 0.29, 0.20, 0.46, 0.56), "stage2/stageback",
               ("stage2/stagefront", -0.1, 0.78, 1.2, 0.44), ("stage2/lamparas", 0.13, 0.7, 0.75, 0.15)],
    "guardianred": ["stage2/cielo2", ("stage2/laser1", 0.38, -0.04, 0.16, 0.88),
                    ("stage2/laser2", 0.62, -0.04, 0.16, 0.88), ("stage2/ciudad copia", 0.29, 0.20, 0.46, 0.56),
                    "stage2/stageback", ("stage2/stagefront", -0.1, 0.78, 1.2, 0.44),
                    ("stage2/lamparas", 0.13, 0.7, 0.75, 0.15)],
    "signalred": ["city"], "signalblue": ["city2"],
    "curtains": ["stages/Dad/bg", ("stages/Dad/scafolding", -0.1, -0.05, 1.2, 0.38), "stages/Dad/curtains"],
    "motorway": ["stages/Mom/cloudy sky", ("stages/Mom/limo back", -0.05, 0.46, 1.15, 0.27),
                 ("stages/Mom/limo front", 0.03, 0.61, 1, 0.43)],
    "railyard": ["stages/Pico/sky", "stages/Pico/city", "stages/Pico/window",
                 ("stages/Pico/trains", -0.08, 0.46, 1.18, 0.38), ("stages/Pico/trainwin", -0.08, 0.46, 1.18, 0.38),
                 ("stages/Pico/ground", -0.04, 0.46, 1.08, 0.64)],
    "attic": ["stages/Spooky/halloween_bglow"],
    "fracture1": ["stages/finale/crack1low"], "fracture2": ["stages/finale/2cracklow"],
    "fracture3": ["stages/finale/3cracklow"], "fracture4": ["stages/finale/4crack2"],
    "signalend": ["stages/BGfinale/Bg1Low", "stages/BGfinale/Bg2", "stages/BGfinale/Bg4", "stages/BGfinale/Fg2"],
    "mustard": ["bg/bg"],
    "buck 2": ["whitebg"], "buck": ["whitebg"],
    "sex": ["onlyfans", ("frontfart", 0, 0.78, 1, 0.29)], "sexalt": ["grillCRY"],
    "kora we": [("stages/kora/bg2", -0.62, -0.62, 2.55, 4.53), ("stages/kora/bg4", 0.09, 0.1, 0.38, 0.32),
                ("stages/kora/bg3", -0.49, 0.1, 1.4, 0.76), ("stages/kora/bg1", -0.04, 0.75, 1.68, 1)],
    "17zak": ["stages/devilBG/BG1"], "domain": ["stages/devilBG/BG2"],
    "asylum": ["stages/asylum/item", "stages/asylum/item2", "stages/asylum/item3"],
    "laranjobg": ["stages/laranjoBG/room"],
    "mens_place": ["stages/j_bg/j2-2", "stages/j_bg/j3", "stages/j_bg/j4",
                   ("stages/j_bg/j7", 0.74, 0.08, 0.52, 0.95), ("stages/j_bg/j8", -0.04, 0.64, 0.6, 0.74),
                   ("stages/j_bg/j10", 0.38, 0.72, 0.23, 0.42)],
    "freefall": ["stages/j_bg/j2-2", "stages/j_bg/j4", ("stages/j_bg/j9", 0.1, 0.05, 0.17, 0.38)],
    "snowfield": ["stages/j_bg/bro2", ("stages/j_bg/bro1", 0, 0.34, 1, 0.66)],
    "nullbg": ["stages/NullBG/NullBG2", "stages/NullBG/NullBG"],
    "nullshadow": ["stages/NullBG/NullBG2"], "wacky": ["stages/NullBG/wackybg"],
    "ravejagt": [f"stages/ravejagt/a{i}" for i in (1, 2, 5, 4, 3)],
    "repobg": ["stages/repobg/back", "stages/repobg/repobg", "stages/repobg/door"],
    "sebone": ["stages/seboneBG/bg2"],
    "12am": ["stages/12am/punkettBG2K"], "64": ["stages/64/bg"],
    "cgbg": ["stages/cg/cgbg"], "chromabg": [f"stages/chroma/{k}" for k in ("SKY", "BG", "MG", "FG")],
    "ckbg": ["stages/ck/ckbg22", "stages/ck/cktable"], "crypbg3": ["stages/cryp/newcrypbg3"],
    "dareibg": ["stages/darei/dareibg"], "fidybg": [f"stages/fidy/{k}" for k in ("temop", "buildings", "signs", "ffloor", "fen_ce")],
    "fuegobg": ["stages/fuego/fuego_bg2"], "idiobg": ["stages/morado/idio_bg"],
    "izzybg": ["stages/izzy/izzy0", "stages/izzy/izzy1", ("stages/izzy/izzy2", 0.6, 0.23, 0.52, 0.76),
               "stages/izzy/izzy5", ("stages/izzy/izzycloud1", 0.01, 0.16, 0.36, 0.41),
               ("stages/izzy/izzycloud2", 0.55, 0.12, 0.45, 0.36), ("stages/izzy/izzycloud3", 0.3, 0.64, 0.55, 0.37)],
    "izzyday": ["stages/izzy/izzy0", "stages/izzy/izzy1", ("stages/izzy/izzy2", 0.6, 0.23, 0.52, 0.76),
                ("stages/izzy/izzy3", 0, 0.36, 1, 0.72), "stages/izzy/izzy4"],
    "jaybg": ["stages/UNUSED/machotaco"], "jcybg": [f"stages/jcy/jcy{i}" for i in (1, 2, 3)],
    "josee": ["stages/bleh/bgAssets"], "junobg": ["stages/neeb/bulletin"],
    "novabg": ["stages/jads/yeahspace", ("stages/jads/yeahground", 0, 0.64, 1, 0.45)],
    "olivbg": ["shaders/olivtest"], "secter0": ["stages/dogshi/bgbackds", ("stages/dogshi/frontds", -0.25, 0.48, 1.5, 0.89)],
    "slitherbg": ["stages/slitherman/slithermanbg"],
    "speedz": [("stages/speedz/sky", 0, 0, 1, 0.66), ("stages/speedz/sunny", 0.81, 0.15, 0.07, 0.125),
               ("stages/speedz/island", 0.16, 0.29, 0.25, 0.32), ("stages/speedz/seaanim", 0, 0.51, 1, 0.43),
               ("stages/speedz/sand", 0, 0.72, 1, 0.45)],
    "spookybg": ["stages/spooky/spookybgvar", "stages/spooky/overlight"], "verbbg": ["stages/verb/verb_bg"],
    "wingzbg": ["stages/wingz/jackiebg2", "stages/wingz/jackietrain", "stages/wingz/wing3"],
    "yeahplaza": ["stages/yeahplaza/bg-sky", "stages/yeahplaza/bg1"], "yunopark": ["stages/yuno/yunobg2"],
}


def _xml(path, sources):
    sources.add(path)
    raw = path.read_bytes()
    if b"<!ENTITY" in raw.upper() or len(raw) > 12_000_000:
        raise ValueError(f"Unexpected sprite metadata in {path}")
    return ET.fromstring(raw)


def _frame(src, entry):
    x, y, w, h = (int(float(entry.get(k))) for k in ("x", "y", "width", "height"))
    if not (0 <= x < x+w <= src.width and 0 <= y < y+h <= src.height):
        raise ValueError("Out-of-bounds sprite dimensions")
    frame = src.crop((x, y, x + w, y + h)).convert("RGBA")
    return frame.rotate(90, expand=True) if entry.get("rotated") == "true" else frame


def _frame_order(name):
    stem = name.rstrip("0123456789")
    digits = name[len(stem):]
    return (stem.casefold(), int(digits) if digits else -1, name.casefold())


def _canvas_frame(src, entry):
    from PIL import Image

    crop = _frame(src, entry)
    width = int(float(entry.get("frameWidth") or entry.get("width")))
    height = int(float(entry.get("frameHeight") or entry.get("height")))
    if width <= 0 or height <= 0:
        raise ValueError("Invalid sprite canvas dimensions")
    canvas = Image.new("RGBA", (width, height))
    canvas.paste(crop, (-int(float(entry.get("frameX") or 0)), -int(float(entry.get("frameY") or 0))))
    return canvas


def _sheet(path, sources, prefix=None):
    from PIL import Image, ImageOps

    frames = _xml(path.with_suffix(".xml"), sources).findall("SubTexture")
    if prefix is None:
        if not 1 <= len(frames) <= 36:
            raise ValueError(f"Invalid frame count in {path}")
        cols = math.ceil(math.sqrt(len(frames)))
        with Image.open(path) as src:
            first = _frame(src, frames[0])
            first.thumbnail((2048 // cols, 2048 // cols), Image.Resampling.LANCZOS)
            w, h = first.size
            sheet = Image.new("RGBA", (w*cols, h*math.ceil(len(frames)/cols)))
            for i, frame in enumerate(frames):
                cell = ImageOps.pad(_frame(src, frame), (w, h), method=Image.Resampling.LANCZOS)
                sheet.paste(cell, (i%cols*w, i//cols*h))
        return _png(sheet), [w, h, cols, len(frames)]
    frames = [frame for frame in frames
              if str(frame.get("name") or "").casefold().startswith(prefix.casefold())]
    frames.sort(key=lambda frame: _frame_order(str(frame.get("name") or "")))
    if not 1 <= len(frames) <= 256:
        raise ValueError(f"Invalid frame count in {path}")
    cols = math.ceil(math.sqrt(len(frames)))
    width = max(int(float(frame.get("frameWidth") or frame.get("width"))) for frame in frames)
    height = max(int(float(frame.get("frameHeight") or frame.get("height"))) for frame in frames)
    bound = 2048 // cols
    scale = min(1.0, bound / width, bound / height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    sheet = Image.new("RGBA", (w * cols, h * math.ceil(len(frames) / cols)))
    with Image.open(path) as src:
        for i, frame in enumerate(frames):
            cell = ImageOps.pad(_canvas_frame(src, frame), (w, h), method=Image.Resampling.LANCZOS)
            sheet.paste(cell, (i % cols * w, i // cols * h))
    return _png(sheet), [w, h, cols, len(frames)]


# The stage XML also lists performers and animated extras. Only scenery belongs on the set.
GUMBALL_LAYERS = {
    "backrooms": ("bg",),
    "bro": ("backWall", "floor", "backShelf", "stairs", "wall", "tv", "plant", "shelf"),
    "ena": ("bg", "polygons", "platform"),
    "highschool": ("sky", "trees", "school", "floor", "leaves", "petals"),
    "philly": ("sky", "buildings", "windows", "ground"),
    "room": ("back", "tv"),
    "snowdin": ("sky", "forest", "trees", "snow"),
    "tank": ("sky", "mountains", "bg2", "bg1", "ground", "objects"),
}


def gumball_scene(root, stage, artifacts, sources, events=()):
    from PIL import Image

    xml = _xml(root / "data/stages" / f"{stage}.xml", sources)
    sprites = {s.get("sprite"): s for s in xml.iter("sprite")}
    layers = []
    for name in GUMBALL_LAYERS[stage]:
        sprite = sprites[name]
        rel = f"stages/{stage}/{name}.png"
        path = root / "images" / rel
        sources.add(path)
        dest = "Assets/Stages/" + rel
        with Image.open(path) as src:
            scale = float(sprite.get("scale", 1))
            rect = [float(sprite.get("x", 0)) / 1280, float(sprite.get("y", 0)) / 720,
                    src.width * scale / 1280, src.height * scale / 720]
            if not all(math.isfinite(v) and abs(v) <= 5 for v in rect) or scale <= 0:
                raise ValueError(f"Invalid stage bounds for {rel}")
            src.thumbnail((1280, 960), Image.Resampling.LANCZOS)
            artifacts[dest] = _png(src.convert("RGBA"))
        layers.append({"path": dest, "rect": rect})
    scene = {"color": "#181825", "layers": layers, "cues": []}
    script = root / "data/stages/tank.hx"
    if stage == "tank" and script.is_file() and sources.add(script)["sha256"] == FIREBRAND_STAGE:
        art = root / "images/stages/tank"
        heads = []
        atlas = _xml(art / "stupidma.xml", sources)
        sources.add(art / "stupidma.png")
        with Image.open(art / "stupidma.png") as sheet:
            for index, frame in enumerate(atlas.findall("SubTexture")):
                dest = f"Assets/StageCallbacks/Firebrand/head_{index}.png"
                artifacts[dest] = _png(_frame(sheet, frame))
                heads.append(dest)
        frames = [frame.attrib for frame in _xml(art / "boom.xml", sources).findall("SubTexture")]
        sources.add(art / "boom.png")
        burst = sprite_frames.character(art / "boom.png", frames,
            [{"anim": "boom", "name": "boom", "fps": 24}],
            "Assets/StageCallbacks/Firebrand/boom", artifacts, _png)
        sound = root / "sounds/gun.ogg"
        dest = "Assets/StageCallbacks/Firebrand/gun.ogg"
        artifacts[dest] = (sound, sources.add(sound))
        from mutagen import File
        duration = File(sound).info.length * 1000
        for event in events:
            if event["name"] == "HScript Call" and event["params"] == ["tankShoot", ""]:
                scene["cues"].append({"time": event["time"], "end": event["time"] + duration,
                                      "kind": "sound", "path": dest})
        scene["callbacks"] = {"kind": "firebrand", "sourceSha256": FIREBRAND_STAGE,
                              "heads": heads, "burst": burst}
    return scene


def build(pack, root, song_id, stage, cues, artifacts, sources, warnings):
    from PIL import Image, ImageOps

    stage = stage.casefold()
    white = stage in ("17buck", "white", "buck", "buck 2")
    color = {"satan": "#19131a", "pure": "#98bce9", "bfbg": "#0b0913", "deadlight": "#070610"}.get(stage)
    scene = {"color": color or ("#FFFFFF" if white else "#000000"), "layers": [], "cues": []}
    if stage == "pure":
        warnings.append({"code": "stage-adaptation", "message": "The five 1shni layers are missing. Studio uses a 3D field."})
    image_dir = root / ("shared/images" if pack == "simpgirl" else "images")
    layers = LAYERS.get(stage, [])
    if song_id == "chromokopia" and stage == "izzybg":
        layers = ["stages/chromokopia/bg"]
    for layer in layers:
        name = layer if isinstance(layer, str) else layer[0]
        path = image_dir / f"{name}.png"
        out = f"Assets/Stages/{name}.png"
        if out not in artifacts:
            sources.add(path)
            with Image.open(path) as raw:
                if path.with_suffix(".xml").is_file():
                    frames = _xml(path.with_suffix(".xml"), sources).findall("SubTexture")
                    image = _frame(raw, max(frames, key=lambda f: int(f.get("width")) * int(f.get("height"))))
                else:
                    image = raw.convert("RGBA")
                if isinstance(layer, str):
                    image = ImageOps.fit(image, (768, 432), Image.Resampling.LANCZOS)
                else:
                    image.thumbnail((1024, 768), Image.Resampling.LANCZOS)
                artifacts[out] = _png(image)
        entry = {"path": out, "rect": [0, 0, 1, 1] if isinstance(layer, str) else layer[1:]}
        if name == "stages/izzy/izzy4":
            entry["blend"] = "add"
        scene["layers"].append(entry)
    sheets = {}
    for cue in cues:
        source = cue["path"]
        if ".." in PurePosixPath(source).parts or source.startswith("/") or ":" in source or "\\" in source:
            raise ValueError("Unexpected scene path")
        path = root / source
        if pack == "yen" and source.startswith("videos/"):
            path = root.parent / source
        if pack == "game-guardians" and source == "videos/gameGuardiansCutscene.mp4":
            path = sources.root / "bin/assets" / source
        dest = f"Assets/Scenes/{source}"
        if not path.is_file():
            warnings.append({"code": "missing-scene-file", "message": f"Missing {source}"})
            continue
        entry = sources.add(path)
        if "fps" in cue or "frame" in cue:
            prefix = cue.get("sheetPrefix")
            sheet_dest = dest
            if prefix:
                sheet_dest = dest[:-4] + f"-{prefix}.png" if dest.endswith(".png") else f"{dest}-{prefix}"
            if sheet_dest not in sheets:
                artifacts[sheet_dest], sheets[sheet_dest] = _sheet(path, sources, prefix)
            cue = {key: value for key, value in cue.items() if key != "sheetPrefix"}
            cue["sheet"] = sheets[sheet_dest]
            dest = sheet_dest
        else:
            artifacts[dest] = (path, entry)
        scene["cues"].append({**cue, "path": dest})
    return scene


def stage_changes(hashes, step_ms, events):
    if PIBBY_EVENTS in hashes:
        steps = [(416, "signalred"), (672, "bfbg"), (800, "signalblue"), (1184, "bfbg"),
                 (1568, "curtains"), (1696, "motorway"), (1952, "railyard"), (2208, "attic"),
                 (2464, "fracture1"), (2528, "fracture2"), (2600, "fracture3"), (2656, "fracture4"),
                 (2722, "bfbg"), (2724, "signalend")]
    elif "4a2f7372e61e8c29f4a52f22fa7b14248a4e89df9e736130f555f858810ac907" in hashes:
        steps = [(532 * 4, "guardianred")]
    elif FOREST in hashes:
        steps = [(318, "deadlight"), (335, "forest2"), (608, "deadlight"), (736, "forest3"),
                 (864, "forest4"), (992, "forest5"), (1120, "deadlight")]
    elif yen_effects.H_NULLBG_STAGE in hashes:
        steps = [(1020, "wacky")]
        if "d861868b313a5cf939a691216e20adde45371a97bdc693530c352a6c8e2fb8cf" in hashes:
            steps.insert(0, (571, "nullshadow"))
    elif yen_effects.H_FURDEVIL in hashes:
        steps = [(528, "domain"), (1040, "17zak"), (1488, "domain")]
    elif yerman_effects.H_IZZBG in hashes:
        steps = [(128, "izzyday")]
    elif yen_effects.H_MENS_HX in hashes:
        sets = {"falling": "freefall", "dokodakoko": "snowfield"}
        return [{"time": e["time"], "stage": sets[e["params"][1]]} for e in events
                if e["name"] == "" and len(e["params"]) >= 2 and e["params"][0] == "mens event"
                and str(e["params"][1]) in sets]
    else:
        return []
    return [{"time": step_ms(step), "stage": stage} for step, stage in steps]


# Durations are measured in milliseconds. Beat callbacks use the declared song's tempo map.
MOVIES = {
    "844dff6b179b4a7d6adf27a16e3183f362cb3975c6a113daf24b3e43626b3f7c": ("gameGuardiansCutscene", None, 6293),
    PIBBY_EVENTS: ("retry", None, 3200),
    "ec0b104d4a2e597b382dfa9fd9ee23e2f7b341e4e370a73c5f00813bfe43103b": ("shintro", 0, 14600),
    "9990333f37571ba69fd88594843d6501f74c115179b9232e29fd1dc057a5c605": ("freespirit", 0, 12866.667),
    "36c0b0177ecaed95a913a130382a798eaff41862e650da6409eae5b69066d0b6": ("two", 347, 2400),
    "8edd3668a63af4fd5c28ea24aba3cb10665986e3c6bdeeebaf0e6f645fccd743": ("sholyb", 182, 14466.667),
    "7768199e25fa8a66cca000e56a67109822030672607fc77ad14f9ed075b02be8": ("death", 202, 13333.333),
}


def extra_cues(hashes, step_ms, events, duration, *, stage_zoom=1):
    cues = []

    def image(name, start, end, **props):
        if end > start:
            cues.append({"time": start, "end": end, "kind": "image", "path": f"images/{name}.png", **props})

    def stage_image(name, start, end, *, rect, **props):
        x, y, width, height = rect
        image(name, start, end,
              rect=[0.5 + (x - 0.5) * stage_zoom, 0.5 + (y - 0.5) * stage_zoom,
                    width * stage_zoom, height * stage_zoom], **props)

    for script, (name, beat, length) in MOVIES.items():
        if script in hashes:
            start = 0 if beat is None else step_ms(beat * 4)
            cues.append({"time": start, "end": start + length, "kind": "video", "path": f"videos/{name}.mp4",
                         "preRoll": beat is None})
    if SHATAN in hashes:
        image("shatan/satan", 0, step_ms(256), fadeIn=20000, zoomMs=30000)
    if "d43d47a37215e47bbce54e699ec90df6966945ca7ad600b6aff3ee5864676436" in hashes:
        for index, event in enumerate(events):
            params = event["params"]
            if event["name"] == "Image Flash" and params and params[0] in ("cricket", "shwardeath"):
                image(params[0], event["time"], duration, sourceEventIndex=index)
    if FOREST in hashes:
        image("dayforest/text", 0, step_ms(32), rect=[.477,.014,.393,.07])
        for start in (608,1120):
            image("screeneffect", step_ms(start), step_ms(start+128), stretch=True)
    if CUSTARD in hashes:
        for ending in ("good", "bad"):
            image(f"endings/{ending}Ending", step_ms(1248), duration, ending=ending, stretch=True)
    if STATIC in hashes:
        start = None
        for event in events:
            if event["name"] != "TooSlowFlashinShit":
                continue
            if start is not None:
                image("daSTAT", start, event["time"], fps=24, loop=True, opacity=.5, stretch=True, motion=True)
            start = None if event["params"][:1] == ["destroy"] else event["time"]
        if start is not None:
            image("daSTAT", start, duration, fps=24, loop=True, opacity=.5, stretch=True, motion=True)
    if yerman_effects.H_IZZBG in hashes:
        start = step_ms(444)
        image("stages/izzy/speakerblast", start, step_ms(448), fadeIn=200, opacity=.6, motion=True)
        image("stages/izzy/speakerblast2", start, start+3000, fadeOut=3000, opacity=.5, motion=True)
        image("stages/izzy/speakerflash", start, step_ms(448), fps=24, fadeOut=500, motion=True)
        for i, step in enumerate((664, 696)):
            image("stages/izzy/activationWindows", step_ms(step), step_ms(step+8), frame=i, rect=[.32,.29,.36,.42])
    if "b717cea0fe872800063bff7c0674eb2eafcfcf88a1cfc5594abbffc13c23a68b" in hashes:
        image("stages/asylum/asylum video", step_ms(1632), step_ms(1648), fps=24)
    if yen_effects.H_ASYLUM_SCRIPT_HX in hashes:
        steps = (2176,2180,2182,2184,2188,2192)
        for i, (start, stop) in enumerate(zip(steps, steps[1:])):
            image("stages/asylum/endgame", step_ms(start), step_ms(stop), frame=i)
    if H_AHHA_EVENT in hashes and H_SPEEDZ_STAGE in hashes:
        for index, event in enumerate(events):
            if event["name"] == "ahha":
                stage_image("stages/speedz/ahha", event["time"], duration, fps=24, sheetPrefix="ahha",
                            rect=[0.59375, 0.069444, 0.703125, 0.486111], sourceEventIndex=index)
    return cues
