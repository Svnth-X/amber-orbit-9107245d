import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from converters import codename_to_afn as importer, stahen_effects, yen_effects


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


def convert(events, hashes=()):
    return importer.convert_psych_chart({"song": {
        "song": "fixture", "bpm": 120, "speed": 2,
        "notes": [{"sectionNotes": [[0, 0, 0]], "lengthInSteps": 16}],
        "events": events,
    }}, script_hashes=set(hashes))


class EventPropertyTests(unittest.TestCase):
    def test_bullshit_stage_silhouettes_never_hide_or_dim_the_notes_or_hud(self):
        source = {"song": {"song": "Bullshit", "bpm": 185, "speed": 3.2,
            "notes": [{"lengthInSteps": 16, "sectionNotes": [[index * 1300, 0, 0]]}
                      for index in range(96)]}}
        chart, report = importer.convert_psych_chart(source, collection="simpgirl",
            script_hashes={stahen_effects.RULE, stahen_effects.MAIN_STAGE})
        visibility = {"Afternight Game Fade", "Afternight Game Alpha", "Afternight HUD Fade",
                      "Afternight HUD Alpha", "Afternight Strums Alpha", "Afternight Strums Side Alpha"}
        self.assertFalse(any(effect[0] in visibility
                             for _, group in chart["song"]["events"] for effect in group))
        self.assertEqual([section["sectionNotes"] for section in chart["song"]["notes"]],
                         [section["sectionNotes"] for section in source["song"]["notes"]])
        self.assertIn("stage-silhouette-unported", [warning["code"] for warning in report["warnings"]])

    def test_stage_silhouette_warning_requires_the_reviewed_bullshit_source(self):
        for title, hashes in (("fixture", {stahen_effects.RULE}), ("Bullshit", set())):
            with self.subTest(title=title, hashes=hashes):
                _, report = importer.convert_psych_chart({"song": {
                    "song": title, "bpm": 185, "speed": 3.2,
                    "notes": [{"lengthInSteps": 16, "sectionNotes": []}],
                }}, collection="simpgirl", script_hashes=hashes)
                self.assertNotIn("stage-silhouette-unported", [warning["code"] for warning in report["warnings"]])

    def test_aire_animation_events_use_the_sprite_clock_once_with_source_order(self):
        source = {"song": {
            "song": "fixture", "bpm": 120, "speed": 2,
            "notes": [{"sectionNotes": [[0, 0, 0]], "lengthInSteps": 16}],
            "events": [
                [9404.145, [["Play Animation", "jumpscare", "BF"]]],
                [9948.187, [["Play Animation", "reflection", "BF"], ["Add Camera Zoom", "", ""]]],
                [12000, [["Alt Idle Animation", "BF", "-alt"], ["Play Animation", "idle-alt", "1"]]],
                [24000, [["Alt Idle Animation", "BF", ""]]],
                [25000, [["Play Animation", "wave", "BF"], ["Play Animation", "wave", "BF"]]],
            ],
        }}
        chart, report = importer.convert_psych_chart(source, collection="aire")
        self.assertEqual(chart["pfnEvents"], [
            {"time": 9404.145, "name": "Play Animation", "params": ["jumpscare", "bf"]},
            {"time": 9948.187, "name": "Play Animation", "params": ["reflection", "bf"]},
            {"time": 12000, "name": "Alt Idle Animation", "params": ["BF", "-alt"]},
            {"time": 12000, "name": "Play Animation", "params": ["idle-alt", "bf"]},
            {"time": 24000, "name": "Alt Idle Animation", "params": ["BF", ""]},
            {"time": 25000, "name": "Play Animation", "params": ["wave", "bf"]},
            {"time": 25000, "name": "Play Animation", "params": ["wave", "bf"]},
        ])
        self.assertFalse(any(effect[0] == "Play Animation"
                             for _, group in chart["song"]["events"] for effect in group))
        self.assertIn([9948.187, [["Add Camera Zoom", "", ""]]], chart["song"]["events"])
        row = next(row for row in report["eventReport"] if row["name"] == "Play Animation")
        self.assertEqual(row["deliveries"], {"pfnEvents": 5})
        self.assertEqual((row["status"], row["portTarget"]), ("supported-port", "local-runtime"))
        native, _ = importer.convert_psych_chart(source)
        self.assertEqual(sum(effect[0] == "Play Animation"
                             for _, group in native["song"]["events"] for effect in group), 5)
        self.assertFalse(any(event["name"] == "Play Animation" for event in native["pfnEvents"]))

    def test_beat_properties_preserve_frequency_strength_and_disable_intervals(self):
        chart, report = convert([
            [0, [["Set Property", "beatsPerZoom", "111111"]]],
            [100, [["Set Property", "camZooming", "false"]]],
            [200, [["Set Property", "camZoomingMult", "2"]]],
            [300, [["Set Property", "beatsPerZoom", "4"]]],
            [400, [["Set Property", "camZooming", "true"]]],
            [500, [["Set Property", "camZoomingMult", "0"]]],
        ])
        pulses = [(time, effect[1]) for time, group in chart["song"]["events"]
                  for effect in group if effect[0] == "Codename Camera Bop"]
        self.assertEqual(pulses, [(0, [111111, 1]), (100, [111111, 0]),
                                 (200, [111111, 0]), (300, [4, 0]),
                                 (400, [4, 2]), (500, [4, 0])])
        self.assertEqual(report["eventReport"][0]["status"], "partial-port")
        self.assertEqual(report["eventReport"][0]["deliveries"], {"song.events": 6})

    def test_unknown_properties_and_invalid_values_remain_unsupported(self):
        for prop, value in [("camZooming", "yes"), ("camZooming", 0),
                            ("beatsPerZoom", "0"), ("beatsPerZoom", "2.5"),
                            ("beatsPerZoom", "1e308"), ("camZoomingMult", "-1"),
                            ("camZoomingDecay", "-1"), ("camZoomingDecay", "NaN"),
                            ("camZoomingDecay", "11"), ("opponentCameraOffset[0]", "550")]:
            with self.subTest(prop=prop, value=value):
                chart, report = convert([[0, [["Set Property", prop, value]]]])
                self.assertEqual(chart["song"]["events"], [])
                self.assertEqual(report["eventReport"][0]["deliveries"], {"unsupported": 1})

    def test_zoom_decay_sets_game_and_hud_speeds_and_restores_one(self):
        chart, report = convert([[1000, [["Set Property", "camZoomingDecay", "2"]]],
                                 [2000, [["Set Property", "camZoomingDecay", "1"]]]])
        self.assertEqual(chart["song"]["events"], [
            [1000, [["Set Property", "camGame.zoomSpeed", 2], ["Set Property", "camHUD.zoomSpeed", 2]]],
            [2000, [["Set Property", "camGame.zoomSpeed", 1], ["Set Property", "camHUD.zoomSpeed", 1]]],
        ])
        self.assertEqual(report["eventReport"][0]["deliveries"], {"song.events": 2})

    def test_beat_idle_and_trails_require_the_reviewed_source(self):
        events = [[0, [["onBeat", "true", ""], ["Toggle Trail", "1", "0"]]]]
        chart, report = convert(events)
        self.assertEqual(chart["pfnEvents"], [])
        self.assertTrue(all(row["status"] == "unsupported" for row in report["eventReport"]))
        chart, report = convert(events, (importer.MESMERIZED_DANCE_SHA256, importer.YEN_TRAIL_SHA256))
        self.assertEqual([event["name"] for event in chart["pfnEvents"]],
                         ["PFN Beat Idle", "PFN Character Trail"])
        self.assertTrue(all(row["status"] == "partial-port" for row in report["eventReport"]))


@unittest.skipUnless(LUAU, "Luau CLI is required")
class EventRuntimeTests(unittest.TestCase):
    def run_luau(self, source):
        with tempfile.TemporaryDirectory(prefix="pfn-event-runtime-") as directory:
            script = Path(directory) / "test.luau"
            script.write_text(source, encoding="utf-8")
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rehearsal_touch_lanes_have_separated_44_pixel_targets(self):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        lane_x = source[source.index("local function laneX"):source.index("local function mediaError")]
        self.run_luau(lane_x + '''
local function check(viewportWidth, hud, single, shift)
    local frameWidth = viewportWidth * hud
    local previous
    for lane = 4, 7 do
        local center = viewportWidth * (0.5 + shift) + (laneX(lane, single, viewportWidth, hud, shift) - 0.5) * frameWidth
        assert(center - 22 >= -0.001 and center + 22 <= viewportWidth + 0.001)
        if previous then assert(center - previous >= 43.999) end
        previous = center
    end
end
check(320, 1, false, 0)
check(390, 1, false, 0)
check(320, 0.65, false, 0.12)
check(320, 0.65, true, -0.12)
check(1240, 1, false, 0)
''')

    def test_complete_loader_compiles(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        self.assertNotIn("]=====]", source)
        self.run_luau("local chunk, err = loadstring([=====[" + source + "]=====]); assert(chunk, err)")

    def test_friedrice_reveal_survives_native_equal_time_event_reordering(self):
        chart, _ = importer.convert_psych_chart({"song": {
            "song": "friedrice", "bpm": 130, "speed": 2,
            "notes": [{"lengthInSteps": 16, "sectionNotes": []}],
        }}, collection="yen", script_hashes={
            yen_effects.H_FRIEDRICE_LUA, yen_effects.CHART_FRIEDRICE_BUCK})
        fades = [(time, effect[1], effect[2]) for time, group in chart["song"]["events"]
                 for effect in group if effect[0] == "Afternight Fade Underlay"]
        events = "{" + ",".join("{%s,%s,%s,%s}" % (*event, index)
                                for index, event in enumerate(fades)) + "}"
        self.run_luau('''
local events = ''' + events + '''
local function play(queue, reverseTies, rate)
    queue = table.clone(queue)
    table.sort(queue, function(a, b)
        if a[1] == b[1] then return if reverseTies then a[4] > b[4] else a[4] < b[4] end
        return a[1] < b[1]
    end)
    local frame = {BackgroundTransparency = 1}
    local tween
    local function advance(ms)
        if tween then
            local progress = math.clamp((ms - tween.start) / tween.duration, 0, 1)
            frame.BackgroundTransparency = tween.from + (tween.target - tween.from) * progress
        end
    end
    for _, event in ipairs(queue) do
        local ms = event[1] / rate
        advance(ms)
        tween = nil
        local duration, alpha = event[2] / rate, event[3]
        frame.BackgroundTransparency = alpha
        if duration <= 0.01 then
            frame.BackgroundTransparency = 1 - alpha
        else
            tween = {start = ms, duration = duration * 1000, from = alpha, target = 1 - alpha}
        end
    end
    advance(4000 / rate)
    local during = frame.BackgroundTransparency
    advance(9000 / rate)
    return during, frame.BackgroundTransparency
end
for _, reverseTies in ipairs({false, true}) do
    for _, rate in ipairs({1, 2}) do
        local during, after = play(events, reverseTies, rate)
        assert(during > 0 and during < 1, "intro must be revealing the stage")
        assert(after == 1, "black underlay must clear after eight song seconds")
    end
end
local old = {{115.385, 0, 1, 0}, {115.385, 8, 0, 1}}
local _, after = play(old, true, 1)
assert(after == 0, "the equal-time native cancellation reproducer must remain meaningful")
''')

    def test_source_zoom_completion_follows_the_final_write_and_respects_cleanup(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local function installCameraZoomCompletion"):source.index("local function getEventOverlay")]
        self.run_luau('''
local activeCtx
local camera = {defaultZoom = 1, zoom = 1}
local globals, tweens = {}, {}
local function tweenProperty(property, target)
    local listeners = {}
    local tween = {Completed = {}}
    function tween.Completed:Connect(fn)
        local connection = {connected = true}
        function connection:Disconnect() self.connected = false end
        table.insert(listeners, {fn = fn, connection = connection})
        return connection
    end
    function tween:finish()
        if property == "camGame.defaultZoom" then camera.defaultZoom = target else camera.zoom = target end
        for _, listener in ipairs(listeners) do
            if listener.connection.connected then listener.fn() end
        end
    end
    table.insert(tweens, tween)
    return tween
end
globals.tweenProperty = tweenProperty
globals.getCamera = function() return camera end
local shouldError = false
local native = function(list)
    globals.tweenProperty("camGame.defaultZoom", list[2], 0.5, "circInOut")
    if shouldError then error("native failure") end
    globals.tweenProperty("camGame.zoom", list[2], 0.5, "circInOut")
    return "native result"
end
local cases = {["Codename Camera Zoom"] = native}
globals.EventManager = {eventCases = cases}
''' + helpers + '''
local ctx = {alive = true, refs = {globals = globals}}
activeCtx = ctx
assert(installCameraZoomCompletion(ctx))
local extended = {true, 1.333333, "camGame", 4, "circ", "InOut", "direct", false, 1.041667}
assert(cases["Codename Camera Zoom"](extended) == "native result")
assert(globals.tweenProperty == tweenProperty)
camera.defaultZoom = 1.041667
tweens[1]:finish()
assert(camera.defaultZoom == 1.041667, "completion must follow the native final write")
tweens[2]:finish()
assert(camera.zoom == 1.333333 and camera.defaultZoom == 1.041667)
cases["Codename Camera Zoom"](extended)
local old = tweens[#tweens - 1]
cases["Codename Camera Zoom"]({true, 1.2, "camGame", 1, "cube", "Out", "direct", false})
old:finish()
assert(camera.defaultZoom == 1.333333, "a newer zoom invalidates an earlier completion override")
cases["Codename Camera Zoom"](extended)
local replaced = tweens[#tweens - 1]
local previous = camera
camera = {defaultZoom = 9, zoom = 9}
replaced:finish()
assert(camera.defaultZoom == 1.333333, "a replaced per-song camera must not get the old completion reset")
camera = previous
shouldError = true
local ok = pcall(cases["Codename Camera Zoom"], extended)
assert(not ok and globals.tweenProperty == tweenProperty, "native failure must restore the tween helper")
shouldError = false
cases["Codename Camera Zoom"](extended)
local stopped = tweens[#tweens - 1]
restoreCameraZoomCompletion(ctx)
stopped:finish()
assert(camera.defaultZoom == 1.333333 and cases["Codename Camera Zoom"] == native)
assert(ctx.zoomCompletionConnections == nil)
restoreCameraZoomCompletion(ctx)
assert(installCameraZoomCompletion(ctx))
local later = function() end
cases["Codename Camera Zoom"] = later
restoreCameraZoomCompletion(ctx)
assert(cases["Codename Camera Zoom"] == later, "cleanup preserves a later handler replacement")
''')

    def test_firebrand_modes_decay_shots_and_cleanup_use_song_time(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        methods = source[source.index("function StageCallbacks.pose"):source.index("function StageCallbacks.create")]
        clear = source[source.index("function StageCallbacks.clear"):source.index("local function presentCustomStage")]
        self.run_luau('''
local StageCallbacks = {}
local UDim2 = {fromScale = function(x, y) return {X = x, Y = y} end}
local Vector2 = {new = function(x, y) return {X = x, Y = y} end}
local Vector3 = {new = function(x, y, z) return {X = x, Y = y, Z = z} end}
local function nowMs(ctx) return ctx.ms end
local function effectCharacters(ctx) return ctx.actors end
local typeof = function(v) return if type(v) == "number" then "CFrame" else type(v) end
''' + methods + clear + '''
local root = {SetAttribute = function(self, key, value) self[key] = value end,
    Destroy = function(self) self.destroyed = true end}
local heads = {}
for i = 1, 8 do heads[i] = {gui = {}, x = 0.8, y = 0.8, top = 301} end
local actor = {currentPos = 10, SetPosition = function(self, position) self.currentPos = position end,
    Dance = function(self) self.dances = (self.dances or 0) + 1 end}
local state = {heads = heads, mode = 0, tick = 0, cycle = 0, root = root, left = -1,
    pages = {{Visible = false}}, report = {switches = 0, shots = 0}, definition = {burst = {
        animations = {boom = {frames = {1, 2}}}, frames = {
            {page = 1, rect = {0, 0, 32, 32}}, {page = 1, rect = {32, 0, 32, 32}}}}}}
local ctx = {stageCallbacks = state, ms = -100, actors = {actor}}
StageCallbacks.beat(ctx, -1)
assert(state.report.beats == nil)
ctx.ms = 0
StageCallbacks.beat(ctx, 0)
assert(heads[1].x == 0.85 and heads[1].top == 309)
StageCallbacks.sync(ctx, 80)
assert(math.abs(heads[1].x - 0.825) < 1e-9 and heads[1].top == 305)
assert(StageCallbacks.call(ctx, {"beatSwitch", "1"}))
StageCallbacks.beat(ctx, 1)
assert(heads[2].x == 0.7 and heads[1].x == 0.81)
assert(StageCallbacks.call(ctx, {"beatSwitch", "2"}))
StageCallbacks.beat(ctx, 2)
assert(heads[2].top == 293 and heads[1].top == 309)
assert(StageCallbacks.call(ctx, {"beatSwitch", "3"}))
StageCallbacks.beat(ctx, 3)
assert(heads[1].top == 309 and heads[2].top == 309)
StageCallbacks.beat(ctx, 4)
assert(heads[1].top == 293 and heads[2].top == 293)
assert(StageCallbacks.call(ctx, {"beatSwitch", "4"}))
local beats = state.report.beats
StageCallbacks.beat(ctx, 5)
assert(state.report.beats == beats and state.report.switches == 4)
assert(not StageCallbacks.call(ctx, {"beatSwitch", "99"}))
assert(not StageCallbacks.call(ctx, {"arbitraryFunction", ""}))
ctx.ms = 1000
assert(StageCallbacks.call(ctx, {"tankShoot", ""}))
StageCallbacks.sync(ctx, 1000)
assert(state.pages[1].Visible and state.pages[1].ImageRectOffset.X == 0)
StageCallbacks.sync(ctx, 1050)
assert(state.pages[1].ImageRectOffset.X == 32)
StageCallbacks.sync(ctx, 1400)
assert(actor.currentPos == 3 and not state.pages[1].Visible)
StageCallbacks.sync(ctx, 1900)
assert(actor.currentPos == 6.5)
StageCallbacks.sync(ctx, 2400)
assert(actor.currentPos == 10 and actor.dances == 1 and state.shot == nil)
ctx.ms = 3000
assert(StageCallbacks.call(ctx, {"tankShoot", ""}))
StageCallbacks.sync(ctx, 3500)
assert(actor.currentPos ~= 10)
StageCallbacks.clear(ctx)
assert(ctx.stageCallbacks == nil and root.destroyed and actor.currentPos == 10)
StageCallbacks.clear(ctx)
''')

    def test_stage_callbacks_attach_for_a_three_dimensional_song_without_gameplay_rules(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        attach = source[source.index("local function attachGameplayCallbacks"):source.index("local function psychCharacterSide")]
        self.run_luau('''
local pack = {_calls = {}, _registeredFuncs = {}}
function pack:add(callbacks) self.callbacks = callbacks end
local function upvalueValues() return {pack} end
local function nowMs(ctx) return ctx.ms end
local stats={allowHealthDrain=true}
local StageCallbacks = {beat = function(ctx, beat) ctx.seenBeat = beat end,
    sync = function(ctx, ms) ctx.seenMs = ms end}
''' + attach + '''
local ctx = {alive = true, spriteOnly = false, gameplay = {}, stageCallbacks = {}, ms = 400,
    refs = {globals = {goodHit = function() end,getHealthStats=function()return stats end}}}
assert(attachGameplayCallbacks(ctx))
assert(stats.allowHealthDrain==false and not ctx.healthCallbacksRequired)
assert(ctx.gameplayCallbacks == pack.callbacks and ctx.gameplayPack == pack)
pack.callbacks.onBeatHit(1)
pack.callbacks.onUpdatePost()
assert(ctx.seenBeat == 1 and ctx.seenMs == 400)
ctx.alive = false
ctx.ms = 800
pack.callbacks.onBeatHit(2)
pack.callbacks.onUpdatePost()
assert(ctx.seenBeat == 1 and ctx.seenMs == 400)
''')

    def test_sprite_preload_draws_hidden_pages_and_removes_samples_after_timeout(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        start = source.index('\tlocal warmup = Instance.new("Frame")', source.index("local function createSpriteStage"))
        finish = source.index('\tfor _, image in ipairs(images) do image.ImageTransparency', start)
        preload = source[start:finish]
        self.run_luau('''
local clock, waits = 0, 0
local os = {clock = function() return clock end}
local Vector2 = {zero = {X = 0, Y = 0}}
local UDim2 = {fromScale = function(x, y) return {X = x, Y = y} end,
    fromOffset = function(x, y) return {X = x, Y = y} end}
local samples, containers = {}, {}
local blocked
local Instance = {new = function(class)
    assert(class == "Frame")
    local frame = {}
    function frame:Destroy()
        self.destroyed = true
        self.Parent = nil
        for _, sample in ipairs(samples) do
            if sample.Parent == self then sample.Parent = nil end
        end
    end
    table.insert(containers, frame)
    return frame
end}
local function image(id)
    local page = {Visible = false, IsLoaded = false, Parent = {}, id = id}
    function page:Clone()
        local copy = table.clone(self)
        table.insert(samples, copy)
        return copy
    end
    return page
end
local images = {image(1), image(2)}
local preload = table.clone(images)
local ctx, gui = {alive = true}, {}
local game = {GetService = function(_, service)
    assert(service == "ContentProvider")
    return {PreloadAsync = function(_, objects)
        assert(#objects == 4 and not images[1].Visible and not images[2].Visible)
    end}
end}
local task = {wait = function(seconds)
    clock += seconds
    waits += 1
    for _, sample in ipairs(samples) do
        if sample.Parent and sample.Visible and sample.ImageTransparency < 1
            and sample.Size.X > 0 and sample.Size.Y > 0 and sample.id ~= blocked then
            sample.IsLoaded = true
        end
    end
end}
local function run()
''' + preload + '''
    return preloaded
end
assert(run() == 2 and waits > 0, "readiness requires drawn samples, not hidden pages")
assert(not images[1].Visible and not images[2].Visible and not images[1].IsLoaded)
assert(containers[1].destroyed and samples[1].Parent == nil and samples[2].Parent == nil)
table.clear(samples)
preload = table.clone(images)
blocked, clock = 2, 0
assert(run() == 1 and clock >= 4 and clock < 4.1, "a missing page has a bounded wait and an accurate count")
assert(containers[2].destroyed and samples[1].Parent == nil and samples[2].Parent == nil)
''')

    def test_sprite_event_dispatch_changes_frames_and_reports_missing_animations(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sprites = source[source.index("local function playSpriteAnimation"):source.index("local function createSpriteStage")]
        effects = source[source.index("local function psychCharacterSide"):source.index("local function captureCharacterTrail")]
        dispatch = source[source.index("local function dispatchTimelineItem"):source.index("local function schedulerLoop")]
        self.run_luau('''
local Vector2 = {new = function(x, y) return {X = x, Y = y} end}
local function nowMs(ctx) return ctx.clock end
local root = {SetAttribute = function(self, key, value) self[key] = value end}
local actor = {side = "R", name = "idle", started = 0, holdUntil = 0, idleSuffix = "",
    root = root, pages = {{}, {}}, entry = {
        animations = {idle = {frames = {1}, fps = 0},
            ["idle-alt"] = {frames = {2, 3}, fps = 2, loop = true},
            jumpscare = {frames = {2, 3}, fps = 10},
            reflection = {frames = {3, 2}, fps = 10, loop = true}},
        frames = {{page = 1, rect = {0, 0, 16, 16}},
            {page = 2, rect = {0, 0, 16, 16}}, {page = 2, rect = {16, 0, 16, 16}}},
    }}
local ctx = {spriteOnly = true, clock = 9404.145, spriteActors = {actor},
    counts = {eventsFired = 0, unsupportedEvents = 0, unsupportedNames = {}}}
''' + sprites + effects + dispatch + '''
dispatchTimelineItem(ctx, {kind = "event", name = "Play Animation", params = {"jumpscare", "BF"}})
syncSpriteStage(ctx, ctx.clock + 110)
assert(root.Animation == "jumpscare" and root.AnimationFrame == 2)
assert(actor.pages[2].Visible and not actor.pages[1].Visible and actor.pages[2].ImageRectOffset.X == 16)
ctx.clock = 9948.187
dispatchTimelineItem(ctx, {kind = "event", name = "Play Animation", params = {"reflection", "bf"}})
syncSpriteStage(ctx, ctx.clock + 1010)
assert(root.Animation == "reflection" and root.AnimationFrame == 1, "looped special animations persist")
ctx.clock = 12000
dispatchTimelineItem(ctx, {kind = "event", name = "Alt Idle Animation", params = {"BF", "-alt"}})
syncSpriteStage(ctx, ctx.clock + 600)
assert(actor.idleSuffix == "-alt" and root.Animation == "idle-alt" and root.AnimationFrame == 2)
ctx.clock = 24000
dispatchTimelineItem(ctx, {kind = "event", name = "Alt Idle Animation", params = {"BF", ""}})
syncSpriteStage(ctx, ctx.clock)
assert(actor.idleSuffix == "" and root.Animation == "idle" and root.AnimationFrame == 1)
assert(ctx.counts.eventsFired == 4)
dispatchTimelineItem(ctx, {kind = "event", name = "Play Animation", params = {"missing", "BF"}})
dispatchTimelineItem(ctx, {kind = "event", name = "Play Animation", params = {"jumpscare", "GF"}})
assert(actor.name == "idle" and ctx.counts.eventsFired == 4)
assert(ctx.counts.unsupportedEvents == 2 and ctx.counts.unsupportedNames["Play Animation"],
    "missing animation or character must not be reported as played")
''')

    def test_complete_rehearsal_player_compiles(self):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        self.assertNotIn("]=====]", source)
        self.run_luau("local chunk, err = loadstring([=====[" + source + "]=====]); assert(chunk, err)")

    def test_sound_creation_resolves_local_assets_preloads_and_reports_missing_files(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        create = source[source.index("local loadPilotAsset:"):source.index("local function parkLobby")]
        self.run_luau('''
local gui = {}
local function getEventOverlay() return gui end
local Vector2 = {new = function(x, y) return {x, y} end}
local UDim2 = {fromScale = function(x, y) return {x, y} end,
    fromOffset = function(x, y) return {x, y} end}
local created = {}
local Instance = {new = function(class)
    local obj = {class = class, IsLoaded = false, Playing = false}
    function obj:Destroy() self.Parent = nil end
    table.insert(created, obj)
    return obj
end}
local preloaded = {}
local game = {GetService = function(_, service)
    assert(service == "ContentProvider")
    return {PreloadAsync = function(_, objects)
        for _, obj in ipairs(objects) do
            obj.IsLoaded = true
            table.insert(preloaded, obj)
        end
    end}
end}
''' + create + '''
local resolved = {}
loadPilotAsset = function(root, path)
    table.insert(resolved, root .. "/" .. path)
    return if path == "cue.ogg" then "local://cue.ogg" else nil
end
local cue = {kind = "sound", path = "cue.ogg", volume = 0.5, rate = 2, loop = true}
local ctx = {basePath = "fixture", rate = 1.5, alive = true, rep = {stageScene = {}},
    stageSceneInfo = {cues = {cue, {kind = "sound", path = "missing.ogg"}}}}
assert(createStageCues(ctx) == 1)
assert(resolved[1] == "fixture/cue.ogg" and resolved[2] == "fixture/missing.ogg")
assert(#ctx.stageCueObjects == 1 and #preloaded == 1)
local rec = ctx.stageCueObjects[1]
assert(rec.mode == "sound" and rec.cue == cue and rec.obj == preloaded[1])
assert(rec.obj.SoundId == "local://cue.ogg" and rec.obj.Parent == ctx.cueContainer)
assert(rec.obj.Volume == 0.5 and rec.obj.PlaybackSpeed == 3 and rec.obj.Looped)
assert(not rec.obj.Playing, "preloading must not start the cue before its song time")
assert(ctx.rep.stageScene.cuesFailed == 1 and #ctx.rep.stageScene.cueErrors == 1)
assert(string.find(ctx.rep.stageScene.cueErrors[1], "sound asset unavailable", 1, true))
assert(ctx.rep.stageScene.cutsceneSoundsTotal == 1 and ctx.rep.stageScene.cutsceneSoundsPreloaded == 1)
''')

    def test_cutscene_preload_draws_the_playback_labels_and_restores_their_layout(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        create = source[source.index("local loadPilotAsset:"):source.index("local function parkLobby")]
        self.run_luau('''
local gui = {}
local function getEventOverlay() return gui end
local Vector2 = {zero = {X = 0, Y = 0}, new = function(x, y) return {X = x, Y = y} end}
local UDim2 = {fromScale = function(x, y) return {X = x, Y = y} end,
    fromOffset = function(x, y) return {X = x, Y = y} end}
local Enum = {ScaleType = {Fit = "Fit", Stretch = "Stretch"}}
local created, preload, clock, waits = {}, {}, 0, 0
local os = {clock = function() return clock end}
local Instance = {new = function(class)
    local obj = {class = class, IsLoaded = false, ImageTransparency = 0, AnchorPoint = Vector2.zero}
    function obj:Destroy() self.destroyed = true; self.Parent = nil end
    function obj:Clone() error("readiness must use the playback label itself") end
    table.insert(created, obj)
    return obj
end}
local game = {GetService = function(_, name)
    assert(name == "ContentProvider")
    return {PreloadAsync = function(_, objects)
        preload = objects
        for _, obj in ipairs(objects) do
            if obj.class == "Sound" then obj.IsLoaded = true end
        end
    end}
end}
local blocked
local task = {wait = function(seconds)
    clock += seconds
    waits += 1
    for _, image in ipairs(preload) do
        if image.class == "ImageLabel" and image.Visible and image.Parent.Name == "CueWarmup"
            and image.ImageTransparency < 1 and image.ImageContent ~= blocked then image.IsLoaded = true end
    end
end}
local function isSafeRel() return true end
local function joinPath(base, path) return base .. "/" .. path end
local function readWorkspaceText() return true, "clip" end
local clip = {pages = {"page1.png", "page2.png"}, audio = "audio.ogg", frameSize = {320, 180}}
local function decodeJson() return true, clip end
local function normalizePilotCutscene(value) return value end
local function loadLocalContent(_, path) return path end
''' + create + '''
loadPilotAsset = function(_, path) return "local://" .. path, path end
local function run()
    local ctx = {alive = true, basePath = "fixture", rate = 1, rep = {stageScene = {}},
        stageSceneInfo = {cues = {
            {kind = "video", path = "video.mp4", cutscene = "clip.json"},
            {kind = "image", path = "title.png", rect = {0.2, 0.3, 0.4, 0.5}, opacity = 0.75},
        }}}
    assert(createStageCues(ctx) == 0)
    return ctx
end
local ctx = run()
local video, image = ctx.stageCueObjects[1], ctx.stageCueObjects[2].obj
assert(waits > 0 and #preload == 4)
for _, page in ipairs(video.pages) do
    assert(page.IsLoaded and page.Parent == video.obj and not page.Visible and page.ImageTransparency == 0)
    assert(page.ImageRectSize.X == 320 and page.ImageRectSize.Y == 180)
end
assert(image.IsLoaded and image.Parent == ctx.cueContainer and not image.Visible)
assert(image.Position.X == 0.2 and image.Position.Y == 0.3 and image.Size.X == 0.4 and image.Size.Y == 0.5)
assert(image.ImageTransparency == 0.25)
assert(ctx.rep.stageScene.cutscenePagesPreloaded == 2 and ctx.rep.stageScene.imagesPreloaded == 1)
assert(created[2].destroyed)
blocked, clock = "page2.png", 0
ctx = run()
assert(clock >= 6 and clock < 6.1 and ctx.rep.stageScene.cutscenePagesPreloaded == 1)
assert(not ctx.stageCueObjects[1].pages[2].IsLoaded)
assert(ctx.stageCueObjects[1].pages[2].Parent == ctx.stageCueObjects[1].obj)
''')

    def test_rehearsal_sound_tracks_seek_pause_loop_and_finish(self):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        draw = source[source.index("local function drawMedia"):source.index("local lightColors=")]
        finish = source[source.index("local function finish()"):source.index("local function makeNote")]
        self.run_luau('''
local paused, finished, reduced, preroll, ending, pos = false, false, false, 0, nil, 0
local images = {}
local sound = {IsReady = true, IsPlaying = false, TimeLength = 2, TimePosition = 0, plays = 0}
function sound:Play() self.IsPlaying = true; self.plays += 1 end
function sound:Stop() self.IsPlaying = false end
local cue = {kind = "sound", time = 1000, ["end"] = 10000, rate = 2}
local film = {{cue, sound}}
local audio, viewport, back, playButton = {TimeLength = 20}, {}, {}, {}
local function clearPilot() end
local function showRoom(room) end
local gui = {SetAttribute = function() end}
''' + draw + finish + '''
drawMedia(0)
assert(sound.plays == 0 and sound.TimePosition == 0)
drawMedia(1000)
assert(sound.IsPlaying and sound.plays == 1)
drawMedia(1400)
assert(sound.IsPlaying and math.abs(sound.TimePosition - 0.8) < 1e-9)
paused = true
drawMedia(1400)
assert(not sound.IsPlaying and math.abs(sound.TimePosition - 0.8) < 1e-9)
paused = false
drawMedia(1400)
assert(sound.IsPlaying and sound.plays == 2)
drawMedia(2000)
assert(not sound.IsPlaying and sound.TimePosition == 0, "finished samples must not restart")
drawMedia(1300)
assert(sound.IsPlaying and math.abs(sound.TimePosition - 0.6) < 1e-9, "backward seek replays at cue time")
cue.loop = true
drawMedia(3400)
assert(sound.IsPlaying and math.abs(sound.TimePosition - 0.8) < 1e-9, "looped audio wraps its playhead")
drawMedia(10000)
assert(not sound.IsPlaying and sound.TimePosition == 0)
sound.IsReady = false
drawMedia(1000)
assert(not sound.IsPlaying, "unready assets remain stopped")
sound.IsReady = true
drawMedia(1000)
finish()
assert(finished and not sound.IsPlaying and sound.TimePosition == 0)
assert(sound.Visible == nil, "audio must not be assigned visual properties")
''')

    def test_sound_seeks_pauses_resumes_finishes_and_stops_during_cleanup(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sync = source[source.index("local function syncStageCues"):source.index("local loadPilotAsset:")]
        hide = source[source.index("local function hideStageCues"):source.index("local function buildStageModel")]
        self.run_luau('''
local sound = {IsLoaded = true, TimeLength = 2, TimePosition = 0, Playing = false, plays = 0}
function sound:Play() self.Playing = true; self.plays += 1 end
function sound:Pause() self.Playing = false end
function sound:Stop() self.Playing = false; self.TimePosition = 0 end
local cue = {mode = "sound", obj = sound, cue = {kind = "sound", t0 = 1000, t1 = 10000, rate = 1}}
local ctx = {phase = "playing", rate = 1.5, refs = {globals = {songPlayer = {paused = false}}},
    stageSceneInfo = {prerollMax = 0}, stageCueObjects = {cue}}
''' + sync + hide + '''
syncStageCues(ctx, 0)
assert(sound.plays == 0)
syncStageCues(ctx, 1000)
assert(sound.Playing and sound.plays == 1 and sound.PlaybackSpeed == 1.5)
syncStageCues(ctx, 1800)
assert(sound.TimePosition == 0.8 and sound.plays == 1)
ctx.refs.globals.songPlayer.paused = true
syncStageCues(ctx, 1800)
assert(not sound.Playing)
ctx.refs.globals.songPlayer.paused = false
syncStageCues(ctx, 1800)
assert(sound.Playing and sound.TimePosition == 0.8)
syncStageCues(ctx, 3000)
assert(not sound.Playing and sound.TimePosition == 0)
syncStageCues(ctx, 1400)
assert(sound.Playing and math.abs(sound.TimePosition - 0.4) < 1e-9, "backward seeking replays at cue time")
hideStageCues(ctx)
assert(not sound.Playing and sound.TimePosition == 0)
''')

    def test_retriggered_sheet_replaces_old_frame_and_preserves_crop_and_fades(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sync = source[source.index("local function syncStageCues"):source.index("local loadPilotAsset:")]
        self.run_luau('''
local Vector2 = {new = function(x, y) return {X = x, Y = y} end}
local first = {mode = "image", obj = {}, cue = {kind = "image", path = "same.png", t0 = 0, t1 = 2000,
    sheet = {20, 30, 2, 4}, fps = 10, opacity = 0.5}}
local second = {mode = "image", obj = {}, cue = {kind = "image", path = "same.png", t0 = 250, t1 = 2000,
    sheet = {20, 30, 2, 4}, fps = 10, opacity = 0.8, fadeIn = 200}}
local ctx = {phase = "playing", stageSceneInfo = {}, stageCueObjects = {first, second}}
''' + sync + '''
syncStageCues(ctx, 100)
assert(first.obj.Visible and not second.obj.Visible and first.obj.ImageRectOffset.X == 20)
syncStageCues(ctx, 350)
assert(not first.obj.Visible and second.obj.Visible, "retrigger must not blend old and new sprite frames")
assert(second.obj.ImageRectOffset.X == 20 and second.obj.ImageRectOffset.Y == 0)
assert(math.abs(second.obj.ImageTransparency - 0.6) < 1e-9)
syncStageCues(ctx, 900)
assert(second.obj.ImageRectOffset.X == 20 and second.obj.ImageRectOffset.Y == 30, "non-looped sheets hold the final frame")
syncStageCues(ctx, 2000)
assert(not first.obj.Visible and not second.obj.Visible)
''')

    def test_idle_beat_updates_skip_singing_and_cleanup_restores_only_owned_changes(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local function psychCharacterSide"):source.index("function StageCallbacks.pose")]
        self.run_luau('''
local actor = {idleName = "Idle", animations = {Idle = {}, ["Idle-alt"] = {}},
    prevIdle = {IsPlaying = true}, recentTrack = {IsPlaying = true}, dances = 0}
function actor:Dance() self.dances += 1 end
local globals = {getCharacters = function(side) return if side == "L" then {actor} else {} end}
local ctx = {refs = {globals = globals, modules = {Conductor = {Beat = 0}}}}
''' + helpers + '''
assert(psychCharacterSide("1") == "L" and psychCharacterSide("0") == "R" and psychCharacterSide("2") == "GF")
assert(setImportedIdle(ctx, "dad", "-alt") and actor.idleName == "Idle-alt")
assert(not setImportedIdle(ctx, "dad", "-missing") and actor.idleName == "Idle-alt")
assert(setImportedIdle(ctx, "dad", "") and actor.idleName == "Idle")
assert(setImportedIdle(ctx, "dad", "-alt"))
ctx.beatIdle = true
syncCharacterEffects(ctx, 0)
assert(actor.dances == 0, "a beat restart must not interrupt singing")
actor.recentTrack.IsPlaying = false
ctx.refs.modules.Conductor.Beat = 1
syncCharacterEffects(ctx, 500)
syncCharacterEffects(ctx, 550)
assert(actor.dances == 1)
local removed = 0
ctx.trailFolder = {Destroy = function() removed += 1 end}
restoreCharacterEffects(ctx)
restoreCharacterEffects(ctx)
assert(actor.idleName == "Idle" and removed == 1 and not ctx.beatIdle)
assert(setImportedIdle(ctx, "dad", "-alt"))
actor.idleName = "LaterReplacement"
restoreCharacterEffects(ctx)
assert(actor.idleName == "LaterReplacement")
''')

    def test_trail_clones_are_passive_bounded_and_removed(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local function psychCharacterSide"):source.index("function StageCallbacks.pose")]
        self.run_luau('''
local workspace = {}
local Color3 = {fromRGB = function(r, g, b) return {r, g, b} end}
local Instance = {}
function Instance.new(class)
    local obj = {class = class}
    function obj:Destroy() self.destroyed = true; self.Parent = nil end
    return obj
end
local function typeof(v) return if type(v) == "table" and v.mockInstance then "Instance" else type(v) end
local clones = {}
local source = {Archivable = false, Transparency = 0.2, CFrame = "pose"}
function source:IsA(class) return class == "BasePart" end
function source:Clone()
    assert(self.Archivable)
    local clone = Instance.new("MeshPart")
    local unwanted = Instance.new("Script")
    local mesh = Instance.new("DataModelMesh")
    unwanted.Parent, mesh.Parent = clone, clone
    function unwanted:IsA(class) return class == "Script" end
    function mesh:IsA(class) return class == "DataModelMesh" end
    clone.tags, mesh.tags = {"EngineCharacter"}, {"EngineMesh"}
    for _, obj in ipairs({clone, mesh}) do
        function obj:GetTags() return table.clone(self.tags) end
        function obj:RemoveTag(tag) table.remove(self.tags, table.find(self.tags, tag)) end
    end
    function clone:GetDescendants() return if unwanted.destroyed then {mesh} else {unwanted, mesh} end
    clone.unwanted, clone.mesh = unwanted, mesh
    table.insert(clones, clone)
    return clone
end
local rig = {mockInstance = true, GetDescendants = function() return {source} end}
local actor = {GetActiveCharacter = function() return rig end}
local ctx = {refs = {globals = {getCharacters = function() return {actor} end}}, trailSides = {L = true}}
''' + helpers + '''
syncCharacterEffects(ctx, 0)
assert(not source.Archivable and source.Transparency == 0.2 and source.CFrame == "pose")
assert(clones[1].unwanted.destroyed and #clones[1].tags == 0 and #clones[1].mesh.tags == 0)
assert(clones[1].Anchored and not clones[1].CanCollide and not clones[1].CanTouch and not clones[1].CanQuery)
assert(math.abs(clones[1].Transparency - 0.52) < 1e-9 and clones[1].CFrame == "pose")
local first = ctx.trailFrames[1].obj
for _, time in ipairs({50, 100, 150, 200, 250}) do syncCharacterEffects(ctx, time) end
assert(#ctx.trailFrames == 5 and first.destroyed, "trail history is bounded to five samples per actor")
ctx.trailSides.L = false
syncCharacterEffects(ctx, 500)
assert(#ctx.trailFrames == 0)
local folder = ctx.trailFolder
restoreCharacterEffects(ctx)
assert(folder.destroyed and ctx.trailFolder == nil and ctx.trailFrames == nil)
''')


if __name__ == "__main__":
    unittest.main()
