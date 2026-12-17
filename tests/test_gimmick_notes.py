import hashlib
import io
import json
import tempfile
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path

from PIL import Image

from converters import codename_to_afn as converter, gimmick_notes, stage_scenes


ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "build/parity-wave2-1.6.1/packs"
MODS = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted")
NOCTURNAL = MODS / "nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)"
CHART_FILE = "data/nocturnal-protocol/nocturnal-protocol-hard.json"
SCRIPT_FILE = "custom_notetypes/CustardNote.lua"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class GimmickTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pfn-notes-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.sources = converter._Sources(self.root)
        self.warnings = []
        self.artifacts = {}

    def stage(self, chart, sha=gimmick_notes.NOCTURNAL_CHART):
        return gimmick_notes.stage_gimmicks(self.root, chart, sha, self.sources, self.artifacts, self.warnings)

    def original_chart(self):
        if not NOCTURNAL.is_dir():
            self.skipTest("Nocturnal Protocol source files unavailable")
        for relative in (CHART_FILE, SCRIPT_FILE, "images/custard.png", "images/custard.xml"):
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((NOCTURNAL / relative).read_bytes())
        raw = self.sources.json(self.root / CHART_FILE)
        self.assertEqual(self.sources.files[CHART_FILE]["sha256"], gimmick_notes.NOCTURNAL_CHART)
        return converter.convert_psych_chart(raw, song_id="nocturnal-protocol", script_hashes={stage_scenes.CUSTARD})

    def test_inventory_keeps_untyped_rows_stacks_and_section_ownership(self):
        chart = {"song": {"song": "other", "notes": [
            {"mustHitSection": True, "sectionNotes": [[0, 3, 0], [0, 3, 10, ""], [0, 3, 0, "CustardNote"]]},
            {"mustHitSection": False, "sectionNotes": [[1, 0, 250, "CustardNote"], [2, 4, 0, "CustardNote"]]},
        ]}}
        rows = gimmick_notes.note_inventory(chart)
        self.assertEqual([row["type"] for row in rows], [None, "", "CustardNote"])
        self.assertEqual(rows[2], {"type": "CustardNote", "heads": 3, "playerHeads": 2,
                                   "opponentHeads": 1, "holds": 1})
        self.assertEqual(self.stage(chart), {})
        self.assertEqual(self.sources.files, {})
        self.assertEqual(self.artifacts, {})

    def test_only_the_matching_chart_and_exact_script_can_enable_a_pickup(self):
        path = self.root / SCRIPT_FILE
        path.parent.mkdir()
        path.write_bytes(b"unreviewed")
        chart = {"song": {"song": "nocturnal-protocol", "notes": [
            {"mustHitSection": True, "sectionNotes": [[i, i % 4, 0, "CustardNote"] for i in range(10)]},
        ]}}
        self.assertEqual(self.stage(chart, "0" * 64), {})
        self.assertEqual(self.warnings[-1]["code"], "gimmick-chart-unreviewed")
        self.assertEqual(self.sources.files, {})
        self.assertEqual(self.stage(chart), {})
        self.assertEqual(self.warnings[-1]["source"], SCRIPT_FILE)
        self.assertEqual(self.artifacts, {})

    def test_mismatched_direction_or_clipped_image_cannot_become_a_shared_sprite(self):
        png = io.BytesIO()
        Image.new("RGBA", (6, 4), (19, 23, 73, 255)).save(png, format="PNG")
        frames = "".join(f'<SubTexture name="{color}0000" x="0" y="0" width="4" height="3" '
                         'frameX="0" frameY="-1" frameWidth="4" frameHeight="4"/>'
                         for color in ("purple", "blue", "green", "red"))
        xml = f"<TextureAtlas>{frames}</TextureAtlas>"
        head = gimmick_notes._custard_head(png.getvalue(), xml.encode())
        self.assertEqual(head.getbbox(), (0, 1, 4, 4))
        with self.assertRaisesRegex(ValueError, "directions"):
            gimmick_notes._custard_head(png.getvalue(), xml.replace('x="0"', 'x="1"', 1).encode())
        with self.assertRaisesRegex(ValueError, "clipped"):
            gimmick_notes._custard_head(png.getvalue(), xml.replace('frameX="0"', 'frameX="1"').encode())

    def test_supplied_pickups_retain_pixels_identity_and_one_owned_pack_file(self):
        chart, report = self.original_chart()
        before = deepcopy(chart)
        rules = self.stage(chart)
        self.assertEqual(chart, before)
        self.assertFalse(self.warnings)
        self.assertEqual(list(rules), ["CustardNote"])
        pickup = rules["CustardNote"]
        self.assertEqual(pickup["sourceSha256"], stage_scenes.CUSTARD)
        self.assertEqual((pickup["playerHeads"], pickup["opponentHeads"], pickup["holds"]), (10, 0, 0))
        self.assertTrue(pickup["headsOnly"] and pickup["noAnimation"])
        self.assertFalse(pickup["isSustainNote"])
        self.assertEqual((pickup["scale"], pickup["feedbackMs"]), (0.7, 2000))
        self.assertEqual(pickup["targets"], [
            [48000, 0], [72000, 3], [93473.6842105263, 3], [110842.105263158, 2], [115421.052631579, 2],
            [132473.684210526, 3], [146368.421052631, 1], [174315.789473684, 0], [191684.210526316, 3],
            [196736.842105263, 0],
        ])
        health = report["gameplay"]["custard"]
        self.assertEqual((health["goal"], health["heal"]), (10, 0.23))
        self.assertAlmostEqual(health["ending"] - pickup["targets"][-1][0], 315.79, places=2)
        self.assertEqual(set(self.sources.files), {SCRIPT_FILE, CHART_FILE, "images/custard.png", "images/custard.xml"})
        self.assertEqual(list(self.artifacts), ["Assets/Notes/CustardNote.png"])
        self.assertEqual(self.stage(chart), rules)
        report["gameplay"]["gimmicks"] = rules
        self.artifacts["manifest.json"] = converter._json_bytes({"gameplay": report["gameplay"]})
        self.artifacts["import-report.json"] = converter._json_bytes({"charts": [report]})
        output = self.root / "out"
        converter._write_output(output, self.artifacts, "nocturnal-protocol", replace=False)
        converter._validate_owned_output(output, "nocturnal-protocol")
        decoded = json.loads((output / "manifest.json").read_bytes())["gameplay"]["gimmicks"]
        self.assertEqual(decoded, rules)
        path = output / decoded["CustardNote"]["headImage"]
        self.assertEqual(digest(path.read_bytes()), pickup["headSha256"])
        with Image.open(path) as head:
            self.assertEqual((head.mode, head.size, head.getbbox()), ("RGBA", (152, 152), (1, 42, 150, 131)))
            self.assertEqual(digest(head.tobytes()), "cfa20a973aef2a062193281fb6330641dac6d6302e31fe9c0b25fec9bf1c5ea0")
        path.write_bytes(b"changed")
        with self.assertRaises(converter.ImportValidationError):
            converter._validate_owned_output(output, "nocturnal-protocol")

    def test_changed_sources_never_publish_a_dangling_asset(self):
        chart, _ = self.original_chart()
        for name in (SCRIPT_FILE, "images/custard.png", "images/custard.xml"):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                self.sources.add(path)
                path.write_bytes(original + b"\n")
                self.assertEqual(self.stage(chart), {})
                self.assertEqual(self.warnings[-1]["source"], name)
                path.unlink()
                self.assertEqual(self.stage(chart), {})
                path.write_bytes(original)
        self.assertEqual(self.artifacts, {})

    def test_pickup_identity_excludes_opponents_holds_and_repeated_targets(self):
        chart, _ = self.original_chart()
        for new_row in ([48000, 4, 0, "CustardNote"], [48000, 0, 1, "CustardNote"],
                        [72000, 3, 0, "CustardNote"], [48000, 0, 0, "No Animation"]):
            with self.subTest(row=new_row):
                changed = deepcopy(chart)
                first = next(row for section in changed["song"]["notes"] for row in section["sectionNotes"]
                             if row[3:] == ["CustardNote"])
                first[:] = new_row
                self.assertEqual(self.stage(changed), {})
                self.assertEqual(self.warnings[-1]["code"], "custard-targets")
        self.assertEqual(self.artifacts, {})

    def test_motion_scripts_are_independently_gated_and_preserve_durations(self):
        original = MODS / "mesmerized/Mesmerized"
        if not original.is_dir():
            self.skipTest("Mesmerized source files unavailable")
        raw = (original / "data/Mesmerized/mesmerized-mesmerized.json").read_bytes()
        chart, _ = converter.convert_psych_chart(json.loads(raw), song_id="mesmerized")
        before = deepcopy(chart)
        scripts = self.root / "custom_notetypes"
        scripts.mkdir()
        for name in ("GoFasttrolled.lua", "SwicthYtrolled.lua"):
            (scripts / name).write_bytes((original / "custom_notetypes" / name).read_bytes())
        rules = self.stage(chart, digest(raw))
        self.assertEqual(chart, before)
        self.assertEqual({row["noteType"]: row["holds"] for row in self.warnings},
                         {"GoFasttrolled": 1, "SwicthYtrolled": 8})
        keys = ("playerHeads", "opponentHeads", "holds", "offsetY", "angle", "returnMs", "rate", "maxRatio")
        self.assertEqual(tuple(rules["SwicthYtrolled"][k] for k in keys), (2, 39, 8, -360, -360, 950, 6, 1))
        self.assertEqual(tuple(rules["GoFasttrolled"][k] for k in keys), (0, 144, 1, 4160, 0, 900, 10, 4))
        for rule in rules.values():
            self.assertEqual(rule["holdPolicy"], "followHead")
            self.assertNotIn("headImage", rule)
        (scripts / "GoFasttrolled.lua").unlink()
        self.assertEqual(list(self.stage(chart, digest(raw))), ["SwicthYtrolled"])
        self.assertEqual(self.artifacts, {})


class SuppliedChartInventory(unittest.TestCase):
    def test_all_routes_match_original_type_ownership_and_hold_counts(self):
        manifests = sorted(PACKS.glob("*/manifest.json"))
        if not MODS.is_dir() or not manifests:
            self.skipTest("Supplied sources and wave 2 packs unavailable")
        self.assertEqual(len(manifests), 14)
        totals, typed, routes, bindings = Counter(), Counter(), Counter(), {}
        for path in manifests:
            manifest = json.loads(path.read_bytes())
            provenance = manifest["provenance"]
            source = MODS / provenance["sourcePack"]
            if path.parent.name == "ImportedMod":
                source = ROOT / "FNFModTest (Uses Codename Engine)"
            elif path.parent.name == "KoraImport":
                source = MODS / "Vs Kora/assets"
            sources = converter._Sources(source.resolve())
            for song in manifest["songs"]:
                for diff in song["difficulties"]:
                    chart = json.loads((path.parent / diff["chart"]).read_bytes())
                    original = source / diff["source"]
                    raw = original.read_bytes()
                    self.assertEqual(digest(raw), diff["sourceSha256"], original)
                    data = json.loads(raw)
                    routes[provenance["sourceFormat"]] += 1
                    if data.get("codenameChart"):
                        rows = [(n, line["type"]) for line in data["strumLines"] for n in line["notes"]]
                        self.assertTrue(all(note["type"] == 0 for note, _ in rows))
                        expected = [("", side == 1, n["sLen"], n["time"], n["id"]) for n, side in rows]
                    else:
                        src = data["song"] if isinstance(data.get("song"), dict) else data
                        absolute = str(src.get("format")).startswith("psych_v1")
                        expected = [(r[3] if len(r) > 3 else None, (r[1] < 4) == (absolute or sec.get("mustHitSection", False)),
                                     r[2], r[0], r[1] % 4) for sec in src["notes"] for r in sec["sectionNotes"] if r[1] != -1]
                    exported = [(r[3] if len(r) > 3 else None, (r[1] < 4) == sec["mustHitSection"], r[2], r[0], r[1] % 4)
                                for sec in chart["song"]["notes"] for r in sec["sectionNotes"]]
                    self.assertEqual(Counter(expected), Counter(exported), original)
                    actual = gimmick_notes.note_inventory(chart)
                    self.assertEqual(sum(row["heads"] for row in actual), len(expected), original)
                    for row in actual:
                        name = row["type"]
                        matching = [(p, length > 0) for t, p, length, _, _ in expected if t == name]
                        self.assertEqual((row["heads"], row["playerHeads"], row["holds"]),
                                         (len(matching), sum(p for p, _ in matching), sum(h for _, h in matching)), original)
                        totals[name] += row["heads"]
                    typed[any(row["type"] for row in actual)] += 1
                    artifacts, warnings = {}, []
                    result = gimmick_notes.stage_gimmicks(original.parents[2], chart, digest(raw), sources, artifacts, warnings)
                    self.assertTrue(all(w["code"] == "gimmick-hold-motion" for w in warnings), warnings)
                    if result:
                        bindings[diff["chart"]] = {name: rule["heads"] for name, rule in result.items()}
                    self.assertEqual(bool(artifacts), "CustardNote" in result)
        self.assertEqual(routes, {"PsychEngine": 101, "Codename": 12})
        self.assertEqual(typed, {False: 77, True: 36})
        self.assertEqual(totals, {None: 65874, "": 16973, "No Animation": 720, "GF Sing": 1471,
                                  "Alt Animation": 1514, "Hey!": 8, "GRIM Sing": 220, "Kokorate Sing": 355,
                                  "alt2": 276, "CustardNote": 10, "SwicthYtrolled": 41, "GoFasttrolled": 144})
        self.assertEqual(bindings, {
            "Charts/nocturnal-protocol.hard.json": {"CustardNote": 10},
            "Charts/mesmerized.mesmerized.json": {"SwicthYtrolled": 41, "GoFasttrolled": 144},
            "Charts/blueballed.normal.json": {"alt2": 92},
            "Charts/blueballed.easy.json": {"alt2": 85},
            "Charts/blueballed.hard.json": {"alt2": 99},
            "Charts/asylum.buck.json": {"GF Sing": 342, "GRIM Sing": 220, "Kokorate Sing": 355},
            "Charts/am2-00.buck.json": {"No Animation": 57, "GF Sing": 60},
            "Charts/deadair70l.buck.json": {"No Animation": 1},
            "Charts/sholyfuckimgonnashum.normal.json": {"No Animation": 16},
        })
