import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


@unittest.skipUnless(LUAU, "Luau CLI is required")
class LoaderLifecycleTests(unittest.TestCase):
    def run_luau(self, source):
        with tempfile.TemporaryDirectory(prefix="pfn-lifecycle-") as directory:
            script = Path(directory) / "test.luau"
            script.write_text(source, encoding="utf-8")
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def loader(self):
        return (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")

    def test_failed_cleanup_keeps_guard_until_retry_and_restores_only_owned_audio(self):
        source = self.loader()
        cleanup = source[source.index("local function doTeardown"):source.index("function M.stop()")]
        mutation = source[source.index('\t\tctx.prevAudio = rawget(entry, "Audio")'):
                          source.index('\n\tend\n', source.index('\t\tctx.prevAudio = rawget(entry, "Audio")'))]
        self.run_luau('''
local M = {_installedMods = {}}
local guard = {installed = true, active = true, blocked = 0, samples = {}}
local restores = 0
local function restoreGuard()
    restores += 1
    guard.installed, guard.active = false, false
    return true
end
local function restoreGameplayHealth() end
local alphaCleanupFails=false
local alphaCleanups=0
local function restoreSourcePlayerAlpha()
    alphaCleanups+=1
    if alphaCleanupFails then error("alpha removal failed")end
end
local function restoreSoloBoard() end
local function restoreCharacterEffects() end
local StageCallbacks = {clear = function() end}
local function restoreStageGlow() end
local function restoreCameraZoomCompletion() end
local function restoreCustomStage() end
local function restoreTempSettings() return true end
local function atGameIdentity(fn) return pcall(fn) end
local clock = 0
local os = {clock = function() return clock end}
local task = {wait = function(dt) clock += dt end}
''' + cleanup + '''
local function context()
    return {cleanupDone = {}, teardownReport = {}, refs = {env = {}, networkFunctions = {}},
        counts = {}, rep = {}, alive = true}
end
local preview = {}
local entry = {Audio = preview}
local ctx = context()
ctx.modRecord = {entry = {Songs = {fixture = entry}}}
ctx.registryKey = "fixture"
assert(doTeardown(ctx).ok and entry.Audio == preview,
    "aborting before audio substitution must preserve the installed preview")
local function apply(ctx, entry, audioInfo)
''' + mutation + '''
end
for _, hadPreview in ipairs({false, true}) do
    ctx = context()
    entry = {Audio = if hadPreview then preview else nil}
    local playback = {}
    apply(ctx, entry, playback)
    assert(entry.Audio == playback)
    assert(doTeardown(ctx).ok)
    assert(entry.Audio == (if hadPreview then preview else nil))
    assert(not ctx.audioOverridden and ctx.audioOverrideEntry == nil)
    assert(doTeardown(ctx).ok, "repeated cleanup must be harmless")
end
ctx = context()
entry = {Audio = preview}
apply(ctx, entry, {})
local later = {}
entry.Audio = later
assert(doTeardown(ctx).ok and entry.Audio == later, "preserve a later audio owner")
ctx = context()
ctx.loadAttempted = true
ctx.refs.state = {inSong = true, loadedSong = true}
local failing = true
ctx.refs.env.abruptGameEnd = function()
    if failing then error("native abort failed") end
    ctx.refs.state.inSong, ctx.refs.state.loadedSong = false, false
end
guard.installed, guard.active = true, true
local before = restores
local report = doTeardown(ctx)
assert(not report.ok and guard.installed and guard.active and restores == before,
    "native abort failure must retain protection")
assert(not ctx.cleanupDone["namecall-guard"])
failing = false
assert(doTeardown(ctx).ok and not guard.installed and not guard.active and restores == before + 1,
    "a successful retry releases the guard once")
ctx=context()
guard.installed,guard.active=true,true
alphaCleanupFails=true
before=restores
local alphaBefore=alphaCleanups
assert(not doTeardown(ctx).ok and guard.active and restores==before)
assert(not ctx.cleanupDone["source-player-alpha"] and alphaCleanups==alphaBefore+1)
alphaCleanupFails=false
assert(doTeardown(ctx).ok and not guard.active and restores==before+1)
assert(ctx.cleanupDone["source-player-alpha"] and alphaCleanups==alphaBefore+2)
''')

    def test_overlapping_stops_have_one_owner_and_failed_cleanup_can_retry(self):
        source = self.loader()
        stop = source[source.index("function M.stop()"):source.index("local function watcherLoop")]
        self.run_luau('''
local M = {playing = true}
local A = {phase = "playing", rep = {}, counts = {}}
local activeCtx = A
local suppressSelectorReopen = false
local reopens, cleanups = 0, 0
local reopenSoloSelector = function(ctx) assert(ctx == A); reopens += 1; return true end
local game = {GetService = function() return {} end}
local mode = "yield"
local B = {phase = "playing"}
local function doTeardown(ctx)
    cleanups += 1
    if mode == "yield" then coroutine.yield("cleanup barrier")
    elseif mode == "failure" then return {ok = false}
    elseif mode == "exception" then error("cleanup exception")
    elseif mode == "new-owner" then activeCtx = B end
    return {ok = true}
end
''' + stop + '''
local firstResult
local first = coroutine.create(function() firstResult = M.stop() end)
local ok, barrier = coroutine.resume(first)
assert(ok and barrier == "cleanup barrier" and A.stopInProgress)
local second = M.stop()
assert(not second.ok and second.stage == "busy" and cleanups == 1)
assert(coroutine.resume(first))
assert(firstResult.ok and activeCtx == nil and not M.playing and reopens == 1)
activeCtx, M.playing = B, true
assert(coroutine.status(first) == "dead" and activeCtx == B and M.playing)
activeCtx = A
mode = "failure"
assert(not M.stop().ok and not A.stopInProgress and activeCtx == A)
mode = "exception"
assert(not M.stop().ok and not A.stopInProgress and activeCtx == A)
mode = "new-owner"
assert(M.stop().ok and activeCtx == B and reopens == 1,
    "an old continuation must not clear or reopen over a later owner")
activeCtx, mode = A, "success"
assert(M.stop().ok and activeCtx == nil and reopens == 2)
''')

    def test_startup_abort_owns_cleanup_and_allows_retry_after_an_exception(self):
        source = self.loader()
        abort = source[source.index("\tlocal function abort(stage:"):
                       source.index("\n\t-- Cache the game's default assets")]
        stop = source[source.index("function M.stop()"):source.index("local function watcherLoop")]
        self.run_luau('''
local M={playing=true}
local ctx={phase="preparing",rep={}}
local rep=ctx.rep
local activeCtx=ctx
local suppressSelectorReopen=false
local cleanups,reopens=0,0
local fail=true
local function doTeardown()
    cleanups+=1
    if fail then
        coroutine.yield("abort barrier")
        error("abort cleanup failed")
    end
    return {ok=true}
end
local function reopenSoloSelector() reopens+=1; return true end
local game={GetService=function()return {}end}
''' + abort + stop + '''
local result
local startup=coroutine.create(function() result=abort("fixture","startup failure") end)
local ok,barrier=coroutine.resume(startup)
assert(ok and barrier=="abort barrier" and ctx.stopInProgress)
assert(M.stop().stage=="busy" and cleanups==1)
assert(coroutine.resume(startup))
assert(result.stage=="cleanup-incomplete" and activeCtx==ctx and not ctx.stopInProgress)
fail=false
assert(M.stop().ok and activeCtx==nil and cleanups==2 and reopens==1)
''')

    def test_failed_category_install_preserves_existing_pack_interception_and_can_retry(self):
        source = self.loader()
        fire_patch = source[source.index("local function installFirePatch"):
                            source.index("local function preflightImpl")]
        install = source[source.index("function M.install(opts: any)"):
                         source.index("function M.uninstall(opts: any)")]
        self.run_luau('''
local function scenario(existing, failure)
    local M = {_installedMods = {}, _basePath = "packs", _modName = "initial"}
    local activeCtx = nil
    local firePatch = {installed = false, blockedDuringRun = 0, samples = {}, swallowedPick = 0, localPlay = 0}
    local sent, plays = 0, 0
    local original = function() sent += 1 end
    local task = {spawn = function(fn) fn() end}
    local function startLocalPlay(mod, song, diff, rate)
        assert(mod == "A" and song == "song" and diff == "Normal" and rate == 1)
        plays += 1
    end
    local mode = "success"
    local refs = {networkFunctions = {fireServer = original}, songIds = {}, selector = {}}
    refs.selector.addCategory = function(_, category)
        if mode == "throw" then error("category registration failed") end
        if mode == "nil" then return nil end
        return category
    end
    local DEFAULT_BASE_PATH, DEFAULT_MOD_NAME = "packs", "initial"
    local function siblingStageMapsPath() return "StageMaps" end
    local function isSafeRel() return true end
    local function preflightImpl() M._refs = refs; return true, {gates = {}, pools = {}} end
    local function loadManifest()
        return {songs = {{id = "song", title = "Song", difficulties = {{id = "normal"}}}}}
    end
    local function buildRegistryEntry() return {Songs = {["song-Normal"] = {}}} end
    local function songIdOf(song) return song.id end
    local function canonicalDiffName() return "Normal" end
    local function ensureDifficultyType() return true end
    local function buildAudioInfo() return {} end
    local ColorSequence = {new = function() return {} end}
    local Color3 = {fromRGB = function() return {} end}
    local function loadCategoryIcon() end
    local function loadSongIcon() end
    local function canonicalNormalKey() return "Normal" end
''' + fire_patch + install + '''
    local first, wrapper
    if existing then
        assert(M.install({modName = "A"}).ok)
        first, wrapper = M._installedMods.A, refs.networkFunctions.fireServer
        refs.networkFunctions.fireServer("PickSong", "A", "song")
        assert(sent == 0 and firePatch.swallowedPick == 1)
    end
    mode = failure
    local failed = M.install({modName = "B"})
    assert(not failed.ok and failed.stage == "addCategory-failed")
    assert(not M._installedMods.B and not refs.songIds.B)
    if existing then
        assert(M._installedMods.A == first and refs.songIds.A == first.entry)
        assert(firePatch.installed and refs.networkFunctions.fireServer == wrapper)
        refs.networkFunctions.fireServer("PickSong", "A", "song")
        refs.networkFunctions.fireServer("Play", "A", "song", "Normal", 1)
        assert(sent == 0 and firePatch.swallowedPick == 2 and plays == 1)
    else
        assert(not firePatch.installed and refs.networkFunctions.fireServer == original)
    end
    refs.networkFunctions.fireServer("PickSong", "B", "song")
    assert(sent == 1)
    mode = "success"
    assert(M.install({modName = "B"}).ok and M._installedMods.B and firePatch.installed)
    refs.networkFunctions.fireServer("PickSong", "B", "song")
    assert(sent == 1)
end
for _, existing in ipairs({false, true}) do
    for _, failure in ipairs({"throw", "nil"}) do scenario(existing, failure) end
end
''')

    def test_uninstalling_other_category_keeps_active_run_guard(self):
        source = self.loader()
        remove = source[source.index("local function removeValue"):source.index("function M.install")]
        uninstall = source[source.index("function M.uninstall"):source.index("function M.preflight")]
        self.run_luau('''
local GLOBAL_KEY = "loader"
local M = {_installedMods = {}}
local executor = {[GLOBAL_KEY] = M}
local guard = {installed = true, active = true}
local guardRestores, fireRestores = 0, 0
local function restoreGuard()
    guardRestores += 1
    guard.installed, guard.active = false, false
    return true
end
local function restoreFirePatch() fireRestores += 1; return true end
local activeCtx = {modName = "A", phase = "playing"}
local suppressSelectorReopen = false
function M.stop() error("unrelated category removal must not stop A") end
local selector = {categories = {}, mods = {}, folders = {}, songs = {}, renderMods = function() end}
local refs = {selector = selector, songIds = {}}
for _, name in ipairs({"A", "B"}) do
    local category, entry = {}, {}
    M._installedMods[name] = {modName = name, category = category, entry = entry,
        songTables = {}, basePath = name, refs = refs}
    table.insert(selector.categories, category)
    refs.songIds[name] = entry
end
''' + remove + uninstall + '''
assert(M.uninstall("B").ok)
assert(M._installedMods.A and not M._installedMods.B and activeCtx.modName == "A")
assert(guard.installed and guard.active and guardRestores == 0 and fireRestores == 0)
activeCtx = nil
assert(M.uninstall("A").ok)
assert(guardRestores == 1 and fireRestores == 1 and executor[GLOBAL_KEY] == nil)
''')

    def test_reload_preserves_previous_owner_until_cleanup_succeeds(self):
        source = self.loader()
        reload = source[source.index("-- Idempotent re-execution:"):]
        self.run_luau('''
local GLOBAL_KEY = "loader"
local executor = {}
local previous = {}
local mode = "failure"
function previous.uninstall()
    executor[GLOBAL_KEY] = nil
    if mode == "exception" then error("old cleanup exception") end
    return {ok = mode == "success", stage = "fixture"}
end
executor[GLOBAL_KEY] = previous
local function load()
    local M = {}
''' + reload + '''
end
assert(load() == previous and executor[GLOBAL_KEY] == previous)
assert(previous._lastReexecCleanup.ok == false and previous._reexecCleanup == nil)
mode = "exception"
assert(load() == previous and executor[GLOBAL_KEY] == previous)
mode = "success"
local replacement = load()
assert(replacement ~= previous and executor[GLOBAL_KEY] == replacement and replacement._reexecCleanup.ok)
''')

    def test_failed_real_uninstall_keeps_public_owner_and_installed_records(self):
        source = self.loader()
        remove = source[source.index("local function removeValue"):source.index("function M.install")]
        uninstall = source[source.index("function M.uninstall"):source.index("function M.preflight")]
        reload = source[source.index("-- Idempotent re-execution:"):]
        self.run_luau('''
local GLOBAL_KEY="loader"
local M={_installedMods={}}
local executor={[GLOBAL_KEY]=M}
local guard={installed=true,active=false}
local function restoreGuard()guard.installed=false;return true end
local fail=true
local function restoreFirePatch()return not fail end
local activeCtx=nil
local suppressSelectorReopen=false
local category,entry={},{}
local selector={categories={category},mods={},folders={},songs={},renderMods=function()end}
local refs={selector=selector,songIds={A=entry}}
M._installedMods.A={modName="A",category=category,entry=entry,songTables={},refs=refs}
''' + remove + uninstall + '''
local previous=M
local failed=previous.uninstall()
assert(not failed.ok and executor[GLOBAL_KEY]==previous and previous._installedMods.A,
    "failed uninstall must keep its public recovery entry point")
local function load()
    local M={}
''' + reload + '''
end
assert(load()==previous and executor[GLOBAL_KEY]==previous and previous._installedMods.A)
fail=false
local replacement=load()
assert(replacement~=previous and executor[GLOBAL_KEY]==replacement)
assert(next(previous._installedMods)==nil and replacement._reexecCleanup.ok,
    "repaired cleanup must permit one replacement owner")
''')


if __name__ == "__main__":
    unittest.main()
