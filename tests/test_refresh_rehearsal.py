import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from converters.yerman_effects import H_FUEGOBG, H_HUD_BYE
from tools import refresh_rehearsal
from tools.stage_rehearsal import stage_rules, unmixed_cues


class RehearsalRefreshTests(unittest.TestCase):
    def test_xml_replacement_preserves_every_byte_outside_owned_text(self):
        data = (b'<?xml version="1.0"?>\n<roblox><Item class="LocalScript" referent="P">'
                b'<Properties><ProtectedString name="Source">old</ProtectedString></Properties>'
                b'</Item><After>&amp;\\n</After></roblox>')
        key = ("P", "Source")
        updated = refresh_rehearsal.replace_properties(data, {key: "new & <player>"})
        before = refresh_rehearsal.text_spans(data, {key: "old"})[key]
        after = refresh_rehearsal.text_spans(updated, {key: "new"})[key]
        self.assertEqual(data[:before[0]], updated[:after[0]])
        self.assertEqual(data[before[1]:], updated[after[1]:])
        root = ET.fromstring(updated)
        self.assertEqual(root.findtext(".//ProtectedString"), "new & <player>")

    def test_candidate_inputs_require_the_test_and_output_receipts_to_match(self):
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory)
            report = candidate / "candidate-verification.json"
            report.write_text("{}", encoding="utf-8")
            (candidate / "test-verification.json").write_text(json.dumps({
                "result": "passed",
                "candidateReportSha256": "0" * 64,
                "sourceSha256": {},
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "receipt"):
                refresh_rehearsal.verify_candidate(candidate, {"stageMapsSha256": {}})

    def test_only_reviewed_source_player_alpha_is_rehearsed(self):
        script = {"scripts": [{"sha256": H_FUEGOBG}, {"sha256": H_HUD_BYE}]}
        diff = {"stage": "verbbg", "gameplay": {"health": {"version": 1}}}
        chart = {"pfnEvents": [{
            "name": "PFN Player Alpha",
            "time": 0,
            "params": [0, 0, "sineOut", H_FUEGOBG],
        }]}
        rules = stage_rules(script, diff, chart)
        self.assertTrue(rules["hudQuadIn"])
        self.assertEqual(rules["playerAlpha"], [[0, 0, 0]])
        chart["pfnEvents"][0]["params"][3] = "unreviewed"
        with self.assertRaisesRegex(ValueError, "Invalid player alpha"):
            stage_rules(script, diff, chart)

    def test_preview_mixed_one_shot_sounds_are_not_replayed_as_cues(self):
        diff = {
            "mediaCues": [{"name": "Play Sound", "time": 10, "source": "sounds/beat.ogg",
                           "path": "Assets/Events/sounds/beat.ogg", "volume": 0.5}],
            "scene": {"cues": [
                {"kind": "sound", "time": 10, "end": 20, "path": "Assets/Events/sounds/beat.ogg", "volume": 0.5},
                {"kind": "sound", "time": 30, "end": 40, "path": "fire.ogg", "loop": True},
            ]},
        }
        self.assertEqual(list(unmixed_cues(diff)), [diff["scene"]["cues"][1]])


if __name__ == "__main__":
    unittest.main()
