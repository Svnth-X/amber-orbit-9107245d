import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from converters import codename_to_afn as converter


ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted")
LUAU = shutil.which("luau")


def captured_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise unittest.SkipTest(f"Native capture unavailable: {path}")


def literal(value):
    if isinstance(value, list):
        return "{" + ",".join(literal(item) for item in value) + "}"
    if isinstance(value, dict):
        return "{" + ",".join("[" + literal(key) + "]=" + literal(item) for key, item in value.items()) + "}"
    return json.dumps(value)


def handler(events, name, next_name):
    start = events.index(f'    ["{name}"] = function')
    stop = events.index(f'    ["{next_name}"]', start)
    return events[start:stop]


class AlphaEventParityTests(unittest.TestCase):
    def original(self, relative, digest):
        path = ORIGINALS / relative
        if not path.exists():
            self.skipTest(f"Original source unavailable: {path}")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
        return json.loads(path.read_text(encoding="utf-8-sig"))

    def run_luau(self, source):
        if not LUAU:
            self.skipTest("Luau CLI is required")
        with tempfile.TemporaryDirectory(prefix="pfn-alpha-events-") as directory:
            path = Path(directory) / "fixture.luau"
            path.write_text(source, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def bop_fixture(self, actions, assertions):
        events = captured_text(ROOT / "evidence/decompiled/Events.lua")
        client = captured_text(ROOT / "evidence/decompiled/Client.lua")
        step_start = client.index("        for _, v119 in { camHUD, camGame } do", client.index("    function stepHit(p)"))
        step_stop = client.index("        local v119 = song3.notes", step_start)
        zoom_start = client.index("    function camZoom(state)")
        zoom_stop = client.index("    globals.camHUD", zoom_start)
        self.run_luau('''
local camHUD = {cameraBeatZoom = 0.03, zoom = 1}
local camGame = {cameraBeatZoom = 0.015, zoom = 1}
local v2 = {setProperty = function(path, value)
    local camera, key = string.match(path, "([^.]+)%.(.+)")
    local target = if camera == "camHUD" then camHUD else camGame
    target[key] = value
end}
local eventCases = {
''' + handler(events, "Codename Camera Bop", "Codename BPM Change") + '''
}
''' + client[zoom_start:zoom_stop] + '''
local function step(step2)
    local v31 = true
''' + client[step_start:step_stop] + '''
end
local actions = ACTIONS
local function apply(index)
    local action = actions[index]
    eventCases[action[1]](action[2])
end
'''.replace("ACTIONS", literal(actions)) + assertions)

    def test_real_deadair_interval_pulses_at_four_eight_twelve_beats(self):
        source = self.original("yen/assets/shared/data/deadair70L/deadair70l-buck.json",
                               "4c96dca5a987711e33135b6fa026e75e392878046ba76b001fb964f2c42c3d0a")
        song = source["song"] if isinstance(source.get("song"), dict) else source
        params = next(cue[1:] for group in song["events"] for cue in group[1]
                      if cue[0] == "Set Property" and cue[1] == "camZooming")
        state = {"enabled": True, "beats": 4, "multiplier": 1}
        action = converter._psych_beat_property(params, state)
        self.bop_fixture([action], '''
apply(1)
assert(camGame.cameraBeat == 16 and camHUD.cameraBeat == 16)
for index = 1, 48 do
    local before = camGame.zoom
    step(index)
    assert((camGame.zoom > before) == (index % 16 == 0), "wrong pulse step " .. index)
end
assert(math.abs(camGame.zoom - 1.045) < 1e-9)
''')

    def test_disable_reenable_and_sentinel_use_actual_native_step_consumer(self):
        source = self.original("yerman/mods/data/12am/12am.json",
                               "afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5")
        song = source["song"] if isinstance(source.get("song"), dict) else source
        properties = [cue[1:] for group in song["events"] for cue in group[1]
                      if cue[0] == "Set Property" and cue[1] == "camZooming"]
        self.assertEqual(properties, [["camZooming", "false"], ["camZooming", "true"],
                                      ["camZooming", "true"]])
        state = {"enabled": True, "beats": 4, "multiplier": 1}
        actions = [converter._psych_beat_property(params, state) for params in properties[:2] + [
            ["beatsPerZoom", "999999999"], ["beatsPerZoom", "4"],
            ["camZoomingMult", "0.5"]]]
        self.bop_fixture(actions, '''
apply(1)
for index = 1, 48 do step(index) end
assert(camGame.zoom == 1 and camHUD.zoom == 1)
apply(2); step(64)
assert(math.abs(camGame.zoom - 1.015) < 1e-9)
apply(3)
local before = camGame.zoom
for index = 65, 256 do step(index) end
assert(camGame.zoom == before and camGame.cameraBeat == 3999999996)
apply(4); apply(5); step(272)
assert(math.abs(camGame.zoom - before - 0.0075) < 1e-9)
''')

    def flash_fixture(self, actions):
        events = captured_text(ROOT / "evidence/decompiled/Events.lua")
        aliases_start = events.index('    ["Afternight Flash Reverse"]')
        aliases_stop = events.index('    ["Afternight HUD Fade"]', aliases_start)
        resolve_start = events.index("for k, v12 in eventCases do")
        resolve_stop = events.index("local Events = {}", resolve_start)
        self.run_luau('''
local fullScreenFrames = {}
local function layer()
    local object = {}
    function object:FindFirstChild(name) return self[name] end
    return object
end
local v2 = {Settings = {CameraFlash = true}, Overlay = layer(), Underlay = layer()}
local Color3 = {new = function() return "#FFFFFF" end, fromHex = function(color) return color end}
local TweenInfo = {new = function(duration) return {duration = duration} end}
local pending = {}
local v = {
    TweenService = {Create = function(_, frame, info, goal)
        local tween = {frame = frame, info = info, goal = goal}
        function tween:Play() table.insert(pending, self) end
        return tween
    end},
    Debris = {AddItem = function(_, frame, duration) frame.debrisAt = duration end},
}
local function createFullScreenFrame(name, color)
    return {Name = name, color = color, Destroy = function(self) self.destroyed = true end}
end
local callEvent
local eventCases = {
''' + handler(events, "Afternight Flash", "Afternight Flash Reverse")
        + events[aliases_start:aliases_stop] + "}\n"
        + events[resolve_start:resolve_stop] + '''
local actions = ACTIONS
for _, rate in {0.5, 1, 2} do
    v2.playbackRate = rate
    for _, action in actions do
        local before = #pending
        callEvent(action[1], action[2], action[3])
        assert(#pending == before + 1)
        local tween = pending[#pending]
        local reverse = string.find(action[1], "Reverse") ~= nil
        local underlay = string.find(action[1], "Underlay") ~= nil
        assert(tween.frame.Parent == (if underlay then v2.Underlay else v2.Overlay))
        assert(tween.frame.color == action[3])
        assert(tween.frame.BackgroundTransparency == (if reverse then 1 else 0))
        assert(tween.goal.BackgroundTransparency == (if reverse then 0 else 1))
        assert(tween.info.duration == action[2] / rate)
        local half = (tween.frame.BackgroundTransparency + tween.goal.BackgroundTransparency) / 2
        assert(half == 0.5)
        tween.frame.Parent.Flash = tween.frame
        callEvent(action[1], action[2], action[3])
        assert(tween.frame.destroyed, "same-layer flash must replace the old instance")
    end
end
v2.Settings.CameraFlash = false
local before = #pending
callEvent(actions[1][1], actions[1][2], actions[1][3])
assert(#pending == before, "native camera-flash preference must remain effective")
'''.replace("ACTIONS", literal(actions)))

    def test_actual_kora_reverse_cues_preserve_target_color_and_direction(self):
        originals = [
            ("Da Pulse Fox/charts/Hard.json", "5823e51064bf8e861f122b2c8961ee6c939304868c4926aa7d29457315fa69c8"),
            ("Not triple times/charts/hard.json", "3c8a302635579e777a0485c0578231165f8aeb968535afabdf96b17f1baf6bcd"),
            ("sum dubstep with beep/charts/Hard.json", "3af2cf697bb5639ac9a568539037bea146ae8cb47973843ef3ba9c87fe1b2b77"),
        ]
        actions = []
        for relative, digest in originals:
            source = self.original("Vs Kora/assets/songs/" + relative, digest)
            cues = [event for event in source["events"] if event["name"] == "Camera Flash" and event["params"][0]]
            native, local, _report = converter._compile_events(cues, bpm=120, line_types=[0, 1])
            emitted = [action for _time, group in native["events"] for action in group]
            self.assertEqual(len(emitted), len(cues), "synthetic resets must not survive")
            self.assertFalse(local)
            for cue, action in zip(cues, emitted):
                reverse, color, steps, camera = cue["params"]
                self.assertEqual(action, ["Afternight Flash Reverse" if camera == "camHUD"
                                         else "Afternight Flash Underlay Reverse", steps * 15 / 120,
                                         f"#{color & 0xFFFFFF:06X}"])
            actions.extend(emitted)
        self.assertEqual(len(actions), 88)
        self.flash_fixture(actions)

    def test_both_cameras_colors_and_directions_use_native_aliases(self):
        cues = [{"time": index * 20, "name": "Camera Flash", "params": [reverse, color, 4, camera]}
                for index, (reverse, color, camera) in enumerate(
                    (reverse, color, camera) for reverse in (False, True)
                    for color in (-16777216, -1) for camera in ("camHUD", "camGame"))]
        native, _local, _report = converter._compile_events(cues, bpm=120, line_types=[0, 1])
        self.assertEqual(len(native["events"]), 8)
        self.flash_fixture([action for _, group in native["events"] for action in group])

    def test_native_alpha_overwrites_base_and_note_inheritance_is_conditional(self):
        events = captured_text(ROOT / "evidence/decompiled/Events.lua")
        client = captured_text(ROOT / "evidence/decompiled/Client.lua")
        start = client.index("                            if v127.shareAlpha then")
        stop = client.index("                            local scale", start)
        self.run_luau('''
local receptors = {{alpha = 0}, {alpha = 0.35}, {alpha = 0.8}}
local shared = {getReceptors = function() return receptors end}
local TweenInfo = {new = function() return {} end}
local Enum = {EasingStyle = {Sine = 1}, EasingDirection = {Out = 1}}
local modules2 = {varTweener = {Create = function(_, receptor, _, goal)
    return {Play = function() receptor.alpha = goal.alpha end}
end}}
local v2 = {playbackRate = 1}
local eventCases = {
''' + handler(events, "Afternight Strums Alpha", "Afternight Strums Side Alpha") + '''
}
eventCases["Afternight Strums Alpha"](0.3, 0)
eventCases["Afternight Strums Alpha"](1, 0)
assert(receptors[1].alpha == 1 and receptors[2].alpha == 1,
    "native absolute alpha loses independent hidden/dim state")
local strum = receptors[3]
local v127 = {shareAlpha = true, multAlpha = 0.3, alpha = 1}
''' + client[start:stop] + '''
assert(v127.alpha == 0.3, "shared notes preserve multAlpha")
v127 = {shareAlpha = false, multAlpha = 0.3, alpha = 0.7}
strum.alpha = 0
''' + client[start:stop] + '''
assert(v127.alpha == 0.7, "unshared notes bypass receptor alpha")
''')

    def test_invalid_beat_properties_leave_state_unchanged(self):
        for params in (["beatsPerZoom", "0"], ["beatsPerZoom", "1.5"],
                       ["beatsPerZoom", "inf"], ["camZooming", "yes"],
                       ["camZoomingMult", "-1"]):
            state = {"enabled": True, "beats": 4, "multiplier": 1}
            self.assertIsNone(converter._psych_beat_property(params, state))
            self.assertEqual(state, {"enabled": True, "beats": 4, "multiplier": 1})

    def test_original_alpha_target_and_easing_evidence(self):
        sources = [
            ("yerman/mods/custom_events/HUD bye bye.lua",
             "ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b",
             ["doTweenAlpha('hudTween', 'camHUD', v1, v2, 'quadIn')"]),
            ("yerman/mods/stages/fuegobg.lua",
             "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f",
             ["for (i in game.playerStrums)", "i.alpha = 0;",
              "FlxTween.tween(i, {alpha: 1},time * 2, {ease: FlxEase.sineOut});"]),
        ]
        for relative, digest, fragments in sources:
            path = ORIGINALS / relative
            if not path.exists():
                self.skipTest(f"Original source unavailable: {path}")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
            text = path.read_text(encoding="utf-8-sig")
            for fragment in fragments:
                self.assertIn(fragment, text)


CAPTURE = ROOT / "evidence/parity-wave2/pfn-v1028-20261217"


class CapturedPlayerAlphaTests(unittest.TestCase):
    original = AlphaEventParityTests.original
    run_luau = AlphaEventParityTests.run_luau
    def captured(self, name, digest):
        path = CAPTURE / f"{name}-{digest}.lua"
        text = captured_text(path)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
        return text

    def yuh_events(self):
        source = self.original("yerman/mods/data/yuh/yuh.json",
                               "7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf")
        stage_hash = "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f"
        chart, report = converter.convert_psych_chart(source, stage_zoom=0.6, script_hashes={stage_hash}, collection="yerman")
        cues = [event for event in chart["pfnEvents"] if event["name"] == "PFN Player Alpha"]
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0]["time"], 0)
        self.assertEqual(cues[0]["params"], [0, 0, "sineOut", stage_hash])
        self.assertEqual(cues[1]["time"], 8333.333)
        self.assertEqual(cues[1]["params"], [1, 0.88889, "sineOut", stage_hash])
        self.assertFalse(any(action[0] == "Afternight Game Fade" for time, group in chart["song"]["events"]
                             for action in group if abs(time - 8333.333) < 0.01))
        return cues

    def player_fixture(self, assertions):
        sprite = self.captured("sprite", "4d81faeefb1226322285574cb32af0938e1ee62be50198933f23c76f17dbde84")
        pack = self.captured("ScriptPack", "4d3683aca513e07385a0859f950840baf11adf9db3a5a71d1fe8deb30836420c")
        native_client = self.captured("client", "c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a")
        loader = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helper = loader[loader.index("local function sourcePlayerAlphaValue"):loader.index("local function dispatchTimelineItem")]
        offset_start, offset_stop = sprite.index("function iterateSum("), sprite.index("function v18:clone")
        pack_start, pack_stop = pack.index("function ScriptPack:mapScript"), pack.index("function ScriptPack.getModule")
        inherit_start = native_client.index("                            if v127.shareAlpha then")
        inherit_stop = native_client.index("                            local scale", inherit_start)
        self.assertLess(native_client.index('scriptPack:call("onUpdate", p)'), inherit_start)
        self.assertIn('Enum.RenderPriority.Input.Value + 10, onUpdate', native_client)
        self.assertIn('Enum.RenderPriority.Last.Value + 1000', sprite)
        self.run_luau('''
local v12 = {}
''' + sprite[offset_start:offset_stop] + '''
local ScriptPack = {}; ScriptPack.__index = ScriptPack
''' + pack[pack_start:pack_stop] + '''
local signal = {Fire = function() end}
local pack = setmetatable({scripts = {}, isCloned = {}, aliases = {}, _calls = {}, _registeredFuncs = {},
    onPreAdd = signal, onAdd = signal, onRemove = signal}, ScriptPack)
local ms = 0
local activeCtx
local function nowMs() return ms end
local function upvalueValues() return {pack} end
''' + helper + '''
local player, opponent = {}, {}
local function spriteFor(line, alpha)
    local object = {strumLine = line, alpha = alpha, multAlpha = 1, shareAlpha = true}
    v18.implement(object)
    return object
end
local playerStrum = spriteFor(player, 0.8)
local opponentStrum = spriteFor(opponent, 0.25)
opponentStrum.offsets.set("alpha", "nativeDim", 0.5)
local head = spriteFor(player, 1); head.multAlpha = 0.3
local sustain = spriteFor(player, 1); sustain.multAlpha = 0.6
local unshared = spriteFor(player, 0.7); unshared.shareAlpha = false
local opponentNote = spriteFor(opponent, 0.25)
local globals = {currentStrumline = player, Strums = {playerStrum, opponentStrum},
    Notes = {head, sustain, unshared, opponentNote}, goodHit = function() end,
    HUDApi = {hidden = false, baseAlpha = 0.4}}
local ctx = {alive = true, refs = {globals = globals}, rep = {}, timeline = ''' + literal(self.yuh_events()) + '''}
activeCtx = ctx
local function nativeInheritance(v127, strum)
''' + native_client[inherit_start:inherit_stop] + '''
end
local function update(time)
    ms = time
    for _, callback in pack._calls.onUpdate or {} do callback(0.016) end
    nativeInheritance(head, playerStrum)
    nativeInheritance(sustain, playerStrum)
    nativeInheritance(unshared, playerStrum)
end
local function near(actual, expected)
    assert(math.abs(actual - expected) < 1e-9, tostring(actual) .. " != " .. tostring(expected))
end
''' + assertions)

    def test_original_yuh_conversion_through_captured_sprite_and_pack(self):
        self.player_fixture('''
assert(prepareSourcePlayerAlpha(ctx))
local state = ctx.sourcePlayerAlpha
assert(#pack._calls.onUpdate == 1)
near(playerStrum:GetProperty("alpha"), 0)
near(opponentStrum:GetProperty("alpha"), 0.125)
for _, time in {0, 8333.332, 8333.333} do
    update(time)
    near(head:GetProperty("alpha"), 0)
    near(sustain:GetProperty("alpha"), 0)
    near(unshared:GetProperty("alpha"), 0)
end
update(8333.333 + 888.89 / 2)
local factor = math.sin(math.pi / 4)
near(playerStrum:GetProperty("alpha"), 0.8 * factor)
near(head:GetProperty("alpha"), 0.8 * 0.3 * factor)
near(sustain:GetProperty("alpha"), 0.8 * 0.6 * factor)
near(unshared:GetProperty("alpha"), 0.7 * factor)
near(opponentStrum:GetProperty("alpha"), 0.125)
assert(globals.HUDApi.baseAlpha == 0.4 and not globals.HUDApi.hidden)
for _, rate in {0.5, 1, 2} do
    local wallDuration = 888.89 / rate
    update(8333.333 + wallDuration * rate / 2)
    near(head:GetProperty("alpha"), 0.8 * 0.3 * factor)
end
playerStrum.alpha = 0.4
head.multAlpha = 0.2
update(9222.223)
near(playerStrum:GetProperty("alpha"), 0.4)
near(head:GetProperty("alpha"), 0.08)
near(unshared:GetProperty("alpha"), 0.7)
update(0)
near(playerStrum:GetProperty("alpha"), 0)
local later = spriteFor(player, 0.6)
table.insert(globals.Notes, later)
update(0)
near(later:GetProperty("alpha"), 0)
restoreSourcePlayerAlpha(ctx)
near(playerStrum:GetProperty("alpha"), 0.4)
near(later:GetProperty("alpha"), 0.6)
near(opponentStrum:GetProperty("alpha"), 0.125)
assert(ctx.sourcePlayerAlpha == nil and #pack._calls.onUpdate == 0)
restoreSourcePlayerAlpha(ctx)
assert(prepareSourcePlayerAlpha(ctx))
near(playerStrum:GetProperty("alpha"), 0)
assert(#pack._calls.onUpdate == 1)
restoreSourcePlayerAlpha(ctx)
''')

    def test_cleanup_preserves_later_factor_owner_and_rejects_stale_updates(self):
        self.player_fixture('''
assert(prepareSourcePlayerAlpha(ctx))
local state = ctx.sourcePlayerAlpha
local stale = state.callbacks.onUpdate
playerStrum.offsets.set("alpha", state.key, 0.6)
restoreSourcePlayerAlpha(ctx)
near(playerStrum:GetProperty("alpha"), 0.48)
assert(playerStrum.offsets.get("alpha", state.key) == 0.6)
activeCtx = {}
stale()
assert(ctx.sourcePlayerAlpha == nil and #pack._calls.onUpdate == 0)
''')

    def test_invalid_source_gate_creates_no_sprite_or_callback_mutation(self):
        self.player_fixture('''
ctx.timeline[1].params[4] = "unreviewed"
local ok, err = prepareSourcePlayerAlpha(ctx)
assert(not ok and err ~= nil and ctx.sourcePlayerAlpha == nil)
assert(next(pack.scripts) == nil)
near(playerStrum:GetProperty("alpha"), 0.8)
''')

    def test_partial_setup_failure_rolls_back_owned_offsets_and_registration(self):
        self.player_fixture('''
table.insert(globals.Notes, {strumLine = player, alpha = 1})
local ok, err = prepareSourcePlayerAlpha(ctx)
assert(not ok and err ~= nil and ctx.sourcePlayerAlpha == nil)
assert(next(pack.scripts) == nil and #pack._calls.onUpdate == 0)
near(playerStrum:GetProperty("alpha"), 0.8)
near(opponentStrum:GetProperty("alpha"), 0.125)
''')


if __name__ == "__main__":
    unittest.main()
