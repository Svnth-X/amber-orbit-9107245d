import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOADER = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
LUAU = shutil.which("luau")
ORIGINALS = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/simpgirl")
SIMPGIRL = ROOT / "build/parity-wave2-1.6.1/packs/SimpgirlImport"


def block(start, stop):
    first = LOADER.index(start)
    return LOADER[first:LOADER.index(stop, first)]


def literal(value):
    if isinstance(value, list):
        return "{" + ",".join(literal(item) for item in value) + "}"
    return json.dumps(value)


FIXTURE = '''
local activeCtx, StageScenery = nil, {}
local pack = {_calls = {}, _registeredFuncs = {}}
function pack:add(callbacks) assert(not self.callbacks); self.callbacks = callbacks end
function pack:remove(callbacks) assert(self.callbacks == callbacks); self.callbacks = nil end
local function upvalueValues() return {pack} end
local gui = {ReducedMotionEnabled = false}
local game = {GetService = function(_, name) assert(name == "GuiService"); return gui end}
local UDim2 = {fromScale = function(x,y) return {x,y} end}
local Color3 = {new = function(r,g,b) return {r,g,b} end}
local Instance = {new = function(kind)
    assert(kind == "Frame")
    return {Destroy = function(self) self.destroyed = true; self.Parent = nil end}
end}
''' + block("local function nowMs", "local function triggerImportedEvent") + block(
    "function StageScenery.at", "function StageScenery.transition"
) + block("local function sourcePlayerAlphaValue", "local function dispatchTimelineItem") + '''
local function near(actual, expected)
    assert(math.abs(actual - expected) < 1e-7, tostring(actual) .. " != " .. tostring(expected))
end
local function sprite(line, lane, y)
    local values = {x = {skin = 7}, y = {skin = -3}, alpha = {nativeDim = 0.5}}
    local item = {strumLine = line, lane = lane, x = 100, y = y, alpha = 0.8, offsets = {}}
    function item.offsets.get(channel, key) return values[channel][key] end
    function item.offsets.set(channel, key, value) values[channel][key] = value end
    function item:GetProperty(channel)
        local result = self[channel]
        for _, value in pairs(values[channel]) do
            if type(value) == "function" then result = value(result)
            elseif channel == "alpha" then result *= value
            else result += value end
        end
        return result
    end
    return item
end
local player, opponent = {}, {}
local receptor, other = sprite(player, 1, 50), sprite(opponent, 1, 50)
local head, tail, bot = sprite(player, nil, 110), sprite(player, nil, 150), sprite(opponent, nil, 100)
head.noteData, tail.strum, tail.sustainNote, bot.noteData = 1, receptor, true, 1
bot.shareAlpha = false
local clock = {timePosition = 0, paused = false}
local globals = {currentStrumline = player, Strums = {[0] = other, [5] = receptor},
    Notes = {head, tail, bot}, songPlayer = clock, Underlay = {}, Settings = {CameraFlash = true}}
local ctx = {alive = true, phase = "playing", timeline = {}, rep = {}, bpm = 160,
    refs = {globals = globals, modules = {Conductor = {Offset = 0}}}}
activeCtx = ctx
local function start(rules, source, events)
    ctx.gameplay = rules
    ctx.lanePlan = LaneEffects.plan(ctx, {sourceSha256 = source}, {song = {events = events}})
    return prepareSourcePlayerAlpha(ctx)
end
local function update(ms)
    clock.timePosition = ms / 1000
    pack.callbacks.onUpdate(1/60)
end
local function stop()
    restoreSourcePlayerAlpha(ctx)
    assert(not ctx.sourcePlayerAlpha and not pack.callbacks)
end
'''


@unittest.skipUnless(LUAU, "Luau CLI is required")
class LaneEffectsTests(unittest.TestCase):
    def check_luau(self, body):
        with tempfile.TemporaryDirectory(prefix="pfn-lanes-") as directory:
            script = Path(directory) / "lanes.luau"
            script.write_text(FIXTURE + body, encoding="utf-8")
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_centered_layout_is_scoped_to_the_settings_clone(self):
        setup = block("\t\tlocal dataTable = refs.dataTable\n\t\tctx.savedSettings", "\n\tend\n")
        restore = block("local function restoreTempSettings", "local function doTeardown")
        self.check_luau(restore + '''
local function apply(ctx)
    local refs = ctx.refs
''' + setup + '''
end
for _, middle in {true, false, "absent"} do
    for _, show in {true, false} do
        local before = if middle == "absent" then nil else middle
        local data = {Middlescroll = before, ShowOpponentOnMiddlescroll = show, DisableOpponentStrums = true}
        for _, rules in {{centered=true}, {hideOpponent=true}, {}} do
            local run = {refs={dataTable=data}, dataTable=data, gameplay=rules}
            apply(run)
            local cloned = table.clone(data)
            assert(restoreTempSettings(run) and restoreTempSettings(run))
            assert(cloned.Middlescroll == (if rules.centered then true else before))
            assert(cloned.ShowOpponentOnMiddlescroll == show and not cloned.DisableOpponentStrums)
            assert(data.Middlescroll == before and data.DisableOpponentStrums)
        end
    end
end
assert(start({centered=true}, "539d50f35d6849a7df52d3c48f7325af70273815e30e3e4fcef748fdb804c164"))
gui.ReducedMotionEnabled = true
update(100)
for _, item in {receptor, head, tail} do near(item:GetProperty("x"),111) end
near(other:GetProperty("x"),107)
near(other:GetProperty("alpha"),0.4)
stop()
near(head:GetProperty("x"),107)
''')

    def test_hide_composes_with_yuh_and_releases_pooled_notes_and_later_owners(self):
        self.check_luau('''
local hash = "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f"
ctx.timeline = {{name="PFN Player Alpha",time=0,params={0,0,"sineOut",hash}},
    {name="PFN Player Alpha",time=8333.333,params={1,0.88889,"sineOut",hash}}}
assert(start({hideOpponent=true}))
local state, stale = ctx.sourcePlayerAlpha.lanes, pack.callbacks.onUpdate
near(head:GetProperty("alpha"),0)
update(8333.333 + 888.89/2)
near(head:GetProperty("alpha"),0.4*math.sin(math.pi/4))
near(bot:GetProperty("alpha"),0)
near(other:GetProperty("alpha"),0)
assert(bot.alpha == 0.8 and bot.shareAlpha == false and #globals.Notes == 3)
local later = sprite(opponent, nil, 120)
table.insert(globals.Notes,later)
update(9999)
near(later:GetProperty("alpha"),0)
near(receptor:GetProperty("alpha"),0.4)
later.strumLine = player
update(9999)
near(later:GetProperty("alpha"),0.4)
table.remove(globals.Notes,3)
update(9999)
near(bot:GetProperty("alpha"),0.4)
assert(not state.owned[bot.offsets])
other.offsets.set("alpha",state.key,0.6)
update(0)
stop()
near(other:GetProperty("alpha"),0.24)
near(head:GetProperty("alpha"),0.4)
ctx.timeline = {}
assert(start({}) and not pack.callbacks)
stale()
near(head:GetProperty("alpha"),0.4)
''')

    def test_wave_uses_song_tempo_and_adds_once_on_both_banks_and_holds(self):
        self.check_luau('''
local wave = {laneWave = {35034.483,44830.401,10,0.25}}
local source = "3f25117ba2c81dba2fa948323917d62afefb2f9a678404e2b7eb23ca96f4f879"
ctx.stageTempo = {{startTime=24000,bpm=174},{startTime=35034.483,bpm=196},{startTime=44830.401,bpm=160}}
assert(start(wave, "unreviewed") and not pack.callbacks)
assert(start(wave,source))
for _, rate in {0.5,1,2} do
    ctx.rate = rate
    for _, ms in {35034.482,35034.483,41411,44830.4,44830.401,35034.483} do
        update(ms / rate * rate)
        local dy = if ms >= 35034.483 and ms < 44830.401 then 10*math.cos((ms/900*196/50+1.25)*math.pi) else 0
        near(receptor:GetProperty("y"),47+dy)
        near(other:GetProperty("y"),47-dy)
        near(bot:GetProperty("y"),97-dy)
        near(head:GetProperty("y"),107+dy)
        near(tail:GetProperty("y"),147+dy)
    end
end
clock.paused = true
local frozen = tail:GetProperty("y")
tail.y += 4
pack.callbacks.onUpdate(10)
near(tail:GetProperty("y"), frozen+4)
gui.ReducedMotionEnabled = true
update(37000)
near(tail:GetProperty("y"),151)
gui.ReducedMotionEnabled = false
update(35034.483)
near(tail:GetProperty("y"),frozen+4)
stop()
near(tail:GetProperty("y"),151)
assert(start(wave,source))
near(tail:GetProperty("y"),frozen+4)
stop()
''')

    def test_shatan_player_only_distribution_all_four_phases_and_replay(self):
        self.check_luau('''
local phases = {{107.143,2},{99371.467,3},{120845.151,5},{139792.519,0}}
local rules = {laneShake = phases}
local source = "b2e35c54c7e60a820a6c207457a2a8e308f0829354f850638aeb3f28d717ebcf"
assert(start(rules,source))
local another = sprite(player,3,50)
globals.Strums[7] = another
update(100)
near(receptor:GetProperty("y"),47)
local sample
for index, limits in {{-1,2,5},{-2,3,4},{-3,5,2},{-1,5,6}} do
    local startMs = phases[index][1]
    local rows = ctx.lanePlan.shake
    assert(StageScenery.at(rows,startMs-0.001) == rows[index-1])
    assert(StageScenery.at(rows,startMs) == rows[index])
    local moving, low, high = 0, 0, 0
    for frame = 0, 999 do
        local ms = startMs + frame*1000/60
        update(ms)
        local x,y = receptor:GetProperty("x")-107, receptor:GetProperty("y")-47
        near(head:GetProperty("x"),107+x)
        near(tail:GetProperty("y"),147+y)
        near(other:GetProperty("x"),107)
        near(bot:GetProperty("y"),97)
        assert(x%1==0 and y%1==0)
        low,high = math.min(low,x,y), math.max(high,x,y)
        if x~=0 or y~=0 or another:GetProperty("x")~=107 or another:GetProperty("y")~=47 then
            moving += 1
            if x~=0 then sample={ms,x,y} end
        end
    end
    assert(low==limits[1] and high==limits[2])
    assert(math.abs(moving/1000-1/limits[3])<0.05, tostring(moving))
end
assert(sample[1]>=phases[4][1] and phases[4][2]==0)
ctx.reducedMotion=true
update(sample[1])
near(head:GetProperty("x"),107)
near(head:GetProperty("y"),107)
ctx.reducedMotion=false
update(sample[1])
near(head:GetProperty("x"),107+sample[2])
stop()
near(head:GetProperty("x"),107)
assert(start(rules,source))
near(head:GetProperty("x"),107+sample[2])
near(head:GetProperty("y"),107+sample[3])
stop()
''')

    def test_setup_failure_and_retryable_teardown_release_only_owned_offsets(self):
        self.check_luau('''
table.insert(globals.Notes, {strumLine=opponent})
local ok, err = start({hideOpponent=true})
assert(not ok and err and not pack.callbacks and not ctx.sourcePlayerAlpha)
near(other:GetProperty("alpha"),0.4)
table.remove(globals.Notes)
assert(start({hideOpponent=true}))
local set = other.offsets.set
other.offsets.set = function() error("transient release failure") end
assert(not pcall(restoreSourcePlayerAlpha,ctx))
assert(not ctx.sourcePlayerAlpha.enabled)
near(other:GetProperty("alpha"),0.4)
other.offsets.set = set
stop()
near(other:GetProperty("alpha"),0.4)
''')

    def test_results_release_lanes_before_delayed_stop(self):
        watcher = block("local function watcherLoop", "\n-- -----")
        self.check_luau('''
local M = {}
local task = {wait=function() end, delay=function() end, defer=function() end}
local function restoreCustomStage() end
local function hideStageCues() end
local function atGameIdentity(fn) return pcall(fn) end
''' + watcher + '''
for _, natural in {true,false} do
    ctx.phase, ctx.alive = "playing", true
    ctx.refs.state = {inSong=natural,loadedSong=natural}
    clock.timeLength, clock.timePosition = 100, 99.9
    globals.endSong = function() end
    assert(start({hideOpponent=true}))
    near(other:GetProperty("alpha"),0)
    watcherLoop(ctx)
    assert(ctx.phase=="ended" and ctx.endedNaturally==natural)
    near(other:GetProperty("alpha"),0.4)
    pack.callbacks.onUpdate()
    near(other:GetProperty("alpha"),0.4)
    stop()
end
''')

    def test_underlay_respects_flash_preference_pause_seek_retrigger_and_cleanup(self):
        self.check_luau('''
local events = {{0,{{"Add Camera Zoom",0.04,0}}}}
local source = "5ba5d6a9dcbe6f432e47d500cb806754d60280389f905ebb85b1ca9a351fc054"
local rules = {lightPulse=true}
assert(start(rules,source,events) and not pack.callbacks and ctx.rep.lightPulseError)
for i=1,199 do table.insert(events,{i*500,{{"Add Camera Zoom",0.02,0}}}) end
events[3][1]=600
assert(start({},source,events) and not pack.callbacks)
assert(start(rules,"unreviewed",events) and not pack.callbacks)
assert(start(rules,source,events))
local state = ctx.sourcePlayerAlpha.lanes
assert(not state.flash)
update(500)
local flash = state.flash
assert(flash.Visible and flash.Parent == globals.Underlay)
near(flash.BackgroundTransparency,0.95)
update(550)
near(flash.BackgroundTransparency,0.9625)
update(600)
near(flash.BackgroundTransparency,0.95)
update(700)
clock.paused = true
pack.callbacks.onUpdate(15)
near(flash.BackgroundTransparency,0.975)
update(800)
assert(not flash.Visible)
update(64500)
near(flash.BackgroundTransparency,0.9)
near(receptor:GetProperty("alpha"),0.4)
near(tail:GetProperty("alpha"),0.4)
assert(next(state.owned)==nil)
globals.Settings.CameraFlash=false
update(64500)
assert(not flash.Visible)
gui.ReducedMotionEnabled=true
globals.Settings.CameraFlash=true
update(500)
assert(not flash.Visible)
gui.ReducedMotionEnabled=false
update(500)
assert(flash.Visible)
stop()
assert(flash.destroyed and flash.Parent==nil)
''')

    @unittest.skipUnless(ORIGINALS.is_dir() and SIMPGIRL.is_dir(), "Local chart comparison requires both packs")
    def test_all_converted_pulse_times_and_levels_against_source_events(self):
        manifest = json.loads((SIMPGIRL / "manifest.json").read_text(encoding="utf-8"))
        total = 0
        for song in manifest["songs"]:
            for diff in song["difficulties"]:
                if not diff["gameplay"].get("lightPulse"):
                    continue
                source = ORIGINALS / diff["source"]
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), diff["sourceSha256"])
                groups = []
                for path in (source, source.with_name("events.json")):
                    if path.is_file():
                        data = json.loads(path.read_text(encoding="utf-8-sig"))
                        groups.extend(data.get("song", data).get("events") or [])
                expected = {}
                alpha = 0.05
                for time, events, *_ in sorted(groups, key=lambda row: row[0]):
                    for event in events:
                        if event[0] == "gaz":
                            alpha = 0.1 if event[1] == "acik" else 0.05
                        elif event[0] == "Stahen0":
                            expected.setdefault(time, alpha)
                converted = json.loads((SIMPGIRL / diff["chart"]).read_text(encoding="utf-8"))
                self.check_luau(f'''
local events = {literal(converted["song"]["events"])}
local expected = {literal([[t,a] for t,a in expected.items()])}
assert(start({{lightPulse=true}}, "{diff['sourceSha256']}", events))
assert(ctx.lanePlan and #expected == #ctx.lanePlan.pulses)
for index, cue in expected do
    local pulse = ctx.lanePlan.pulses[index]
    near(pulse.t,cue[1])
    near(pulse.alpha,cue[2])
end
stop()
''')
                total += len(expected)
        self.assertEqual(total, 1495)
