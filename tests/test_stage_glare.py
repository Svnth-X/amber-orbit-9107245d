import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tools.export_studio_maps import attributes, name


ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "build/StageMaps"
LUAU = shutil.which("luau")


def luau_function(source, signature):
    start = source.index(signature)
    return source[start:source.index("\nend", start) + 4] + "\n"


@unittest.skipUnless(LUAU, "Luau CLI is required")
class StageGlareTests(unittest.TestCase):
    def run_rooms(self, cases):
        loader = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        rehearsal = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        renderers = (
            luau_function(loader, "function StageScenery.softenBackdrop(")
            + luau_function(loader, "local function buildStageModel(")
            + luau_function(rehearsal, "local function softenBackdrop(")
            + luau_function(rehearsal, "local function showRoom(")
        )
        script = '''
local Enum = {Material={Neon=288, SmoothPlastic=272}}
local Color3 = {new=function() return {} end}
function Color3.fromRGB(r,g,b) return {R=r/255,G=g/255,B=b/255} end
local function rgb(c) return math.round(c.R*255)*65536 + math.round(c.G*255)*256 + math.round(c.B*255) end
local function part(label,material,color,expected,transparency)
    local c = Color3.fromRGB(color//65536, color//256%256, color%256)
    return table.freeze({Name=label, Material=material, Color=c, Transparency=transparency or 0,
        original=color, expected=expected or color, IsA=function(_,kind) return kind=="BasePart" end})
end
local currentRoom,roomLook,distance
local templates,world,stage,lights,lamps,rifts = {},{},{},{},{},{}
local gui = {SetAttribute=function() end}
local track = {gameplay={}, scene={cues={}}}
local function loadStageTemplate(id) return templates[id] end
local function check(room)
    for i,p in room.parts do
        local original=templates[room.Name].parts[i]
        assert(rgb(p.Color)==original.expected, `{room.Name}.{p.Name}: got {rgb(p.Color)}, expected {original.expected}`)
        local finish=if original.expected~=original.original then Enum.Material.SmoothPlastic else original.Material
        assert(p.Material==finish and p.Transparency==original.Transparency)
    end
    return room
end
local StageLook = {mount=function(_,room) return check(room) end}
local StageScenery = {mount=check}
local function identity() return 1 end
local CFrame = {identity=1, new=identity, lookAt=identity, Angles=identity}
local Vector3 = {new=identity}
local ctx = {stageSceneInfo={}, stageFolder={Parent=true},
    soloStage={GetPivot=function() return {Position={}} end, FindFirstChild=function() end}}
''' + renderers + '''
local function verify(id,parts,grade,version)
    local profile=table.freeze({SceneVersion=2, ProfileVersion=version or 3, Grade=grade or "paper"})
    local template={Name=id, parts=parts, GetAttribute=function(_,key) return profile[key] end,
        GetPivot=identity, GetScale=identity, PivotTo=identity, ScaleTo=identity, Destroy=identity,
        GetDescendants=function(self) return self.parts end}
    function template:FindFirstChild(label)
        if label=="Scenery" then return {GetChildren=function() return self.parts end} end
    end
    function template:Clone()
        local copy=table.clone(self)
        copy.parts={}
        for i,p in self.parts do copy.parts[i]=table.clone(p) end
        return copy
    end
    templates[id]=table.freeze(template)
    for play=1,2 do
        local built,_,mounted=buildStageModel(ctx,id)
        assert(built==mounted and built~=template)
        showRoom(id)
        assert(currentRoom==roomLook and currentRoom~=template)
        showRoom(id)
        check(currentRoom)
        showRoom(nil)
        for _,p in parts do assert(rgb(p.Color)==p.original) end
    end
end
''' + cases
        with tempfile.TemporaryDirectory(prefix="pfn-stage-glare-") as folder:
            path = Path(folder) / "rooms.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_mount_and_replay_keep_the_gallery_art_and_neon_accents(self):
        self.run_rooms('''
for _,room in {"17Buck","Buck","Buck2","White"} do
    verify(room, {part("Sweep",288,0xEFEFEF,0x929292), part("Floor",288,0xEFEFEF,0x929292),
        part("Window",288,0xEFEFEF), part("Wing",288,0xEFEFEC), part("Canopy",272,0xEFEFEF),
        part("Floor",288,0x444444), part("Sweep",288,0xEFEFEF,nil,.45)})
end
verify("WhiteGallery", {part("RearWall",272,0xFDFDFD,0xAEAEAE), part("Armillary",1088,0xBCC2D1),
    part("Pearl",784,0xF4F5FC), part("Pillar",272,0xEDEDF0), part("Inset",272,0xFDFDFD),
    part("Ceiling",288,0xFDFDFD), part("Floor",288,0xEFEFEF)})
''')

    def test_same_surfaces_with_other_profiles_or_room_names_keep_their_color(self):
        self.run_rooms('''
local parts={part("Sweep",288,0xEFEFEF),part("RearWall",272,0xFDFDFD)}
verify("NotebookCity",parts)
verify("White",parts,"void")
verify("WhiteGallery",parts,"paper",2)
verify("DeadLight",{part("Sweep",288,0)},"void")
verify("CloudDoors",{part("PortalEdge",288,0x64F4EA)},"midday")
''')

    @unittest.skipUnless((MAPS / "index.json").is_file(), "Local authored stage library required")
    def test_authored_shells_and_controls_in_both_renderers(self):
        cases = []
        for room in ("17Buck", "Buck", "Buck2", "White", "WhiteGallery", "NotebookCity", "Ravejagt", "OpenField"):
            model = ET.parse(MAPS / f"{room}.rbxmx").find("Item")
            profile = attributes(model)
            self.assertEqual((name(model), profile["SceneVersion"], profile["ProfileVersion"]), (room, 2, 3))
            scenery = next(child for child in model.findall("Item") if name(child) == "Scenery")
            rows = []
            changed = 0
            for part in scenery.findall("Item[@class='Part']"):
                props = {p.get("name"): p.text for p in part.find("Properties")}
                color = int(props["Color3uint8"]) & 0xFFFFFF
                expected = color
                if room in ("17Buck", "Buck", "Buck2", "White"):
                    expected = 0x929292
                elif room == "WhiteGallery" and name(part) in ("RearWall", "ReturnWall", "Ceiling"):
                    expected = 0xAEAEAE
                changed += expected != color
                rows.append(f'part({json.dumps(name(part))},{int(props["Material"])},'
                            f'{color},{expected},{float(props["Transparency"])})')
            self.assertEqual(changed, {"17Buck": 21, "Buck": 21, "Buck2": 21, "White": 21, "WhiteGallery": 4}.get(room, 0))
            cases.append(f'verify("{room}",{{{",".join(rows)}}},{json.dumps(profile["Grade"])})')
        self.run_rooms("\n".join(cases))
