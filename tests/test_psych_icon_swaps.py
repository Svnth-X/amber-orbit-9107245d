import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "converters"))
import codename_to_afn as conv  # noqa: E402


def _write_pack(root: Path, *, chart_events=None, extra_chars=None, extra_icons=None, opp_healthicon="icon-opp", include_opp_icon=True):
    pack = root / "mod"
    (pack / "data" / "testsong").mkdir(parents=True)
    (pack / "songs" / "testsong").mkdir(parents=True)
    (pack / "characters").mkdir(parents=True)
    (pack / "images" / "icons").mkdir(parents=True)
    chart = {"song": {
        "song": "testsong", "bpm": 120, "speed": 2, "player1": "bf", "player2": "opp",
        "gfVersion": "gf", "stage": "stage", "needsVoices": False,
        "notes": [{"lengthInSteps": 16, "mustHitSection": False, "sectionNotes": [[0, 0, 0]]}],
        "events": chart_events or [],
    }}
    (pack / "data" / "testsong" / "testsong.json").write_text(json.dumps(chart), encoding="utf-8")
    (pack / "characters" / "opp.json").write_text(json.dumps({"healthicon": opp_healthicon}), encoding="utf-8")
    if include_opp_icon:
        (pack / "images" / "icons" / "icon-opp.png").write_bytes(b"opp")
    for name, data in (extra_chars or {}).items():
        (pack / "characters" / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    for name, data in (extra_icons or {}).items():
        (pack / "images" / "icons" / name).write_bytes(data)
    (pack / "songs" / "testsong" / "Inst.ogg").write_bytes(b"inst")
    return pack


class PsychIconSwapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pfn-icon-swap-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def _convert(self, pack):
        out = self.root / "out"
        manifest = conv._convert_psych_pack(pack, out, "testmod")
        return json.loads((out / "manifest.json").read_text(encoding="utf-8"))

    def test_swap_target_with_declared_icon_file_is_resolved(self):
        # Source evidence: char json declares healthicon; matching icon file exists.
        pack = _write_pack(
            self.root,
            chart_events=[[0, [["Change Character", "Dad", "friend"]]]],
            extra_chars={"friend": {"healthicon": "icon-friend"}},
            extra_icons={"icon-friend.png": b"friend"},
        )
        manifest = self._convert(pack)
        diff = manifest["songs"][0]["difficulties"][0]
        self.assertEqual(diff["icon"], "icon-opp")
        self.assertEqual(diff["iconPath"], "Assets/Icons/opp.png")
        swap = {row["character"]: row for row in diff.get("swapIcons", [])}
        self.assertIn("friend", swap)
        self.assertEqual(swap["friend"]["icon"], "icon-friend")
        self.assertEqual(swap["friend"]["iconPath"], "Assets/Icons/friend.png")

    def test_swap_target_with_declared_mapping_but_missing_icon_file_is_reported(self):
        # Source evidence: balgi/sheldon declare healthicon "dadq" but no icon-dadq.png exists.
        pack = _write_pack(
            self.root,
            chart_events=[[0, [["Change Character", "Dad", "balgi"]]]],
            extra_chars={"balgi": {"healthicon": "dadq"}},
        )
        manifest = self._convert(pack)
        diff = manifest["songs"][0]["difficulties"][0]
        swap = {row["character"]: row for row in diff.get("swapIcons", [])}
        self.assertIn("balgi", swap)
        self.assertEqual(swap["balgi"]["icon"], "dadq")
        self.assertNotIn("iconPath", swap["balgi"])

    def test_swap_target_without_declared_mapping_or_icon_is_not_guessed(self):
        # No char json, no icon file => unresolved gap, no invented mapping.
        pack = _write_pack(
            self.root,
            chart_events=[[0, [["Change Character", "Dad", "mystery"]]]],
        )
        manifest = self._convert(pack)
        diff = manifest["songs"][0]["difficulties"][0]
        swap = {row["character"]: row for row in diff.get("swapIcons", [])}
        self.assertNotIn("mystery", swap)

    def test_source_declared_no_healthicon_mapping_is_preserved(self):
        # Miku/slender source chars declare healthicon "no" and no icon-no.png exists.
        pack = _write_pack(
            self.root,
            chart_events=[
                [0, [["Change Character", "Dad", "miku-2"], ["Change Character", "BF", "slender-2"]]],
                [100, [["Change Character", "Dad", "miku-1"], ["Change Character", "BF", "slender-1"]]],
            ],
            extra_chars={
                "miku-1": {"healthicon": "no"},
                "miku-2": {"healthicon": "no"},
                "slender-1": {"healthicon": "no"},
                "slender-2": {"healthicon": "no"},
            },
            opp_healthicon="no",
            include_opp_icon=False,
        )
        manifest = self._convert(pack)
        diff = manifest["songs"][0]["difficulties"][0]
        swap = {row["character"]: row for row in diff.get("swapIcons", [])}
        for name in ("miku-1", "miku-2", "slender-1", "slender-2"):
            self.assertIn(name, swap)
            self.assertEqual(swap[name]["icon"], "no")
            self.assertNotIn("iconPath", swap[name])


if __name__ == "__main__":
    unittest.main()
