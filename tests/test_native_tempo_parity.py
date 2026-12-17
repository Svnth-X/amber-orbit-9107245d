import copy
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "evidence/parity-wave2/pfn-v1028-20261217"
LUAU = shutil.which("luau")


def lua(value):
    if isinstance(value, dict):
        return "{" + ",".join("[" + json.dumps(str(k)) + "]=" + lua(v) for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "{" + ",".join(map(lua, value)) + "}"
    if value is None:
        return "nil"
    return json.dumps(value)


@unittest.skipUnless(LUAU, "Luau CLI is required")
class NativeTempoParityTests(unittest.TestCase):
    def run_native(self, body):
        conductor_path = CAPTURE / "Conductor-9cf7098a91b626d4228f9b4206625a47a84f88c129d0431b4b9bca000bb9f709.lua"
        conductor = conductor_path.read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(conductor_path.read_bytes()).hexdigest(), "9cf7098a91b626d4228f9b4206625a47a84f88c129d0431b4b9bca000bb9f709")
        conductor = conductor[conductor.index("local v = {"):]
        loader = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        helper = loader[loader.index("local function loadImportedSongWithTempo"):loader.index("local function buildChartSource")]
        client_path = CAPTURE / "client-c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a.lua"
        client = client_path.read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(client_path.read_bytes()).hexdigest(), "c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a")
        clock = client[client.index("                    for _ = 1, #conductor.BPMChangeMap do"):client.index("                    if v31 then", client.index("                    for _ = 1, #conductor.BPMChangeMap do"))]
        timing_path = CAPTURE / "TimeFunctions-b66f2d0baef31b751682223ad143c2e5a081485622a9f8ade27cfd5a4bac5f37.lua"
        timing = timing_path.read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(timing_path.read_bytes()).hexdigest(), "b66f2d0baef31b751682223ad143c2e5a081485622a9f8ade27cfd5a4bac5f37")
        timing_functions = timing[timing.index("function TimeFunctions.getBPMFromTime"):timing.index("function TimeFunctions.calculateSectionLength")]
        timing_functions += timing[timing.index("function TimeFunctions.getStepFromTime"):timing.index("function TimeFunctions.getChartSongLength")]
        fixture = "local Conductor = (function()\n" + conductor + "\nend)()\n" + helper + '''
local TimeFunctions = {}
local v = {Conductor = Conductor, lastBPMChange = {songTime = 0, stepTime = 0, bpm = 0}}
''' + timing_functions + '''
local function near(a, b) assert(math.abs(a - b) < 1e-7, tostring(a) .. " != " .. tostring(b)) end
local function nativeClock(conductor, position, last)
    local songPosition = position
    local lastBPMChange = last
    local characters = {}
    local characterModule = {}
    local function syncCharToBpm() end
    local function stepHit() end
''' + clock + '''
    return conductor.DecimalStep, lastBPMChange
end
local function context(load)
    return {alive = true, refs = {modules = {Conductor = Conductor}, loadSong = load}}
end
'''
        with tempfile.TemporaryDirectory(prefix="pfn-tempo-") as directory:
            path = Path(directory) / "tempo.luau"
            path.write_text(fixture + body, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_actual_15_charts_all_41_boundaries_and_preserved_native_fields(self):
        cases = []
        for manifest_path in sorted((ROOT / "build/rehearsal-packs").glob("*/manifest.json")):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for song in manifest["songs"]:
                for diff in song["difficulties"]:
                    chart_path = manifest_path.parent / diff["chart"]
                    chart = json.loads(chart_path.read_text(encoding="utf-8"))
                    changes = chart.get("bpmChanges", [])
                    if not any(row["startTime"] > 0 for row in changes):
                        continue
                    self.assertEqual(hashlib.sha256(chart_path.read_bytes()).hexdigest(), diff["sha256"])
                    cases.append({"id": manifest_path.parent.name + "/" + song["id"] + "/" + diff["id"],
                                  "chart": {"song": {"bpm": chart["song"]["bpm"], "timeSignature": chart["song"].get("timeSignature")},
                                            "bpmChanges": copy.deepcopy(changes)}})
        self.assertEqual(len(cases), 15)
        self.assertEqual(sum(c["startTime"] > 0 for case in cases for c in case["chart"]["bpmChanges"]), 41)
        self.run_native("local cases = " + lua(cases) + '''
local totalChanged, changedCharts, boundaries = 0, 0, 0
for _, case in ipairs(cases) do
    local chart = case.chart
    Conductor.init(chart.song.bpm)
    local baseline = Conductor.mapBPMChanges(chart)
    local before = {}
    for i, row in ipairs(baseline) do before[i] = table.clone(row) end
    local original = Conductor.mapBPMChanges
    local ctx = context(function(received)
        assert(received == chart)
        Conductor.init(chart.song.bpm)
        local result = Conductor.mapBPMChanges(chart)
        assert(result == Conductor.BPMChangeMap)
        -- This is the point before parseChart's later duplicate-note time lookups.
        local time, steps, length = 0, 0, Conductor.StepCrochet
        for _, row in ipairs(result) do
            steps += (row.songTime - time) / length
            near(row.stepTime, steps)
            near(TimeFunctions.getStepFromTime(row.songTime), steps)
            near(TimeFunctions.getStepFromTime(row.songTime + .0001), steps + .0001 / row.stepCrochet)
            time, length = row.songTime, row.stepCrochet
        end
        return result
    end)
    local rows = loadImportedSongWithTempo(ctx, chart)
    assert(Conductor.mapBPMChanges == original)
    local changed = 0
    for i, row in ipairs(rows) do
        if math.abs(row.stepTime - before[i].stepTime) > 1e-7 then changed += 1 end
        for key, value in pairs(before[i]) do
            if key ~= "stepTime" then assert(row[key] == value, key) end
        end
        for key in pairs(row) do assert(before[i][key] ~= nil) end
    end
    totalChanged += changed
    if changed > 0 then changedCharts += 1 end
    assert(ctx.tempoMapCorrections == changed)
    local last = {songTime = 0, stepTime = 0, bpm = chart.song.bpm}
    for _, row in ipairs(table.clone(rows)) do
        if row.songTime <= 0 then
            local _, nextLast = nativeClock(Conductor, 0, last)
            last = nextLast
            continue
        end
        local oldLength = Conductor.StepCrochet
        local previous = nativeClock(Conductor, row.songTime - .0001, last)
        near(previous, row.stepTime - .0001 / oldLength)
        local at, nextLast = nativeClock(Conductor, row.songTime, last)
        last = nextLast
        near(at, row.stepTime)
        local after = nativeClock(Conductor, row.songTime + .0001, last)
        near(after, row.stepTime + .0001 / row.stepCrochet)
        boundaries += 1
    end
end
assert(totalChanged == 26, tostring(totalChanged))
assert(changedCharts == 11, tostring(changedCharts))
assert(boundaries == 41, tostring(boundaries))
''')

    def test_zero_same_time_signature_fractional_steps_and_replay(self):
        self.run_native('''
local chart = {song = {bpm = 120, timeSignature = "3.5/8"}, bpmChanges = {
    {startTime = 0, bpm = 60, stepsPerBeat = 8, beatsPerMeasure = 3.5},
    {startTime = 250.5, bpm = 90},
    {startTime = 250.5, bpm = 180, stepsPerBeat = 4, beatsPerMeasure = 7},
    {startTime = 1000.25, bpm = 100}}}
local original = Conductor.mapBPMChanges
for _ = 1, 2 do
    local ctx = context(function()
        Conductor.init(120)
        return Conductor.mapBPMChanges(chart), nil, "tail"
    end)
    local rows, absent, tail = loadImportedSongWithTempo(ctx)
    assert(absent == nil and tail == "tail")
    near(rows[1].stepTime, 0)
    near(rows[2].stepTime, 250.5 / 125)
    near(rows[3].stepTime, rows[2].stepTime)
    near(rows[4].stepTime, 250.5 / 125 + (1000.25 - 250.5) / (15000 / 180))
    assert(rows[1].beatsPerMeasure == 3.5 and rows[1].stepsPerBeat == 8)
    assert(rows[3].beatsPerMeasure == 7 and rows[3].stepsPerBeat == 4)
    assert(Conductor.mapBPMChanges == original)
end
''')

    def test_load_error_later_owner_foreign_coroutine_and_native_section_branch(self):
        self.run_native('''
local original = Conductor.mapBPMChanges
local chart = {song = {bpm = 120}, bpmChanges = {{startTime = 1000, bpm = 60}, {startTime = 2000, bpm = 180}}}
local ctx = context(function()
    Conductor.init(120)
    Conductor.mapBPMChanges(chart)
    error("load failed")
end)
local ok, err = pcall(loadImportedSongWithTempo, ctx)
assert(not ok and string.find(err, "load failed") and Conductor.mapBPMChanges == original)
local later = function() return "later" end
ctx = context(function() Conductor.mapBPMChanges = later; error("replacement") end)
assert(not pcall(loadImportedSongWithTempo, ctx))
assert(Conductor.mapBPMChanges == later)
Conductor.mapBPMChanges = original
ctx = context(function()
    Conductor.init(120)
    ctx.alive = false
    local rows = Conductor.mapBPMChanges(chart)
    near(rows[2].stepTime, 16)
end)
loadImportedSongWithTempo(ctx)
assert(ctx.tempoMapCorrections == nil and Conductor.mapBPMChanges == original)
ctx = context(function()
    Conductor.init(120)
    local rows = Conductor.mapBPMChanges(chart)
    near(rows[2].stepTime, 12)
    Conductor.mapBPMChanges = later
    return rows
end)
loadImportedSongWithTempo(ctx)
assert(Conductor.mapBPMChanges == later)
Conductor.mapBPMChanges = original
ctx = context(function()
    local thread = coroutine.create(function()
        Conductor.init(120)
        local rows = Conductor.mapBPMChanges(chart)
        near(rows[2].stepTime, 16)
    end)
    assert(coroutine.resume(thread))
end)
loadImportedSongWithTempo(ctx)
assert(ctx.tempoMapCorrections == nil and Conductor.mapBPMChanges == original)
local sections = {song = {bpm = 120, notes = {
    {sectionBeats = 3.5}, {sectionBeats = 4, changeBPM = true, bpm = 60}}}}
ctx = context(function()
    Conductor.init(120)
    return Conductor.mapBPMChanges(sections)
end)
local rows = loadImportedSongWithTempo(ctx)
near(rows[1].stepTime, 14)
near(rows[1].songTime, 1750)
assert(ctx.tempoMapCorrections == nil)
''')

    def test_caller_scope_order_and_complete_loader_compilation(self):
        loader = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        load = loader.index("return loadImportedSongWithTempo(ctx,")
        self.assertLess(loader.index('rep.stage = "loading"'), load)
        self.assertLess(load, loader.index("rep.load_ok = okLoad"))
        self.assertNotIn("return refs.loadSong(", loader)
        client = (CAPTURE / "client-c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a.lua").read_text(encoding="utf-8")
        parse = client.index("function parseChart(p, p2, _, list)")
        mapped = client.index("modules.Conductor.mapBPMChanges(p)", parse)
        self.assertLess(mapped, client.index("addNotesFromChart(", mapped))
        delimiter = "="
        while "]" + delimiter + "]" in loader:
            delimiter += "="
        self.run_native("local fn, err = loadstring([" + delimiter + "[" + loader + "]" + delimiter + "])\nassert(fn, err)\n")


if __name__ == "__main__":
    unittest.main()
