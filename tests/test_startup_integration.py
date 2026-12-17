from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


@unittest.skipUnless(LUAU, "Luau CLI is required")
class StartupIntegrationTests(unittest.TestCase):
    def test_source_player_alpha_is_prepared_before_intro_and_failure_aborts(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        setup = source.index("\tlocal alphaCallOk, alphaReady, alphaError = pcall(prepareSourcePlayerAlpha, ctx)")
        start = source.rfind("\tif activeCtx ~= ctx then", 0, setup)
        stop = source.index("\n\t-- Start avatar/rig preparation", setup)
        self.assertLess(stop, source.index("local okIntro, introErr = pcall(runPilotIntro, ctx)", setup))
        block = source[start:stop]
        script = '''
local ctx={alive=true}
local activeCtx=ctx
local rep={}
local calls=0
local mode="success"
local function prepareSourcePlayerAlpha()
    calls+=1
    if mode=="throw"then error("sprite offset setup failed")end
    return mode=="success","missing update pack"
end
local function abort(stage,err)return{ok=false,stage=stage,err=err}end
local function prepare()
''' + block + '''
    return{ok=true}
end
assert(prepare().ok and calls==1 and rep.sourcePlayerAlphaPrepared)
mode="missing"
local result=prepare()
assert(result.stage=="source-player-alpha-unavailable" and result.err=="missing update pack")
mode="throw"
result=prepare()
assert(result.stage=="source-player-alpha-unavailable" and string.find(result.err,"sprite offset"))
local before=calls
activeCtx={}
assert(prepare().stage=="startup-superseded" and calls==before)
activeCtx=ctx
ctx.alive=false
assert(prepare().stage=="startup-cancelled" and calls==before)
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prepare.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_health_attachment_and_context_ownership_gate_actual_start_call(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        attachment = source.index("\tlocal callbacksOk, callbacksResult = pcall(attachGameplayCallbacks, ctx)")
        start = source.rfind("\tif activeCtx ~= ctx then", 0, attachment)
        block = source[start:source.index('\n\tctx.phase = "playing"', start)]
        script = '''
local starts,aborts,attachments=0,0,0
local ctx={alive=true,healthCallbacksRequired=true}
local activeCtx=ctx
local rep={gameplay={}}
local refs={state={loadedSong=true},networkFunctions={remoteListen={Start=function()
    starts+=1
end}}}
local function atGameIdentity(fn)return pcall(fn)end
local function abort(stage,err)aborts+=1;return {ok=false,stage=stage,err=err}end
local mode="missing"
local function attachGameplayCallbacks()
    attachments+=1
    if mode=="error"then error("partial registration failed")end
    if mode=="yield"then coroutine.yield("attachment barrier")end
    return mode~="missing"
end
local function begin()
''' + block + '''
    return {ok=true}
end
local result=begin()
assert(result.stage=="gameplay-callbacks-unavailable" and starts==0 and aborts==1)
mode="error"
result=begin()
assert(result.stage=="gameplay-callbacks-unavailable" and starts==0 and aborts==2)
mode="missing"
ctx.healthCallbacksRequired=false
assert(begin().ok and starts==1,"reviewed empty health programs may proceed after native drain suppression")
ctx.healthCallbacksRequired=true
mode="success"
assert(begin().ok and starts==2)
mode="yield"
local suspended=coroutine.create(function()result=begin()end)
local ok,barrier=coroutine.resume(suspended)
assert(ok and barrier=="attachment barrier")
ctx.alive=false
assert(coroutine.resume(suspended))
assert(result.stage=="startup-cancelled" and starts==2 and aborts==3)
ctx.alive=true
local oldOwner=activeCtx
suspended=coroutine.create(function()result=begin()end)
assert(coroutine.resume(suspended))
activeCtx={alive=true}
assert(coroutine.resume(suspended))
assert(result.stage=="startup-superseded" and starts==2 and aborts==3 and activeCtx~=oldOwner,
    "an old preparing continuation must not start or tear down a newer owner")
local before=attachments
result=begin()
assert(result.stage=="startup-superseded" and attachments==before and starts==2 and aborts==3,
    "a superseded context must never attach callbacks or suppress the current native health table")
activeCtx=ctx
ctx.alive=false
result=begin()
assert(result.stage=="startup-cancelled" and attachments==before and starts==2 and aborts==4,
    "a cancelled context must never reattach callbacks after teardown")
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "startup.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
