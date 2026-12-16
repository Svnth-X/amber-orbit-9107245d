import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from converters import codename_to_afn as importer, stage_scenes
from tools.stage_rehearsal import make_place
from tools.stage_rooms import Room


class RehearsalTests(unittest.TestCase):
    def test_stage_changes_follow_tempo_and_require_the_reviewed_script(self):
        source = {"song": "test", "bpm": 120, "notes": [{}, {"changeBPM": True, "bpm": 150}]}
        _, plain = importer.convert_psych_chart(source)
        self.assertEqual(plain["stageChanges"], [])
        _, port = importer.convert_psych_chart(source, script_hashes={stage_scenes.FOREST})
        self.assertEqual(port["stageChanges"][0], {"time": 2000 + (318-16)*100, "stage": "deadlight"})
        self.assertEqual(port["stageChanges"][1], {"time": 2000 + (335-16)*100, "stage": "forest2"})
        self.assertNotIn("custard", port["gameplay"])

    def test_custard_endings_share_a_single_decision_time(self):
        source = {"song": "test", "bpm": 95, "notes": [{}]*80}
        _, port = importer.convert_psych_chart(source, script_hashes={stage_scenes.FOREST, stage_scenes.CUSTARD})
        rule = port["gameplay"]["custard"]
        endings = [cue for cue in port["sceneCues"] if "ending" in cue]
        self.assertEqual({cue["ending"] for cue in endings}, {"good", "bad"})
        self.assertEqual({cue["time"] for cue in endings}, {rule["ending"]})
        self.assertAlmostEqual(rule["ending"], 197052.632, places=3)

    def test_static_retrigger_resets_the_sheet_and_destroy_closes_it(self):
        source = {"song": "test", "bpm": 120, "notes": [{}], "events": [
            [45, [["TooSlowFlashinShit", "", "true"]]], [60, [["TooSlowFlashinShit", "", "true"]]],
            [100, [["TooSlowFlashinShit", "destroy", "false"]]],
        ]}
        _, report = importer.convert_psych_chart(source, {"events": source["events"]}, script_hashes={stage_scenes.STATIC})
        self.assertEqual([(cue["time"], cue["end"]) for cue in report["sceneCues"]], [(45, 60), (60, 100)])

    def test_lobby_floor_survives_removing_every_song_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.rbxlx"
            package = path.with_name("PFNStagePlayer.rbxmx")
            make_place([{"scene": {"room": "Temporary"}}], {"Temporary": Room("Temporary", "000000", None)}, path, package)
            root = ET.parse(path).getroot()
            standalone = ET.parse(package).getroot().find("Item[@class='LocalScript']")
        self.assertEqual(ET.tostring(standalone), ET.tostring(root.find(".//Item[@class='LocalScript']")))
        track = standalone.find("Item[@class='Folder']/Item[@class='StringValue']")
        self.assertEqual(json.loads(track.findtext("Properties/string[@name='Value']"))["scene"]["room"], "Temporary")
        root.remove(root.find("Item[@class='StarterPlayer']"))
        workspace = root.find("Item[@class='Workspace']")
        spawn = workspace.find(".//Item[@class='SpawnLocation']/Properties")
        floor = next(part.find("Properties") for part in workspace.iter("Item")
                     if part.findtext("Properties/string[@name='Name']") == "Floor")
        for field in ("CanCollide", "Anchored"):
            self.assertEqual(floor.findtext(f"bool[@name='{field}']"), "true")
        for axis in "XZ":
            extent = float(floor.findtext(f"Vector3/{axis}"))/2
            offset = abs(float(spawn.findtext(f"CoordinateFrame/{axis}"))-float(floor.findtext(f"CoordinateFrame/{axis}")))
            self.assertLessEqual(offset+float(spawn.findtext(f"Vector3/{axis}"))/2+2, extent)
        self.assertNotIn("ReplicatedStorage", standalone.findtext("Properties/string[@name='Source']"))
        surface = float(floor.findtext("CoordinateFrame/Y"))+float(floor.findtext("Vector3/Y"))/2
        self.assertEqual(surface, float(spawn.findtext("CoordinateFrame/Y"))+float(spawn.findtext("Vector3/Y"))/2)
