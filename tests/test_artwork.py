"""No provider calls or pictures. Check the branching, reference identity and motion math."""

import base64
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from studio import assets, layers, plan


class SceneArtwork(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "film"
        shutil.copytree(Path(__file__).resolve().parents[1] / "examples/harbour", self.root)
        self.spec = [
            {
                "id": "bag",
                "subject": "leather satchel",
                "purpose": "Show how the flap opens",
                "parts": [
                    {"id": "body", "instruction": "Show the body behind the flap."},
                    {"id": "flap", "instruction": "Isolate the flap.", "pivot": [0.5, 0.2]},
                ],
            }
        ]
        plan.save(self.root / "shots/V01.art.json", self.spec)
        for p in [
            mock.patch("studio.assets.locked"),
            mock.patch("studio.assets.verify_png"),
            mock.patch.dict(os.environ, {"OPENAI_API_KEY": "unit-test"}),
        ]:
            p.start()
            self.addCleanup(p.stop)

    def test_only_pending_parts_use_same_parent_and_cache(self):
        with mock.patch("studio.assets.post") as api:
            api.return_value = {"data": [{"b64_json": base64.b64encode(b"mock-only").decode()}]}
            queue = assets.artwork(self.root, shot="V01")
            self.assertEqual([j["operation"] for j in queue], ["generate"])
            api.assert_not_called()
            self.assertEqual(assets.artwork(self.root, generate=True, shot="V01"), [])
            self.assertEqual(api.call_count, 3)
            self.assertTrue(api.call_args_list[0].args[0].endswith("generations"))
            for call in api.call_args_list[1:]:
                self.assertTrue(call.args[0].endswith("edits"))
                self.assertIn(b"mock-only", call.args[2])
                self.assertIn(b"multipart/form-data", call.args[1]["Content-Type"].encode())
            assets.artwork(self.root, generate=True, shot="V01")
            self.assertEqual(api.call_count, 3)
        index = plan.read(self.root, "out/V01.layers")["layers"]
        self.assertTrue(index["bag"]["reference_only"])
        self.assertEqual(index["bag.flap"]["pivot"], [0.5, 0.2])
        self.assertEqual(list(index), ["bag", "bag.body", "bag.flap"])

    def test_component_direction_and_model(self):
        scenes = plan.read(self.root, "techniques")
        scenes[0]["look"] = {"lighting": "Warm key from camera left"}
        plan.save(self.root / "techniques.json", scenes)
        with mock.patch("studio.assets.post") as api:
            with self.assertRaisesRegex(ValueError, "GPT Image"):
                assets.artwork(self.root, generate=True, model="other", shot="V01")
            api.assert_not_called()
        self.assertIn("Warm key from camera left", assets.jobs(self.root, "V01")[0]["prompt"])

    def test_replacing_parent_invalidates_both_parts(self):
        master = assets.jobs(self.root, "V01")[0]
        assets.store_art(self.root, master, b"mock parent", "test")
        old = assets.jobs(self.root, "V01")[1:]
        for j in old:
            assets.store_art(self.root, j, b"mock part", "test")
        assets.store_art(self.root, master, b"changed parent", "test")
        pending = assets.artwork(self.root, shot="V01")
        self.assertEqual(len(pending), 2)
        self.assertTrue(all(j["operation"] == "edit" for j in pending))
        self.assertFalse({j["key"] for j in pending} & {j["key"] for j in old})
        with self.assertRaisesRegex(ValueError, "Parent artwork changed"):
            assets.store_art(self.root, old[0], b"obsolete", "test")

    def test_part_pivots_are_normalized(self):
        self.spec[0]["parts"][0]["pivot"] = [1.3, 0]
        plan.save(self.root / "shots/V01.art.json", self.spec)
        with self.assertRaisesRegex(ValueError, "pivot"):
            assets.jobs(self.root, "V01")

    def test_rotation_keeps_the_hinge_fixed(self):
        keys = [{"frame": 0}, {"frame": 30, "angle": 90}]
        layers.verify_tracks([{"id": "lid"}], {"lid": keys}, 40)
        state = layers.pose(keys, 15)
        self.assertEqual(state["angle"], 45)
        a, b, c, d, e, f = layers.inverse((600, 150), (200, 50), state)
        self.assertAlmostEqual(a * 800 + b * 200 + c, 200)
        self.assertAlmostEqual(d * 800 + e * 200 + f, 50)
        with self.assertRaisesRegex(ValueError, "move"):
            layers.verify_tracks([{"id": "lid"}], {"lid": [{"frame": 0}]}, 40)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            layers.verify_tracks([{"id": "lid"}], {"missing": keys}, 40)
