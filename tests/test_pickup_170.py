import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LUAU = shutil.which("luau")


@unittest.skipUnless(LUAU, "Luau CLI is required")
class PickupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")

        def block(start, stop):
            begin = source.index(start)
            return source[begin:source.index(stop, begin)]

        health = block("local function syncGameplay(", "local NoteVisuals =")
        callbacks = block("local function attachGameplayCallbacks(", "local function psychCharacterSide(")
        cleanup = block("local function doTeardown(", 'step("note-visuals",') + "end\n"
        fields = block("healthResets = {},", "duetCam = false,")
        targets = block("ctx.rep.gameplay = {collected = 0}", "local function abort(stage:")
        cls.fixture = '''
local decision = 197052.632
local stats = {currentHealth = 1, allowHealthDrain = true}
local globals = {
    getHealthStats = function() return stats end,
    setHealth = function(value) stats.currentHealth = value end,
}
local pack = {_calls = {}, _registeredFuncs = {}}
function pack:add(callbacks)
    assert(not self.callbacks)
    self.callbacks = callbacks
end
function pack:remove(callbacks)
    assert(self.callbacks == callbacks)
    self.callbacks = nil
end
local function upvalueValues() return {pack} end
local function nowMs(ctx) return ctx.clock end
local function spriteAnimationName() return nil end
local function showCustardFeedback(ctx) ctx.feedback += 1 end
local function near(value, expected)
    assert(math.abs(value - expected) < 1e-9, `expected {expected}, got {value}`)
end
''' + health + callbacks + cleanup + '''
local function row(time, lane, length, kind)
    return {time, lane, length or 0, kind or "CustardNote"}
end
local function head(raw)
    return {rawData = raw, strumTime = raw[1], shouldBeHitted = true, hitHealth = .023}
end
local rows = {
    row(48000, 0), row(72000, 3), row(93473.6842105263, 3), row(110842.105263158, 2),
    row(115421.052631579, 2), row(132473.684210526, 3), row(146368.421052631, 1),
    row(174315.789473684, 0), row(191684.210526316, 3), row(196736.842105263, 0),
}
local function start(sections)
    local ctx = {
        alive = true, clock = 0, feedback = 0, rep = {}, cleanupDone = {}, teardownReport = {},
        refs = {globals = globals, modules = {}},
        gameplay = {custard = {goal = 10, heal = .23, ending = decision},
            health = {opponentHit = {}, noteMiss = {}}},
        sections = sections or {{mustHitSection = true, sectionNotes = rows}},
''' + fields + '''
    }
''' + targets + '''
    assert(attachGameplayCallbacks(ctx) and ctx.healthCallbacksRequired)
    return ctx
end
local function hit(note)
    pack.callbacks.onPlayerNoteHit(note)
    pack.callbacks.onPlayerNoteHitPost(note)
end
local function collect(ctx, count)
    for i = 1, count do
        ctx.clock = rows[i][1]
        hit(head(rows[i]))
    end
    assert(ctx.collected == count and ctx.rep.gameplay.collected == count and ctx.feedback == count)
end
'''

    def run_pickup(self, body):
        with tempfile.TemporaryDirectory(prefix="pfn-pickup-") as directory:
            path = Path(directory) / "pickup.luau"
            path.write_text(self.fixture + body, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_distinct_time_and_lane_pairs_heal_once_and_preserve_note_gain(self):
        self.run_pickup('''
local ctx = start({
    {mustHitSection = true, sectionNotes = {row(1000, 0), row(1000, 1), row(1000, 0)}},
    {mustHitSection = false, sectionNotes = {row(1001, 4)}},
})
ctx.clock = 1000
local first = head(row(1000, 0))
first.strumTime = 1010
hit(first)
near(stats.currentHealth, 1.23)
assert(first.hitHealth == .023 and ctx.collected == 1 and ctx.feedback == 1)
hit(first)
hit(head(row(1000, 0)))
near(stats.currentHealth, 1.23)
assert(ctx.collected == 1 and ctx.feedback == 1)
hit(head(row(1000, 1)))
near(stats.currentHealth, 1.46)
ctx.clock = 1001
stats.currentHealth = 1.95
hit(head(row(1001, 4)))
near(stats.currentHealth, 2)
assert(ctx.collected == 3 and ctx.rep.gameplay.collected == 3 and ctx.feedback == 3)
''')

    def test_wrong_identity_misses_opponents_and_holds_do_not_collect(self):
        self.run_pickup('''
local ctx = start({
    {mustHitSection = true, sectionNotes = {row(1000, 0), row(1100, 4), row(1200, 1, 300)}},
    {mustHitSection = false, sectionNotes = {row(1300, 2)}},
})
ctx.clock = 1000
local wrongTime = head(row(1001, 0))
wrongTime.strumTime = 1000
hit(wrongTime)
hit(head(row(1000, 1)))
hit(head(row(1000, 0, 0, "Normal")))
hit(head(row(1000, 0, 300)))
hit(head(row(1100, 4)))
hit(head(row(1200, 1, 300)))
hit(head(row(1300, 2)))
hit({shouldBeHitted = true, strumTime = 1000})
for _, flag in {"sustainNote", "isSustain", "hitCausesMiss", "shouldBeHitted"} do
    local note = head(row(1000, 0))
    note[flag] = flag ~= "shouldBeHitted"
    hit(note)
end
pack.callbacks.onNoteMiss(head(row(1000, 0)))
pack.callbacks.onOpponentNoteHit(head(row(1000, 0)))
assert(ctx.collected == 0 and ctx.rep.gameplay.collected == 0 and ctx.feedback == 0)
assert(next(ctx.custardTaken) == nil and stats.currentHealth == 1)
hit(head(row(1000, 0)))
assert(ctx.collected == 1)
''')

    def test_nine_and_ten_at_decision_and_late_heal_after_bad_ending(self):
        for count in (9, 10):
            with self.subTest(count=count):
                self.run_pickup(f"local count = {count}\n" + '''
local ctx = start()
collect(ctx, count)
stats.currentHealth = .8
syncGameplay(ctx, decision - .001)
assert(ctx.ending == nil and ctx.rep.gameplay.collectedAtDecision == nil)
syncGameplay(ctx, decision)
local outcome = if count == 10 then "good" else "bad"
assert(ctx.ending == outcome and ctx.rep.gameplay.ending == outcome)
near(stats.currentHealth, if count == 10 then .8 else .01)
ctx.clock = decision + 1
hit(head(rows[10]))
hit(head(rows[10]))
syncGameplay(ctx, decision + 100)
assert(ctx.collected == 10 and ctx.rep.gameplay.collected == 10 and ctx.feedback == 10)
assert(ctx.rep.gameplay.collectedAtDecision == count)
assert(ctx.ending == outcome and ctx.rep.gameplay.ending == outcome)
near(stats.currentHealth, if count == 10 then .8 else .24)
''')

    def test_tenth_hit_decides_before_heal_when_scheduler_has_not_run(self):
        for delta in (-.001, 0, .001):
            with self.subTest(delta=delta):
                self.run_pickup(f"local delta = {delta}\n" + '''
local ctx = start()
collect(ctx, 9)
stats.currentHealth = .5
ctx.clock = decision + delta
hit(head(rows[10]))
assert(ctx.collected == 10 and ctx.feedback == 10)
if delta < 0 then
    assert(ctx.ending == nil)
    near(stats.currentHealth, .73)
else
    assert(ctx.ending == "bad")
    near(stats.currentHealth, .24)
end
syncGameplay(ctx, decision + 50)
assert(ctx.rep.gameplay.collectedAtDecision == (if delta < 0 then 10 else 9))
assert(ctx.ending == (if delta < 0 then "good" else "bad"))
near(stats.currentHealth, if delta < 0 then .73 else .24)
''')

    def test_cleanup_invalidates_old_callbacks_and_replay_starts_empty(self):
        self.run_pickup('''
local ctx = start()
collect(ctx, 9)
syncGameplay(ctx, decision)
local old = pack.callbacks
local token = ctx.custardFeedbackToken or 0
assert(not stats.allowHealthDrain)
doTeardown(ctx)
doTeardown(ctx)
assert(not ctx.alive and not pack.callbacks and not ctx.gameplayCallbacks and not ctx.gameplayPack)
assert(ctx.custardFeedbackToken == token + 1 and stats.allowHealthDrain)
stats.currentHealth = 1
local replay = start()
old.onPlayerNoteHit(head(rows[10]))
assert(ctx.collected == 9 and ctx.feedback == 9 and stats.currentHealth == 1)
assert(replay.collected == 0 and next(replay.custardTaken) == nil and replay.ending == nil)
assert(replay.rep.gameplay.collected == 0 and replay.rep.gameplay.collectedAtDecision == nil)
collect(replay, 10)
syncGameplay(replay, decision)
assert(replay.ending == "good" and replay.rep.gameplay.collectedAtDecision == 10)
assert(ctx.ending == "bad" and ctx.rep.gameplay.collectedAtDecision == 9)
''')
