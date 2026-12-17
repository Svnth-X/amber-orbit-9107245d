import base64
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tools.export_studio_maps import attributes
from tools.stage_rehearsal import stage_rules
from converters import codename_to_afn as importer, stage_scenes


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


class StudioMapExportTests(unittest.TestCase):
    def test_attribute_decoder_preserves_profile_colors_vectors_and_boolean_values(self):
        def text(value):
            raw = value.encode()
            return struct.pack("<I", len(raw)) + raw

        raw = struct.pack("<I", 5)
        raw += text("ProfileVersion") + b"\x06" + struct.pack("<d", 3)
        raw += text("Grade") + b"\x02" + text("sodium")
        raw += text("GlobalShadows") + b"\x03\x01"
        raw += text("TintColor") + b"\x0f" + struct.pack("<fff", 1, 0.5, 0.25)
        raw += text("FloatPivot") + b"\x11" + struct.pack("<fff", -4, 8, 2)
        model = ET.fromstring('<Item><Properties><BinaryString name="AttributesSerialize"/></Properties></Item>')
        model.find("Properties/BinaryString").text = base64.b64encode(raw).decode()
        self.assertEqual(attributes(model), {"ProfileVersion": 3, "Grade": "sodium", "GlobalShadows": True,
                                             "TintColor": {"color": [1, 0.5, 0.25]}, "FloatPivot": {"vector": [-4, 8, 2]}})


@unittest.skipUnless(LUAU, "Luau CLI is required")
class StageUpgradeRuntimeTests(unittest.TestCase):
    def run_luau(self, script):
        with tempfile.TemporaryDirectory(prefix="pfn-stage-upgrade-") as folder:
            path = Path(folder) / "test.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def helpers(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        return source[source.index("local StageScenery ="):source.index("local function setStageLighting")]

    def test_converted_firebrand_callbacks_reach_both_kiln_preparers(self):
        switches = [(12700, "1"), (19100, "2"), (25500, "1"), (31900, "2"),
                    (38300, "0"), (44700, "3"), (63800, "1"), (76700, "3"),
                    (92409.756097561, "4")]
        chart, _ = importer.convert_chart({"codenameChart": True, "scrollSpeed": 2,
            "strumLines": [{"type": 0, "notes": []}, {"type": 1, "notes": []}],
            "events": [{"time": time, "name": "HScript Call", "params": ["beatSwitch", mode]}
                       for time, mode in switches] + [
                           {"time": 76800, "name": "BPM Change", "params": [123]}]},
            {"name": "firebrand", "bpm": 150}, script_hashes={stage_scenes.FIREBRAND_STAGE})
        self.assertTrue(all(event["name"] == "PFN Stage Call" for event in chart["pfnEvents"]))
        manifest = {"scripts": [{"sha256": stage_scenes.FIREBRAND_STAGE}]}
        rules = stage_rules(manifest, {"stage": "tank"}, chart)
        self.assertEqual([(row[0], row[1]) for row in rules["beatLights"]],
                         [(0, 0)] + [(time, int(mode)) for time, mode in switches])
        self.assertEqual(stage_rules({"scripts": []}, {"stage": "tank"}, chart), {})
        events = ",".join('{time=%s,name=%s,params={"beatSwitch",%s}}' %
                          (event["time"], json.dumps(event["name"]), json.dumps(event["params"][1]))
                          for event in chart["pfnEvents"])
        expected = ",".join("{%s,%s,%s}" % tuple(row) for row in rules["beatLights"])
        self.run_luau('local Color3={fromHex=function(value)return value end}\n' + self.helpers() + '''
local callbacks={kind="firebrand",sourceSha256="''' + stage_scenes.FIREBRAND_STAGE + '''"}
local ctx={bpm=150,stageSceneInfo={callbacks=callbacks}}
local decoded={song={events={}},bpmChanges={{startTime=76800,bpm=123}},pfnEvents={''' + events + '''}}
StageScenery.prepare(ctx,decoded)
local expected={''' + expected + '''}
assert(#ctx.stageKilns==10)
for i,row in ipairs(expected) do
    local actual=ctx.stageKilns[i]
    assert(actual.t==row[1] and actual.value==row[2] and actual.beat==row[3])
end
for i=#expected,2,-1 do
    local row=expected[i]
    assert(StageScenery.at(ctx.stageKilns,row[1]-.001).value==expected[i-1][2])
    assert(StageScenery.at(ctx.stageKilns,row[1]).value==row[2])
    assert(StageScenery.at(ctx.stageKilns,row[1]+.001).value==row[2])
end
for _,params in ipairs({{"beatSwitch","2.5"},{"beatSwitch",2},{"beatSwitch","2","extra"}}) do
    decoded.pfnEvents={{time=1000,name="PFN Stage Call",params=params}}
    StageScenery.prepare(ctx,decoded)
    assert(#ctx.stageKilns==1,"only exact reviewed callback arguments may affect kilns")
end
ctx.stageSceneInfo.callbacks={kind="firebrand",sourceSha256="unknown"}
decoded.pfnEvents={{time=1000,name="PFN Stage Call",params={"beatSwitch","2"}}}
StageScenery.prepare(ctx,decoded)
assert(#ctx.stageKilns==1,"callback names cannot bypass the source gate")
''')

    def test_timing_uses_song_tempo_and_selects_replay_and_backward_seek_cues(self):
        self.run_luau('local Color3={fromHex=function(value)return value end}\n' + self.helpers() + '''
local ctx={bpm=120,stageSceneInfo={callbacks={kind="firebrand",
    sourceSha256="801d1675de4e616bd5296b8765798bb98395177f7e1f57a99517af6080b64c5b"}}}
StageScenery.prepare(ctx,{song={events={{200,{{"Add Camera Zoom"}}},{300,{{"Blammed Lights","2"}}}}},
    bpmChanges={{startTime=1000,bpm=60}},pfnEvents={
        {time=1500,name="HScript Call",params={"beatSwitch","3"}},
        {time=1700,name="HScript Call",params={"beatSwitch","9"}}}})
assert(StageScenery.beat(ctx,500)==1 and StageScenery.beat(ctx,2000)==3)
assert(StageScenery.at(ctx.stageLights,299)==nil)
assert(StageScenery.at(ctx.stageLights,300).value==2)
assert(StageScenery.at(ctx.stageKilns,1600).value==3)
assert(StageScenery.at(ctx.stageKilns,1600).beat==2)
assert(StageScenery.at(ctx.stageKilns,100).value==0)
assert(#ctx.stageKilns==2)
local changes={{t=1000,map="Forest2"},{t=2000,map="DeadLight"},{t=2050,map="Forest3"},
    {t=3000,map="Fracture1"},{t=3400,map="LostSignal"}}
assert(StageScenery.transition("Forest",changes,1).duration==420)
assert(StageScenery.transition("Forest",changes,2).duration==0)
assert(StageScenery.transition("Forest",changes,3).duration==0)
assert(StageScenery.transition("Forest",changes,4).duration==115)
assert(StageScenery.transition("Forest",changes,5).duration==0)
''')

    def test_all_eight_kiln_lights_follow_modes_and_reduced_motion(self):
        self.run_luau('''
local Color3={fromHex=function(value)return value end}
local gui={ReducedMotionEnabled=false}
local game={GetService=function()return gui end}
''' + self.helpers() + '''
local look={room={Name="Firebrand"},emitters={},moving={},kilns={},lastStep=-1,lastColor=-1}
for i=1,8 do look.kilns[i]={part={},lamp={}} end
local ctx={bpm=120,stageScenery=look,stageKilns={{t=0,value=0,beat=0},{t=500,value=1,beat=1},
    {t=5000,value=2,beat=10},{t=6000,value=3,beat=12},{t=7000,value=4,beat=14}},rep={stageScenery={}}}
for _,ms in ipairs({0,500,1000,4500,5000,5500,6000,6500,7000}) do
    StageScenery.draw(ctx,ms)
    local enabled=0
    for _,e in pairs(look.kilns) do
        if e.lamp.Enabled then enabled+=1 end
        assert(math.abs(e.lamp.Brightness/1.35-(1-e.part.Transparency/.88))<1e-9)
    end
    local expected=if ms<500 then 8 elseif ms<5000 then 1 elseif ms<6000 then 4
        elseif ms==6000 then 8 else 0
    assert(enabled==expected,`wrong kiln count at {ms}: {enabled}`)
end
gui.ReducedMotionEnabled=true
for _,ms in ipairs({0,800,5200,6500,7400}) do
    StageScenery.draw(ctx,ms)
    for _,e in pairs(look.kilns) do
        assert(e.lamp.Enabled and math.abs(e.lamp.Brightness-.53*1.35)<1e-9)
        assert(math.abs(e.part.Transparency-.88*(1-.53))<1e-9)
    end
end
assert(ctx.rep.stageScenery.reducedMotion)
''')

    def test_alternating_kilns_select_the_source_even_then_odd_light_ids(self):
        rehearsal = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        pattern = rehearsal[rehearsal.index('    local pattern=get("beatLights"'):
                            rehearsal.index('    local hud=if reduced')]
        self.run_luau('''
local Color3={fromHex=function(value)return value end}
local game={GetService=function()return {ReducedMotionEnabled=false}end}
''' + self.helpers() + '''
local look={room={Name="Firebrand"},emitters={},moving={},kilns={},lastStep=-1,lastColor=-1}
local lights,lamps={},{}
for i=1,8 do
    look.kilns[i]={part={},lamp={}}
    lights[i]={}
    lamps[i]={}
end
local ctx={bpm=120,stageScenery=look,stageKilns={{t=19100,value=2,beat=38}},rep={stageScenery={}}}
local reduced=false
local function get()return {19100,2,38}end
local function rehearsal(ms,beat)
''' + pattern + '''
end
for _,ms in ipairs({19500,20000,20500}) do
    local beat=StageScenery.beat(ctx,ms)
    StageScenery.draw(ctx,ms)
    rehearsal(ms,beat)
    local firstBeat=ms~=20000
    for i=1,8 do
        local expected=if firstBeat then i%2==0 else i%2==1
        assert(look.kilns[i].lamp.Enabled==expected,`wrong light {i} at {ms}`)
        assert((lights[i].Transparency<.8)==expected,`wrong rehearsal light {i} at {ms}`)
        assert(lamps[i].Enabled==expected and math.abs(lamps[i].Brightness-look.kilns[i].lamp.Brightness)<1e-9)
    end
end
''')

    def test_lighting_profiles_transition_and_restore_after_interruption_and_replay(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local DAY_ROOMS"):source.index("-- Custom stage presentation:")]
        self.run_luau('''
local Color3={}
function Color3.new(r,g,b)
    local c={R=r,G=g,B=b,kind="Color3"}
    function c:Lerp(other,t)return Color3.new(self.R+(other.R-self.R)*t,self.G+(other.G-self.G)*t,self.B+(other.B-self.B)*t)end
    return c
end
function Color3.fromRGB(r,g,b)return Color3.new(r/255,g/255,b/255)end
function Color3.fromHex(_)return Color3.new(1,1,1)end
local function typeof(value)return if type(value)=="table" then value.kind or "table" else type(value)end
local lighting={ClockTime=16,Brightness=3,Ambient=Color3.new(.1,.2,.3),OutdoorAmbient=Color3.new(.2,.3,.4),
    ExposureCompensation=.4,EnvironmentDiffuseScale=.8,EnvironmentSpecularScale=.9,
    ColorShift_Top=Color3.new(1,0,0),ColorShift_Bottom=Color3.new(0,1,0),FogStart=500,FogEnd=2000,
    FogColor=Color3.new(.8,.7,.6),GlobalShadows=false}
local prior={Parent=lighting,Enabled=true,IsA=function(_,class)return class=="PostEffect"end}
local off={Parent=lighting,Enabled=false,IsA=prior.IsA}
local atmosphere={Parent=lighting,Density=.35,Haze=2,Glare=.5,IsA=function(_,class)return class=="Atmosphere"end}
function lighting:GetChildren()return {prior,off,atmosphere}end
local gui={ReducedMotionEnabled=false}
local game={GetService=function(_,name)return if name=="Lighting" then lighting else gui end}
local Instance={new=function()return {Destroy=function(self)self.Parent=nil;self.destroyed=true end}end}
local from={ProfileVersion=3,Grade="fog",ClockTime=23,Brightness=1,Ambient=Color3.new(.3,.3,.3),
    OutdoorAmbient=Color3.new(.4,.4,.4),ExposureCompensation=0,EnvironmentDiffuseScale=.19,
    EnvironmentSpecularScale=.14,FogStart=22,FogEnd=54,FogColor=Color3.new(.7,.8,.9),GlobalShadows=true,
    TintColor=Color3.new(1,.8,.7),Saturation=-.13,Contrast=-.04}
local target=table.clone(from)
target.ClockTime,target.Brightness,target.TintColor=1,2,Color3.new(.7,.8,1)
local function model(profile)return {GetAttributes=function()return profile end,
    GetAttribute=function(_,key)return profile[key]end}end
local function loadStageTemplate()return model(from)end
''' + helpers + '''
local saved=table.clone(lighting)
for run=1,2 do
    local ctx={stageModel=model(target),stageSceneInfo={stageMapsPath="maps"},rep={}}
    setStageLighting(ctx,"Forest2",{t=1000,duration=420,previous="Forest"})
    local grade=ctx.stageGrade
    assert(lighting.Brightness==2 and grade.Parent==lighting and ctx.rep.lighting.mode=="profile")
    assert(not prior.Enabled and not off.Enabled and atmosphere.Density==0)
    StageScenery.lighting(ctx,1210)
    assert(math.abs(lighting.ClockTime)<1e-9 and math.abs(lighting.Brightness-1.5)<1e-9,
        "lighting must follow the shortest clock arc")
    if run==2 then
        gui.ReducedMotionEnabled=true
        StageScenery.lighting(ctx,1211)
        assert(lighting.ClockTime==1 and ctx.stageLightingTransition==nil)
    end
    restoreStageLighting(ctx)
    restoreStageLighting(ctx)
    for _,key in ipairs(LIGHTING_PROPERTIES)do assert(lighting[key]==saved[key],`did not restore {key}`)end
    assert(prior.Enabled and not off.Enabled and atmosphere.Density==.35 and atmosphere.Haze==2 and atmosphere.Glare==.5)
    assert(grade.destroyed and ctx.stageGrade==nil and ctx.stageLightingTransition==nil)
end
''')


if __name__ == "__main__":
    unittest.main()
