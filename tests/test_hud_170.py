import json
import unittest

from converters import codename_to_afn as converter, yen_effects, yerman_effects
from tests import test_lane_effects_170 as lanes
from tests.test_alpha_event_parity import literal
from tests.test_visual_events_170 import ORIGINALS, fixture


HUD = "ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b"
TIMELINE = lanes.block("local function extractTimeline", "local function opponentIsSans")
DISPATCH = lanes.block("local function dispatchTimelineItem", "local function schedulerLoop")


@unittest.skipUnless(lanes.LUAU, "Luau CLI is required")
class HudAlphaTests(unittest.TestCase):
    def check(self, body):
        self.assertEqual(yerman_effects.H_HUD_BYE, HUD)
        lanes.LaneEffectsTests.check_luau(self, TIMELINE + DISPATCH + f'\nlocal hash = "{HUD}"\n' + '''
local function hud(time, alpha, seconds)
    return {time=time, name="PFN HUD Alpha", params={alpha, seconds, "quadIn", hash}}
end
local function load(chart, rules)
    local info
    ctx.timeline, info = extractTimeline(chart)
    ctx.counts = {eventsFired=0, eventsFailed=0, unsupportedEvents=0, unsupportedNames={}}
    assert(info.events == #ctx.timeline)
    assert(start(rules or {}))
end
local function opacity(item, expected) near(item:GetProperty("alpha"), expected) end
''' + body)

    def test_verbalase_paired_widget_events_and_actual_rendered_recovery(self):
        chart, _ = fixture([
            [27600, [["HUD bye bye", "0", "0.1"]]],
            [28400, [["HUD bye bye", "1", "0.4"]]],
            [64000, [["HUD bye bye", "0.3", "0.3"], ["Camera Flash", "ffffff", "1"]]],
            [66800, [["HUD bye bye", "1", "0.4"], ["camera_target", "dad", ""]]],
        ], {HUD, yerman_effects.H_CAMERA_FLASH})
        self.check("local chart = " + literal(chart) + '''
globals.HUDApi = {hidden=false, baseAlpha=0.4}
receptor.alpha, other.alpha = 1, 0.25
receptor.offsets.set("alpha","nativeDim",nil)
other.offsets.set("alpha","nativeDim",nil)
head.shareAlpha, head.multAlpha = true, 0.6
tail.isEnd, tail.shareAlpha, tail.multAlpha = true, true, 0.3
bot.alpha = 0.7
load(chart)
assert(#ctx.timeline == 4 and ctx.counts.eventsFired == 0)
local registered = pack.callbacks
for _, item in ctx.timeline do
    dispatchTimelineItem(ctx,item)
    assert(pack.callbacks == registered)
end
assert(ctx.counts.eventsFired==4 and ctx.counts.eventsFailed==0 and ctx.counts.unsupportedEvents==0)
for _, sample in {{27599,1},{27650,0.75},{27700,0},{28400,0},{28600,0.25},{28800,1},
    {64000,1},{64150,0.825},{64300,0.3},{66800,0.3},{67000,0.475},{67200,1},{66800,0.3}} do
    update(sample[1])
    local factor = sample[2]
    head.alpha = receptor.alpha * head.multAlpha
    tail.alpha = receptor.alpha * tail.multAlpha
    opacity(receptor,factor)
    opacity(other,0.25*factor)
    opacity(head,0.6*0.5*factor)
    opacity(tail,0.3*0.5*factor)
    opacity(bot,0.7*0.5*factor)
    assert(receptor.alpha==1 and other.alpha==0.25 and bot.alpha==0.7)
    assert(not globals.HUDApi.hidden and globals.HUDApi.baseAlpha==0.4)
end
stop()
opacity(receptor,1)
opacity(bot,0.35)
load(chart,{hideOpponent=true})
update(67000)
opacity(receptor,0.475)
opacity(other,0)
update(67200)
opacity(receptor,1)
opacity(bot,0)
stop()
opacity(other,0.25)
''')

    def test_mens_interlude_reveals_player_lanes_in_source_order(self):
        inputs = [{"time": time, "name": "", "params": ["mens event", cmd]}
                  for time, cmd in [(109776.536, "oo"), (131396.648, "notedetekita")]]
        _, groups, _, _ = yen_effects.compile_track({"notes": []}, inputs, {yen_effects.H_MENS_HX}, 1, lambda s: s * 125)
        cues = [{"time": t, "name": e[0], "params": e[1:]} for t, group in groups for e in group
                if e[0] == "PFN Player Alpha"]
        self.assertEqual(len(cues), 2)
        self.check("local chart = " + literal({"pfnEvents": cues}) + '''
load(chart)
receptor.lane=0
receptor.alpha=1
receptor.offsets.set("alpha","nativeDim",nil)
update(119000)
opacity(receptor,0)
opacity(other,.4)
update(131896.648)
opacity(receptor,.5)
receptor.lane=3
opacity(receptor,.2)
update(134413.408)
opacity(receptor,1)
update(119000)
opacity(receptor,0)
stop()
opacity(receptor,1)
''')

    def test_interrupted_and_equal_time_cues_seek_pause_and_rate(self):
        self.check('''
load({pfnEvents={hud(500,1,1), hud(0,0,1), hud(1600,0,0), hud(1600,1,0.4), hud(2100,0,0)}})
for _, rate in {0.5,1,2} do
    ctx.rate = rate
    for _, sample in {{250,0.9375},{500,0.75},{1000,0.8125},{1500,1},
        {1600,0},{1800,0.25},{2000,1},{2100,0},{-100,1},{1000,0.8125}} do
        local wallMs = sample[1]/rate
        update(wallMs*rate)
        opacity(head,0.4*sample[2])
        opacity(other,0.4*sample[2])
    end
end
clock.paused = true
pack.callbacks.onUpdate(123)
opacity(tail,0.4*0.8125)
update(2100)
opacity(head,0)
update(-1)
opacity(head,0.4)
stop()
''')

    def test_player_only_sine_combines_once_and_keeps_pre_roll_hide(self):
        self.check('''
local stage = "c503b98ebf3070cd5e8a52ea0cbdeda282a0862d1baf07d07540fe6483629e9f"
clock.timePosition = 0.5
load({pfnEvents={
    hud(0,0.5,0),
    {name="PFN Player Alpha",time=0,params={0,0,"sineOut",stage}},
    {name="PFN Player Alpha",time=0,params={1,1,"sineOut",stage}},
}})
opacity(receptor,0.2*math.sin(math.pi/4))
opacity(bot,0.2)
update(-1)
opacity(head,0)
opacity(other,0.4)
update(500)
globals.currentStrumline = opponent
update(500)
opacity(head,0.2)
opacity(bot,0.2*math.sin(math.pi/4))
stop()
''')

    def test_late_spawn_replacement_removal_unrelated_sprites_and_replay(self):
        self.check('''
local unrelated, pending = sprite({},2,50), sprite(player,2,50)
globals.UnspawnedNotes = {pending}
table.insert(globals.Notes,unrelated)
table.insert(globals.Notes,{alpha=0.9})
load({pfnEvents={hud(0,0.3,0)}})
local key, stale = ctx.sourcePlayerAlpha.key, pack.callbacks.onUpdate
local later = sprite(opponent,2,100)
later.shareAlpha = false
later.offsets.set("alpha","dim",0.25)
table.insert(globals.Notes,later)
update(200)
opacity(later,0.03)
opacity(pending,0.4)
opacity(unrelated,0.4)
assert(not unrelated.offsets.get("alpha",key))
other.alpha = 0.2
update(201)
opacity(other,0.03)
local replacement = sprite(opponent,1,50)
globals.Strums[0] = replacement
table.remove(globals.Notes)
update(202)
opacity(other,0.1)
opacity(replacement,0.12)
opacity(later,0.1)
assert(not later.offsets.get("alpha",key))
replacement.offsets.set("alpha",key,0.7)
update(203)
opacity(replacement,0.28)
stop()
opacity(replacement,0.28)
opacity(head,0.4)
load({song={events={{0,{{"Afternight HUD Fade",false,1},{"Afternight HUD Alpha",0.3,0}}}}}})
assert(not pack.callbacks and #ctx.timeline==0)
stale()
opacity(head,0.4)
''')

    def test_invalid_local_cues_fail_before_mutation_and_report_failed_dispatch(self):
        self.check('''
for _, invalid in {hud(-1,0,1),hud(nil,1,0),hud("now",1,0),hud(0/0,0,1),hud(math.huge,0,1),
    hud(0,-0.1,1),hud(0,1.1,1),hud(0,0/0,1),hud(0,"0",0),hud(0,true,1),
    hud(0,0,-1),hud(0,0,1e308),hud(0,0,0/0),
    {time=0,name="PFN HUD Alpha",params={1,0,"sineOut",hash}},
    {time=0,name="PFN HUD Alpha",params={1,0,"quadIn","unknown"}},
    {time=0,name="PFN HUD Alpha",params={1,0,"quadIn",hash,"extra"}}} do
    ctx.timeline = extractTimeline({pfnEvents={invalid,hud(0,0,0)}})
    ctx.counts = {eventsFailed=0,eventsFired=0}
    local ok, err = start({})
    assert(not ok and err and not pack.callbacks and not ctx.sourcePlayerAlpha)
    dispatchTimelineItem(ctx,ctx.timeline[1])
    assert(ctx.counts.eventsFailed==1 and ctx.counts.eventsFired==0 and ctx.rep.hudAlphaError)
    opacity(head,0.4)
end
''')

    def test_failed_setup_cancellation_results_and_retryable_stop(self):
        self.check('''
ctx.timeline = {hud(0,0,0)}
table.insert(globals.Notes,{strumLine=player})
assert(not start({}) and not pack.callbacks and not ctx.sourcePlayerAlpha)
table.remove(globals.Notes)
opacity(head,0.4)
assert(start({}))
opacity(head,0)
local state = ctx.sourcePlayerAlpha
activeCtx = {}
pack.callbacks.onUpdate()
opacity(head,0.4)
activeCtx = ctx
ctx.alive = false
LaneEffects.finish(ctx)
assert(next(state.owned)==nil)
opacity(receptor,0.4)
stop()
ctx.alive = true
assert(start({}))
opacity(head,0)
local set = head.offsets.set
head.offsets.set = function() error("failed to remove") end
assert(not pcall(restoreSourcePlayerAlpha,ctx))
opacity(head,0.4)
head.offsets.set = set
stop()
assert(not head.offsets.get("alpha",state.key))
''')

    @unittest.skipUnless(ORIGINALS.is_dir(), "Supplied Yerman charts are unavailable")
    def test_all_reviewed_yerman_cues_through_converter_and_renderer(self):
        audit = json.loads((lanes.ROOT / "docs/fidelity-audit.json").read_text(encoding="utf-8"))
        pack = next(pack for pack in audit["packs"] if pack["pack"] == "YermanImport")
        cases = []
        for song in pack["songs"]:
            for diff in song["difficulties"]:
                data = converter._read_json(ORIGINALS / pack["sourcePack"] / diff["sourceChart"])
                chart, _ = converter.convert_psych_chart(data, collection="yerman", script_hashes={HUD})
                events = [cue for cue in chart["pfnEvents"] if cue["name"] == "PFN HUD Alpha"]
                if events:
                    cases.append(events)
        self.assertEqual((len(cases), sum(map(len, cases))), (12, 26))
        self.check("local cases = " + literal(cases) + '''
for _, cues in cases do
    clock.timePosition = -1
    load({pfnEvents=cues})
    opacity(receptor,0.4)
    local previous = 1
    for _, cue in cues do
        local target, duration = cue.params[1], cue.params[2]*1000
        update(cue.time + duration/2)
        opacity(head,0.4*(previous*0.75 + target*0.25))
        update(cue.time + duration)
        opacity(bot,0.4*target)
        previous = target
    end
    stop()
end
''')
