import json
from unittest import mock

from test_studio import Project
from studio import direction, plan, references, routing


class References(Project):
    def test_collection_uses_only_marked_queries_and_cached_motion(self):
        preview = references.collect(self.root, only=["V02"])
        marked = self.get("techniques")[1]
        self.assertEqual(preview["queries"], list(dict.fromkeys(
            [*marked["reference_queries"], *(c["reference_query"] for c in marked["choices"])]
        )))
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

    def test_comparison_anchors_are_inside_their_own_clips(self):
        scenes = self.get("techniques")
        study = scenes[1]["look"]["studies"][0]
        story = self.get("film")
        for key, value in (("anchor_s", -0.01), ("anchor_s", 2), ("anchor_s", True),
                           ("anchor_frame", 240), ("anchor_frame", 0.5), ("anchor_frame", None)):
            with self.subTest(key=key, value=value), mock.patch.dict(study, {key: value}):
                with self.assertRaisesRegex(ValueError, key):
                    references.verify(self.root, scenes, story)
        study.update(anchor_s=0, anchor_frame=239)
        references.verify(self.root, scenes, story)

    def test_precise_technique_query_cannot_borrow_another_result(self):
        scene = self.get("techniques")[1]
        scene["choices"][0]["reference_query"] = "paper match cut"
        story = self.get("film")
        mark = references.mark(scene, story["sections"][1])
        self.assertEqual(mark["choice_queries"]["0"], "paper match cut")
        self.assertIn("paper match cut", mark["queries"])
        batch = self.get("references/V02")
        batch["mark"] = plan.digest(mark)
        self.put("references/V02", batch)
        with self.assertRaisesRegex(ValueError, "own query"):
            references.verify(self.root, [scene], story)
        item = batch["candidates"][scene["look"]["media"]]
        item["queries"].append("paper match cut")
        self.put("references/V02", batch)
        references.verify(self.root, [scene], story)
        scene["choices"][0]["reference_query"] = "   "
        with self.assertRaisesRegex(ValueError, "reference_query"):
            references.mark(scene, story["sections"][1])

    def test_worked_transfers_match_marked_techniques_and_intervals(self):
        from test_studio import REPO
        from studio.compare import timing

        studies = plan.read(REPO, ".agents/skills/documentary-references/references/harbour-transfers")
        expected = {(s["id"], i): c for s in self.get("techniques")
                    for i, c in enumerate(s["choices"]) if c["category"] != "12"}
        for study in studies:
            choice = expected.pop((study["scene"], study["choice"]))
            self.assertEqual(choice["technique"], study["technique"])
            self.assertEqual(choice["reference_query"], study["query"])
            self.assertRegex(study["media"], "^[a-f0-9]{64}$")
            times = [state["at_s"] for state in study["evidence"]]
            self.assertGreaterEqual(len(times), 3)
            self.assertEqual(sorted(set(times)), times)
            self.assertTrue(study["from_s"] <= times[0] < times[-1] < study["to_s"])
            timing({"frames": 240}, study)
        self.assertFalse(expected)

    def test_primary_sample_and_three_observations_describe_the_selected_interval(self):
        scene = self.get("techniques")[0]
        story = self.get("film")
        for study in scene["look"]["studies"]:
            study["to_s"] = 1.75
        scene["look"]["sample_s"] = 1.8
        with self.assertRaisesRegex(ValueError, "primary sample time"):
            references.verify(self.root, [scene], story)
        scene["look"]["sample_s"] = 1
        observations = scene["look"]["studies"][0]["evidence"]
        observations[0]["visible"] = observations[1]["visible"].upper()
        with self.assertRaisesRegex(ValueError, "distinct observations"):
            references.verify(self.root, [scene], story)
