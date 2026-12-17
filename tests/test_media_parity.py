import copy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from converters import yen_effects as yen
from converters import yerman_effects as yerman


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


class MediaConverterParityTests(unittest.TestCase):
    def test_yerman_source_mutes_rate_postroll_and_background_envelope(self):
        hashes = {yerman.H_CGBG_HX, yerman.H_SPEEDZ_HX, yerman.H_CRYP_HX,
                  yerman.H_IDIOBG, yerman.H_JOSEE, yerman.H_FUEGOBG,
                  yerman.H_NOVABG, yerman.H_CHROMOKOPIA_SCRIPT}
        song = {"notes": [{"lengthInSteps": 1024, "sectionNotes": [[200000, 0, 123]]}]}
        original = copy.deepcopy(song)
        cues = yerman.compile_track(song, [], hashes, 1, lambda step: step * 125)[3]
        by_name = {cue["path"].split("/")[-1]: cue for cue in cues}
        self.assertEqual(len(cues), 8)
        for name in ("crypwalkcutscene.mp4", "Yeahjoseecutscene1.mp4", "YUHSTORYBOARD.mp4",
                     "testyeah_Scene_1_2.mp4", "chromokopia.mp4"):
            self.assertIs(by_name[name]["muted"], True, name)
        for name in ("hopeintro.mp4", "salesday.mp4", "morado_cutscene.mp4"):
            self.assertFalse(by_name[name].get("muted", False), name)
        self.assertEqual(by_name["morado_cutscene.mp4"]["rate"], 0.9)
        self.assertEqual(by_name["morado_cutscene.mp4"]["end"], 9213)
        for name in ("hopeintro.mp4", "salesday.mp4"):
            self.assertEqual(by_name[name]["postRoll"], 1000)
        chromo = by_name["chromokopia.mp4"]
        self.assertEqual((chromo["opacity"], chromo["fadeIn"], chromo["composition"]),
                         (0.4, 5000, "background"))
        self.assertEqual(song, original)
        self.assertEqual(yerman.compile_track(song, [], set(), 1, lambda s: s * 125)[3], [])

    def test_mens_origin_reveal_loop_end_and_subtitle_clears(self):
        commands = [(335.196, "amakunai"), (1340.782, "amakunaicancel"),
                    (66368.715, "katenaitte"), (67039.106, "katenaittecancel"),
                    (88491.620, "yen"), (109776.536, "oo"),
                    (110279.330, "tenannte"), (111620.112, "start mens video"),
                    (131396.648, "notedetekita"), (134413.408, "falling"),
                    (155530.726, "emo")]
        events = [{"time": time, "name": "", "params": ["mens event", cmd]} for time, cmd in commands]
        song = {"notes": [{"sectionNotes": [[200000, 0, 0]]}]}
        original = copy.deepcopy((song, events))
        for include_yen in (True, False):
            selected = events if include_yen else [ev for ev in events if ev["params"][1] != "yen"]
            _, native, _, cues = yen.compile_track(song, selected, {yen.H_MENS_HX}, 1, lambda s: s * 125)
            subs = [(time, event[1]) for time, group in native for event in group
                    if event[0] == "Afternight Subtitles"]
            self.assertEqual(subs, [(335.196, "It's not that easy."), (1340.782, ""),
                                    (66368.715, "You can't beat me."), (67039.106, ""),
                                    (110279.330, "No one's coming to help you."), (111620.112, "")])
            mens = next(c for c in cues if c["path"] == "videos/mens.mp4")
            self.assertAlmostEqual(mens["end"], 134270.096)
            fires = [c for c in cues if c["path"] == "videos/fire.mp4"]
            self.assertEqual(len(fires), 2 if include_yen else 1)
            self.assertTrue(all(c.get("composition") == "background" for c in fires))
            self.assertNotEqual(mens.get("composition"), "background")
            if include_yen:
                self.assertEqual((fires[0]["time"], fires[0]["end"], fires[0]["playbackOrigin"]),
                                 (88491.620, 109776.536, 335.196))
                self.assertEqual((fires[0]["opacity"], fires[0]["fadeIn"], fires[0]["loop"]),
                                 (0.5, 10000, True))
            later = fires[-1]
            fades = [(t, event[2]) for t, group in native for event in group
                     if event[0] == "Afternight Fade Underlay" and 109776 <= t <= later["time"]]
            self.assertEqual(fades, [(109776.536, 1), (later["time"], 0)])
            self.assertEqual((later["rate"], later["opacity"], later["fadeOut"], later["end"]),
                             (5, 0.25, 5000, 160530.726))
            self.assertAlmostEqual((later["time"] - later["playbackOrigin"]) * 5,
                                   later["time"] - 335.196)
        self.assertEqual((song, events), original)
        self.assertEqual(yen.compile_track(song, events, set(), 1, lambda s: s * 125)[3], [])


@unittest.skipUnless(LUAU, "Luau CLI is required")
class MediaRuntimeParityTests(unittest.TestCase):
    def run_luau(self, code):
        with tempfile.TemporaryDirectory(prefix="pfn-media-") as directory:
            script = Path(directory) / "test.luau"
            script.write_text(code, encoding="utf-8")
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_complete_loader_compiles_without_executing_it(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        self.assertNotIn("]=======]", source)
        self.run_luau("local fn, err = loadstring([=======[" + source + "]=======]); assert(fn, err)")

    def test_actual_preroll_player_waits_after_natural_end_and_cancels_without_reviving_media(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        normalize = source[source.index("local function resolveStageScene"):source.index("local function pilotSongMatch")]
        resolve = source[source.index("local function resolvePreRollCutscene"):source.index("local function resolveStageForPlay")]
        clear = source[source.index("local function clearPilotIntro"):source.index("local function clearPilotStage")]
        run = source[source.index("local function runPilotIntro"):source.index("local function clearSpriteStage")]
        self.run_luau('''
local activeCtx
local clock = 0
local os = {clock = function() return clock end}
local function isSafeRel(path) return type(path) == "string" end
local function joinPath(base, path) return base .. "/" .. path end
local clip = {durationMs = 100, fps = 10, frameCount = 1, pagesTotal = 1}
local function readWorkspaceText() return true, "clip" end
local function decodeJson() return true, clip end
local function normalizePilotCutscene(value) return value end
local attrs = {}
local function setPilotAttr(_, key, value) attrs[key] = value end
local function setPilotMediaError(ctx, message) ctx.introInfo.report.mediaError = message end
local function updatePilotCutsceneFrame(ctx, ms) ctx.lastFrameMs = ms end
local keyHandler
local game = {GetService = function()
    return {InputBegan = {Connect = function(_, fn)
        keyHandler = fn
        return {Disconnect = function() keyHandler = nil end}
    end}}
end}
local Enum = {KeyCode = {X = "X", ButtonR2 = "R2"}}
local task = {}
''' + normalize + resolve + clear + run + '''
local function fixture(options)
    options = options or {}
    clock = 0
    clip.durationMs = options.durationMs or 100
    clip.frameCount = math.ceil(clip.durationMs * clip.fps / 1000)
    local stage = resolveStageScene({scene = {cues = {
        {kind = "video", path = "intro.mp4", cutscene = "clip.json", time = 0, ["end"] = 100,
            preRoll = true, postRoll = options.postRoll or 1000},
        {kind = "video", path = "other.mp4", cutscene = "other.json", time = 0, ["end"] = 100,
            preRoll = true, postRoll = 17000},
    }}})
    local info = resolvePreRollCutscene(stage, "fixture")
    assert(info.postRollMs == math.clamp(options.postRoll or 1000, 0, 30000))
    local function resource()
        local obj = {Parent = true, destroys = 0}
        function obj:Destroy() self.Parent = nil; self.destroys += 1 end
        return obj
    end
    local audio = resource()
    audio.TimePosition = 0
    audio.TimeLength = options.audioLength
    function audio:Play()
        if options.playError then error("fixture play failure") end
        self.Playing = true
    end
    function audio:Stop() self.Playing = false end
    local container, gui = resource(), resource()
    local ctx = {alive = true, introInfo = info,
        pilotInfo = {postRollMs = 19000, report = {}},
        pilotIntroGui = gui,
        pilotState = {clip = clip, introContainer = container, audio = audio, pages = {}}}
    activeCtx = if options.stale then {} else ctx
    local state = ctx.pilotState
    local postStarted
    local replacement = {alive = true, untouched = true}
    task.wait = function(seconds)
        assert(seconds > 0 and seconds <= 0.02000001)
        clock += seconds
        if state.postRollActive then
            postStarted = postStarted or (clock - seconds)
            assert(audio.destroys == 1 and container.destroys == 1 and gui.destroys == 1,
                "media is removed before the source post-video timer")
            assert(state.audio == nil and state.introContainer == nil and keyHandler == nil)
            if options.cancel == "alive" then ctx.alive = false end
            if options.cancel == "owner" then activeCtx = replacement end
            if options.cancel == "clear" then clearPilotIntro(ctx) end
        elseif audio.Playing and not options.frozen then
            audio.TimePosition += seconds
        end
        if options.skip and clock >= 0.04 and keyHandler then keyHandler({KeyCode = "X"}) end
        if options.audioEnded and clock >= 0.04 then state.ended = true end
        if options.cancelDuringVideo and clock >= 0.04 then activeCtx = replacement end
    end
    runPilotIntro(ctx)
    local report = info.report
    assert(not audio.Playing and audio.destroys == 1 and gui.destroys == 1 and container.destroys == 1)
    assert(state.audio == nil and state.introContainer == nil and keyHandler == nil and not state.postRollActive)
    assert(replacement.alive and replacement.untouched)
    return report, clock, postStarted
end

local report, elapsed, postStarted = fixture()
assert(report.introEnded and not report.introSkipped and not report.introCancelled)
assert(report.postRollMs == 1000 and report.postRollCompleted and not report.postRollCancelled)
assert(report.postRollElapsedMs == 1000 and not report.postRollActive)
assert(math.abs(elapsed - postStarted - 1) < 1e-9 and elapsed >= 1.1 and elapsed < 1.121)
for _, duration in ipairs({7500, 25920}) do
    report, elapsed, postStarted = fixture({durationMs = duration})
    assert(report.introEnded and report.postRollCompleted and report.postRollElapsedMs == 1000)
    assert(postStarted >= duration / 1000 and postStarted < duration / 1000 + 0.021)
    assert(math.abs(elapsed - postStarted - 1) < 1e-9)
end
report, elapsed = fixture({audioEnded = true})
assert(report.introEnded and report.postRollCompleted and elapsed >= 1.1 and elapsed < 1.141)
report, elapsed = fixture({audioEnded = true, audioLength = .057})
assert(report.introEnded and report.introMs == 100 and elapsed >= 1.083 and elapsed < 1.121)

report, elapsed = fixture({postRoll = 0})
assert(report.introEnded and not report.postRollCompleted and elapsed < 0.121)
report, elapsed = fixture({skip = true})
assert(report.introSkipped and not report.introEnded and not report.postRollCompleted and elapsed < 0.061)
report, elapsed = fixture({playError = true})
assert(report.introMediaFailed and not report.postRollCompleted and elapsed == 0)
report, elapsed = fixture({frozen = true})
assert(not report.introEnded and not report.postRollCompleted and elapsed > 5.1 and elapsed < 5.13)
report, elapsed = fixture({stale = true})
assert(report.introCancelled and elapsed == 0)
report, elapsed = fixture({cancelDuringVideo = true})
assert(report.introCancelled and not report.introEnded and not report.postRollCompleted and elapsed < 0.061)
for _, reason in ipairs({"alive", "owner", "clear"}) do
    report, elapsed = fixture({cancel = reason})
    assert(report.introEnded and report.postRollCancelled and not report.postRollCompleted)
    assert(report.postRollElapsedMs == 20 and elapsed < 0.141)
end
report, elapsed = fixture({postRoll = 999999})
assert(report.postRollMs == 30000 and report.postRollElapsedMs == 30000 and elapsed < 30.121)
local info = {valid = true, postRollMs = 1000, report = {}}
local missing = {alive = true, introInfo = info}
activeCtx = missing
clock = 0
runPilotIntro(missing)
assert(clock == 0 and not info.report.introActive and not info.report.postRollCompleted)
for _, invalid in ipairs({-10, math.huge, -math.huge, 0/0}) do
    local stage = resolveStageScene({scene = {cues = {{kind = "video", path = "intro.mp4",
        cutscene = "clip.json", time = 0, ["end"] = 100, preRoll = true, postRoll = invalid}}}})
    assert(resolvePreRollCutscene(stage, "fixture").postRollMs == 0)
end
''')

    def test_converted_placement_depth_muting_and_overlay_fallback(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        create = source[source.index("local loadPilotAsset:"):source.index("local function parkLobby")]
        self.run_luau('''
local gui = {}
local function getEventOverlay() return gui end
local Vector2 = {zero = {X = 0, Y = 0}, new = function(x, y) return {X = x, Y = y} end}
local UDim2 = {fromScale = function(x, y) return {X = x, Y = y} end,
    fromOffset = function(x, y) return {X = x, Y = y} end}
local Enum = {ScaleType = {Fit = "Fit", Stretch = "Stretch"}, NormalId={Front="Front"},
    SurfaceGuiSizingMode={FixedSize="FixedSize"}}
local Vector3 = {new = function(x,y,z) return {X=x,Y=y,Z=z} end}
local CFrame = {new = function(_,_,z) return z end, Angles=function() return 1 end}
local Instance = {new = function(class)
    local obj = {class = class, IsLoaded = true, ImageTransparency = 0, AnchorPoint = Vector2.zero}
    function obj:Destroy() self.destroyed = true; self.Parent = nil end
    return obj
end}
local game = {GetService = function() return {PreloadAsync = function() end} end}
local task = {wait = function() error("loaded fixture must not wait") end}
local function isSafeRel() return true end
local function joinPath(base, path) return base .. "/" .. path end
local function readWorkspaceText() return true, "clip" end
local clip = {pages = {"page1.png", "page2.png"}, audio = "audio.ogg", frameSize = {512, 288}}
local function decodeJson() return true, clip end
local function normalizePilotCutscene(value) return value end
''' + create + '''
loadPilotAsset = function(_, path) return "local://" .. path, path end
local cue = {kind = "video", path = "video.mp4", cutscene = "clip.json", composition = "background",
    opacity = 0.4, rect = {0.2, 0.3, 0.4, 0.5}, stretch = true}
local ctx = {alive = true, basePath = "fixture", rep = {stageScene = {}}, stageSceneInfo = {cues = {cue}}}
assert(createStageCues(ctx) == 0)
local rec = ctx.stageCueObjects[1]
assert(rec.obj.Position.X == 0.2 and rec.obj.Position.Y == 0.3)
assert(rec.obj.Size.X == 0.4 and rec.obj.Size.Y == 0.5)
for _, page in ipairs(rec.pages) do
    assert(page.Parent == rec.obj and page.ImageTransparency == 0.6 and not page.Visible)
    assert(page.ScaleType == "Stretch" and page.ImageRectSize.X == 512 and page.ImageRectSize.Y == 288)
end
assert(#ctx.rep.stageScene.compositionLimits == 1)
assert(string.find(ctx.rep.stageScene.compositionLimits[1], "depth behind 3D actors unavailable", 1, true))
cue.muted=true
local second=table.clone(cue)
local foreground=table.clone(cue)
foreground.composition=nil
ctx={alive=true, stageFolder={}, stageModel={GetPivot=function() return 1 end,GetScale=function() return 2 end},
    basePath="fixture",rep={stageScene={}},stageSceneInfo={cues={cue,foreground,second}}}
assert(createStageCues(ctx)==0 and #ctx.stageCueObjects==3)
local plane=ctx.filmPlane
assert(plane.Parent==ctx.stageFolder and plane.Anchored and not plane.CanCollide and not plane.CanQuery and not plane.CanTouch)
assert(plane.CFrame==-18 and plane.Size.X==96 and plane.Size.Y==54)
assert(not ctx.filmSurface.AlwaysOnTop and ctx.filmSurface.Parent==plane)
assert(ctx.stageCueObjects[1].obj.Parent==ctx.filmSurface and ctx.stageCueObjects[3].obj.Parent==ctx.filmSurface)
assert(ctx.stageCueObjects[2].obj.Parent==ctx.cueContainer)
for _,rec in ctx.stageCueObjects do assert(not rec.audio) end
''')

    def test_normalization_keeps_independent_origin_and_visibility(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local function resolveStageScene"):source.index("local function pilotSongMatch")]
        self.run_luau('''
local function isSafeRel(path) return type(path) == "string" and not string.find(path, "..", 1, true) end
''' + helpers + '''
local info = resolveStageScene({scene = {cues = {
    {kind = "video", path = "fire.mp4", time = 10000, ["end"] = 80000, playbackOrigin = 100,
        loop = true, opacity = 0.5, fadeIn = 10000, rect = {0.2, 0.3, 0.4, 0.5}},
    {kind = "video", path = "intro.mp4", time = 0, ["end"] = 1000, preRoll = true,
        postRoll = 1000, composition = "background", muted = true, rate = 0.9},
}}})
local intro, fire = info.cues[1], info.cues[2]
assert(intro.postRoll == 1000 and intro.muted and intro.rate == 0.9)
assert(intro.composition == "background" and intro.playbackOrigin == 0)
assert(fire.t0 == 10000 and fire.playbackOrigin == 100 and fire.t1 == 80000)
assert(fire.opacity == 0.5 and fire.fadeIn == 10000 and fire.loop)
assert(fire.rect[1] == 0.2 and fire.rect[4] == 0.5)
''')

    def test_converted_frames_alpha_audio_clocks_seek_pause_replay_and_stop(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sync = source[source.index("local function syncStageCues"):source.index("local loadPilotAsset:")]
        hide = source[source.index("local function hideStageCues"):source.index("local function buildStageModel")]
        self.run_luau('''
local settings = {ReducedMotionEnabled=false}
local game = {GetService=function() return settings end}
local Vector2 = {new = function(x, y) return {X = x, Y = y} end}
local function sound()
    local s = {IsLoaded = true, TimePosition = 0, Playing = false}
    function s:Play() self.Playing = true end
    function s:Pause() self.Playing = false end
    function s:Stop() self.Playing = false; self.TimePosition = 0 end
    return s
end
local rec = {mode = "cutscene", obj = {IsA = function() return false end}, frame = -1,
    pages = {{}, {}, {}, {}}, audio = sound(),
    clip = {fps = 10, durationMs = 2000, frameCount = 20, cols = 2, rows = 3, frameSize = {512, 288}},
    cue = {kind = "video", path = "fire.mp4", t0 = 10000, t1 = 50000, playbackOrigin = 100,
        rate = 1, loop = true, opacity = 0.5, fadeIn = 10000, fadeOut = 5000}}
local ctx = {phase = "playing", rate = 1, refs = {globals = {songPlayer = {}}},
    stageSceneInfo = {}, stageCueObjects = {rec}}
''' + sync + hide + '''
syncStageCues(ctx, 9999)
assert(not rec.obj.Visible and not rec.audio.Playing)
syncStageCues(ctx, 10000)
assert(rec.obj.Visible and rec.frame == 19 and rec.pages[4].ImageTransparency == 1)
for _, rate in ipairs({0.5, 1, 2}) do
    ctx.rate = rate
    syncStageCues(ctx, 15000)
    assert(rec.frame == 9 and math.abs(rec.audio.TimePosition - 0.9) < 1e-9)
    assert(rec.audio.PlaybackSpeed == rate and rec.pages[2].ImageTransparency == 0.75)
end
syncStageCues(ctx, 26000)
assert(rec.frame == 19 and rec.pages[4].ImageTransparency == 0.5)
rec.cue.composition="background"
settings.ReducedMotionEnabled=true
syncStageCues(ctx, 26001)
assert(not rec.obj.Visible and not rec.audio.Playing)
settings.ReducedMotionEnabled=false
syncStageCues(ctx, 26010)
assert(rec.obj.Visible and rec.audio.Playing and rec.frame==19)
syncStageCues(ctx, 47500)
assert(rec.pages[3].ImageTransparency == 0.75)
ctx.refs.globals.songPlayer.paused = true
syncStageCues(ctx, 47500)
assert(not rec.audio.Playing)
ctx.refs.globals.songPlayer.paused = false
syncStageCues(ctx, 15000)
assert(rec.audio.Playing and rec.frame == 9 and rec.pages[2].Visible and not rec.pages[4].Visible)
rec.cue.muted = true
syncStageCues(ctx, 15000)
assert(rec.audio.Volume == 0)
syncStageCues(ctx, 50000)
assert(not rec.obj.Visible and not rec.audio.Playing and rec.audio.TimePosition == 0)
syncStageCues(ctx, 15000)
assert(rec.audio.Playing and rec.frame == 9)
hideStageCues(ctx)
syncStageCues(ctx, 16000)
assert(not rec.obj.Visible and not rec.audio.Playing and rec.audio.TimePosition == 0)

ctx.cuesHidden = false
rec.cue = {kind = "video", t0 = 0, t1 = 9213, rate = 0.9}
rec.clip = {fps = 15, durationMs = 8291.534, frameCount = 125, cols = 10, rows = 10, frameSize = {512, 288}}
rec.pages = {{}, {}}
rec.frame = -1
for _, rate in ipairs({0.5, 1, 2}) do
    ctx.rate = rate
    syncStageCues(ctx, 4000)
    assert(rec.frame == 54 and math.abs(rec.audio.TimePosition - 3.6) < 1e-9)
    syncStageCues(ctx, 8500)
    assert(rec.frame == 114 and math.abs(rec.audio.TimePosition - 7.65) < 1e-9)
    assert(rec.audio.PlaybackSpeed == rate * 0.9)
end
syncStageCues(ctx, 9213)
assert(not rec.obj.Visible and not rec.audio.Playing)

rec.cue = {kind = "video", t0 = 111620.112, t1 = 134270.096, rate = 1}
rec.clip = {fps = 15, durationMs = 22649.984, frameCount = 340, cols = 20, rows = 20, frameSize = {512, 288}}
rec.pages, rec.frame = {{}}, -1
for _, time in ipairs({131396.647, 131396.648, 131396.649, 134200}) do
    syncStageCues(ctx, time)
    assert(rec.obj.Visible and rec.audio.Playing and rec.frame == math.floor((time - 111620.112) * 15 / 1000))
end
syncStageCues(ctx, 134270.096)
assert(not rec.obj.Visible and not rec.audio.Playing)

rec.cue = {kind = "video", t0 = 1000, t1 = 9000, rate = 1, opacity = 0.4, fadeIn = 5000, muted = true}
rec.clip = {fps = 10, durationMs = 8000, frameCount = 80, cols = 10, rows = 10, frameSize = {512, 288}}
rec.pages, rec.frame = {{}}, -1
for _, sample in ipairs({{1000, 0}, {3500, 0.2}, {6000, 0.4}}) do
    syncStageCues(ctx, sample[1])
    assert(math.abs(rec.pages[1].ImageTransparency - (1 - sample[2])) < 1e-9)
    assert(rec.audio.Volume == 0)
end
''')
