import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from converters.chart_timing import rehearsal_timing
from tools.stage_rehearsal import rows


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


def lua(value):
    if isinstance(value, list):
        return "{" + ",".join(map(lua, value)) + "}"
    if isinstance(value, dict):
        return "{" + ",".join(f"[{lua(k)}]={lua(v)}" for k, v in value.items()) + "}"
    return json.dumps(value)


@unittest.skipUnless(LUAU, "Luau CLI is required")
class RehearsalTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.charts = None

    def require_charts(self):
        if self.charts is not None:
            return
        baseline = ROOT / "build/rehearsal-packs"
        if not baseline.exists():
            self.skipTest(f"Rehearsal baseline packs unavailable: {baseline}")
        manifests = sorted(baseline.glob("*/manifest.json"))
        self.assertEqual(len(manifests), 14, "Rehearsal baseline must contain all 14 pack manifests")
        charts = {}
        for manifest in manifests:
            pack = json.loads(manifest.read_bytes())
            for song in pack["songs"]:
                for diff in song["difficulties"]:
                    path = manifest.parent / diff["chart"]
                    chart = json.loads(path.read_bytes())
                    timing = rehearsal_timing(chart, pack["provenance"]["sourceFormat"])
                    charts[path.stem] = chart, timing
        self.assertEqual(len(charts), 113, "Rehearsal baseline must contain all 113 charts")
        type(self).charts = charts

    def run_luau(self, body):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")

        def block(start, stop, after=0):
            begin = source.index(start, after)
            return source[begin:source.index(stop, begin)]

        fixture = '''
local styles,Enum={}, {EasingStyle={Cubic="cubic"},EasingDirection={InOut="InOut"}}
local TweenService={}
function TweenService:GetValue(t,style,direction)
    if style=="cubic" then
        return if t<.5 then 4*t^3 else 1-4*(1-t)^3
    end
    return t
end
local track
local audio={TimeLength=1000,Stop=function(self) self.IsPlaying=false end,Play=function(self) self.IsPlaying=true end}
local gui,back,viewport={SetAttribute=function() end},{},{}
local function showRoom() end
local SongHealth={gain=function() health+=.03 end}
local lastMiss
local function applyDamage(event,ms,kind)
    if event=="noteMiss" then lastMiss={ms,kind} end
end
'''
        fixture = block("local index,generation,pos,preroll", "local reduced =") + fixture
        fixture += block("local function keyIndex", "local tracks =")
        fixture += block("local function miss(", "local function cueSound(")
        fixture += "local function advance(ms)\n" + block("    while judge<=", "    while first<=",
                                                           source.index("local function tickNotes(")) + "end\n"
        fixture += '''
local function start(notes,gameplay,bpm,tempo)
    for _,row in notes do if not table.isfrozen(row) then table.freeze(row) end end
    track={notes=notes,gameplay=gameplay or {},bpm=bpm or 120,tempo=tempo or {},
        events={},camera={},scene={changes={}}}
    get=timeline(track)
    ready,paused=true,false
    seek(0)
end
local function input(lane,down,ms)
    audio.TimePosition=ms/1000
    listen(lane,down)
end
local function sample(ms)
    return musicBeat(track.gameplay.sectionClock,ms,get("tempo",ms,track.bpm),get("beatOffset",ms,0))
end
'''
        with tempfile.TemporaryDirectory(prefix="rehearsal-timing-") as directory:
            path = Path(directory) / "timing.luau"
            path.write_text(fixture + body, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rendered_camera_tracks_seek_back_to_the_same_pose(self):
        self.run_luau('''
start({}, {renderedZoom={{op="intro",time=0,start=.5,target=1.333333,secondsPerLeg=10}}})
for _,t in {0,5000,10000,15000,20000,5000,0} do
    local zoom,hud=renderedZoom(get,t)
    local target=({[0]=.5,[5000]=.9166665,[10000]=1.333333,[15000]=1.1666665,[20000]=1})[t]
    assert(math.abs(zoom-target)<1e-6 and hud==1)
end
start({}, {renderedZoom={
    {op="testZoom",time=1000,target=1.0875,hudDelta=.01305,seconds=.1,suspendBop=true,cancelAt=1050},
    {op="killTest",time=1050},
}})
track.events={{0,{{"Codename Camera Zoom",{true,1.333333,"camGame",1,"circ","InOut","direct",false,1.041667}}}},
              {1050,{{"Add Camera Zoom",.015,.03}}}}
get=timeline(track)
local z,h,b=renderedZoom(get,1050)
assert(z>1.08 and z<1.0875 and math.abs(h-1-.01305*.875)<1e-6 and not b)
assert(get("pulse",1050,nil)[2]==.015)
local after,hud=renderedZoom(get,5000)
assert(math.abs(after-1.041667)<1e-6 and math.abs(hud-1)<1e-6)
assert(select(3,renderedZoom(get,1049)) and renderedZoom(get,1050)==z)
assert(renderedZoom(get,-1)==1)
''')

    def test_source_sections_and_all_positive_tempo_changes(self):
        self.require_charts()
        cases = [[chart["song"]["bpm"], chart.get("bpmChanges", []),
                  {"sectionClock": timing["sectionClock"]} if "sectionClock" in timing else {}]
                 for chart, timing in self.charts.values()]
        self.assertEqual(len(cases), 113)
        self.assertEqual(sum("sectionClock" in timing for _, _, timing in cases), 101)
        self.assertIn([106971.429, 1176], self.charts["game-guardians.normal"][1]["sectionClock"])
        self.assertIn([79160.94, 768], self.charts["shatan.normal"][1]["sectionClock"])
        self.run_luau("local cases=" + lua(cases) + '''
local changes,sections=0,0
for _,c in cases do
    start({},c[3],c[1],c[2])
    for i,point in c[3].sectionClock or {} do
        local beat,index=sample(point[1])
        assert(beat*4==point[2] and index==i-1)
        local following=sample(point[1]+.01)
        local previous=sample(point[1]-.01)
        assert(previous<beat and following>beat)
        sections+=1
    end
    for _,change in c[2] do
        local t=change.startTime
        assert(get("tempo",t,c[1])==change.bpm)
        if t>0 then
            local beat=sample(t)
            assert(beat==math.round(beat) and sample(t-.001)<beat)
            assert(math.abs(sample(t+1)-beat-change.bpm/60000)<1e-7)
            changes+=1
        end
    end
end
assert(changes==41 and sections==10312)
''')

    def test_fractional_sections_and_arbitrary_tempo_times_after_backward_seek(self):
        sections = [{"sectionBeats": beats, "bpm": bpm} for beats, bpm in [(4, 120), (2, 120), (3.5, 150), (5, 60)]]
        rules = rehearsal_timing({"song": {"notes": sections}}, "PsychEngine")
        self.assertEqual(rules["sectionClock"], [[0, 0], [2000, 16], [3000, 24], [4400, 38]])
        self.run_luau("local rules=" + lua(rules) + '''
start({},rules,120,{{startTime=3000,bpm=150},{startTime=4400,bpm=60}})
local beat,index=sample(5400)
assert(beat==10.5 and index==3)
beat,index=sample(2500)
assert(beat==5 and index==1)
start({}, {}, 90, {{startTime=0,bpm=120},{startTime=502.5,bpm=180},{startTime=502.5,bpm=60}})
assert(math.abs(sample(1502.5)-2.005)<1e-10 and sample(250)==.5)
''')

    def test_same_lane_stacks_and_independent_chords(self):
        self.require_charts()
        stacks = []
        for name, (chart, _) in self.charts.items():
            groups = {}
            for note in sorted(rows(chart["song"]).elements()):
                if note[1]:
                    groups.setdefault(note[:3], []).append(list(note))
            stacks.extend([name, group] for group in groups.values() if len(group) > 1)
        self.assertCountEqual([name for name, _ in stacks],
                              ["shelixir.normal", "shelixir.normal", "deluxe.normal", "untitled.normal"])
        self.run_luau("local stacks=" + lua([group for _, group in stacks]) + '''
for _,pair in stacks do
    for _,notes in {pair,{pair[2],pair[1]}} do
        local t,lane=notes[1][1],notes[1][3]
        start(notes)
        input(lane,true,t)
        assert(hits==1 and health==1.03 and taken[1] and taken[2])
        if pair[2][4]>0 then assert(holds[lane][4]==87) end
        input(lane,false,t+90)
        advance(t+146)
        assert(misses==0)
        seek(t)
        advance(t+146)
        assert(hits==0 and misses==1)
    end
end
''')

    def test_independent_chords_and_close_heads(self):
        self.run_luau('''
start({{1000,0,0,0,""},{1000,1,0,0,""},{1000,1,1,0,""},{1004.999,1,0,0,""},{1009.999,1,0,0,""}})
input(0,true,1000)
assert(hits==1 and not taken[1] and not taken[3] and not taken[4] and not taken[5])
input(1,true,1000)
advance(1300)
assert(hits==2 and misses==2)
''')

    def test_codename_last_required_segment_including_partial_tails(self):
        self.require_charts()
        checks, near = [], 0
        for chart, timing in self.charts.values():
            step = timing.get("codenameStepMs")
            if not step:
                continue
            for t, player, lane, length, kind in rows(chart["song"]).elements():
                if 0 < step - length < .001:
                    near += 1
                if not player or not length:
                    continue
                self.assertGreater(length, max(10, .75 * step))
                remaining = length
                while remaining > 10:
                    last = t + (length - remaining)
                    remaining -= min(remaining, step)
                checks.append([[t, player, lane, length, kind], step, last])
        self.assertEqual((len(checks), near), (1101, 496))
        self.run_luau("local checks=" + lua(checks) + '''
for _,case in checks do
    local note,step,last=case[1],case[2],case[3]
    start({note},{codenameStepMs=step})
    input(note[3],true,note[1])
    assert(holds[note[3]]==note)
    assert(releasedEarly(note,last-.001,step) and not releasedEarly(note,last+.001,step))
end
''')

    def test_codename_partial_tail_thresholds(self):
        self.run_luau('''
for _,length in {50,75,75.001,99.9999999,100,110,110.001,275} do
    start({{1000,1,1,length,""}},{codenameStepMs=100})
    input(1,true,1000)
    assert((holds[1]~=nil)==(length>75))
    input(1,false,1090)
    assert(misses==(if length>110 then 1 else 0))
end
''')

    def test_psych_uses_owning_section_and_earliest_eligible_head(self):
        self.require_charts()
        count = skipped = 0
        cases = []
        for name, (chart, timing) in self.charts.items():
            if "psychHoldChecks" not in timing:
                continue
            holds = sorted(list(n) for n in rows(chart["song"]).elements() if n[1] and n[3])
            self.assertEqual(len(holds), len(timing["psychHoldChecks"]))
            count += len(holds)
            skipped += timing["psychHoldChecks"].count(False)
            if name in ("asylum.buck", "sholyfuckimgonnashum.raffi", "sholyfuckimgonnashum.normal"):
                cases.append([holds, timing])
        self.assertEqual((count, skipped, len(cases)), (5817, 3, 3))
        self.run_luau("local cases=" + lua(cases) + '''
local checked=0
for _,case in cases do
    start(case[1],case[2])
    for _,n in track.notes do
        if math.abs(n[1]-145806.451612903)<.001 then
            assert(math.abs(track.holdChecks[n]-n[1]-150)<.001)
            checked+=1
        elseif n[4]==3 then
            input(n[3],true,n[1])
            assert(not holds[n[3]])
            checked+=1
        elseif n[1]==72000 then
            assert(track.holdChecks[n]==n[1])
            checked+=1
        end
    end
end
assert(checked==3)
''')

    def test_psych_earliest_eligible_head_and_codename_nearest_head(self):
        self.run_luau('''
local fast={{15330,1,3,0,""},{15360,1,3,900,""}}
start(fast,{sectionClock={{0,0}},psychHoldChecks={16200}})
input(3,true,15358)
assert(taken[1] and not taken[2])
start(fast,{codenameStepMs=100})
input(3,true,15358)
assert(taken[2] and not taken[1])
''')

    def test_cross_tempo_chord_audio_clock_pause_release_and_seek(self):
        self.require_charts()
        chart, timing = self.charts["game-guardians.normal"]
        notes = sorted(list(n) for n in rows(chart["song"]).elements())
        chord = [n for n in notes if n[1] and abs(n[0] - 75942.857) < .001]
        self.assertEqual([(n[2], n[3]) for n in chord], [(0, 514.285714285714), (1, 0)])
        self.run_luau("local notes,rules,tempo=" + ",".join(map(lua, (notes, timing, chart["bpmChanges"]))) + '''
local t=75942.8571428571
local boundary=t+5*15000/175
for _,speed in {.5,1,2} do
    start(notes,rules,175,tempo)
    seek(t)
    audio.PlaybackSpeed=speed
    local wallMs=200/speed
    pos=t-200
    input(0,true,pos+wallMs*speed)
    input(1,true,t)
    assert(hits==2 and holds[0] and not holds[1])
    assert(math.abs(track.holdChecks[holds[0]]-boundary)<.000001)
    input(0,false,boundary+.001)
    assert(misses==0 and not holds[0])
    seek(t)
    input(0,true,t)
    paused=true
    pos=boundary-.001
    input(0,false,boundary+500)
    assert(holds[0] and misses==0 and not held[0])
    paused=false
    releaseHold(0)
    releaseHold(0)
    assert(misses==1 and not holds[0])
    seek(t)
    assert(misses==0 and hits==0 and not next(holds))
end
''')

    def test_early_release_and_hit_window_boundaries(self):
        self.run_luau('''
start({{1000,1,0,87,"GF Sing"}})
input(0,true,900)
input(0,false,995)
assert(misses==1 and lastMiss[1]==995 and lastMiss[2]=="GF Sing")
for _,delay in {-146,-145,145,146} do
    start({{1000,1,0,0,""}})
    pos=1000
    input(0,true,1000+delay)
    advance(1146)
    assert(hits==(if math.abs(delay)<=145 then 1 else 0) and misses+hits==1)
end
''')
