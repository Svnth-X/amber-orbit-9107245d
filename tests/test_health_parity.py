import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from converters import codename_to_afn, stage_scenes


ROOT = Path(__file__).resolve().parents[1]
EXT = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted")
LUAU = shutil.which("luau")


def luau(value):
    if isinstance(value, dict):
        return "{" + ",".join("[" + json.dumps(k) + "]=" + luau(v) for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "{" + ",".join(map(luau, value)) + "}"
    return json.dumps(value)


class HealthProgramTests(unittest.TestCase):
    def test_all_113_source_routes_have_explicit_exported_health_decisions(self):
        manifests = sorted((ROOT / "build/rehearsal-packs").glob("*/manifest.json"))
        if len(manifests) != 14 or not EXT.is_dir():
            self.skipTest("Full original collection and baseline manifests required")
        expected_counts = {"AireMuertoImport": 4, "BwesweesImport": 1, "FrenemyImport": 20,
                           "GameoverseImport": 1, "ImportedMod": 8, "KoraImport": 4,
                           "MesmerizedImport": 1, "MikuImport": 1, "NocturnalImport": 1,
                           "OtherfloorImport": 6, "PibbyImport": 3, "SimpgirlImport": 5,
                           "YenImport": 25, "YermanImport": 33}
        decisions = {}
        fnf_baseline = json.loads((ROOT / "build/rehearsal-packs/ImportedMod/manifest.json").read_text(encoding="utf-8"))
        represented_fnf = {song["sourceName"] for song in fnf_baseline["songs"]}
        fnf_songs = ROOT / "FNFModTest (Uses Codename Engine)/songs"
        original_iterdir = Path.iterdir

        def represented_directories(path):
            entries = original_iterdir(path)
            return (entry for entry in entries if path != fnf_songs or not entry.is_dir() or entry.name in represented_fnf)

        with tempfile.TemporaryDirectory(prefix="pfn-health-matrix-") as directory:
            with patch.object(Path, "iterdir", represented_directories), \
                 patch.object(codename_to_afn, "_write_output") as write, \
                 patch.object(codename_to_afn, "_audio_for_song", return_value=[]), \
                 patch.object(codename_to_afn, "_psych_audio_for_song", return_value=[]), \
                 patch.object(codename_to_afn, "_stage_psych_icons", return_value=({}, {})), \
                 patch.object(codename_to_afn, "_crop_icon_frames", return_value={}), \
                 patch.object(codename_to_afn, "_aire_sprite_presentation", return_value=None), \
                 patch.object(codename_to_afn, "_apply_countdown_metadata", return_value=None), \
                 patch.object(codename_to_afn, "_attach_converted_cutscenes"), \
                 patch.object(stage_scenes, "build", side_effect=lambda *args, **kwargs: {"cues": []}), \
                 patch.object(stage_scenes, "gumball_scene", return_value={"cues": []}):
                for path in manifests:
                    baseline = json.loads(path.read_text(encoding="utf-8"))
                    source = EXT / baseline["provenance"]["sourcePack"]
                    if path.parent.name == "ImportedMod":
                        source = ROOT / "FNFModTest (Uses Codename Engine)"
                    elif path.parent.name == "KoraImport":
                        source = EXT / "Vs Kora"
                    self.assertTrue(source.is_dir(), str(source))
                    manifest = codename_to_afn.convert_pack(source, Path(directory) / path.parent.name, baseline["id"])
                    actual_keys = {(song["id"], diff["id"]) for song in manifest["songs"] for diff in song["difficulties"]}
                    baseline_keys = {(song["id"], diff["id"]) for song in baseline["songs"] for diff in song["difficulties"]}
                    self.assertEqual(actual_keys, baseline_keys, path.parent.name)
                    self.assertEqual(len(actual_keys), expected_counts[path.parent.name])
                    inventory_hashes = {entry["sha256"] for entry in manifest["scripts"]}
                    for song in manifest["songs"]:
                        for diff in song["difficulties"]:
                            health = diff["gameplay"]["health"]
                            self.assertEqual(health["version"], 1)
                            self.assertIsInstance(health["opponentHit"], list)
                            self.assertIsInstance(health["noteMiss"], list)
                            for handler in health["opponentHit"] + health["noteMiss"]:
                                self.assertIn(handler["sourceSha256"], inventory_hashes)
                            decisions[path.parent.name, song["id"], diff["id"]] = health
                self.assertEqual(write.call_count, 14)
            self.assertEqual(list(Path(directory).iterdir()), [])
        self.assertEqual(len(decisions), 113)
        self.assertEqual(sum(bool(h["opponentHit"]) and h.get("sourceOpponentIcon") != "sans" for h in decisions.values()), 38)
        self.assertEqual(sum(bool(h["noteMiss"]) for h in decisions.values()), 1)
        fnf = [h for key, h in decisions.items() if key[0] == "ImportedMod"]
        self.assertEqual(len(fnf), 8)
        self.assertTrue(all(h["opponentHit"][0]["sourceSha256"] == stage_scenes.H_FNF_DRAIN for h in fnf))
        self.assertEqual(sum(h["sourceOpponentIcon"] == "sans" for h in fnf), 1)
        self.assertEqual(decisions["ImportedMod", "snowed-in", "normal"]["sourceOpponentIcon"], "sans")
        for key, health in decisions.items():
            if key[0] in {"PibbyImport", "YermanImport"}:
                self.assertEqual(health["opponentHit"], [], key)

    def test_codename_report_always_exports_health_and_uses_integrated_steps(self):
        chart = {"codenameChart": True, "scrollSpeed": 1, "events": [
            {"time": 1000, "name": "BPM Change", "params": [60]}], "strumLines": [
            {"type": 0, "characters": ["fixture"], "notes": []},
            {"type": 1, "characters": ["bf"], "notes": []}]}
        _, report = codename_to_afn.convert_chart(chart, {"bpm": 120, "name": "fixture"})
        self.assertEqual(report["gameplay"]["health"], {"version": 1, "opponentHit": [], "noteMiss": []})
        _, report = codename_to_afn.convert_chart(chart, {"bpm": 120, "name": "fixture"},
                                                script_hashes={stage_scenes.H_SEBONE_DRAIN})
        self.assertEqual(report["gameplay"]["health"]["opponentHit"][0]["amounts"][0][0], 353000)

    def test_codename_pack_inventories_real_global_and_resolves_xml_exemption(self):
        mechanic = ROOT / "FNFModTest (Uses Codename Engine)/songs/healthmechanic.hx"
        if not mechanic.exists():
            self.skipTest("Original health source unavailable")
        chart = {"codenameChart": True, "scrollSpeed": 1, "events": [], "strumLines": [
            {"type": 0, "characters": ["friendly"], "notes": [{"time": 1000, "id": 0, "sLen": 0, "type": 0}]},
            {"type": 1, "characters": ["bf"], "notes": []}]}
        with tempfile.TemporaryDirectory(prefix="pfn-health-source-") as directory:
            source = Path(directory) / "source"
            charts = source / "songs/fixture/charts"
            chars = source / "data/characters"
            charts.mkdir(parents=True)
            chars.mkdir(parents=True)
            (source / "songs/healthmechanic.hx").write_bytes(mechanic.read_bytes())
            (charts / "normal.json").write_text(json.dumps(chart), encoding="utf-8")
            (source / "songs/fixture/meta.json").write_text(json.dumps({"bpm": 120, "name": "fixture", "icon": "wrong-ui-icon"}), encoding="utf-8")
            (chars / "friendly.xml").write_text('<character icon="sans"/>', encoding="utf-8")
            with patch.object(codename_to_afn, "_audio_for_song", return_value=[]), patch.object(codename_to_afn, "_write_output") as write:
                manifest = codename_to_afn.convert_pack(source, Path(directory) / "unwritten-output", "fixture")
            self.assertFalse((Path(directory) / "unwritten-output").exists())
            self.assertEqual(write.call_count, 1)
            difficulty = manifest["songs"][0]["difficulties"][0]
            health = difficulty["gameplay"]["health"]
            self.assertEqual(health["sourceOpponentIcon"], "sans")
            self.assertEqual(health["opponentHit"][0]["sourceSha256"], stage_scenes.H_FNF_DRAIN)
            inventory = {entry["path"]: entry for entry in manifest["scripts"]}
            self.assertEqual(inventory["songs/healthmechanic.hx"]["sha256"], stage_scenes.H_FNF_DRAIN)
            self.assertEqual(inventory["songs/healthmechanic.hx"]["status"], "not-executed")
            provenance = {entry["path"]: entry for entry in manifest["provenance"]["files"]}
            self.assertEqual(provenance["data/characters/friendly.xml"]["sha256"], hashlib.sha256((chars / "friendly.xml").read_bytes()).hexdigest())
            (source / "songs/healthmechanic.hx").write_text("changed bytes", encoding="utf-8")
            with patch.object(codename_to_afn, "_audio_for_song", return_value=[]), patch.object(codename_to_afn, "_write_output"):
                changed = codename_to_afn.convert_pack(source, Path(directory) / "unwritten-output", "fixture")
            self.assertEqual(changed["songs"][0]["difficulties"][0]["gameplay"]["health"]["opponentHit"], [])

    def test_original_source_hashes_and_conditions(self):
        sources = [
            (ROOT / "FNFModTest (Uses Codename Engine)/songs/healthmechanic.hx", stage_scenes.H_FNF_DRAIN, 'dad.xml.get("icon") != "sans"'),
            (EXT / "frenemy update possibly/scripts/hpdrain.lua", stage_scenes.H_FRENEMY_DRAIN, "health- 0.01"),
            (EXT / "FNF x Gameoverse/bin/mods/GameOverse/data/game-guardians/health drain.lua", stage_scenes.H_GUARDIANS_DRAIN, "addHealth(-0.01)"),
            (EXT / "nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/scripts/icons.lua", stage_scenes.H_NOCTURNAL_DRAIN, "if not isSustainNote then"),
            (EXT / "yen/assets/shared/data/sebone-conditioning/scripts/scream.lua", stage_scenes.H_SEBONE_DRAIN, "curStep == 1528"),
            (EXT / "yen/assets/shared/data/j-crisis/script.lua", stage_scenes.H_JCRISIS_MISS, 'getProperty("health") - 0.5'),
            (EXT / "yen/assets/shared/data/furdevil/script.lua", stage_scenes.yen_effects.H_FURDEVIL, "health - devilpower"),
            (EXT / "frenemy update possibly/data/Shatan/shatanScript.lua", stage_scenes.SHATAN, "health- 0.0045"),
            (EXT / "simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/scripts/stahenrule.stahen", stage_scenes.H_SIMPGIRL_DRAIN, 'songName == "Fanfire"'),
            (EXT / "otherfloor/bin/mods/otropiso april fools/data/romitoaethos/healthdrain.lua", "395bab4405c14971d1912907ec030d9a9287d0d9d36c818130d12faf91920797", "addHealth(-0.016)"),
        ]
        for path, expected, condition in sources:
            with self.subTest(path=path):
                if not path.exists():
                    self.skipTest("Original source collection unavailable")
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)
                self.assertIn(condition, path.read_text(encoding="utf-8-sig"))

    def test_explicit_no_drain_and_hash_gates(self):
        rules = stage_scenes.gameplay({"song": "Blueballed"}, set(), lambda s: s)
        self.assertEqual(rules["health"], {"version": 1, "opponentHit": [], "noteMiss": []})
        self.assertEqual(stage_scenes.health_program({}, {"wrong-hash"}, lambda s: s)["opponentHit"], [])
        self.assertEqual(stage_scenes.health_program({}, {stage_scenes.H_SEBONE_DRAIN}, lambda s: s)["opponentHit"][0]["amounts"], [[1416, .05], [1528, 0]])

    def test_asylum_uses_source_section_lengths_and_independent_conditions(self):
        song = {"notes": [{"sectionBeats": 3} for _ in range(138)]}
        handlers = stage_scenes.health_program(song, {"15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287"}, lambda s: s)["opponentHit"]
        self.assertEqual(handlers[0]["amounts"], [[0, .00425], [2176, 0]])
        self.assertEqual(handlers[1]["amounts"], [[1632, .05], [1644, 0]])
        self.assertEqual(handlers[2]["amounts"], [[1644, .007]])
        self.assertTrue(all(h["headsOnly"] and "stopThreshold" not in h for h in handlers))
        old_sections = {"notes": [{"sectionBeats": None, "lengthInSteps": 12} for _ in range(138)]}
        self.assertEqual(stage_scenes.health_program(old_sections, {"15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287"}, lambda s: s)["opponentHit"], handlers)

    def test_actual_asylum_section_boundaries(self):
        path = EXT / "yen/assets/shared/data/asylum/asylum-buck.json"
        if not path.exists():
            self.skipTest("Original Asylum chart unavailable")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        song = data["song"] if isinstance(data.get("song"), dict) else data
        handlers = stage_scenes.health_program(song, {"15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287"}, lambda s: s)["opponentHit"]
        self.assertEqual(handlers[1]["amounts"], [[2176, .05], [2192, 0]])
        self.assertEqual(handlers[2]["amounts"], [[2192, .007]])

    def test_simpgirl_source_fanfire_exemption(self):
        digest = "4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5"
        self.assertEqual(stage_scenes.health_program({"song": "Fanfire"}, {digest}, lambda s: s)["opponentHit"], [])

    def test_timed_health_original_routes_and_tempo_changes(self):
        if not EXT.is_dir():
            self.skipTest("Original Psych charts unavailable")
        frenemy = EXT / "frenemy update possibly"
        global_hash = hashlib.sha256((frenemy / "scripts/hpdrain.lua").read_bytes()).hexdigest()
        for directory, filename in (("Shatan", "shatan"), ("Shatan", "shatan-raffi"), ("Shatanr", "shatanr-raffi")):
            with self.subTest(chart=filename):
                folder = frenemy / "data" / directory
                digest = hashlib.sha256((folder / "shatanScript.lua").read_bytes()).hexdigest()
                data = json.loads((folder / f"{filename}.json").read_text(encoding="utf-8-sig"))
                _, report = codename_to_afn.convert_psych_chart(data, script_hashes={digest, global_hash})
                rules = report["gameplay"]
                health = rules["health"]
                self.assertNotIn("resetHealth", rules)
                self.assertNotIn("unhandled", health)
                self.assertNotIn("gainGate", health)
                self.assertEqual([hit["sourceSha256"] for hit in health["opponentHit"]], [global_hash, digest, digest])
                for key in ("updateDrain", "stepReset", "beatAssignment"):
                    self.assertEqual(health[key]["sourceSha256"], digest)
                self.assertEqual(health["updateDrain"]["startMs"], 55141.953)
                self.assertAlmostEqual(health["updateDrain"]["endMs"], 139476.73, places=2)
                self.assertEqual([w[0] for w in health["stepReset"]["windows"]], [42857.143, 99371.467])
                windows = health["beatAssignment"]["windows"]
                self.assertEqual(len(windows), 59)
                self.assertEqual(windows[0][0], 120845.151)
                self.assertAlmostEqual(windows[-1][0], 139160.94, places=2)
                self.assertAlmostEqual(windows[0][1] - windows[0][0], 15000 / 190, places=2)
        folder = EXT / "yen/assets/shared/data/furdevil"
        digest = hashlib.sha256((folder / "script.lua").read_bytes()).hexdigest()
        data = json.loads((folder / "furdevil-buck.json").read_text(encoding="utf-8-sig"))
        _, report = codename_to_afn.convert_psych_chart(data, script_hashes={digest})
        health = report["gameplay"]["health"]
        self.assertEqual(health["gainGate"]["sourceSha256"], digest)
        self.assertEqual(health["gainGate"]["domain"], [[52800, True], [104000, False], [148800, True]])
        self.assertNotIn("updateDrain", health)

    def test_timed_health_requires_reviewed_bytes_even_for_named_charts(self):
        for name in ("Shatan", "Shatanr", "Furdevil"):
            data = {"song": {"song": name, "bpm": 140, "notes": [{"sectionNotes": []}]}}
            _, report = codename_to_afn.convert_psych_chart(data, script_hashes={"other", stage_scenes.yen_effects.H_FURDEVIL_MIDDLE})
            self.assertEqual(report["gameplay"]["health"], {"version": 1, "opponentHit": [], "noteMiss": []})


@unittest.skipUnless(LUAU, "Luau CLI is required")
class HealthRuntimeTests(unittest.TestCase):
    def test_chart_heads_are_counted_without_synthetic_health_penalty(self):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        timeline = source[source.index("local function extractTimeline"):source.index("local function opponentIsSans")]
        dispatch = source[source.index("local function dispatchTimelineItem"):source.index("local function schedulerLoop")]
        script = timeline + dispatch + '''
local row = {1000, 0, 2000, "Normal"}
local items, info = extractTimeline({song = {notes = {{mustHitSection = false, sectionNotes = {row}}}}})
assert(info.opponentNotes == 1 and #items == 0)
assert(row[1] == 1000 and row[2] == 0 and row[3] == 2000 and row[4] == "Normal")
dispatchTimelineItem({counts = {}}, {kind = "oppHit"})
'''
        with tempfile.TemporaryDirectory(prefix="pfn-health-") as directory:
            path = Path(directory) / "timeline.luau"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def run_health(self, program, assertions, *, legacy="nil"):
        source = (ROOT / "runtime/fnfmodtest_loader.luau").read_text(encoding="utf-8")
        values = source[source.index("local function gameplayValue"):source.index("local function showCustardFeedback")]
        callbacks = source[source.index("local function restoreGameplayHealth"):source.index("local function psychCharacterSide")]
        fixture = '''
local function nowMs(ctx) return ctx.clock end
local task = {defer = function() end}
local pack = {_calls = {}, _registeredFuncs = {}}
function pack:add(callbacks) self.callbacks = callbacks end
local found = true
local function upvalueValues() return if found then {pack} else {} end
local function spriteAnimationName() return nil end
local function playSpriteAnimation() end
local stats = {currentHealth = 1, allowHealthDrain = true, forceHealthDrain = true}
local globals = {goodHit = function() end,
    getHealthStats = function() return stats end,
    setHealth = function(value) stats.currentHealth = value end}
local ctx = {alive = true, clock = 0, refs = {globals = globals, modules = {}},
    gameplay = {}, pendingGains = {}}
'''
        fixture += "ctx.gameplay.health = " + luau(program) + "\nctx.gameplay.drain = " + legacy + "\n"
        fixture += values + callbacks + "\n" + assertions
        with tempfile.TemporaryDirectory(prefix="pfn-health-") as directory:
            path = Path(directory) / "health.luau"
            path.write_text(fixture, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def program(self, *hashes, song=None):
        return stage_scenes.health_program(song or {}, set(hashes), lambda s: s)

    def timed_program(self, *hashes):
        rules = stage_scenes.gameplay({}, set(hashes), lambda step: step)
        codename_to_afn._psych_health_updates(rules, set(hashes), lambda step: step)
        return rules["health"]

    def test_timed_health_shatan_update_phase_threshold_resets_and_rewind(self):
        self.run_health(self.timed_program(stage_scenes.SHATAN, stage_scenes.H_FRENEMY_DRAIN), '''
ctx.phase = "playing"
globals.songPlayer = {paused = false}
assert(attachGameplayCallbacks(ctx))
local function update(step, expected)
    ctx.clock = step
    SongHealth.update(ctx)
    assert(math.abs(stats.currentHealth - expected) < 1e-10, tostring(step) .. " got " .. stats.currentHealth)
end
for _, rate in ipairs({.5, 1, 2}) do
    ctx.rate = rate
    stats.currentHealth = .3
    update(399.9, .3)
    update(400, .3)
    update(400.1, 1)
    pack.callbacks.onOpponentNoteHit({})
    assert(math.abs(stats.currentHealth - .975) < 1e-10)
    update(400.4, 1)
    update(401, 1)
    stats.currentHealth = .3
    update(514.9, .3)
    update(515, .3)
    update(515.2, .2997)
    update(515.3, .2994)
    globals.songPlayer.paused = true
    pack.callbacks.onOpponentNoteHit({})
    update(515.3, .2994)
    globals.songPlayer.paused = false
    update(516, .2991)
    stats.currentHealth = .0501
    update(517, .0498)
    update(518, .0498)
    stats.currentHealth = .05
    update(1023, .05)
    update(1025, .05)
    update(1024, 1)
    pack.callbacks.onOpponentNoteHit({})
    update(1024.5, 1)
    update(1025, 1)
    update(1531.9, .9997)
    update(1532, .9994)
    update(1532.1, .9994)
    ctx.alive = false
    update(515, .9994)
    ctx.alive = true
    update(-1, .9994)
    assert(ctx.healthFrame == nil)
end
stats.currentHealth = .27
update(400, 1)
globals.songPlayer.paused = true
update(900, 1)
globals.songPlayer.paused = false
stats.currentHealth = .27
update(900.1, .2697)
restoreGameplayHealth(ctx)
assert(ctx.healthFrame == nil)
''')

    def test_timed_health_shatan_one_roll_per_observed_beat_after_update(self):
        self.run_health(self.timed_program(stage_scenes.SHATAN), '''
ctx.phase = "playing"
local rolls = 0
ctx.healthFrame = {random = function()
    rolls += 1
    return if rolls == 1 then 0 else .99999
end}
for step = 1292, 1532 do
    ctx.clock = step
    SongHealth.update(ctx)
    if step % 4 == 0 and step > 1292 and step < 1530 then
        assert(stats.currentHealth == (if rolls == 1 then .5 else 1.49999))
    end
    local before = stats.currentHealth
    ctx.clock += .2
    SongHealth.update(ctx)
    if step < 1532 then assert(math.abs(stats.currentHealth - (before - .0003)) < 1e-10) end
end
assert(rolls == 59)
ctx.clock = 1292
SongHealth.update(ctx)
ctx.clock = 1296
SongHealth.update(ctx)
assert(rolls == 59, "the beat callback still sees the previously published step")
ctx.clock = 1295
SongHealth.update(ctx)
ctx.clock = 1297
SongHealth.update(ctx)
assert(rolls == 59, "missed beat steps cannot roll retroactively")
ctx.clock = 1300
SongHealth.update(ctx)
assert(rolls == 60)
ctx.clock = 1300.1
SongHealth.update(ctx)
assert(rolls == 60)
''')

    def test_timed_health_furdevil_samples_gain_once_and_preserves_damage(self):
        self.run_health(self.timed_program(stage_scenes.yen_effects.H_FURDEVIL), '''
ctx.phase = "playing"
ctx.gameplay.gainLimit = {{528,.2},{1040,2},{1488,.2}}
assert(attachGameplayCallbacks(ctx))
local function update(step)
    ctx.clock = step
    SongHealth.update(ctx)
end
local function hit(amount, expected)
    local note = {shouldBeHitted = true, hitHealth = amount}
    pack.callbacks.onPlayerNoteHit(note)
    assert(note.hitHealth == expected, tostring(ctx.clock) .. " got " .. note.hitHealth)
    stats.currentHealth += note.hitHealth
    pack.callbacks.onPlayerNoteHitPost(note)
    assert(note.hitHealth == amount and ctx.pendingGains[note] == nil)
end
update(527.9)
update(528)
hit(.03, .03)
update(528.1)
hit(.03, 0)
stats.currentHealth = .199
hit(.03, 0)
update(529)
hit(.03, .03)
hit(.03, .03)
update(530)
hit(.03, 0)
hit(-.1, -.1)
stats.currentHealth = .2
update(531)
hit(.03, .03)
update(1040)
hit(.03, 0)
update(1040.1)
stats.currentHealth = 2.1
hit(.03, .03)
update(1488)
hit(.03, .03)
update(1488.1)
hit(.03, 0)
update(10)
hit(.03, .03)
for _, row in ipairs({{527.9,.007},{528,0},{1039,0},{1040,.007},{1296,.025},{1424,.007},{1488,0}}) do
    stats.currentHealth = .101
    ctx.clock = row[1]
    pack.callbacks.onOpponentNoteHit({sustainNote = true})
    assert(math.abs(stats.currentHealth - (.101 - row[2])) < 1e-10)
end
restoreGameplayHealth(ctx)
assert(ctx.healthFrame == nil)
''')

    def test_timed_health_rehearsal_pause_seek_replay_and_clocked_hits(self):
        source = (ROOT / "runtime/StageRehearsal.client.luau").read_text(encoding="utf-8")
        arithmetic = source[source.index("local SongHealth = {}"):source.index("local function miss(")]
        seek = source[source.index("local function seek("):source.index("local function cueSound(")]
        tick = source[source.index("local function tickNotes("):source.index("    local positions={}", source.index("local function tickNotes("))]
        shatan = self.timed_program(stage_scenes.SHATAN, stage_scenes.H_FRENEMY_DRAIN)
        furdevil = self.timed_program(stage_scenes.yen_effects.H_FURDEVIL)
        fixture = "local shatan, furdevil = " + luau(shatan) + ", " + luau(furdevil) + '''
local track = {gameplay = {health = shatan}, scene = {}, stacked = {}, notes = {{400,0,0,0}}}
local health, hits, misses, judge, first, pos, preroll, lastReset = 1,0,0,1,1,0,100,-1
local paused, finished, hitWindow = true, false, 145
local holds, hitUntil, taken, back, viewport = {}, {}, {}, {}, {}
local gui = {SetAttribute = function() end}
local audio = {TimeLength = 2, Stop = function() end, Play = function() end}
local function get(_, _, default) return default end
local function showRoom() end
''' + arithmetic + seek + tick + '''
end
local function update(ms, expected)
    pos = ms
    tickNotes(ms, 150, 1, 0)
    assert(math.abs(health - expected) < 1e-10, tostring(ms) .. " got " .. health)
end
seek(400)
update(400, 1)
assert(first == 1)
paused = false
update(400, .975)
update(400.1, 1)
track.notes = {}
seek(515)
update(515.1, .9997)
paused = true
update(515.1, .9997)
seek(1295.9)
update(1295.9, 1)
paused = false
healthFrame.random = function() return .25 end
update(1296, .75)
update(1296.1, .7497)
seek(1300.2)
update(1300.3, .9997)
seek(-10)
update(-10, 1)
update(0, 1)
seek(1295.9)
healthFrame.random = function() return .9 end
update(1296, 1.4)
track.gameplay.health = furdevil
track.notes = {{527.9,0,0,0}}
seek(527.9)
update(528, 1)
update(528.1, 1)
SongHealth.gain(527.9)
assert(health == 1)
health = .199
update(529, .199)
SongHealth.gain(529)
SongHealth.gain(529)
update(529.1, .259)
SongHealth.gain(529)
assert(math.abs(health - .259) < 1e-10)
track.notes = {}
seek(1041)
SongHealth.gain(1039.9)
update(1041, 1.03)
seek(1489)
SongHealth.gain(1487)
update(1489, 1)
'''
        with tempfile.TemporaryDirectory(prefix="pfn-health-rehearsal-") as directory:
            path = Path(directory) / "rehearsal.luau"
            path.write_text(fixture, encoding="utf-8")
            result = subprocess.run([LUAU, str(path)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_nocturnal_heads_threshold_undershoot_and_rate_independence(self):
        self.run_health(self.program(stage_scenes.H_NOCTURNAL_DRAIN), '''
assert(attachGameplayCallbacks(ctx))
assert(ctx.healthCallbacksRequired and not stats.allowHealthDrain)
for _, rate in ipairs({0.5, 1, 2}) do
    ctx.rate = rate
    stats.currentHealth = 0.251
    pack.callbacks.onOpponentNoteHit({sustainNote = true})
    assert(stats.currentHealth == 0.251)
    pack.callbacks.onOpponentNoteHit({playAnim = false})
    assert(math.abs(stats.currentHealth - 0.232) < 1e-10)
    stats.currentHealth = 0.25
    pack.callbacks.onOpponentNoteHit({})
    assert(stats.currentHealth == 0.25)
end
''')

    def test_existing_sources_subtract_full_amount_and_preserve_negative_hit_health(self):
        cases = [
            (stage_scenes.yen_effects.H_FURDEVIL, 1296, .101, .025),
            (stage_scenes.H_SIMPGIRL_DRAIN, 0, .101, .01),
            ("395bab4405c14971d1912907ec030d9a9287d0d9d36c818130d12faf91920797", 0, .151, .016),
        ]
        for digest, clock, start, amount in cases:
            self.run_health(self.program(digest), '''
ctx.gameplay.gainLimit = {{0, .2}}
assert(attachGameplayCallbacks(ctx))
ctx.clock = CLOCK
stats.currentHealth = START
pack.callbacks.onOpponentNoteHit({sustainNote = true, playAnim = false})
assert(math.abs(stats.currentHealth - (START - AMOUNT)) < 1e-10)
stats.currentHealth = 1
local hurt = {hitHealth = -.1}
pack.callbacks.onPlayerNoteHit(hurt)
assert(hurt.hitHealth == -.1)
'''.replace("CLOCK", str(clock)).replace("START", str(start)).replace("AMOUNT", str(amount)))

    def test_additive_shatan_checks_each_threshold_and_note_type(self):
        self.run_health(self.program(stage_scenes.H_FRENEMY_DRAIN, stage_scenes.SHATAN), '''
assert(attachGameplayCallbacks(ctx))
ctx.clock = 515
pack.callbacks.onOpponentNoteHit({})
assert(math.abs(stats.currentHealth - 0.9705) < 1e-10)
stats.currentHealth = 0.071
pack.callbacks.onOpponentNoteHit({sustainNote = true})
assert(math.abs(stats.currentHealth - 0.046) < 1e-10)
stats.currentHealth = 1
pack.callbacks.onOpponentNoteHit({rawData = {0, 0, 0, "No Animation"}})
assert(stats.currentHealth == 0.99)
ctx.clock = 399
stats.currentHealth = 1
pack.callbacks.onOpponentNoteHit({})
assert(stats.currentHealth == 0.99)
''')

    def test_asylum_head_damage_can_be_lethal(self):
        self.run_health(self.program("15b65c932b05ef4e63cd75e614ff27994fae4b309793248d4902b77994e44287", song={"notes": [{} for _ in range(138)]}), '''
assert(attachGameplayCallbacks(ctx))
for _, row in ipairs({{2175, .00425}, {2176, .05}, {2192, .007}}) do
    ctx.clock = row[1]
    stats.currentHealth = 0.002
    pack.callbacks.onOpponentNoteHit({sustainNote = true})
    assert(stats.currentHealth == 0.002)
    pack.callbacks.onOpponentNoteHit({})
    assert(math.abs(stats.currentHealth - (0.002 - row[2])) < 1e-10)
end
''')

    def test_sebone_boundaries_and_jcrisis_extra_miss(self):
        self.run_health(self.program(stage_scenes.H_SEBONE_DRAIN, stage_scenes.H_JCRISIS_MISS), '''
assert(attachGameplayCallbacks(ctx))
for _, row in ipairs({{1415, 0}, {1416, .05}, {1527, .05}, {1528, 0}}) do
    ctx.clock = row[1]
    stats.currentHealth = .101
    pack.callbacks.onOpponentNoteHit({sustainNote = true})
    assert(math.abs(stats.currentHealth - (.101 - row[2])) < 1e-10)
end
stats.currentHealth = 1
pack.callbacks.onNoteMiss({})
pack.callbacks.onNoteMiss({sustainNote = true})
assert(stats.currentHealth == 0)
assert(pack.callbacks.onGhostMiss == nil)
ctx.alive = false
pack.callbacks.onNoteMiss({})
assert(stats.currentHealth == 0)
''')

    def test_empty_health_owns_native_drain_and_restores_only_owned_state(self):
        self.run_health(self.program(), '''
assert(attachGameplayCallbacks(ctx))
assert(not ctx.healthCallbacksRequired and not stats.allowHealthDrain)
pack.callbacks.onOpponentNoteHit({})
assert(stats.currentHealth == 1)
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain)
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain)
assert(attachGameplayCallbacks(ctx))
local replaced = stats
stats = {currentHealth = 1, allowHealthDrain = true}
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain and replaced.allowHealthDrain == false)
assert(attachGameplayCallbacks(ctx))
stats.allowHealthDrain = "later-owner"
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain == "later-owner")
''', legacy="{{0, .03, .2}}")

    def test_missing_and_partially_registered_pack_preserve_cleanup(self):
        self.run_health(self.program(stage_scenes.H_GUARDIANS_DRAIN), '''
found = false
assert(not attachGameplayCallbacks(ctx))
assert(ctx.healthCallbacksRequired and not stats.allowHealthDrain)
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain)
found = true
pack.add = function(self, callbacks) self.callbacks = callbacks; error("partial add") end
local ok = pcall(attachGameplayCallbacks, ctx)
assert(not ok and ctx.gameplayPack == pack and ctx.gameplayCallbacks == pack.callbacks)
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain)
''')

    def test_empty_program_suppresses_native_drain_without_pack_or_setter(self):
        self.run_health(self.program(), '''
found = false
globals.setHealth = nil
assert(not attachGameplayCallbacks(ctx))
assert(not ctx.healthCallbacksRequired and not stats.allowHealthDrain)
restoreGameplayHealth(ctx)
assert(stats.allowHealthDrain)
''')

    def test_fnf_sans_gate_and_guardians_amount(self):
        for digest, amount in [(stage_scenes.H_FNF_DRAIN, .03), (stage_scenes.H_GUARDIANS_DRAIN, .01)]:
            self.run_health(self.program(digest), '''
assert(attachGameplayCallbacks(ctx))
stats.currentHealth = .201
pack.callbacks.onOpponentNoteHit({sustainNote = true})
assert(math.abs(stats.currentHealth - (.201 - AMOUNT)) < 1e-10)
stats.currentHealth = .2
pack.callbacks.onOpponentNoteHit({})
assert(stats.currentHealth == .2)
'''.replace("AMOUNT", str(amount)))
        self.run_health(self.program(stage_scenes.H_FNF_DRAIN), '''
ctx.opponentSans = true
assert(attachGameplayCallbacks(ctx))
pack.callbacks.onOpponentNoteHit({})
assert(stats.currentHealth == 1 and not stats.allowHealthDrain)
''')

    def test_fnf_xml_value_overrides_guessed_ui_icon_with_source_case(self):
        for icon, guessed, expected in [("sans", False, 1), ("Sans", True, .97), ("", True, .97)]:
            program = self.program(stage_scenes.H_FNF_DRAIN)
            program["sourceOpponentIcon"] = icon
            self.run_health(program, '''
ctx.opponentSans = GUESSED
assert(attachGameplayCallbacks(ctx))
pack.callbacks.onOpponentNoteHit({})
assert(math.abs(stats.currentHealth - EXPECTED) < 1e-10)
'''.replace("GUESSED", luau(guessed)).replace("EXPECTED", str(expected)))

    def test_gain_limit_matches_native_miss_conjunction_for_mixed_flags(self):
        self.run_health(self.program(), '''
ctx.gameplay.gainLimit={{0,.2}}
assert(attachGameplayCallbacks(ctx))
for _,flags in ipairs({{true,false},{true,true},{false,false},{false,true}})do
    local note={shouldBeHitted=flags[1],hitCausesMiss=flags[2],hitHealth=.04}
    local nativeMiss=not note.shouldBeHitted and note.hitCausesMiss
    stats.currentHealth=1
    pack.callbacks.onPlayerNoteHit(note)
    assert(note.hitHealth==(if nativeMiss then .04 else 0))
    pack.callbacks.onPlayerNoteHitPost(note)
    assert(note.hitHealth==.04)
    note.hitHealth=-.1
    pack.callbacks.onPlayerNoteHit(note)
    assert(note.hitHealth==-.1 and ctx.pendingGains[note]==nil)
end
''')


if __name__ == "__main__":
    unittest.main()
