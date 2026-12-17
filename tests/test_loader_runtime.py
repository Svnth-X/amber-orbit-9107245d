import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


@unittest.skipUnless(LUAU, "Luau CLI is required")
class LoaderRuntimeTests(unittest.TestCase):
    def run_luau(self, source):
        with tempfile.TemporaryDirectory(prefix="pfn-loader-test-") as directory:
            script = Path(directory) / "test.luau"
            script.write_text(source, encoding="utf-8")
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_countdown_song_override_pack_default_and_native_fallback(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local NATIVE_COUNTDOWN"):source.index("local function buildRegistryEntry")]
        self.run_luau(helpers + '''
local custom = {sounds = {}, source = "fixture"}
assert(resolveCountdownChoice({}, {}) == "native")
local kind, selected = resolveCountdownChoice({}, {countdown = custom})
assert(kind == "custom" and selected == custom)
local override = {steps = {}, sounds = {}}
kind, selected = resolveCountdownChoice({countdown = override}, {countdown = custom})
assert(kind == "custom" and selected == override)
assert(resolveCountdownChoice({countdown = {skip = true}}, {countdown = custom}) == "skip")
local skip, name = countdownRegistryFields("native")
assert(skip == false and name == "Friday Night Funkin'")
skip, name = countdownRegistryFields("custom")
assert(skip == false and name == "PFNCountdown")
skip, name = countdownRegistryFields("skip")
assert(skip == true and name == nil)
''')

    def test_native_countdown_recovers_missing_assets_before_guard_and_reuses_cache(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helper = source[source.index("local function prepareNativeCountdown"):source.index("local function installCountdownAssets")]
        self.run_luau('''
local NATIVE_COUNTDOWN = "Friday Night Funkin'"
local guard = {active = false}
local time = 0
local os = {clock = function() return time end}
local native
local requests = 0
local deliver = true
local cancelled = false
local request = {}
function request:IsA(class) return class == "RemoteEvent" end
function request:FireServer(category, name, options)
    assert(not guard.active, "default assets must be fetched before playback blocks remotes")
    assert(category == "Countdowns" and name == NATIVE_COUNTDOWN and options.persistentInstance)
    requests += 1
end
local function node(children)
    return {FindFirstChild = function(_, name) return children[name] end}
end
local countdowns = {FindFirstChild = function(_, name)
    if name == NATIVE_COUNTDOWN then return native end
end}
local gui = node({__AssetContainer = node({Countdowns = countdowns})})
local storage = node({Events = node({Engine = node({RequestEvent = request})})})
local players = {LocalPlayer = node({PlayerGui = gui})}
local game = {GetService = function(_, name)
    return ({Players = players, ReplicatedStorage = storage})[name]
end}
local ctx = {alive = true}
local task = {wait = function(dt)
    time += dt
    if deliver then native = {} end
    if cancelled then ctx.alive = false end
end}
local function atGameIdentity(fn) return pcall(fn) end
''' + helper + '''
assert(prepareNativeCountdown(ctx))
assert(requests == 1 and native ~= nil, "an abandoned native request can be retried")
guard.active = true
assert(prepareNativeCountdown(ctx))
assert(requests == 1, "cached assets must not trigger another network request")
native = nil
local ready, err = prepareNativeCountdown(ctx)
assert(not ready and requests == 1 and string.find(err, "before the network guard"))
guard.active = false
deliver = false
ready, err = prepareNativeCountdown(ctx)
assert(not ready and time >= 5 and time < 5.1 and string.find(err, "within 5 seconds"))
cancelled = true
ready, err = prepareNativeCountdown(ctx)
assert(not ready and string.find(err, "cancelled"))
''')

    def test_video_waits_for_song_zero_and_audio_stops_at_cue_end(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sync = source[source.index("local function syncStageCues"):source.index("local loadPilotAsset:")]
        self.run_luau('''
local Vector2 = {new = function(x, y) return {X = x, Y = y} end}
local sound = {IsLoaded = true, TimePosition = 0, Playing = false, plays = 0, PlaybackSpeed = 1}
function sound:Play() self.Playing = true self.pauses = 0 self.plays += 1 end
function sound:Pause() self.Playing = false self.pauses = (self.pauses or 0) + 1 end
function sound:Stop() self.Playing = false self.TimePosition = 0 end
local rec = {mode = "cutscene", obj = {}, frame = -1, pages = {{}, {}}, audio = sound,
    cue = {kind = "video", t0 = 0, t1 = 800, rate = 1},
    clip = {fps = 15, durationMs = 800, frameCount = 12, cols = 2, rows = 3, frameSize = {512, 288}}}
local ctx = {phase = "playing", rate = 1.5, refs = {globals = {songPlayer = {paused = false}}}, stageClock0 = os.clock() - 10,
    stageSceneInfo = {prerollMax = 0}, stageCueObjects = {rec}}
''' + sync + '''
syncStageCues(ctx, -1000)
assert(not rec.obj.Visible and sound.plays == 0, "countdown must not start song video/audio")
syncStageCues(ctx, 0)
assert(rec.obj.Visible and sound.Playing and rec.frame == 0 and sound.PlaybackSpeed == 1.5)
rec.cue.muted = true
syncStageCues(ctx, 0)
assert(sound.Volume == 0, "source-declared video muting survives the converted audio path")
syncStageCues(ctx, 500)
assert(rec.page == 2 and sound.TimePosition == 0.5)
ctx.refs.globals.songPlayer.paused = true
syncStageCues(ctx, 500)
assert(not sound.Playing and sound.pauses == 1 and sound.TimePosition == 0.5, "video audio pauses at the song clock")
ctx.refs.globals.songPlayer.paused = false
syncStageCues(ctx, 700)
assert(sound.Playing and sound.TimePosition == 0.7, "video audio resumes at its synchronized position")
syncStageCues(ctx, 800)
assert(not rec.obj.Visible and not sound.Playing and sound.TimePosition == 0)
ctx.skipPreRollCues = true
ctx.stageSceneInfo.prerollMax = 800
rec.cue.preRoll = true
syncStageCues(ctx, -400)
assert(not rec.obj.Visible and not sound.Playing, "handled pre-roll must not replay")
''')

    def test_imported_event_parameters_match_psych_scalars_and_codename_arrays(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helper = source[source.index("local function triggerImportedEvent"):source.index("local STAGE_GLOW_COLORS")]
        self.run_luau('''
local identity = 8
local function atGameIdentity(fn)
    local previous = identity
    identity = 2
    local ok, result = pcall(fn)
    identity = previous
    return ok, result
end
''' + helper + '''
local calls = {}
local function trigger(...)
    assert(identity == 2)
    table.insert(calls, table.pack(...))
end
local ctx = {refs = {globals = {triggerEvent = trigger}}}
assert(triggerImportedEvent(ctx, "Set Camera Zoom", {1.4, 6}))
assert(calls[1].n == 3 and calls[1][2] == 1.4 and calls[1][3] == 6)
assert(triggerImportedEvent(ctx, "Add Camera Zoom", {"", ""}))
assert(calls[2][2] == "" and calls[2][3] == "")
local params = {true, 2, "camGame", 4}
assert(triggerImportedEvent(ctx, "Codename Camera Zoom", params))
assert(calls[3].n == 2 and calls[3][2] == params)
ctx.refs.globals = {EventManager = {callEvent = trigger}}
assert(triggerImportedEvent(ctx, "Blammed Lights", {1}))
assert(calls[4][2] == 1 and calls[4][3] == nil)
ctx.refs.globals = {}
assert(not triggerImportedEvent(ctx, "Add Camera Zoom", {}))
ctx.refs.globals.triggerEvent = function() error("event failure") end
assert(not triggerImportedEvent(ctx, "Set Camera Zoom", {2, 0}))
assert(identity == 8)
''')

    def test_sprite_hits_use_direction_and_successful_custard_hits(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        sprites = source[source.index("local function playSpriteAnimation"):source.index("local function createSpriteStage")]
        gameplay_values = source[source.index("local function gameplayValue"):source.index("local function showCustardFeedback")]
        gameplay_callbacks = source[source.index("local function syncGameplay"):source.index("local function presentCustomStage")]
        self.run_luau('''
local function nowMs(ctx) return ctx.clock end
local deferred = {}
local task = {defer = function(fn) table.insert(deferred, fn) end}
local callbackPack = {_calls = {}, _registeredFuncs = {}}
function callbackPack:add(callbacks) self.callbacks = callbacks end
function callbackPack:remove(callbacks) self.removed = callbacks == self.callbacks end
local function upvalueValues() return {callbackPack} end
local inputHandler
local game = {GetService = function(_, name)
    assert(name == "UserInputService")
    return {InputBegan = {Connect = function(_, callback)
        inputHandler = callback
        return {Disconnect = function(self) self.disconnected = true end}
    end}}
end}
local Enum = {KeyCode = {Space = "Space"}}
local adapters = {convertNoteAnimToBase = function(dir)
    return ({rLeft = "Left", rDown = "Down", rUp = "Up", rRight = "Right"})[dir] or dir
end}
local health = {currentHealth = 1, maxHealth = 2, gainMult = 1, allowHealthDrain = true}
local globals = {
    goodHit = function() end, Adapters = adapters,
    getHealthStats = function() return health end,
    setHealth = function(value) health.currentHealth = value end,
}
local ctx = {
    refs = {globals = globals, modules = {Adapters = adapters, Conductor = {BPM = 120}}},
    gameplay = {custard = {goal = 10, heal = 0.23, ending = 197052}, spaceHeal = 0.1,
        drain = {{0, 0.2, 0.05}}, gainLimit = {{0, 0.2}}},
    phase = "playing", alive = true, soloSide = "R", clock = 48000,
    spriteActors = {{side = "R", name = "idle", started = 0, holdUntil = 0,
        entry = {singDuration = 2, animations = {singLEFT = {}}}}},
    healthResets = {}, custardNotes = {["48000:0"] = true}, custardTaken = {}, pendingGains = {}, collected = 0,
    rep = {gameplay = {collected = 0}},
}
''' + sprites + gameplay_values + '''
local function showCustardFeedback(ctx) ctx.feedback = (ctx.feedback or 0) + 1 end
''' + gameplay_callbacks + '''
assert(attachGameplayCallbacks(ctx))
assert(health.allowHealthDrain == false, "imported drain replaces native drain")
local callbacks = callbackPack.callbacks
assert(callbacks ~= nil)
local firstNote = {playAnim = true, shouldBeHitted = true, charSide = "R", dir = "rLeft",
    noteData = 3, strumTime = 48000, rawData = {48000, 4, 0, "CustardNote"}, hitHealth = 0.023}
callbacks.onPlayerNoteHit(firstNote)
assert(ctx.spriteActors[1].name == "singLEFT", "direction comes from the note direction, not numeric lane")
assert(ctx.spriteActors[1].holdUntil == 48250, "sing_duration follows the source step duration")
assert(ctx.collected == 1 and health.currentHealth == 1.23 and ctx.feedback == 1)
assert(firstNote.hitHealth == 0 and health.gainMult == 1, "gainLimit only suppresses this note's heal")
callbacks.onPlayerNoteHitPost(firstNote)
assert(firstNote.hitHealth == 0.023 and health.gainMult == 1)
local earlyReturn = {hitHealth = 0.04, shouldBeHitted = true}
callbacks.onPlayerNoteHit(earlyReturn)
assert(earlyReturn.hitHealth == 0)
for _, fn in ipairs(deferred) do fn() end
table.clear(deferred)
assert(earlyReturn.hitHealth == 0.04 and next(ctx.pendingGains) == nil and health.gainMult == 1,
    "an engine early return must not suppress later health gain")
callbacks.onPlayerNoteHit({playAnim = true, shouldBeHitted = true, charSide = "R", dir = "Up",
    noteData = 2, strumTime = 48000, rawData = {48000, 4, 0, "Normal"}})
assert(ctx.collected == 1, "a stacked normal note cannot collect a custard")
callbacks.onPlayerNoteHit({playAnim = true, shouldBeHitted = false, charSide = "R", dir = "Right",
    noteData = 3, strumTime = 48000, rawData = {48000, 4, 0, "CustardNote"}})
assert(ctx.spriteActors[1].name == "singLEFT" and ctx.collected == 1, "missed notes neither animate nor collect")
ctx.clock = 100000
callbacks.onOpponentNoteHit({playAnim = true, charSide = "L", dir = "Down"})
assert(math.abs(health.currentHealth - 1.03) < 1e-9, "opponent drain respects its health floor")
inputHandler({KeyCode = "Space"}, false)
assert(math.abs(health.currentHealth - 1.13) < 1e-9 and ctx.rep.gameplay.spaceHeals == 1)
inputHandler({KeyCode = "Space"}, true)
inputHandler({KeyCode = "A"}, false)
assert(math.abs(health.currentHealth - 1.13) < 1e-9, "processed or unrelated keys do not heal")
callbacks.onPlayerNoteHit(earlyReturn)
assert(earlyReturn.hitHealth == 0)
restoreGameplayHealth(ctx)
assert(earlyReturn.hitHealth == 0.04 and health.allowHealthDrain == true and ctx.nativeDrainOverride == nil)
for _, fn in ipairs(deferred) do fn() end
assert(earlyReturn.hitHealth == 0.04 and next(ctx.pendingGains) == nil)
restoreGameplayHealth(ctx)
assert(health.allowHealthDrain == true, "health cleanup can safely run again")
callbackPack:remove(callbacks)
ctx.gameplayInputConnection:Disconnect()
assert(callbackPack.removed and ctx.gameplayInputConnection.disconnected)
''')

    def test_stage_glow_replay_off_cancellation_and_handler_restoration(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helpers = source[source.index("local STAGE_GLOW_COLORS"):source.index("local function getEventOverlay")]
        self.run_luau('''
local activeCtx
local delayed = {}
local effects = {}
local lighting = {}
local Enum = {HighlightDepthMode = {Occluded = "Occluded", AlwaysOnTop = "AlwaysOnTop"}}
local priorEffect = {Name = "ExistingLighting", Parent = lighting, Enabled = true}
local Color3 = {}
function Color3.new(r, g, b) return {R = r, G = g, B = b} end
function Color3.fromRGB(r, g, b) return Color3.new(r / 255, g / 255, b / 255) end
local Instance = {}
function Instance.new(class)
    assert(class == "ColorCorrectionEffect" or class == "Highlight")
    local effect = {TintColor = Color3.new(1, 1, 1)}
    function effect:Destroy() self.Parent = nil; self.destroyed = true end
    table.insert(effects, effect)
    return effect
end
local TweenInfo = {new = function(duration) return duration end}
local tweens = {}
local tweenService = {}
function tweenService:Create(effect, duration, goal)
    local tween = {duration = duration, goal = goal, effect = effect}
    function tween:Cancel() self.cancelled = true end
    function tween:Play() self.played = true end
    table.insert(tweens, tween)
    return tween
end
local task = {delay = function(duration, fn) table.insert(delayed, fn) end}
local game = {GetService = function(_, service)
    return if service == "Lighting" then lighting else tweenService
end}
''' + helpers + '''
local nativeCalls = 0
local native = function() nativeCalls += 1 end
local unrelated = function() return "other handler" end
local cases = {["Blammed Lights"] = native, ["Afternight Flash"] = unrelated}
local oldHighlight = {Parent = {}, Enabled = false, IsA = function(_, class) return class == "Highlight" end}
local char = {GetDescendants = function() return {oldHighlight} end}
local function run()
    local ctx = {alive = true, rate = 2, rep = {}, stageModel = {}, stageFolder = {},
        refs = {globals = {EventManager = {eventCases = cases}, getCharacters = function() return {{ {char = char} }} end}}}
    activeCtx = ctx
    assert(installStageGlow(ctx))
    assert(cases["Afternight Flash"] == unrelated)
    cases["Blammed Lights"]("0")
    assert(ctx.stageGlowEffect == nil and not ctx.rep.stageGlow.active)
    cases["Blammed Lights"]("1")
    local effect = ctx.stageGlowEffect
    assert(effect.Parent == lighting and effect.Enabled and ctx.rep.stageGlow.active)
    assert(tweens[#tweens].duration == 0.5)
    assert(tweens[#tweens - 1].goal.TintColor.B == 253 / 255)
    assert(ctx.stageGlowBackground.Adornee == ctx.stageModel and ctx.rep.stageGlow.highlights == 2)
    assert(tweens[#tweens].goal.FillTransparency == 0)
    local highlights = ctx.stageGlowHighlights
    cases["Blammed Lights"]("3")
    assert(effect.TintColor.R == 247 / 255 and effect.TintColor.G == 148 / 255)
    cases["Blammed Lights"]("0")
    local off = tweens[#tweens - 1]
    cases["Blammed Lights"]("2")
    delayed[#delayed]()
    assert(off.cancelled and not effect.destroyed and ctx.stageGlowEffect == effect,
        "an earlier off cue cannot remove a newly enabled glow")
    assert(priorEffect.Parent == lighting and priorEffect.Enabled)
    ctx.alive = false
    restoreStageGlow(ctx)
    restoreStageGlow(ctx)
    assert(effect.destroyed and cases["Blammed Lights"] == native)
    for _, highlight in ipairs(highlights) do assert(highlight.destroyed) end
    assert(not oldHighlight.Enabled, "cleanup preserves an originally disabled highlight")
    assert(ctx.stageGlowEffect == nil and not ctx.rep.stageGlow.active)
    for _, fn in ipairs(delayed) do fn() end
    return effect
end
local first = run()
local second = run()
assert(first ~= second and nativeCalls == 0, "replays must not reuse the native handler's retained state")
local ctx = {alive = true, rate = 1, rep = {}, refs = {globals = {EventManager = {eventCases = cases}}}}
activeCtx = ctx
assert(installStageGlow(ctx))
cases["Blammed Lights"]("1")
cases["Blammed Lights"]("0")
delayed[#delayed]()
assert(ctx.stageGlowEffect == nil and not ctx.rep.stageGlow.active, "off cue finishes without needing Stop")
cases["Blammed Lights"]("1")
local replacement = function() end
cases["Blammed Lights"] = replacement
restoreStageGlow(ctx)
assert(cases["Blammed Lights"] == replacement, "cleanup must preserve a later replacement")
assert(priorEffect.Parent == lighting and priorEffect.Enabled)
''')

    def test_stage_glow_teardown_removes_the_owned_stage_folder(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        glow = source[source.index("local STAGE_GLOW_COLORS"):source.index("local function getEventOverlay")]
        stage = source[source.index("local function restoreCustomStage"):source.index("local function showCreditOverlay")]
        start = min(source.index('\tstep("stage-glow",'), source.index('\tstep("custom-stage",'))
        teardown = source[start:source.index('\tstep("abruptGameEnd",', start)]
        self.run_luau('''
local Color3 = {fromRGB = function() return {} end}
local function restoreStageLighting() end
local function hideStageCues() end
local function clearSpriteStage() end
local function restoreStageBackground() end
local function restoreLobbyPark() end
''' + glow + stage + '''
local folder = {children = {}}
function folder:GetChildren() return self.children end
function folder:Destroy() self.destroyed = true end
local function child()
    local object = {Parent = folder}
    table.insert(folder.children, object)
    function object:Destroy()
        for index, value in ipairs(folder.children) do
            if value == self then table.remove(folder.children, index); break end
        end
        self.Parent = nil
    end
    return object
end
local ctx = {stageFolder = folder, stageFolderCreated = true, stageModel = child(),
    stageGlowHighlights = {child()}, rep = {stageGlow = {active = true}}}
local function step(_, action) action() end
''' + teardown + '''
assert(folder.destroyed and #folder:GetChildren() == 0,
    "glow objects must be removed before the owned stage folder is checked for deletion")
assert(ctx.stageFolder == nil and not ctx.rep.stageGlow.active)
''')

    def test_song_clock_advances_when_conductor_stalls_and_respects_pause_and_seek(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helper = source[source.index("local function nowMs"):source.index("local function triggerImportedEvent")]
        self.run_luau(helper + '''
local conductor = {SongPosition = -1500, Offset = 0.125}
local player = {timePosition = 0, paused = true}
local ctx = {refs = {modules = {Conductor = conductor}, globals = {songPlayer = player}}}
assert(nowMs(ctx) == -1500)
conductor.SongPosition = -500
assert(nowMs(ctx) == -500)
player.paused = false
assert(nowMs(ctx) == 125)
player.timePosition = 10
conductor.SongPosition = 4000
assert(nowMs(ctx) == 10125)
player.timePosition = 11
assert(nowMs(ctx) == 11125)
player.paused = true
assert(nowMs(ctx) == 11125)
player.timePosition = 2
assert(nowMs(ctx) == 2125)
player.timePosition = 0
assert(nowMs(ctx) == 125)
conductor.Offset = 0 / 0
assert(nowMs(ctx) == 0)
player.timePosition = math.huge
assert(nowMs(ctx) == 4000)
conductor.SongPosition = 0 / 0
ctx.refs.globals.getTimeElapsed = function() return 3 end
assert(nowMs(ctx) == 3000)
ctx.refs.globals.getTimeElapsed = function() error("unavailable") end
assert(nowMs(ctx) == -1)
''')


if __name__ == "__main__":
    unittest.main()
