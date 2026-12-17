import base64
import contextlib
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from tools import export_studio_maps, stage_rehearsal, stage_rooms


class MapBuildPreservationTests(unittest.TestCase):
    def test_direct_legacy_export_preserves_existing_model_and_backdrop(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            folder = build / "StageMaps"
            folder.mkdir()
            model, image = folder / "Firebrand.rbxmx", folder / "Firebrand.png"
            model.write_bytes(b"authored model")
            image.write_bytes(b"retained art")
            with patch.object(stage_rooms, "flatten") as flatten:
                with self.assertRaisesRegex(FileExistsError, "retained assets"):
                    stage_rooms.export_map("Firebrand", {}, {}, build, self.fail)
            flatten.assert_not_called()
            self.assertEqual(model.read_bytes(), b"authored model")
            self.assertEqual(image.read_bytes(), b"retained art")

    def test_maps_preflight_fails_before_conversion_or_any_output_write(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            folder = build / "StageMaps"
            folder.mkdir()
            originals = {"Existing.rbxmx": b"retained model", "index.json": b"retained routes"}
            for name, data in originals.items():
                (folder / name).write_bytes(data)
            with patch.object(stage_rehearsal, "BUILD", build), \
                 patch.object(stage_rehearsal, "convert_pack") as convert, \
                 patch("sys.argv", ["stage_rehearsal.py", "unused", "--maps", "--convert"]), \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit) as result:
                    stage_rehearsal.main()
            self.assertEqual(result.exception.code, 2)
            self.assertIn("empty --map-output", errors.getvalue())
            convert.assert_not_called()
            self.assertEqual({path.name: path.read_bytes() for path in folder.iterdir()}, originals)
            self.assertFalse((build / "stage-verification.json").exists())

    def test_explicit_scratch_destination_generates_without_touching_retained_library(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            retained = build / "StageMaps"
            retained.mkdir()
            (retained / "Black.rbxmx").write_bytes(b"authored")
            scratch = build / "scratch" / "maps"
            stage_rooms.check_map_destination(scratch)
            stage_rooms.export_map("Black", {"layers": [], "color": "#000000"}, {}, build,
                                   self.fail, output=scratch)
            self.assertEqual((retained / "Black.rbxmx").read_bytes(), b"authored")
            self.assertEqual(ET.parse(scratch / "Black.rbxmx").getroot().find("Item").get("class"), "Model")

    def test_refresh_refuses_authored_player_before_installing_pilot_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            place = root / "saved.rbxlx"
            document = ET.Element("roblox", version="4")
            player = stage_rooms.item(document, "LocalScript", "PFNStagePlayer", Source="authored source")
            stage_rooms.item(player, "ModuleScript", "StageLook", Source="authored behavior")
            ET.ElementTree(document).write(place, encoding="utf-8")
            original = place.read_bytes()
            studio = root / "RobloxStudioBeta.exe"
            studio.touch()
            with patch("sys.argv", ["stage_rehearsal.py", "unused", "--refresh-pilot", "--studio", str(studio),
                                     "--output", str(place)]), \
                 patch.object(stage_rehearsal, "attach_pilot") as attach, \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit):
                    stage_rehearsal.main()
            self.assertIn("authored player", errors.getvalue())
            attach.assert_not_called()
            self.assertEqual(place.read_bytes(), original)

    def test_profiled_or_nested_rooms_cannot_silently_lose_data_in_player_outputs(self):
        for kind in ("profile", "nested-folder", "nested-model", "extra-model", "mesh-part"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                room = stage_rooms.Room("Fixture", "000000", None)
                if kind == "profile":
                    stage_rooms.prop(room.model, "BinaryString", "AttributesSerialize", "serialized profile")
                elif kind == "nested-folder":
                    stage_rooms.item(room.props, "Folder", "AuthoredDetails")
                elif kind == "mesh-part":
                    stage_rooms.item(room.props, "MeshPart", "UnsupportedMesh")
                else:
                    group = stage_rooms.item(room.props if kind == "nested-model" else room.model,
                                             "Model", "GroupedScenery")
                    stage_rooms.item(group, "Part", "GroupedPart")
                root = Path(directory)
                for writer, target in ((stage_rehearsal.make_place, root / "preview.rbxlx"),
                                       (stage_rehearsal.emit_luau, root / "preview.luau")):
                    with self.assertRaisesRegex(ValueError, "cannot preserve"):
                        writer([], {"Fixture": room}, target)
                    self.assertFalse(target.exists())

    def test_refresh_preflights_every_sibling_output_before_assets_or_writes(self):
        for suffix in ("rbxmx", "luau"):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                place = root / "legacy.rbxlx"
                room = stage_rooms.Room("Fixture", "000000", None)
                stage_rehearsal.make_place([], {"Fixture": room}, place)
                protected = root / f"PFNStagePlayer.{suffix}"
                if suffix == "luau":
                    protected.write_text("local StageLook = {}", encoding="utf-8")
                else:
                    document = ET.Element("roblox", version="4")
                    stage_rooms.item(document, "ModuleScript", "StageLook", Source="authored")
                    ET.ElementTree(document).write(protected, encoding="utf-8")
                self.assert_refresh_preserves_outputs(root, place)

    def test_refresh_rejects_unsupported_rooms_before_assets_or_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            place = root / "legacy.rbxlx"
            room = stage_rooms.Room("Fixture", "000000", None)
            stage_rehearsal.make_place([], {"Fixture": room}, place)
            tree = ET.parse(place)
            model = next(entry for entry in tree.iter("Item")
                         if entry.findtext("Properties/string[@name='Name']") == "Fixture")
            scenery = next(entry for entry in model
                           if entry.findtext("Properties/string[@name='Name']") == "Scenery")
            group = stage_rooms.item(scenery, "Model", "Nested")
            stage_rooms.item(group, "Part", "Part")
            tree.write(place, encoding="utf-8")
            self.assert_refresh_preserves_outputs(root, place)

    def assert_refresh_preserves_outputs(self, root, place):
        studio = root / "RobloxStudioBeta.exe"
        studio.touch()
        originals = {path.name: path.read_bytes() for path in root.iterdir()}
        with patch("sys.argv", ["stage_rehearsal.py", "unused", "--refresh-pilot", "--studio", str(studio),
                                 "--output", str(place)]), \
             patch.object(stage_rehearsal, "attach_pilot") as attach, \
             contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                stage_rehearsal.main()
        attach.assert_not_called()
        self.assertEqual({path.name: path.read_bytes() for path in root.iterdir()}, originals)

    def test_legacy_refresh_accepts_the_builders_string_source_property(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            place = root / "legacy.rbxlx"
            room = stage_rooms.Room("Fixture", "000000", None)
            stage_rehearsal.make_place([], {"Fixture": room}, place)
            studio = root / "RobloxStudioBeta.exe"
            studio.touch()
            with patch("sys.argv", ["stage_rehearsal.py", "unused", "--refresh-pilot", "--studio", str(studio),
                                     "--output", str(place)]), \
                 patch.object(stage_rehearsal, "attach_pilot"), contextlib.redirect_stdout(io.StringIO()):
                stage_rehearsal.main()
            model = next(entry for entry in ET.parse(place).iter("Item")
                         if entry.findtext("Properties/string[@name='Name']") == "Fixture")
            self.assertEqual(ET.tostring(model), ET.tostring(room.model))
            self.assertTrue((root / "PFNStagePlayer.rbxmx").exists())
            self.assertTrue((root / "PFNStagePlayer.luau").exists())

    def test_converter_only_run_does_not_require_replacing_the_map_library(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory)
            (build / "StageMaps").mkdir()
            retained = build / "StageMaps" / "Retained.rbxmx"
            retained.write_bytes(b"authored")
            with patch.object(stage_rehearsal, "BUILD", build), patch.object(stage_rehearsal, "PACKS", {}), \
                 patch("sys.argv", ["stage_rehearsal.py", "unused", "--convert"]):
                stage_rehearsal.main()
            self.assertEqual(retained.read_bytes(), b"authored")
            self.assertEqual(json.loads((build / "stage-verification.json").read_text()), {})

    @unittest.skipUnless(shutil.which("luau"), "Luau CLI is required")
    def test_light_only_part_creates_a_lamp_without_a_nil_texture_decal(self):
        room = stage_rooms.Room("Fixture", "000000", None)
        lamp = room.part("Lamp", (0, 10, -10), (1, 1, 1), "ffffff")
        room.light(lamp, "ffeedd")
        point_light = next(child for child in lamp if child.get("class") == "PointLight")
        default_rows = stage_rehearsal.room_data(room.model)
        self.assertTrue(next(row for row in default_rows if row[0] == "Lamp")[-1][-1])
        stage_rooms.prop(point_light, "bool", "Enabled", "false")
        rows = stage_rehearsal.room_data(room.model)
        self.assertFalse(next(row for row in rows if row[0] == "Lamp")[-1][-1])
        builder = stage_rehearsal.ADAPTER[stage_rehearsal.ADAPTER.index("local function buildRoom"):
                                         stage_rehearsal.ADAPTER.index('local library = Instance.new("Folder")')]
        source = '''
local created={}
local Instance={new=function(class)
    local object={ClassName=class}
    table.insert(created,object)
    return object
end}
local Vector3={new=function(...)return {...}end}
local CFrame={new=function(...)return {...}end}
local Color3={fromRGB=function(...)return {...}end}
local MATERIALS,SHAPES={},{}
local Enum={Material={SmoothPlastic=1},PartType={Block=1},SurfaceType={Smooth=1},NormalId={Back=1}}
''' + builder + '\nlocal result=buildRoom("Fixture",' + stage_rehearsal._lua(rows) + ''')
local lamps=0
for _,object in ipairs(created)do
    assert(object.ClassName~="Decal","a light-only part must not acquire a texture")
            if object.ClassName=="PointLight"then lamps+=1;assert(object.Brightness==1.4 and object.Enabled==false)end
end
assert(lamps==1 and result.PrimaryPart~=nil)
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lights.luau"
            path.write_text(source, encoding="utf-8")
            result = subprocess.run([shutil.which("luau"), str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_slow_video_playback_is_baked_into_the_studio_clip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "morado_cutscene.mp4"
            source.write_bytes(b"source video")

            def fake_ffmpeg(arguments, check):
                self.assertTrue(check)
                Path(arguments[-1]).write_bytes(b"encoded video")

            with patch.object(stage_rehearsal, "BUILD", root), \
                 patch.object(stage_rehearsal.subprocess, "run", side_effect=fake_ffmpeg) as run:
                slow = stage_rehearsal.studio_clip(source, 0.9)
                self.assertEqual(stage_rehearsal.studio_clip(source, 0.9), slow)
                other_rate = stage_rehearsal.studio_clip(source, 0.8)
            self.assertNotEqual(slow, source)
            self.assertNotEqual(other_rate, slow)
            self.assertEqual(run.call_count, 2)
            filters = [call.args[0][call.args[0].index("-vf") + 1] for call in run.call_args_list]
            self.assertIn("setpts=PTS/0.9", filters[0])
            self.assertIn("setpts=PTS/0.8", filters[1])


class AuthoredMapExportValidationTests(unittest.TestCase):
    def fixture(self, root):
        place, index, output = root / "place.rbxlx", root / "index.json", root / "exported"
        output.mkdir()
        (output / "Fixture.rbxmx").write_bytes(b"previous model")
        document = ET.Element("roblox", version="4")
        player = stage_rooms.item(document, "LocalScript", "PFNStagePlayer", Source="player")
        maps = stage_rooms.item(player, "Folder", "StageMaps")
        maps.append(stage_rooms.Room("Fixture", "000000", None).model)
        library = stage_rooms.item(player, "Folder", "Rehearsal")
        rows = []
        for song in ("a", "b"):
            track = {"id": f"pack/{song}/normal", "scene": {"room": "Fixture", "changes": []}}
            stage_rooms.item(library, "StringValue", song, Value=json.dumps(track))
            rows.append({"packId": "pack", "songId": song, "difficultyId": "normal", "map": "Fixture", "changes": []})
        stage_rooms.item(player, "ModuleScript", "StageLook", Source="return {}")
        ET.ElementTree(document).write(place, encoding="utf-8")
        index.write_text(json.dumps(rows), encoding="utf-8")
        return place, index, output, document, rows

    def test_invalid_index_population_never_writes_partial_export(self):
        for kind in ("empty", "missing", "duplicate", "unknown"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                place, index, output, _, rows = self.fixture(Path(directory))
                if kind == "empty":
                    rows = []
                elif kind == "missing":
                    rows.pop()
                elif kind == "duplicate":
                    rows.append(rows[0])
                else:
                    rows[0]["songId"] = "unknown"
                index.write_text(json.dumps(rows), encoding="utf-8")
                with self.assertRaises(ValueError):
                    export_studio_maps.export_maps(place, index, output)
                self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()},
                                 {"Fixture.rbxmx": b"previous model"})

    def test_late_invalid_model_is_rejected_before_overwriting_an_earlier_model(self):
        with tempfile.TemporaryDirectory() as directory:
            place, index, output, document, _ = self.fixture(Path(directory))
            maps = next(entry for entry in document.iter("Item") if export_studio_maps.name(entry) == "StageMaps")
            invalid = stage_rooms.item(maps, "Model", "ZInvalid")
            stage_rooms.item(invalid, "Script", "NotScenery", Source="return")
            ET.ElementTree(document).write(place, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unexpected map contents"):
                export_studio_maps.export_maps(place, index, output)
            self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()},
                             {"Fixture.rbxmx": b"previous model"})

    def test_complete_index_and_models_export_with_the_authored_behavior(self):
        with tempfile.TemporaryDirectory() as directory:
            place, index, output, _, _ = self.fixture(Path(directory))
            report = export_studio_maps.export_maps(place, index, output)
            self.assertEqual((report["charts"], report["mapCount"]), (2, 1))
            self.assertEqual((output / "index.json").read_bytes(), index.read_bytes())
            self.assertEqual((output / "StageLook.studio.luau").read_text(), "return {}")
            self.assertEqual(ET.parse(output / "Fixture.rbxmx").getroot().find("Item").get("class"), "Model")

    def test_nonfinite_numeric_attributes_fail_before_any_export_write(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                place, index, output, document, _ = self.fixture(Path(directory))
                model = next(entry for entry in document.iter("Item")
                             if export_studio_maps.name(entry) == "Fixture")
                key = b"Exposure"
                encoded = struct.pack("<II", 1, len(key)) + key + struct.pack("<Bd", 6, value)
                stage_rooms.prop(model, "BinaryString", "AttributesSerialize", base64.b64encode(encoded).decode("ascii"))
                ET.ElementTree(document).write(place, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Out of range float"):
                    export_studio_maps.export_maps(place, index, output)
                self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()},
                                 {"Fixture.rbxmx": b"previous model"})
