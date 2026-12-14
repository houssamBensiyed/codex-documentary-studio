"""Offline rejection, revision and recheck tests with disposable metadata."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from studio import plan, review, signals, sound


class Detection(unittest.TestCase):
    def test_detect_short_hole_but_allow_marked_rest(self):
        music = np.full(120, -35.0)
        music[20:24] = -100
        music[60:80] = -100
        ref = np.full(120, -22.0)
        encoded = ref.copy()
        encoded[90:94] = -90
        flags = signals.audio_flags(
            music,
            music,
            np.full(120, -50.0),
            ref,
            encoded,
            [{"category": "rest", "start": 3, "end": 4}],
            6,
        )
        gaps = [f for f in flags if "near-silence" in f["reason"]]
        self.assertEqual([(f["start"], f["end"]) for f in gaps], [(1, 1.2)])
        self.assertEqual(
            {f["role"] for f in flags if "Final audio" in f["reason"]}, {"music", "sfx"}
        )

    def test_mono_loss_and_competing_effect(self):
        music = np.full(100, -35.0)
        other = music.copy()
        other[12:23] = -60
        effects = np.full(100, -50.0)
        effects[45:51] = -27
        flags = signals.audio_flags(music, other, effects, music, music, [], 5)
        self.assertEqual([f["role"] for f in flags], ["music", "sfx"])

    def test_freeze_flash_and_black_frames_bound_to_shots(self):
        light = np.full(144, 75.0)
        light[10] = 240
        light[60:63] = 0
        motion = np.ones(144)
        motion[1:45] = 0
        motion[96:] = 0
        scenes = [
            {"id": "V" + str(i), "mode": mode, "start": 2 * i, "end": 2 * i + 2}
            for i, mode in enumerate(("2d", "3d", "footage"))
        ]
        flags = signals.frame_flags(light, motion, scenes)
        self.assertEqual([f["role"] for f in flags], ["2d", "2d", "3d"])
        self.assertTrue(any("flash" in f["reason"] for f in flags))
        self.assertTrue(any("black" in f["reason"] for f in flags))
        self.assertTrue(any("freeze" in f["reason"] for f in flags))

    def test_direct_cut_has_no_double_fade(self):
        rows = [
            {"start": 0, "end": 2, "category": "hope", "energy": "low"},
            {
                "start": 2,
                "end": 4,
                "category": "reflection",
                "energy": "low",
                "transition_reason": "Intentional cut on a physical action.",
            },
        ]
        x = np.sin(2 * np.pi * 200 * np.arange(2 * sound.RATE) / sound.RATE).astype("f")
        with mock.patch("studio.sound.excerpt", return_value=np.stack([x, x], axis=1)):
            bed = sound.arrange(None, rows, 4 * sound.RATE)
        level = sound.db(sound.levels(bed, sound.HOP))
        self.assertGreater(min(level[38:42]), -35)


class FinalReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "film"
        shutil.copytree(Path(__file__).resolve().parents[1] / "examples/harbour", self.root)
        # Stand-ins for hashing only. No video, imagery or listening is generated.
        for name in [
            "Film.mp4",
            "Voice-only.mp4",
            "music-bed.wav",
            "effects.wav",
            "mix.wav",
            "Draft.srt",
        ]:
            path = self.root / "out" / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"fixture")
        (self.root / "shots").mkdir(exist_ok=True)
        for shot in plan.read(self.root, "shots"):
            (self.root / shot["file"]).write_bytes(b"test")
        plan.save(self.root / "locks/sfx.json", {"signature": "example"})
        for patch in [
            mock.patch("studio.review.locked"),
            mock.patch("studio.review.inspect_export", return_value=[]),
        ]:
            patch.start()
            self.addCleanup(patch.stop)
        redirect = contextlib.redirect_stdout(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        self.directory = review.prepare(self.root)

    def reports(self):
        # Synthetic sign-offs exercise the validator on the test fixture only.
        for role in review.ROLES:
            path = self.directory / (role + ".json")
            if not path.is_file():
                continue
            report = plan.read(self.directory, role)
            report.update(played_final=True, playback_method="Unit test fixture")
            report["checks"] = {k: "Fixture observation for " + k for k in report["checks"]}
            for key, item in report["items"].items():
                item.update(decision="pass", evidence="Test observation for " + key)
                if "heard_tone" in item:
                    item.update(
                        heard_tone="unresolved", fit_to_words="Question still open at the line"
                    )
                if "worker_response" in item:
                    item["worker_response"] = "Worker replaced excerpt in fixture."
            plan.save(path, report)

    def change(self, role, key, **details):
        data = plan.read(self.directory, role)
        data["items"][key].update(details)
        plan.save(self.directory / (role + ".json"), data)

    def reject(self):
        with self.assertRaisesRegex(ValueError, "Review incomplete"):
            review.verify(self.root)

    def test_camera_lighting_and_layout_are_routed_separately(self):
        self.reports()
        packet = plan.read(self.directory, "manifest")["assignments"]
        for role, key, worker in [
            ("cinematography", "cinematography-0001", "lighting_3d"),
            ("cinematography", "cinematography-0002", "camera_3d"),
            ("2d", "2d-0001", "frame_2d"),
        ]:
            self.assertIn(key, packet[role])
            self.change(
                role,
                key,
                decision="revise",
                worker=worker,
                fix="Make the specific correction",
                retest="Review on the full cut",
            )
        self.reject()
        self.assertEqual(
            {r["worker"] for r in plan.read(self.directory, "requests")},
            {"lighting_3d", "camera_3d", "frame_2d"},
        )

    def test_cinematography_is_required_per_reconstruction(self):
        self.reports()
        self.change("cinematography", "cinematography-0002", decision="pending")
        self.reject()
        self.assertEqual(
            set(plan.read(self.root, "out/review-status")["pending"]), {"cinematography"}
        )

    def test_blank_and_missing_forms_cannot_pass(self):
        self.reject()
        self.reports()
        (self.directory / "3d.json").rename(self.directory / "missing.json")
        self.reject()
        self.assertEqual(plan.read(self.root, "out/review-status")["roles"]["3d"], "pending")

    def test_all_intersections_and_transitions_including_rests(self):
        items = plan.read(self.directory, "manifest")["assignments"]
        self.assertEqual(sum(t["kind"] == "tone" for t in items["music"].values()), 5)
        self.assertEqual(sum(t["kind"] == "transition" for t in items["music"].values()), 2)
        self.assertEqual(items["music"]["music-0003"]["intended"], "investigation")
        self.assertEqual(items["music"]["music-0003"]["listen_from"], 16)
        self.assertEqual(items["sfx"]["sfx-0001"]["music"], ["M01"])
        self.assertEqual(items["3d"]["3d-0001"]["disclosure"], "Illustrative reconstruction")

    def test_cut_without_animated_shots_still_reviews_sound(self):
        scenes = plan.read(self.root, "techniques")
        for row in scenes:
            row.update(mode="footage", icons=[])
        plan.save(self.root / "techniques.json", scenes)
        plan.save(self.root / "sfx.json", [])
        items = review.assignments(self.root, [], [])
        self.assertFalse(items["3d"] or items["2d"])
        self.assertEqual(items["sfx"]["sfx-0001"]["kind"], "overview")

    def test_missing_tone_and_out_of_window_observations(self):
        self.reports()
        self.change("music", "music-0001", fit_to_words="OK")
        self.change("2d", "2d-0001", at=20)
        self.reject()
        self.assertEqual(set(plan.read(self.root, "out/review-status")["pending"]), {"music", "2d"})

    def test_wrong_reviewer_and_missing_playback(self):
        self.reports()
        for role in ("sfx", "3d"):
            form = plan.read(self.directory, role)
            if role == "sfx":
                form["reviewer"] = "sfx_marker"
            else:
                form["played_final"] = False
            plan.save(self.directory / (role + ".json"), form)
        self.reject()
        self.assertEqual(set(plan.read(self.root, "out/review-status")["pending"]), {"sfx", "3d"})

    def test_revision_stays_open_until_new_cut_and_recheck(self):
        self.reports()
        self.change(
            "music",
            "music-0001",
            decision="revise",
            at=4.5,
            evidence="Resolution before narrator asks the question.",
            fix="Keep a low pulse through the question.",
            retest="Replay the first ten seconds in mono.",
        )
        self.reject()
        self.assertIn("music_marker", (self.directory / "fixes.csv").read_text())
        previous = self.directory
        self.assertEqual(review.prepare(self.root), previous)
        self.change("music", "music-0001", decision="pass", fix="", retest="")
        self.reject()
        (self.root / "out/Film.mp4").write_bytes(b"revised")
        self.directory = review.prepare(self.root)
        self.assertNotEqual(self.directory, previous)
        self.reject()
        self.reports()
        new = plan.read(self.directory, "manifest")["assignments"]["music"]
        key = next(k for k, t in new.items() if t["kind"] == "recheck")
        self.assertEqual(new[key]["original"]["at"], 4.5)
        self.change("music", key, worker_response="")
        self.reject()
        self.change(
            "music", key, worker_response="Music worker moved the resolution to the answer."
        )
        self.assertEqual(review.verify(self.root)["status"], "passed")
        self.assertEqual(review.status(self.root)[0], "passed")
        self.change("music", key, decision="pending")
        self.assertEqual(review.status(self.root)[0], "pending verification")

    def test_copied_evidence_is_incomplete(self):
        self.reports()
        self.change("2d", "2d-0002", evidence="Test observation for 2d-0001")
        self.reject()

    def test_outstanding_request_survives_export_without_compile_and_then_closes(self):
        self.reports()
        self.change(
            "sfx",
            "sfx-0001",
            decision="revise",
            at=2.6,
            fix="Shorten the tail of the paper movement.",
            retest="Listen at the end of the word.",
        )
        (self.root / "out/Film.mp4").write_bytes(b"second")
        self.directory = review.prepare(self.root)
        self.assertEqual(
            sum(
                t["kind"] == "recheck"
                for t in plan.read(self.directory, "manifest")["assignments"]["sfx"].values()
            ),
            1,
        )
        self.reports()
        review.verify(self.root)
        (self.root / "out/Film.mp4").write_bytes(b"third")
        self.directory = review.prepare(self.root)
        self.assertFalse(
            any(
                t["kind"] == "recheck"
                for t in plan.read(self.directory, "manifest")["assignments"]["sfx"].values()
            )
        )

    def test_stale_source_and_changed_master(self):
        self.reports()
        review.verify(self.root)
        for name in (
            "shots/V02.mp4",
            "out/Film.mp4",
            "out/Voice-only.mp4",
            "out/music-bed.wav",
            "out/Draft.srt",
        ):
            path = self.root / name
            before = path.read_bytes()
            path.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "stale"):
                review.verify(self.root)
            path.write_bytes(before)

    def test_unreviewed_flag_or_missing_item_blocks_approval(self):
        flags = [{"role": "3d", "start": 2, "end": 3, "reason": "Possible flicker"}]
        packet = {"assignments": review.assignments(self.root, flags, []), "cut": "x"}
        report = review.template("x", "3d", packet["assignments"]["3d"])
        key = next(k for k, v in packet["assignments"]["3d"].items() if v["kind"] == "inspect")
        del report["items"][key]
        with self.assertRaisesRegex(ValueError, "exact assigned"):
            review.evaluate("3d", report, packet)

    def test_unexplained_back_to_back_music_requires_a_crossfade(self):
        cues = plan.read(self.root, "music")
        cues[1]["start"] = 19
        with self.assertRaisesRegex(ValueError, "transition_reason"):
            plan.score(self.root, plan.film(self.root), cues)
        cues[1]["transition_reason"] = "A deliberate cut lands on the reveal."
        plan.score(self.root, plan.film(self.root), cues)
