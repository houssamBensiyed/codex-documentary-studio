"""Preproduction decisions, rejection handoffs and invalidation."""

import csv

from test_studio import Project

from studio import assets, direction, export, motion2d, plan


def unrelated(scene):
    """A legitimate pair of techniques applied to the wrong story."""
    scene.update(
        parts=[{"id": "V03_FOOTAGE", "worker": "footage_assignator", "choices": [0, 1],
                "from_frame": 0, "to_frame": 240, "target": "Football stadium crowd",
                "steps": ["Find a licensed match", "Select a wide crowd shot"],
                "test": "Verify the crowd is visible", "output": "shots/V03.mp4"}],
        mode="footage",
        technique="Wide shot",
        movement="Pull out from a stand of fans to show a modern football stadium.",
        source_plan="Licensed present-day match footage with an anonymous crowd.",
        why="Show how many people buy tickets.",
        choices=[
            {
                "category": "01",
                "technique": "Stock footage",
                "at": 20,
                "cue": "A ticket records a purchase",
                "how": "Show a crowd in the stands.",
                "why": "Connect ticket buying to an everyday experience.",
            },
            {
                "category": "02",
                "technique": "Wide shot",
                "at": 24,
                "cue": "another record",
                "how": "Show every spectator in the stadium.",
                "why": "Convey the scale of the crowd.",
            },
        ],
    )


class Direction(Project):
    def test_complete_pyramid_and_cross_category_names(self):
        catalog = direction.CATALOG
        self.assertEqual(list(catalog), [f"{n:02}" for n in range(1, 13)])
        self.assertEqual(sum(len(c["groups"]) for c in catalog.values()), 63)
        self.assertEqual(len(direction.INDEX), 276)
        # Pin the complete taxonomy transcribed from the Documentary Production Techniques Pyramid.
        self.assertEqual(
            plan.digest(catalog), "17fa4179e04be00afdb903654f0864f259fa05a2a8c1c7a08064466a222712e9"
        )
        for label, codes in [
            ("Match cut", ["09", "10"]),
            ("Morphing", ["03", "10"]),
            ("Quotation reveals", ["05", "08"]),
            ("Historical reenactments", ["01", "06"]),
        ]:
            self.assertEqual([k for k, t in direction.INDEX if t == label], codes)

    def test_single_technique_and_overlapping_categories(self):
        scenes = self.get("techniques")
        scene = scenes[1]
        cut, route, _ = scene["choices"]
        scene["choices"] = [route]
        self.put("techniques", scenes)
        plan.validate(self.root, "techniques")
        scene["choices"] += [
            cut,
            {**cut, "category": "09", "why": "Preserve position over the edit."},
        ]
        self.put("techniques", scenes)
        plan.validate(self.root, "techniques")

    def test_invalid_technique_or_spoken_beat(self):
        scenes = self.get("techniques")
        choice = scenes[1]["choices"][1]
        for field, value, reason in [
            ("category", "01", "category/technique"),
            ("technique", "Generic B-roll", "category/technique"),
            ("cue", "A ticket records a purchase", "quote"),
            ("at", 20, "outside"),
            ("at", True, "outside"),
            ("why", "TBD", "specific why"),
            ("how", "", "specific how"),
        ]:
            with self.subTest(field=field, value=value):
                old = choice[field]
                choice[field] = value
                self.put("techniques", scenes)
                with self.assertRaisesRegex(ValueError, reason):
                    plan.validate(self.root, "techniques")
                choice[field] = old

    def test_scene_requires_objectives_and_a_visual_choice(self):
        scene = self.get("techniques")[2]
        section = self.get("film")["sections"][2]
        for key in ("information", "narrative", "emotion", "source_plan", "incoming", "outgoing"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                direction.validate_scene({**scene, key: ""}, section)
        with self.assertRaisesRegex(ValueError, "visual treatment"):
            direction.validate_scene(
                {**scene, "technique": "Silence", "choices": scene["choices"][1:]}, section
            )
        with self.assertRaisesRegex(ValueError, "primary"):
            direction.validate_scene({**scene, "technique": "Evidence boards"}, section)
        with self.assertRaisesRegex(ValueError, "different alternative"):
            direction.validate_scene({**scene, "alternative": scene["choices"][0]}, section)

    def test_production_fails_closed(self):
        self.audio()
        with self.assertRaisesRegex(ValueError, "scene-review"):
            plan.seal(self.root, "techniques")
        folder = direction.prepare(self.root)
        self.assertEqual(folder, direction.prepare(self.root))
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.seal(self.root, "techniques")
        for action in [
            lambda: assets.artwork(self.root, generate=True),
            lambda: motion2d.render(self.root, "V02"),
            lambda: export.picture(self.root),
        ]:
            with self.assertRaisesRegex(ValueError, "techniques review"):
                action()
        self.post.assert_not_called()

    def test_wrong_reviewer_missing_duplicate_or_incomplete_checks(self):
        self.audio()
        folder = direction.prepare(self.root)
        for issue in ("director", "version", "missing", "repeated", "incomplete", "placeholder"):
            with self.subTest(issue=issue):
                form = self.reviewed(folder)
                if issue == "director":
                    form["reviewer"] = direction.DIRECTOR
                if issue == "version":
                    form["version"] = "old"
                if issue == "missing":
                    del form["scenes"]["V02"]
                if issue == "repeated":
                    form["scenes"]["V03"]["fit"] = form["scenes"]["V01"]["fit"]
                if issue == "incomplete":
                    del form["scenes"]["V02"]["continuity"]
                if issue == "placeholder":
                    form["scenes"]["V02"]["integrity"] = "Looks good"
                plan.save(folder / "review.json", form)
                with self.assertRaises(ValueError):
                    plan.seal(self.root, "techniques")
                self.assertFalse((self.root / "locks/techniques.json").exists())

    def rejected(self):
        self.audio()
        scenes = self.get("techniques")
        unrelated(scenes[2])
        self.put("techniques", scenes)
        self.study()
        folder = direction.prepare(self.root)
        form = self.reviewed(folder)
        form["scenes"]["V03"].update(
            decision="revise",
            fit="A stadium crowd cannot establish ferry boarding.",
            fix="Compare purchase with the missing boarding record instead.",
            retest="Check that a possible passenger list remains an open question.",
        )
        plan.save(folder / "review.json", form)
        return folder

    def test_return_incorrect_scene_and_verify_replacement(self):
        original = self.get("techniques")
        folder = self.rejected()
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.seal(self.root, "techniques")
        with (folder / "corrections.csv").open(encoding="utf-8-sig") as stream:
            (issue,) = csv.DictReader(stream)
        self.assertEqual(
            [issue[k] for k in ("worker", "scene", "section", "start", "end")],
            ["scene_director", "V03", "S03", "20", "30"],
        )
        self.assertIn("stadium", issue["problem"])
        self.assertIn("purchase", issue["fix"])
        self.assertIn("passenger", issue["retest"])
        # Changing a decision alone must never erase the return.
        plan.save(folder / "review.json", self.reviewed(folder))
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.seal(self.root, "techniques")
        self.put("techniques", original)
        self.study()
        with self.assertRaisesRegex(ValueError, "must respond"):
            direction.prepare(self.root)
        original[2]["responses"] = {issue["id"]: "Replaced crowd with two claims and a question."}
        self.put("techniques", original)
        revision = direction.prepare(self.root)
        self.assertEqual(plan.read(revision, "plan")["parent"], folder.name)
        self.assertTrue(
            all(
                r["decision"] == "pending" for r in plan.read(revision, "review")["scenes"].values()
            )
        )
        form = self.reviewed(revision)
        self.assertIn(issue["id"], form["scenes"]["V03"]["rechecks"])
        form["scenes"]["V03"]["rechecks"] = {}
        plan.save(revision / "review.json", form)
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.seal(self.root, "techniques")
        self.approve_plan()
        plan.locked(self.root, "techniques")
        self.assertEqual(plan.read(folder, "result")["status"], "returned")

    def test_renaming_without_fix_even_before_submission(self):
        self.rejected()
        scenes = self.get("techniques")
        scenes[2]["id"] = "V04"
        self.put("techniques", scenes)
        self.study()
        with self.assertRaisesRegex(ValueError, "change the rejected treatment"):
            direction.prepare(self.root)

    def test_changed_approval_research_and_script_block_production(self):
        self.audio()
        folder = self.approve_plan()
        form = plan.read(folder, "review")
        form["scenes"]["V01"]["decision"] = "revise"
        plan.save(folder / "review.json", form)
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.locked(self.root, "techniques")
        plan.save(folder / "review.json", self.reviewed(folder))
        film = self.get("film")
        film["sections"][0]["evidence"] = "Revised historical context."
        self.put("film", film)
        with self.assertRaisesRegex(ValueError, "stale"):
            plan.locked(self.root, "techniques")
        self.study()
        self.approve_plan()
        (self.root / "research.md").write_text("New source")
        with self.assertRaisesRegex(ValueError, "stale"):
            plan.locked(self.root, "techniques")

    def test_repeated_returns_preserve_all_acceptance_tests(self):
        replacement = self.get("techniques")
        first = self.rejected()
        first_id = first.name[:12] + "/V03"
        replacement[2]["responses"] = {first_id: "Restored the ferry question."}
        self.put("techniques", replacement)
        self.study()
        second = direction.prepare(self.root)
        form = self.reviewed(second)
        form["scenes"]["V03"].update(
            decision="revise",
            fit="Final two labels compete for the same reading time.",
            fix="Show the boarding question earlier.",
            retest="Check the remaining reading hold.",
        )
        plan.save(second / "review.json", form)
        with self.assertRaisesRegex(ValueError, "blocked"):
            plan.seal(self.root, "techniques")
        second_id = second.name[:12] + "/V03"
        replacement[2]["movement"] += " Carry the boarding question over from the prior scene."
        replacement[2]["responses"][second_id] = "Question now appears at the cut."
        self.put("techniques", replacement)
        third = direction.prepare(self.root)
        self.assertEqual(plan.read(third, "plan")["rechecks"]["V03"], [first_id, second_id])
        self.approve_plan()
        plan.locked(self.root, "techniques")

    def test_missing_take_and_edited_packet(self):
        with self.assertRaisesRegex(ValueError, "section take"):
            direction.prepare(self.root)
        self.audio()
        folder = self.approve_plan()
        data = plan.read(folder, "plan")
        data["inputs"]["scenes"][0]["movement"] = "Cut elsewhere."
        plan.save(folder / "plan.json", data)
        with self.assertRaisesRegex(ValueError, "packet changed"):
            plan.locked(self.root, "techniques")

    def test_cues_are_verbatim_words_and_disclosure_is_required(self):
        scene = self.get("techniques")[1]
        section = self.get("film")["sections"][1]
        scene["choices"][0]["cue"] = "harb"
        with self.assertRaisesRegex(ValueError, "quote"):
            direction.validate_scene(scene, section)
        scene["choices"][0]["cue"] = "No"
        section["text"] += " No."
        direction.validate_scene(scene, section)
        scene["choices"][0].update(category="01", technique="AI-generated images")
        del scene["disclosure"]
        with self.assertRaisesRegex(ValueError, "disclosure"):
            direction.validate_scene(scene, section)
