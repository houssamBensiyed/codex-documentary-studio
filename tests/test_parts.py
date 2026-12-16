import copy
import json
import unittest
from pathlib import Path

from studio import parts


class PartsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenes = json.loads(
            (Path(__file__).resolve().parents[1] / "examples/harbour/techniques.json").read_text()
        )

    def test_examples_and_phase(self):
        for scene in self.scenes:
            parts.validate(scene)
        scene = self.scenes[0]
        self.assertEqual(parts.phase(scene, parts.by_worker(scene, "motion_3d")[-1]), "render_3d")

    def test_consistent_shared_controls(self):
        controls = {}
        parts.validate(self.scenes[1], controls)
        scene = copy.deepcopy(self.scenes[2])
        parts.validate(scene, controls)
        parts.by_worker(scene, "style_2d")[0]["values"][0]["value"] = "#555555"
        with self.assertRaisesRegex(ValueError, "conflicting values"):
            parts.validate(scene, controls)

    def test_controls_require_real_paths_and_exact_types(self):
        for values in (
            [],
            [{"path": ["keys", -1], "value": 1}],
            [{"path": ["keys", True], "value": 1}],
        ):
            scene = copy.deepcopy(self.scenes[0])
            scene["parts"][0]["values"] = values
            with self.assertRaises(ValueError):
                parts.validate(scene)
        part = self.scenes[1]["parts"][0]
        parts.verify_values(part, {"ready": True})
        for actual in ({}, {"ready": 1}, {"ready": False}):
            with self.assertRaises(ValueError):
                parts.verify_values(part, actual)

    def test_invalid_coverage_frames_and_worker(self):
        for mutate in (
            lambda s: s["parts"][0].update(worker="unknown"),
            lambda s: s["parts"][-1].update(to_frame=239),
            lambda s: s["parts"][0].update(test=s["parts"][1]["test"]),
            lambda s: [p.update(to_frame=1) for p in s["parts"]],
            lambda s: s["parts"][0].update(from_frame=10, to_frame=10),
        ):
            scene = copy.deepcopy(self.scenes[0])
            mutate(scene)
            with self.assertRaises(ValueError):
                parts.validate(scene)

    def test_footage_and_safe_path(self):
        scene = copy.deepcopy(self.scenes[0])
        scene["mode"] = "footage"
        scene["parts"] = [
            {
                "id": "cut",
                "worker": "footage_assignator",
                "choices": [0, 1, 2],
                "from_frame": 0,
                "to_frame": 240,
                "target": "licensed harbour cut",
                "steps": ["Find a licensed harbour source.", "Cut the source to the shot timing."],
                "test": "The cut holds for ten seconds.",
                "output": "sources/harbour.mp4",
            }
        ]
        parts.validate(scene)
        scene["parts"][0]["output"] = "../outside.mp4"
        with self.assertRaises(ValueError):
            parts.validate(scene)

    def test_icons_and_missing_render(self):
        scene = copy.deepcopy(self.scenes[1])
        scene["parts"][0]["icons"] = []
        with self.assertRaises(ValueError):
            parts.validate(scene)
        scene = copy.deepcopy(self.scenes[0])
        scene["parts"].pop()
        with self.assertRaises(ValueError):
            parts.validate(scene)
