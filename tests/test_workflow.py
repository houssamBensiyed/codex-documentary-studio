"""Routing, design, render invalidation and search. No external requests or approvals."""

import io
import shutil
import tomllib
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from test_studio import REPO, Project

from studio import direction, layers, opengameart, plan, routing, spotting, three


class Workflow(Project):
    def test_models_and_design_skills(self):
        profiles = routing.profiles()
        self.assertEqual(len(profiles), 24)
        for role, profile in profiles.items():
            model = profile["model"]
            if role in routing.ASTRA_ROLES:
                self.assertEqual(model, "gpt-6.3-astra")
            else:
                self.assertIn(model, ("gpt-6.1-terra", "gpt-6-luna"))
            config = tomllib.loads((REPO / ".codex/agents" / (role + ".toml")).read_text())
            for mode, skill in [("2d", "documentary-motion"), ("3d", "documentary-three")]:
                if (
                    mode in role
                    or role in routing.PLANNERS
                    or (mode == "3d" and role == "cinematography_reviewer")
                ):
                    path = f".agents/skills/{skill}/SKILL.md"
                    self.assertIn(path, config["developer_instructions"])
                    self.assertIn("name: " + skill, (REPO / path).read_text())

    def test_scriptwriting_cannot_fall_back_to_a_worker_or_inherit(self):
        folder = self.root / "profiles"
        shutil.copytree(REPO / ".codex/agents", folder)
        path = folder / "story_editor.toml"
        source = path.read_text()
        for model in ("gpt-6.1-terra", "gpt-6-luna", "gpt-6.2-sol", None):
            with self.subTest(model=model):
                replacement = f'model = "{model}"' if model else ""
                path.write_text(source.replace('model = "gpt-6.3-astra"', replacement))
                with self.assertRaisesRegex(ValueError, "story_editor"):
                    routing.profiles(folder)

    def test_misconfigured_worker_cannot_inherit_or_escalate(self):
        folder = self.root / "profiles"
        shutil.copytree(REPO / ".codex/agents", folder)
        path = folder / "motion_3d.toml"
        source = path.read_text()
        for bad in ("gpt-6.3-astra", "gpt-6.2-sol", ""):
            path.write_text(source.replace("gpt-6.1-terra", bad))
            with self.assertRaisesRegex(ValueError, "Invalid model"):
                routing.profiles(folder)

    def test_dispatch_approved_batches_and_targeted_repairs(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            routing.dispatch(self.root)
        self.audio()
        self.approve_plan()
        batches = routing.dispatch(self.root)
        self.assertNotIn("footage_assignator", batches)
        self.assertEqual(len(batches["motion_2d"]["briefs"]), 2)
        shot = batches["motion_3d"]["briefs"][0]
        brief = plan.read(self.root, shot.removesuffix(".json"))
        self.assertEqual(brief["cue_frames"], [0, 78, 168])
        self.assertEqual(brief["frames"], 240)
        self.assertEqual(brief["scene"]["spatial"], self.get("techniques")[0]["spatial"])
        self.assertEqual(brief["reference_studies"]["studies"], self.get("techniques")[0]["look"]["studies"])
        self.assertEqual(set(routing.dispatch(self.root, ["V01"])), set(routing.BRANCHES["3d"]))
        with self.assertRaisesRegex(ValueError, "Unknown shot"):
            routing.dispatch(self.root, ["V04"])
        self.post.assert_not_called()

    def test_no_flattened_or_under_specified_reconstruction(self):
        scene = self.get("techniques")[0]
        section = self.get("film")["sections"][0]
        for delta, error in [
            ({"mode": "2d"}, "3D technique"),
            ({"technique": "Unanswered questions"}, "visual treatment"),
            ({"acceptance": "TBD"}, "acceptance"),
            ({"spatial": {**scene["spatial"], "geometry": ""}}, "geometry"),
            ({"spatial": dict.fromkeys(direction.SPATIAL_FIELDS, "Use camera")}, "distinct"),
            ({"technique": "Rack focus", "choices": scene["choices"][1:]}, "3D technique"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                direction.validate_scene({**scene, **delta}, section)

    def test_text_check_follows_animation_and_wipes(self):
        keys = [{"frame": 0, "wipe": 0}, {"frame": 20, "dx": 45}]
        layers.verify_tracks([{"id": "title"}], {"title": keys}, 21)
        self.assertEqual(layers.pose(keys, 10)["wipe"], 0.5)
        with self.assertRaisesRegex(ValueError, "leaves title safe"):
            layers.check_text_motion("title", (130, 40), (1600, 120), (65, 20), keys, 21)
        keys[1]["wipe"] = 1.2
        with self.assertRaisesRegex(ValueError, "wipe"):
            layers.verify_tracks([{"id": "title"}], {"title": keys}, 21)

    def test_three_receipt_tracks_set_label_clip_and_glb(self):
        scene = self.get("techniques")[0]
        shot = self.get("shots")[0]
        clip = self.root / shot["file"]
        clip.write_bytes(b"fixture")
        self.put("shots/V01.scene", {"file": "set.glb"})
        model = self.root / "set.glb"
        model.write_bytes(b"model A")
        sig, _ = three.inputs(self.root, scene)
        self.put("shots/V01.render", {"signature": sig, "clip": spotting.checksum(clip)})
        three.verify(self.root, scene, shot)
        with self.assertRaisesRegex(ValueError, "stale"):
            three.verify(self.root, {**scene, "disclosure": "Changed label"}, shot)
        model.write_bytes(b"model B")
        with self.assertRaisesRegex(ValueError, "stale"):
            three.verify(self.root, scene, shot)
        clip.write_bytes(b"another clip")
        self.assertFalse(three.fresh(self.root, "V01", sig))

    def test_audio_search_kind_work_links_and_cache(self):
        for kind, category in [("music", "12"), ("sfx", "13")]:
            url = urlsplit(opengameart.search_url(kind, "A&B / rain"))
            query = parse_qs(url.query)
            self.assertEqual(query["keys"], ["A&B / rain"])
            self.assertEqual(query["field_art_type_tid[]"], [category])
        html = b"""
        <a href="/content/noise">Menu</a>
        <span class="art-preview-title"><a href="/content/paper">Paper &amp; pen</a></span>
        <span class="art-preview-title"><a href="//other.example/content/false">Wrong</a></span>
        """
        with (
            mock.patch("studio.plan.locked"),
            mock.patch("studio.spotting.viewing"),
            mock.patch("studio.opengameart.urlopen", return_value=io.BytesIO(html)) as request,
        ):
            found = opengameart.find(self.root, "sfx", "F01")
            self.assertEqual(
                found["candidates"],
                [{"title": "Paper & pen", "source": "https://opengameart.org/content/paper"}],
            )
            self.assertEqual(opengameart.find(self.root, "sfx", "F01"), found)
            request.assert_called_once()
            with self.assertRaisesRegex(ValueError, "active cue"):
                opengameart.find(self.root, "music", "M03")

    def test_audio_sources_fail_closed_and_proof_invalidates_seal(self):
        self.audio()
        for kind in ["music", "sfx"]:
            cue = self.get(kind)[0]
            for source in [
                "https://opengameart.org.example/content/a",
                "https://opengameart.org/art-search-advanced?keys=A",
                "https://opengameart.org/content/../download",
            ]:
                with self.assertRaisesRegex(ValueError, "work page"):
                    opengameart.selection(self.root, {**cue, "source": source})
            for key in opengameart.CREDITS:
                with self.assertRaisesRegex(ValueError, key):
                    opengameart.selection(self.root, {**cue, key: "pending"})
        with mock.patch("studio.spotting.viewing", return_value="test"):
            before = plan.audio_inputs(self.root, "music")
            (self.root / "audio/test.txt").write_text("Changed terms")
            self.assertNotEqual(plan.audio_inputs(self.root, "music"), before)
