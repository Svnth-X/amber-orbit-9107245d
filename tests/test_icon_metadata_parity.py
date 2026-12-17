import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from converters import codename_to_afn as converter


ORIGINAL = Path("C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yerman")
SOURCE_HASHES = {
    "mods/characters/verb.json": "64110dd5551a7bb1b657c5fc28d0b20f7a71f1810f545906401e6aed98aeb639",
    "mods/characters/oliv.json": "cea5080033329039cdfe06e0ee4135cac7096d8691c3a703d1c87d163858ad8e",
    "mods/characters/junoo.json": "ed8ae0088225197c3f8b271ee3aaf5a08d6d7cb659887d5696ffdad7ca333a45",
    "mods/characters/yuno.json": "1fad3e3d85c1732caa30423316a919d8148b179cb908bd8661a88251a8609cb8",
    "mods/images/icons/icon-cryp.png": "5a8cbd2c76eeaa3f4b6381552033223ac39394a188203aacd541dc225880509c",
    "assets/shared/images/icons/icon-face.png": "e9ac8814eb17d4a03e6d2fa72a7d77550a8a99ed894cac9a70a8a4438a3689f7",
}
CHART_HASHES = {
    "verbalase": "a9c780fc8eaaf575e88ffb2b8ca5582ac39c86abe048ea6d6884269351e49b03",
    "aura": "7ae3070a9defe70091b8dbb970ced95ce9b2f30bf276fcb8ae19e07ee1be0d8d",
    "neeb": "493915864d4b3ab5284dc2f1a1507ed7125f0870e3231fc9d7b5787cb9df654f",
    "yuno": "efe966595a36f2a674ca8d4c0a3bd44bf6756421ed64e7c4e33ab543cde331a4",
}


class IconMetadataParityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pfn-icon-metadata-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def original_bytes(self, relative):
        path = ORIGINAL / relative
        if not path.is_file():
            self.skipTest(f"Original source unavailable: {path}")
        data = path.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), SOURCE_HASHES[relative])
        return data

    def put(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_exact_original_verb_recovers_only_root_scalar_with_diagnostic(self):
        path = self.put("mods/characters/verb.json", self.original_bytes("mods/characters/verb.json"))
        with self.assertRaisesRegex(converter.ImportValidationError, "duplicate object key 'indices'"):
            converter._read_json(path)
        sources = converter._Sources(self.root)
        warnings = []
        for _ in range(2):
            self.assertEqual(converter._psych_healthicon(self.root / "mods", sources, "verb", warnings), "cryp")
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0]["code"], "recovered-character-healthicon")
        self.assertEqual(warnings[0]["sha256"], SOURCE_HASHES["mods/characters/verb.json"])
        self.assertIn("duplicate object key 'indices'", warnings[0]["message"])
        self.assertEqual(sources.files["mods/characters/verb.json"]["sha256"], warnings[0]["sha256"])
        with self.assertRaises(converter.ImportValidationError):
            sources.json(path)

    def test_changed_verb_bytes_do_not_receive_reviewed_exception(self):
        raw = self.original_bytes("mods/characters/verb.json")
        self.put("mods/characters/verb.json", raw + b"\n")
        warnings = []
        self.assertEqual(converter._psych_healthicon(self.root / "mods", converter._Sources(self.root),
                                                     "verb", warnings), "")
        self.assertEqual(warnings[0]["code"], "invalid-character-healthicon")

    def test_arbitrary_duplicate_root_and_nested_keys_remain_strict(self):
        for index, raw in enumerate([
            b'{"healthicon":"cryp","healthicon":"face"}',
            b'{"healthicon":"cryp","animations":[{"indices":[1],"indices":[]}]}',
            b'{"healthicon":"face",',
        ]):
            with self.subTest(raw=raw):
                path = self.put(f"mods/characters/unknown{index}.json", raw)
                with self.assertRaises(converter.ImportValidationError):
                    converter._read_json(path)
                warnings = []
                self.assertEqual(converter._psych_healthicon(self.root / "mods", converter._Sources(self.root),
                                                             path.stem, warnings), "")
                self.assertEqual(warnings[0]["code"], "invalid-character-healthicon")

    def fixture(self, *, include_shared=True, mod_face=False):
        for relative in SOURCE_HASHES:
            if not include_shared and relative.startswith("assets/"):
                continue
            self.put(relative, self.original_bytes(relative))
        if mod_face:
            self.put("mods/images/icons/ICON-Face.png", self.original_bytes("mods/images/icons/icon-cryp.png"))
        for song, character in [("verbalase", "verb"), ("aura", "oliv"), ("neeb", "junoo"), ("yuno", "yuno")]:
            original_chart = ORIGINAL / f"mods/data/{song}/{song}.json"
            if not original_chart.is_file():
                self.skipTest(f"Original chart unavailable: {original_chart}")
            self.assertEqual(hashlib.sha256(original_chart.read_bytes()).hexdigest(), CHART_HASHES[song])
            source = json.loads(original_chart.read_text(encoding="utf-8-sig"))
            source_song = source["song"] if isinstance(source.get("song"), dict) else source
            self.assertEqual(source_song["player2"], character)
            chart = {"song": {"song": song, "bpm": 120, "speed": 2, "player1": "bf", "player2": character,
                              "stage": "icon-fixture", "needsVoices": False,
                              "notes": [{"lengthInSteps": 16, "mustHitSection": False,
                                         "sectionNotes": [[0, 0, 0]]}], "events": []}}
            self.put(f"mods/data/{song}/{song}.json", json.dumps(chart).encode())
            self.put(f"mods/songs/{song}/Inst.ogg", b"fixture audio, not decoded by metadata tests")
        return next(collection for collection in converter.COLLECTIONS if collection.key == "yerman")

    def convert_fixture(self, **options):
        collection = self.fixture(**options)
        output = self.root / "output"
        converter._convert_psych_pack(self.root, output, "iconfixture", collection=collection)
        return output, json.loads((output / "manifest.json").read_text(encoding="utf-8"))

    def test_staged_original_icons_reach_song_difficulty_character_map_and_provenance(self):
        output, manifest = self.convert_fixture()
        for song in manifest["songs"]:
            expected = "cryp" if song["id"] == "verbalase" else "face"
            for entry in (song, song["difficulties"][0]):
                self.assertEqual(entry["icon"], expected)
                self.assertEqual(entry["iconPath"], f"Assets/Icons/{expected}.png")
                self.assertEqual((entry["iconWidth"], entry["iconHeight"]), (150, 150))
                pixels = converter._read_png_rgba((output / entry["iconPath"]).read_bytes())
                self.assertTrue(pixels and any(pixels[2][3::4]))
        self.assertEqual(manifest["characterIcons"], {"verb": "cryp", "oliv": "face", "junoo": "face", "yuno": "face"})
        for expected, relative in [("cryp", "mods/images/icons/icon-cryp.png"),
                                   ("face", "assets/shared/images/icons/icon-face.png")]:
            self.assertEqual((output / f"Assets/Icons/{expected}.png").read_bytes(),
                             converter.stage_scenes.icon(ORIGINAL / relative))
        provenance = {entry["path"]: entry for entry in manifest["provenance"]["files"]}
        for relative, digest in SOURCE_HASHES.items():
            self.assertEqual(provenance[relative]["sha256"], digest)
        verbalase = next(song for song in manifest["songs"] if song["id"] == "verbalase")
        self.assertIn("recovered-character-healthicon", [warning["code"] for warning in verbalase["difficulties"][0]["warnings"]])
        self.assertIn("recovered-character-healthicon", [warning["code"] for warning in manifest["warnings"]])

    def test_mod_icon_wins_over_supplied_shared_fallback_case_insensitively(self):
        output, manifest = self.convert_fixture(mod_face=True)
        face = next(value for key, value in manifest["icons"].items() if key.casefold() == "face")
        self.assertEqual((output / face).read_bytes(),
                         converter.stage_scenes.icon(ORIGINAL / "mods/images/icons/icon-cryp.png"))
        provenance = {entry["path"] for entry in manifest["provenance"]["files"]}
        self.assertNotIn("assets/shared/images/icons/icon-face.png", provenance)
        for song in manifest["songs"]:
            if song["id"] != "verbalase":
                self.assertEqual(song["iconPath"], face)

    def test_missing_fallback_stays_unresolved_and_diagnostic(self):
        output, manifest = self.convert_fixture(include_shared=False)
        for song in manifest["songs"]:
            if song["id"] == "verbalase":
                continue
            self.assertNotIn("iconPath", song)
            difficulty = song["difficulties"][0]
            self.assertEqual(difficulty["icon"], "face")
            self.assertNotIn("iconPath", difficulty)
            self.assertIn("missing-character-icon", [warning["code"] for warning in difficulty["warnings"]])
        self.assertFalse((output / "Assets/Icons/face.png").exists())

    def test_unrequested_shared_icons_are_not_staged(self):
        self.put("assets/shared/images/icons/icon-face.png", self.original_bytes("assets/shared/images/icons/icon-face.png"))
        sources = converter._Sources(self.root)
        artifacts = {}
        icons, sizes = converter._stage_psych_icons(self.root / "mods", sources, artifacts, [])
        self.assertEqual((icons, sizes, artifacts, sources.files), ({}, {}, {}, {}))


if __name__ == "__main__":
    unittest.main()
