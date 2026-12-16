"""End-to-end workflow tests. Only the Codex transport and media are synthetic."""

import json
from pathlib import Path
from unittest.mock import patch

from test_speed import entry
from test_studio import Project
from test_visual_review import reviewed

from studio import direction, execution, plan, routing, visual_review


class Execution(Project):
    exercise_execution = True  # No patches to plan, build or review gates.

    def setUp(self):
        super().setUp()
        proxy = patch("studio.compare.render_pair")  # Fixture media are synthetic bytes.
        self.pairs = proxy.start()
        self.addCleanup(proxy.stop)
        self.audio()
        self.calls = []
        self.transform = lambda role, value: value
        self.reuse = self.substitute = None

    def models(self):
        efforts = [{"reasoningEffort": e} for e in ("low", "medium")]
        return [
            entry(m, supportedReasoningEfforts=efforts)
            for m in (direction.MODEL, "gpt-6-luna", "gpt-6.1-terra")
        ]

    def turn(self, *, model, effort, instructions, prompt, cwd, read_only):
        if not prompt.startswith("{"):
            self.assertTrue(read_only)
            fastest = "gpt-6-luna" if effort == "low" else "gpt-6.1-terra"
            return {"model": model, "elapsed_s": 1 if model == fastest else 2, "text": "READY"}
        task = json.loads(prompt)
        role = task["role"]
        self.calls.append((role, model, task.get("phase")))
        self.assertEqual(read_only, role in routing.ASTRA_ROLES)
        if role == direction.DIRECTOR:
            data = self.get("techniques")
        elif role == direction.REVIEWER:
            data = self.reviewed(Path(task["packet"]))
        elif role == visual_review.REVIEWER:
            data = reviewed(Path(task["packet"]))
        else:
            data = {}
            for sid, job in task["jobs"].items():
                brief = plan.read(self.root, job["brief"].removesuffix(".json"))
                self.assertEqual(brief["worker"], role)
                checks = {}
                for part in job["parts"]:
                    self.assertIn(part, brief["assigned_parts"])
                    self.assertEqual(part["worker"], role)
                    path = self.root / part["output"]
                    if role == "component_designer":
                        (self.root / "icons/prop.png").write_bytes(b"fixture")
                        plan.save(
                            path, {"ready": True, "layers": {"ship": {"file": "icons/prop.png"}}}
                        )
                    elif path.suffix == ".json":
                        if not path.exists():
                            plan.save(
                                path,
                                {
                                    "background": "paper",
                                    "tracks": {
                                        "route": [{"frame": 0}, {"frame": 96}, {"frame": 164}]
                                    },
                                },
                            )
                        payload = json.loads(path.read_text())
                        if role == "camera_3d" and job["fixes"]:
                            payload["keys"][0]["position"][0] -= 0.05
                        plan.save(path, payload)
                    else:
                        path.write_bytes(f"{sid}-{part['id']}-{len(self.calls)}".encode())
                    checks[part["id"]] = "Inspected " + part["target"]
                data[sid] = {
                    "checks": checks,
                    "repairs": {
                        f["id"]: {"change": "Moved the key", "test": "Checked the margin"}
                        for f in job["fixes"]
                    },
                }
                if task["phase"] in execution.FINAL:
                    data[sid]["shot"] = {
                        "id": sid,
                        "file": f"shots/{sid}.mp4",
                        "offset": 0,
                        "source": "Fixture",
                        "license": "Local",
                        "review": "Checked rights",
                    }
        data = self.transform(role, data)
        return {
            "model": self.substitute or model,
            "thread": self.reuse or f"thread-{len(self.calls)}",
            "turn": f"turn-{len(self.calls)}",
            "text": json.dumps(data),
        }

    def stage(self, stage, shots=None):
        from types import SimpleNamespace

        execution.run(self.root, stage, SimpleNamespace(models=self.models, run=self.turn), shots)

    def approve(self):
        self.stage("plan")
        self.stage("plan-review")

    def test_complete_and_cached(self):
        self.stage("mark")
        self.approve()
        self.stage("build")
        self.stage("review")
        visual_review.clearance(self.root)
        self.assertEqual(self.pairs.call_count, 8)
        count = len(self.calls)
        self.stage("build")
        self.assertEqual(count, len(self.calls))
        self.assertIn(("motion_3d", "gpt-6.1-terra", "render_3d"), self.calls)
        self.assertIn(("camera_3d", "gpt-6-luna", "camera_3d"), self.calls)
        self.assertTrue(
            all(model == direction.MODEL for role, model, phase in self.calls if not phase)
        )
        _, packet = visual_review.current(self.root)
        for item in packet["inputs"]["items"].values():
            self.assertEqual(set(item["execution"]), {p["id"] for p in item["scene"]["parts"]})

    def test_no_paper_approvals_or_silent_fallback(self):
        with self.assertRaisesRegex(ValueError, "execution record"):
            direction.prepare(self.root)
        self.substitute = "gpt-6.1-terra"
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            self.stage("plan")
        self.substitute = None
        self.stage("plan")
        folder = direction.prepare(self.root)
        plan.save(folder / "review.json", self.reviewed(folder))
        with self.assertRaisesRegex(ValueError, "execution record"):
            plan.seal(self.root, "techniques")
        self.reuse = "thread-2"
        with self.assertRaisesRegex(ValueError, "independent"):
            self.stage("plan-review")

    def test_final_reviewer_must_be_independent_of_entire_team(self):
        self.approve()
        self.stage("build")
        for previous in ("thread-1", "thread-2", "thread-3"):
            self.reuse = previous
            with self.assertRaisesRegex(ValueError, "independent"):
                self.stage("review")
        self.reuse = None
        self.stage("review")

    def test_pending_plan_cannot_be_cleared_by_editing_status(self):
        self.stage("plan")

        def incomplete(role, data):
            data["scenes"]["V01"]["parts"].pop("camera")
            return data

        self.transform = incomplete
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.stage("plan-review")
        folder, _ = direction.current(self.root)
        state = plan.read(folder, "result")
        state.update(status="approved", pending=[])
        plan.save(folder / "result.json", state)
        with self.assertRaisesRegex(ValueError, "blocked"):
            direction.clearance(self.root)

    def test_missing_part_plan_and_incomplete_inspections(self):
        def omit(role, form):
            if role == direction.DIRECTOR:
                form[0]["parts"] = []
            else:
                form["scenes"]["V01"]["parts"].pop("light")
            return form

        self.transform = omit
        with self.assertRaisesRegex(ValueError, "parts"):
            self.stage("plan")
        self.transform = lambda role, value: value
        self.stage("plan")
        self.transform = omit
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.stage("plan-review")
        self.transform = lambda role, value: value
        self.stage("plan-review")
        self.stage("build")
        self.transform = omit
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.stage("review")

    def test_no_worker_substitution_or_missing_tests(self):
        self.approve()
        self.substitute = direction.MODEL
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            self.stage("build", ["V01"])
        self.substitute = None

        def omit(role, data):
            data["V01"]["checks"] = {}
            return data

        self.transform = omit
        with self.assertRaisesRegex(ValueError, "test result"):
            self.stage("build", ["V01"])

    def test_worker_files_and_review_must_still_match(self):
        self.approve()
        self.stage("build")
        self.stage("review")
        folder, _ = visual_review.current(self.root)
        form = plan.read(folder, "review")
        saved = (folder / "review.json").read_bytes()
        form["scenes"]["V01"]["acceptance"] = "Manual edit"
        plan.save(folder / "review.json", form)
        with self.assertRaises(ValueError):
            visual_review.clearance(self.root, submit=True)
        (folder / "review.json").write_bytes(saved)
        lights = self.get("shots/V01.lights")
        lights["lights"][1]["keys"][1]["intensity"] = 1
        self.put("shots/V01.lights", lights)
        with self.assertRaisesRegex(ValueError, "approved value"):
            visual_review.clearance(self.root)
        lights["lights"][1]["keys"][1]["intensity"] = 17
        lights["exposure"] = 0.99
        self.put("shots/V01.lights", lights)
        with self.assertRaisesRegex(ValueError, "stale"):
            visual_review.clearance(self.root)
        self.stage("build", ["V01"])
        (self.root / "icons/prop.png").write_bytes(b"changed art")
        with self.assertRaisesRegex(ValueError, "stale"):
            visual_review.prepare(self.root, ["V02"])

    def test_return_rebuilds_owner_and_dependents(self):
        self.approve()
        self.stage("build")

        def reject(role, form):
            row = form["scenes"]["V01"]
            row["decision"] = row["comparisons"]["0"]["decision"] = "revise"
            row["parts"]["camera"]["decision"] = "revise"
            row["fixes"] = [
                {
                    "worker": "camera_3d",
                    "part": "camera",
                    "choice": 0,
                    "problem": "Edge cropped",
                    "fix": "Move back",
                    "retest": "Check edge",
                    "at": 1,
                }
            ]
            return form

        self.transform = reject
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.stage("review")
        self.transform = lambda role, value: value
        n = len(self.calls)
        self.stage("build", ["V01"])
        self.assertEqual([c[2] for c in self.calls[n:]], ["camera_3d", "render_3d"])
        self.stage("review")
        visual_review.clearance(self.root)
