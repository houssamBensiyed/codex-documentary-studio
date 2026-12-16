import json
from unittest import mock

from test_studio import Project
from studio import direction, plan, references, routing


class References(Project):
    def test_collection_uses_only_marked_queries_and_cached_motion(self):
        preview = references.collect(self.root, only=["V02"])
        self.assertEqual(preview["queries"], self.get("techniques")[1]["reference_queries"])
        pin = {"id": "123", "videoUrl": "https://v1.pinimg.com/videos/demo.mp4",
               "sourceQueries": preview["queries"]}
        unrelated = {**pin, "id": "456", "sourceQueries": ["desk"]}
        with (mock.patch("studio.references.request",
                         return_value=json.dumps([pin, unrelated]).encode()) as network,
              mock.patch("studio.references.excerpt", return_value=b"clip") as clip,
              mock.patch("studio.references.sample", return_value=(b"strip", {"samples": 20}))):
            with self.assertRaisesRegex(ValueError, "max-usd"):
                references.collect(self.root, fetch=True)
            counts = references.collect(self.root, fetch=True, max_usd=0.1)
            self.assertEqual(counts, {"V01": 0, "V02": 1, "V03": 0})
            self.assertEqual(counts, references.collect(self.root, fetch=True))
            network.assert_called_once()
            clip.assert_called_once()
            url, _, data = network.call_args.args
            self.assertIn("maxTotalChargeUsd=0.1", url)
            self.assertEqual(set(json.loads(data)), {"searchQueries", "searchType", "maxPins"})
            self.assertEqual(json.loads(data)["searchType"], "videos")

    def test_selection_is_per_scene_and_fresh(self):
        self.audio()
        scenes = self.get("techniques")
        look = scenes[0]["look"]
        for key, value, error in [
            ("media", scenes[1]["look"]["media"], "this scene"),
            ("sample_s", 2, "sample time"),
            ("overlays", "todo", "overlays"),
        ]:
            scenes[0]["look"] = {**look, key: value}
            self.put("techniques", scenes)
            with self.assertRaisesRegex(ValueError, error):
                direction.prepare(self.root)
        scenes[0]["look"] = look
        self.put("techniques", scenes)
        self.approve_plan()
        self.assertIn("component_designer", routing.dispatch(self.root, ["V02"]))
        board = self.root / "references/samples" / (look["media"] + ".jpg")
        board.write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "stale"):
            plan.locked(self.root, "techniques")
        scenes[0]["choices"][1]["at"] += 1
        self.put("techniques", scenes)
        with self.assertRaisesRegex(ValueError, "stale reference"):
            direction.prepare(self.root)

    def test_untrusted_media_and_stills_rejected(self):
        for url in ("http://v1.pinimg.com/videos/a", "https://v1.pinimg.com.evil/videos/a",
                    "https://localhost/videos/a", "file:///test"):
            with self.assertRaisesRegex(ValueError, "Pinterest"):
                references.excerpt(url)
        result = mock.Mock(stdout=bytes(320 * 180 * 3 * 10))
        with mock.patch("studio.references.subprocess.run", return_value=result):
            with self.assertRaisesRegex(ValueError, "movement"):
                references.sample(b"video")

    def test_each_visual_choice_needs_timed_scene_scoped_motion(self):
        self.audio()
        scenes = self.get("techniques")
        original = scenes[0]["look"]["studies"]
        scenes[0]["look"]["studies"] = original[:1]
        self.put("techniques", scenes)
        with self.assertRaisesRegex(ValueError, "missing reference studies"):
            direction.prepare(self.root)
        scenes[0]["look"]["studies"] = original
        scenes[0]["look"]["studies"][0]["evidence"][1]["at_s"] = 2.5
        self.put("techniques", scenes)
        with self.assertRaisesRegex(ValueError, "outside reference range"):
            direction.prepare(self.root)

    def test_mutating_selected_motion_invalidates_approved_plan(self):
        self.audio()
        self.approve_plan()
        media = self.get("techniques")[0]["look"]["media"]
        (self.root / "references/samples" / (media + ".mp4")).write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "stale"):
            plan.locked(self.root, "techniques")
