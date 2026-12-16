"""Network-free fixtures exercise the handoff contract, never real playback."""

import csv
from unittest.mock import patch

from test_studio import Project

from studio import export, plan, visual_review


def reviewed(folder):
    packet = plan.read(folder, "manifest")
    form = {"version": folder.name, "model": visual_review.MODEL,
            "reviewer": visual_review.REVIEWER, "scenes": {}}
    for sid, item in packet["inputs"]["items"].items():
        requests = [{"id": rid} for rid in packet["rechecks"][sid]]
        row = form["scenes"][sid] = visual_review.blank(item, requests)
        row.update(watched=True, heard=True, acceptance=f"Fixture outcome {sid}", decision="approve")
        row["continuity"] = {edge: f"{sid} {edge} cut" for edge in row["continuity"]}
        for study in item["scene"]["look"]["studies"]:
            key = str(study["choice"])
            row["comparisons"][key].update(
                watched=True, reference_s=study["from_s"], at=item["scene"]["start"],
                reference=f"Source {sid} {key}", rendered=f"Render {sid} {key}",
                comparison=f"Transfer {sid} {key}", decision="approve",
            )
        for part in item["scene"]["parts"]:
            row["parts"][part["id"]].update(frame=part["from_frame"], observed=f"Observed {sid} {part['id']}", decision="approve")
        row["rechecks"] = {key: "Fixture retest " + key for key in row["rechecks"]}
    return form


def approve_visual(root):
    folder = visual_review.prepare(root)
    plan.save(folder / "review.json", reviewed(folder))
    visual_review.clearance(root, submit=True)
    return folder


class VisualReview(Project):
    def setUp(self):
        super().setUp()
        self.audio()
        self.approve_plan()
        self.shots = self.get("shots")
        for shot in self.shots:
            shot["review"] = "Fixture rights check"
            (self.root / shot["file"]).write_bytes(shot["id"].encode())
        self.put("shots", self.shots)

    def test_pending_and_partial_coverage(self):
        with self.assertRaisesRegex(ValueError, "visual-review"):
            visual_review.clearance(self.root)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            visual_review.prepare(self.root, ["wrong"])
        path = self.root / self.shots[1]["file"]
        path.unlink()
        first = visual_review.prepare(self.root, ["V01"])
        first_item = plan.read(first, "manifest")["inputs"]["items"]["V01"]
        self.assertTrue(first_item["neighbors"]["outgoing"]["pending"])
        voice = first_item["voice"]
        self.assertTrue((self.root / voice["file"]).is_file())
        self.assertEqual((voice["from_s"], voice["to_s"]), (0, 10))
        self.assertEqual(first, visual_review.prepare(self.root, ["V01"]))
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        self.assertEqual(len(plan.read(first, "result")["pending"]), 3)
        plan.save(first / "review.json", reviewed(first))
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        self.assertEqual(set(plan.read(first, "result")["pending"]), {"V02", "V03"})
        path.write_bytes(b"second")
        second = visual_review.prepare(self.root, ["V02"])
        rows = plan.read(second, "review")["scenes"]
        self.assertEqual(rows["V01"]["decision"], "pending")
        self.assertTrue(rows["V01"]["watched"])
        self.assertEqual(rows["V01"]["continuity"], {"outgoing": ""})
        self.assertEqual(rows["V02"]["decision"], "pending")
        self.assertNotIn("V03", rows)
        approve_visual(self.root)
        visual_review.clearance(self.root)

    def test_review_requires_playback_timing_and_every_study(self):
        folder = visual_review.prepare(self.root)
        for change in ("model", "worker", "missing", "wrong binding", "unseen", "time",
                       "unwatched", "outside", "generic", "duplicate", "choice", "revise",
                       "unheard", "cut"):
            with self.subTest(change=change):
                form = reviewed(folder)
                rows = form["scenes"]
                row = rows["V02"]
                pair = next(iter(row["comparisons"].values()))
                if change == "model":
                    form["model"] = "gpt-6.1-terra"
                if change == "worker":
                    form["reviewer"] = "motion_2d"
                if change == "missing":
                    del rows["V01"]
                if change == "wrong binding":
                    row["binding"] = "old"
                if change == "unseen":
                    row["watched"] = False
                if change == "unheard":
                    row["heard"] = False
                if change == "cut":
                    row["continuity"]["outgoing"] = ""
                if change == "time":
                    pair["reference_s"] = 2
                if change == "unwatched":
                    pair["watched"] = False
                if change == "outside":
                    pair["at"] = 0
                if change == "generic":
                    pair["comparison"] = "Looks good"
                if change == "duplicate":
                    pair["rendered"] = next(iter(rows["V01"]["comparisons"].values()))["rendered"]
                if change == "choice":
                    row["comparisons"].popitem()
                if change == "revise":
                    pair["decision"] = "revise"
                plan.save(folder / "review.json", form)
                with self.assertRaises(ValueError):
                    visual_review.clearance(self.root, submit=True)
        with patch("studio.export.conform") as conform, self.assertRaises(ValueError):
            export.picture(self.root)
        conform.assert_not_called()

    def reject(self, folder, worker="motion_2d"):
        form = reviewed(folder)
        row = form["scenes"]["V02"]
        key = next(iter(row["comparisons"]))
        row["comparisons"][key]["decision"] = "revise"
        parts = plan.read(folder, "manifest")["inputs"]["items"]["V02"]["scene"]["parts"]
        part = next(p for p in parts if p["worker"] == "motion_2d" and int(key) in p["choices"])
        row["parts"][part["id"]]["decision"] = "revise"
        row.update(decision="revise", fixes=[{
            "choice": int(key), "part": part["id"], "at": 11, "worker": worker,
            "problem": "Map moves before the narration cue", "fix": "Delay by six frames",
            "retest": "First move lands on 'harbour'",
        }])
        plan.save(folder / "review.json", form)

    def test_worker_routing_and_repeated_revisions(self):
        first = visual_review.prepare(self.root)
        self.reject(first, worker="scene_director")
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        self.assertFalse(plan.read(first, "result")["requests"])
        self.reject(first)
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        with (first / "corrections.csv").open(encoding="utf-8-sig") as stream:
            (issue,) = csv.DictReader(stream)
        self.assertEqual((issue["worker"], issue["scene"], issue["at"]), ("motion_2d", "V02", "11"))
        self.assertIn("six frames", issue["fix"])
        plan.save(first / "review.json", reviewed(first))
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        shot = self.shots[1]
        shot["review"] = "Edited note"
        self.put("shots", self.shots)
        with self.assertRaisesRegex(ValueError, "replace"):
            visual_review.prepare(self.root)
        path = self.root / shot["file"]
        path.write_bytes(b"second")
        with self.assertRaisesRegex(ValueError, "response"):
            visual_review.prepare(self.root)
        reply = {"change": "Delayed the boat", "test": "Checked cue frame 24"}
        shot["responses"] = {issue["id"]: reply}
        self.put("shots", self.shots)
        second = visual_review.prepare(self.root)
        rows = plan.read(second, "review")["scenes"]
        self.assertEqual(rows["V01"]["decision"], "pending")
        self.assertTrue(rows["V01"]["watched"])
        self.assertFalse(rows["V02"]["watched"])
        self.assertEqual(rows["V02"]["decision"], "pending")
        self.reject(second)  # Even a return before --submit must survive.
        path.write_bytes(b"third")
        with self.assertRaisesRegex(ValueError, "response"):
            visual_review.prepare(self.root)
        (again,) = plan.read(second, "result")["requests"]
        shot["responses"][again["id"]] = reply
        self.put("shots", self.shots)
        third = visual_review.prepare(self.root)
        report = reviewed(third)
        checks = report["scenes"]["V02"]["rechecks"]
        self.assertEqual(set(checks), {issue["id"], again["id"]})
        del checks[issue["id"]]
        plan.save(third / "review.json", report)
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        approve_visual(self.root)
        (self.root / self.shots[0]["file"]).write_bytes(b"unrelated change")
        fourth = visual_review.prepare(self.root)
        rows = plan.read(fourth, "review")["scenes"]
        self.assertEqual(rows["V02"]["decision"], "pending")
        self.assertEqual(rows["V02"]["continuity"], {"incoming": "", "outgoing": "V02 outgoing cut"})
        self.assertEqual(rows["V03"]["decision"], "approve")
        self.assertEqual(rows["V01"]["decision"], "pending")
        self.assertFalse(plan.read(fourth, "manifest")["requests"])
        approve_visual(self.root)

    def test_changed_review_render_offset_and_reference(self):
        folder = approve_visual(self.root)
        report = plan.read(folder, "review")
        plan.save(folder / "review.json", {**report, "model": "other"})
        with self.assertRaisesRegex(ValueError, "changed"):
            visual_review.clearance(self.root)
        plan.save(folder / "review.json", report)
        self.shots[0]["offset"] = 0.5
        self.put("shots", self.shots)
        with self.assertRaisesRegex(ValueError, "Stale"):
            visual_review.clearance(self.root)
        self.shots[0]["offset"] = 0
        self.put("shots", self.shots)
        (self.root / self.shots[0]["file"]).write_bytes(b"new content")
        with self.assertRaisesRegex(ValueError, "Stale"):
            visual_review.clearance(self.root, submit=True)
        folder = approve_visual(self.root)
        packet = plan.read(folder, "manifest")
        item = packet["inputs"]["items"]["V01"]
        source = next(iter(item["sources"].values()))
        (self.root / source["clip"]).write_bytes(b"new source content")
        with self.assertRaisesRegex(ValueError, "stale"):
            visual_review.clearance(self.root)
        item["scene"]["look"]["studies"][0]["transfer"] = "Tampered"
        plan.save(folder / "manifest.json", packet)
        with self.assertRaisesRegex(ValueError, "manifest changed"):
            visual_review.clearance(self.root)

    def test_exclude_review_files_and_other_scenes_reference_media(self):
        for directory in ("references", "visual-review"):
            path = self.root / directory / "comparison.mp4"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"local proxy")
            self.shots[1]["file"] = str(path.relative_to(self.root))
            self.put("shots", self.shots)
            with self.assertRaisesRegex(ValueError, "cannot be final"):
                visual_review.prepare(self.root, ["V02"])
        # Use a distinct source on another scene and refresh its approved binding.
        source = self.get("techniques")[0]["look"]["media"]
        (self.root / f"references/samples/{source}.mp4").write_bytes(b"borrowed")
        self.approve_plan()
        self.shots[1]["file"] = "shots/V02.mp4"
        (self.root / self.shots[1]["file"]).write_bytes(b"borrowed")
        self.put("shots", self.shots)
        with self.assertRaisesRegex(ValueError, "reference footage"):
            visual_review.prepare(self.root, ["V02"])

    def test_changing_only_the_result_cannot_clear_a_pending_review(self):
        folder = visual_review.prepare(self.root)
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root, submit=True)
        result = plan.read(folder, "result")
        result.update(status="approved", pending={})
        plan.save(folder / "result.json", result)
        with self.assertRaisesRegex(ValueError, "blocked"):
            visual_review.clearance(self.root)
