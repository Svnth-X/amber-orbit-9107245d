import copy
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from converters import codename_to_afn as converter
from converters import stage_scenes


ROOT = Path(__file__).resolve().parents[1]
EXT = Path('C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted')
LUAU = shutil.which('luau')


def lua(value):
    if isinstance(value, dict):
        return '{' + ','.join('[' + json.dumps(k) + ']=' + lua(v) for k, v in value.items()) + '}'
    if isinstance(value, list):
        return '{' + ','.join(map(lua, value)) + '}'
    if value is None:
        return 'nil'
    return json.dumps(value)


def memory_pack(source, mod_id):
    with tempfile.TemporaryDirectory(prefix='pfn-difficulty-') as directory, \
         patch.object(converter, '_write_output') as write, \
         patch.object(converter, '_psych_audio_for_song', return_value=[]), \
         patch.object(converter, '_stage_psych_icons', return_value=({}, {})), \
         patch.object(converter, '_attach_converted_cutscenes'), \
         patch.object(stage_scenes, 'build', side_effect=lambda *args, **kwargs: {'cues': []}):
        result = converter.convert_pack(source, Path(directory) / 'output', mod_id.lower())
        assert write.call_count == 1
        assert list(Path(directory).iterdir()) == []
        return result


@unittest.skipUnless(EXT.is_dir(), 'Supplied source collection is required')
class DifficultyConverterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.yen = memory_pack(EXT / 'yen', 'YenImport')
        cls.frenemy = memory_pack(EXT / 'frenemy update possibly', 'FrenemyImport')

    def test_actual_yen_resource_pairs_countdowns_and_composers(self):
        songs = {s['id']: s for s in self.yen['songs']}
        retained_composers = 0
        self.assertIn('countdown', self.yen)
        for song_id, expected in {
            'sebone-conditioning': {'buck': True, 'old': False},
            'raevejagt': {'buck': True, 'remix': True},
            'friedrice': {'buck': False, 'old': False},
            'sweet-business': {'buck': False, 'old': False},
            'real-gold': {'buck': False, 'null': False},
        }.items():
            song = songs[song_id]
            self.assertNotIn('countdown', song)
            actual = {d['id']: d['countdown']['skip'] for d in song['difficulties']}
            self.assertEqual(actual, expected, song_id)
        remix = next(d for d in songs['raevejagt']['difficulties'] if d['id'] == 'remix')
        self.assertEqual(remix['countdown']['source'], 'data/raevejagt-remix/script.lua')
        self.assertEqual(remix['countdown']['sourceSha256'], converter.COUNTDOWN_SKIP_SHA256[remix['countdown']['source']])
        for song in self.yen['songs']:
            composers = []
            for diff in song['difficulties']:
                source = EXT / 'yen' / diff['source']
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), diff['sourceSha256'])
                obj = converter._psych_song(json.loads(source.read_text(encoding='utf-8-sig')))
                composer = obj.get('composer')
                if isinstance(composer, str) and composer.strip():
                    self.assertEqual(diff['composer'], composer)
                    self.assertEqual(diff['artist'], composer)
                    composers.append(composer)
                    retained_composers += 1
                self.assertEqual(diff['title'], obj['song'])
            if len(set(d['artist'] for d in song['difficulties'])) > 1:
                self.assertEqual(song['artist'], self.yen['artist'])
        self.assertEqual(songs['raevejagt']['artist'], 'Unknown artist')
        self.assertEqual(songs['sweet-business']['artist'], 'Unknown artist')
        self.assertEqual(songs['sebone-conditioning']['artist'], 'Honebana')
        self.assertEqual(retained_composers, 23)

    def test_frenemy_base_and_raffi_bindings_keep_their_own_skips(self):
        for song in self.frenemy['songs']:
            for diff in song['difficulties']:
                expected = song['id'] in {'shatan', 'shatanr', 'shelixir', 'shelixirr'}
                self.assertEqual(diff['countdown']['skip'], expected, (song['id'], diff['id']))

    def test_all_prior_skip_scripts_are_hash_verified_from_supplied_sources(self):
        packs = ROOT / 'build/rehearsal-packs'
        if not packs.exists():
            self.skipTest('Local rehearsal packs required for prior countdown bindings; see tests/README.md')
        checked = 0
        for path in sorted(packs.glob('*/manifest.json')):
            baseline = json.loads(path.read_text(encoding='utf-8'))
            source = EXT / baseline['provenance']['sourcePack']
            for song in baseline['songs']:
                old = song.get('countdown')
                if not old or not old.get('skip'):
                    continue
                matches = [s for s in baseline['scripts'] if s['path'].casefold().endswith('/' + old['source'].casefold())
                           or s['path'].casefold() == old['source'].casefold()]
                self.assertEqual(len(matches), 1)
                script = source / matches[0]['path']
                self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), converter.COUNTDOWN_SKIP_SHA256[old['source']])
                sources = converter._Sources(source)
                digest = sources.add(script)['sha256']
                relative_root = script.relative_to(source).as_posix()[:-len(old['source'])].rstrip('/')
                source_root = source / relative_root
                skip_key = next(key for key, mapping in converter.COUNTDOWN_SKIP_SCRIPTS.items()
                                if old['source'] in mapping.values())
                resource = next(key for key, reason in converter.COUNTDOWN_SKIP_SCRIPTS[skip_key].items()
                                if reason == old['source'])
                hashes = {digest}
                if song['id'] == 'sebone-conditioning':
                    hashes.add(sources.add(source_root / 'data/sebone-conditioning/script.lua')['sha256'])
                    hashes.add(converter.yen_effects.CHART_SEBONE_BUCK)
                catalog = [{'id': song['id'], 'difficulties': [{'id': 'buck', 'chart': 'fixture'}]}]
                with patch.object(converter, '_stage_static_countdown', return_value=None):
                    converter._apply_countdown_metadata(catalog, source, {}, sources, skip_key=skip_key,
                        source_root=source_root, difficulty_bindings={'fixture': {'resource': resource, 'hashes': hashes}})
                self.assertTrue(catalog[0]['difficulties'][0]['countdown']['skip'], song['id'])
                checked += 1
        self.assertEqual(checked, 29)

    def test_changed_or_inapplicable_script_does_not_authorize_skip(self):
        source_root = EXT / 'yen/assets/shared'
        sources = converter._Sources(EXT / 'yen')
        reason = 'data/sebone-conditioning/scripts/scream.lua'
        sources.add(source_root / reason)
        dispatcher = source_root / 'data/sebone-conditioning/script.lua'
        dispatcher_hash = sources.add(dispatcher)['sha256']
        cue_hash = converter.COUNTDOWN_SKIP_SHA256[reason]
        for diff_id, hashes, expected in [
            ('buck', {cue_hash, dispatcher_hash, converter.yen_effects.CHART_SEBONE_BUCK}, True),
            ('old', {cue_hash, dispatcher_hash, converter.yen_effects.CHART_SEBONE_BUCK}, False),
            ('buck', {cue_hash, converter.yen_effects.CHART_SEBONE_BUCK}, False),
            ('buck', {'changed', dispatcher_hash, converter.yen_effects.CHART_SEBONE_BUCK}, False),
        ]:
            catalog = [{'id': 'sebone-conditioning', 'difficulties': [{'id': diff_id, 'chart': 'fixture'}]}]
            with patch.object(converter, '_stage_static_countdown', return_value=None):
                converter._apply_countdown_metadata(catalog, sources.root, {}, sources, skip_key='yen',
                    source_root=source_root, difficulty_bindings={'fixture': {'resource': 'sebone-conditioning', 'hashes': hashes}})
            diff = catalog[0]['difficulties'][0]
            self.assertEqual(diff['countdown']['skip'], expected)
            self.assertEqual(bool(diff.get('warnings')), not expected)

    def test_chart_retains_exact_composer_without_changing_notes(self):
        song = {'song': 'Fixture Old', 'bpm': 120, 'speed': 2, 'composer': 'Remix By Somebody',
                'notes': [{'mustHitSection': False, 'sectionNotes': [[100, 0, 250]]}]}
        original = copy.deepcopy(song)
        chart, _ = converter.convert_psych_chart({'song': song})
        self.assertEqual(chart['song']['composer'], song['composer'])
        self.assertEqual(chart['song']['title'], 'Fixture Old')
        self.assertEqual(song, original)


@unittest.skipUnless(LUAU, 'Luau CLI is required')
class DifficultyLoaderTests(unittest.TestCase):
    def run_luau(self, source):
        with tempfile.TemporaryDirectory(prefix='pfn-countdown-runtime-') as directory:
            script = Path(directory) / 'test.luau'
            script.write_text(source, encoding='utf-8')
            result = subprocess.run([LUAU, str(script)], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_actual_registry_and_play_resolution_use_selected_difficulty(self):
        source = (ROOT / 'runtime/fnfmodtest_loader.luau').read_text(encoding='utf-8')
        helpers = source[source.index('local NATIVE_COUNTDOWN'):source.index('local function loadLocalContent')]
        if not EXT.is_dir():
            self.skipTest('Supplied source collection required')
        manifest = memory_pack(EXT / 'yen', 'YenImport')
        minimal = {'countdown': manifest['countdown'], 'songs': [
            {k: copy.deepcopy(s[k]) for k in ('id', 'title', 'artist', 'sourceName', 'difficulties')}
            for s in manifest['songs'] if s['id'] in {'sebone-conditioning', 'raevejagt', 'sweet-business'}]}
        for song in minimal['songs']:
            song['difficulties'] = [{k: d[k] for k in ('id', 'countdown', 'title', 'artist')} for d in song['difficulties']]
        play_start = source.index('local countdownKind, countdownChoice = resolveCountdownChoice(song, manifest, diffEntry)')
        play_call = source[play_start:source.index('\n', play_start)]
        display_start = source.index('local difficultyTitle, difficultyArtist = difficultyDisplay(song, diffEntry)')
        display_call = source[display_start:source.index('\n', display_start)]
        self.run_luau('''
local function songIdOf(song) return song.id end
local function canonicalDiffName(_, difficulty) return difficulty.id end
''' + helpers + '\nlocal manifest = ' + lua(minimal) + '''
local registry = buildRegistryEntry({}, manifest)
assert(registry.Songs["sebone-conditioning-buck"].SkipCountdown)
assert(not registry.Songs["sebone-conditioning-old"].SkipCountdown)
assert(registry.Songs["sebone-conditioning-old"].Countdown == "PFNCountdown")
assert(registry.Songs["raevejagt-remix"].SkipCountdown)
assert(registry.Metadata.Countdown == "PFNCountdown")
for _, song in ipairs(manifest.songs) do
    for _, diffEntry in ipairs(song.difficulties) do
''' + play_call + '\n' + display_call + '''
        assert(countdownKind == (if diffEntry.countdown.skip then "skip" else "custom"))
        assert(difficultyTitle == diffEntry.title and difficultyArtist == diffEntry.artist)
        local alias = registry.Songs[diffEntry.title .. "-" .. diffEntry.id]
        assert(alias == registry.Songs[song.id .. "-" .. diffEntry.id])
    end
end
local legacy = {countdown = {skip = true}, title = "Base", artist = "Pack"}
assert(resolveCountdownChoice(legacy, manifest) == "skip")
assert(resolveCountdownChoice(legacy, manifest, {countdown = {skip = false}}) == "custom")
assert(resolveCountdownChoice(legacy, {}, {countdown = {skip = false}}) == "native")
local custom = {steps = {}}
assert(resolveCountdownChoice(legacy, {}, {countdown = custom}) == "custom")
local title, artist = difficultyDisplay(legacy, {})
assert(title == "Base" and artist == "Pack")
''')

    def test_complete_loader_compiles(self):
        source = (ROOT / 'runtime/fnfmodtest_loader.luau').read_text(encoding='utf-8')
        self.run_luau('local fn, err = loadstring([=======[' + source + ']=======]); assert(fn, err)')
