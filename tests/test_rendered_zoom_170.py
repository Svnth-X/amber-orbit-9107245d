import hashlib
import json
import unittest

from converters import codename_to_afn as converter, yerman_effects as yerman
from tests import test_lane_effects_170 as lanes
from tests.test_camera_170 import MOD, actions


def literal(value):
    if isinstance(value, dict):
        return "{" + ",".join(f"[{json.dumps(k)}]={literal(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "{" + ",".join(map(literal, value)) + "}"
    return json.dumps(value)


@unittest.skipUnless(lanes.LUAU, "Local Luau CLI required")
class RenderedZoomTests(unittest.TestCase):
    def original(self, name):
        if not MOD.is_dir():
            self.skipTest("Supplied Yerman charts unavailable")
        path = MOD / "data" / name / f"{name}.json"
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(digest, yerman.CHART_YUH if name == "yuh" else yerman.CHART_12AM)
        hashes = {digest, yerman.H_HUD_BYE, yerman.H_CAMZOOM_CHANGE}
        if name == "yuh":
            hashes.add(yerman.H_FUEGOBG)
        else:
            hashes.update([yerman.H_STAGE_12AM, yerman.H_SONG_12AM])
        return converter.convert_psych_chart(json.loads(data), collection="yerman", script_hashes=hashes,
                                             stage_zoom=0.6 if name == "yuh" else 0.3)

    def check(self, chart, digest, assertions):
        track = {"renderedZoom": chart["renderedZoom"],
                 "timeline": [e for e in chart["pfnEvents"] if e["name"] in ("PFN HUD Alpha", "PFN Player Alpha")]}
        setup = lanes.block("\tctx.renderedZoom, ctx.zoomChartHash =", "\tctx.lanePlan =")
        lanes.LaneEffectsTests.check_luau(self, f"""
local decoded = {literal(track)}
local diffEntry = {{sourceSha256 = "{digest}"}}
{setup}
ctx.timeline = decoded.timeline
local world = {{zoom = 1.061, defaultZoom = 1.041667, cameraBeatZoom = 0.015}}
local hud = {{zoom = 1.08, defaultZoom = 1, cameraBeatZoom = 0.03}}
function globals.getCamera(name) return if name == "camGame" then world else hud end
""" + assertions)

    def test_yuh_all_cues_and_independent_pulse(self):
        chart, report = self.original("yuh")
        row = next(r for r in report["eventReport"] if r["name"] == "")
        self.assertEqual(row["deliveries"]["renderedZoom"], 35)
        self.assertEqual(sum(row["deliveries"].values()), 37)
        self.assertEqual(len(chart["renderedZoom"]), 35)
        self.assertEqual(actions(chart["song"]["events"], "Codename Camera Zoom"),
                         [(28000, [[True, 1.333333, "camGame", 4, "circ", "InOut", "direct", False, 1.041667], ""])])
        self.assertTrue(any(round(t, 3) == 69333.333 for t, _ in actions(chart["song"]["events"], "Add Camera Zoom")))
        self.check(chart, yerman.CHART_YUH, """
assert(start({}))
local callback = pack.callbacks
for i, cue in decoded.renderedZoom do
    if cue.op == "killTest" then
        world.zoom, hud.zoom = 1.12, 1.2
        update(cue.time + 0.001)
        near(world.zoom, 1.12)
        near(hud.zoom, 1.2)
        break
    end
    world.zoom, hud.zoom = 1.061, 1 + i/1000
    update(cue.time + 0.001)
    near(world.cameraBeatZoom, 0)
    near(hud.cameraBeatZoom, 0)
    local mid = cue.time + cue.seconds * 500
    update(mid)
    near(world.zoom, 1.061 + (1.0875 - 1.061) * 0.875)
    near(hud.zoom, 1 + i/1000 + 0.01305 * 0.875)
    clock.paused = true
    update(mid)
    near(hud.zoom, 1 + i/1000 + 0.01305 * 0.875)
    clock.paused = false
    update(cue.time + cue.seconds * 1000 + 0.001)
    near(world.zoom, 1.0875)
    near(hud.zoom, 1 + i/1000 + 0.01305)
    near(world.defaultZoom, 1.041667)
    near(hud.defaultZoom, 1)
    near(world.cameraBeatZoom, 0.015)
    near(hud.cameraBeatZoom, 0.03)
    assert(pack.callbacks == callback)
end
stop()
""")

    def test_midnight_preparation_chain_and_release(self):
        chart, _ = self.original("12am")
        self.assertEqual(len(chart["renderedZoom"]), 1)
        self.assertFalse(actions(chart["song"]["events"], "Codename Camera Zoom"))
        self.assertEqual(actions(chart["song"]["events"], "Set Camera Zoom"),
                         [(78367.347, [1.333333, 0]), (97959.184, [1, 0])])
        self.check(chart, yerman.CHART_12AM, """
ctx.phase = "preparing"
world.defaultZoom = 1
assert(start({}))
near(world.zoom, 0.5)
ctx.phase = "playing"
update(5000)
near(world.zoom, (0.5 + 1.333333)/2)
near(world.defaultZoom, 1)
world.defaultZoom = 1.05
update(10000)
near(world.zoom, 1.333333)
world.defaultZoom = 1.02
update(15000)
near(world.zoom, (1.333333 + 1.05)/2)
update(20000)
near(world.zoom, 1.05)
world.zoom = 1.11
update(78367)
near(world.zoom, 1.11)
near(world.defaultZoom, 1.02)
near(hud.zoom, 1.08)
stop()
""")

    def test_stop_replay_replacement_and_reduced_motion(self):
        chart, _ = self.original("yuh")
        self.check(chart, yerman.CHART_YUH, """
assert(start({}))
local stale = pack.callbacks
update(56940)
assert(world.zoom ~= 1.061)
ctx.reducedMotion = true
update(56941)
near(world.zoom, 1.061)
near(hud.zoom, 1.08)
near(world.cameraBeatZoom, 0.015)
ctx.reducedMotion = false
update(56945)
stop()
near(world.zoom, 1.061)
near(hud.zoom, 1.08)
near(hud.cameraBeatZoom, 0.03)
clock.timePosition = 0
assert(start({}))
update(56940)
local old = world
world = {zoom = 1.2, defaultZoom = 1, cameraBeatZoom = 0.04}
hud.cameraBeatZoom, hud.zoom = 0.07, 1.5
update(56941)
near(old.cameraBeatZoom, 0.015)
near(world.zoom, 1.2)
near(world.cameraBeatZoom, 0.04)
near(hud.cameraBeatZoom, 0.07)
near(hud.zoom, 1.5)
stop()
stale.onUpdate()
near(world.zoom, 1.2)
""")

    def test_cancel_mid_curve_finish_and_invalid_source(self):
        events = [[0, [["", "fadeHUD", ""], ["", "testZoom", ""]]], [50, [["", "killTest", ""]]]]
        chart, _ = converter.convert_psych_chart({"song": "fixture", "bpm": 135, "notes": [{}], "events": events},
            collection="yerman", script_hashes={yerman.CHART_YUH, yerman.H_FUEGOBG}, stage_zoom=0.6)
        self.check(chart, yerman.CHART_YUH, """
assert(start({}))
update(25)
near(world.zoom, 1.061 + (1.0875 - 1.061)*(1 - (1 - 25*9/1000)^3))
world.zoom = 1.14
update(50)
near(world.zoom, 1.14)
near(hud.cameraBeatZoom, 0.03)
update(500)
near(world.zoom, 1.14)
update(20)
near(hud.cameraBeatZoom, 0)
LaneEffects.finish(ctx)
near(hud.cameraBeatZoom, 0.03)
near(world.zoom, 1.14)
stop()
decoded.renderedZoom[1].sourceSha256 = "unreviewed"
assert(not pcall(start, {}))
assert(not pack.callbacks and not ctx.sourcePlayerAlpha)
near(world.zoom, 1.14)
""")
