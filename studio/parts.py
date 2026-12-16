"""Validate the director's concrete, shot-local production assignments."""

from pathlib import PurePosixPath

from .direction import details, specific
from .plan import ID, digest, require
from .routing import BRANCHES


def by_worker(scene, worker):
    return [part for part in scene.get("parts", []) if part.get("worker") == worker]


def phase(scene, part):
    if part["worker"] == "motion_3d" and part["output"] == f"shots/{scene['id']}.mp4":
        return "render_3d"
    return part["worker"]


def validate(scene, controls=None):
    sid = scene["id"]
    choices = scene["choices"]
    count = round(scene["end"] * 24) - round(scene["start"] * 24)
    parts = scene.get("parts")
    require(isinstance(parts, list) and parts, f"{sid} needs production parts")
    roles = BRANCHES[scene["mode"]]
    seen, covered, icons = set(), set(), set()
    allowed = {
        "style_2d": {"style.json"},
        "frame_2d": {f"shots/{sid}.frame.json"},
        "motion_2d": {f"shots/{sid}.motion.json", f"shots/{sid}.mp4"},
        "motion_3d": {f"shots/{sid}.scene.json", f"shots/{sid}.mp4"},
        "camera_3d": {f"shots/{sid}.camera.json"},
        "lighting_3d": {f"shots/{sid}.lights.json"},
        "component_designer": {f"out/{sid}.layers.json"},
    }
    outputs = set()
    if controls is None:
        controls = {}
    for part in parts:
        details(part, sid, "id", "worker", "target", "test", "output")
        pid, worker, output = part["id"], part["worker"], part["output"]
        require(ID.fullmatch(pid) and pid not in seen, f"{sid} bad or duplicate part ID {pid}")
        seen.add(pid)
        require(worker in (*roles, "component_designer"), f"{pid} unknown worker {worker}")
        path = PurePosixPath(output)
        require(
            not path.is_absolute()
            and "\\" not in output
            and all(x not in ("..", ".") for x in output.split("/"))
            and str(path) == output,
            f"{pid} unsafe output",
        )
        require(
            worker == "footage_assignator" or output in allowed[worker],
            f"{pid} output is not owned by {worker}",
        )
        if worker == "footage_assignator":
            require(
                path.suffix.lower()
                in {
                    ".mp4",
                    ".mov",
                    ".mkv",
                    ".webm",
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".tif",
                    ".tiff",
                    ".pdf",
                },
                f"{pid} needs a local footage or evidence file",
            )
        values = part.get("values", [])
        require(
            isinstance(values, list) and bool(values) == (path.suffix == ".json"),
            f"{pid} specify exact values for each JSON deliverable",
        )
        for control in values:
            require(
                isinstance(control, dict)
                and "value" in control
                and isinstance(control.get("path"), list)
                and control["path"]
                and all(
                    (type(k) is int and k >= 0) or (isinstance(k, str) and k.strip())
                    for k in control["path"]
                ),
                f"{pid} invalid control path",
            )
            key = output, tuple(control["path"])
            value = digest(control["value"])
            require(
                controls.setdefault(key, value) == value, f"{pid} conflicting values for {output}"
            )
        outputs.add((worker, output))
        a, b = part.get("from_frame"), part.get("to_frame")
        require(
            type(a) is int and type(b) is int and 0 <= a < b <= count, f"{pid} invalid frame range"
        )
        indices = part.get("choices")
        require(
            isinstance(indices, list)
            and indices
            and all(type(i) is int and 0 <= i < len(choices) for i in indices)
            and len(indices) == len(set(indices)),
            f"{pid} invalid choice indexes",
        )
        for i in indices:
            frame = min(
                count - 1, max(0, round(choices[i]["at"] * 24) - round(scene["start"] * 24))
            )
            require(choices[i]["category"] != "12", f"{pid} leave audio selection to sound review")
            if a <= frame < b:
                covered.add(i)
        steps = part.get("steps")
        require(
            isinstance(steps, list)
            and len(steps) >= 2
            and all(specific(s) for s in steps)
            and len({s.strip().casefold() for s in steps}) == len(steps),
            f"{pid} needs distinct concrete steps",
        )
        ix = part.get("icons", [])
        require(
            isinstance(ix, list)
            and (worker == "component_designer" or not ix)
            and all(type(i) is int and 0 <= i < len(scene.get("icons", [])) for i in ix)
            and len(ix) == len(set(ix)),
            f"{pid} invalid icon indexes",
        )
        icons.update(ix)
    require(
        all(i in covered for i, choice in enumerate(choices) if choice["category"] != "12"),
        f"{sid} uncovered choice",
    )
    for field in ("target", "test"):
        require(
            len({" ".join(part[field].casefold().split()) for part in parts}) == len(parts),
            f"{sid} each part needs a distinct {field}",
        )
    require(set(roles) <= {p["worker"] for p in parts}, f"{sid} missing branch worker")
    require(icons == set(range(len(scene.get("icons", [])))), f"{sid} missing icon coverage")
    # Cues can all occur near the start. The final hold still needs an assignment.
    spans = sorted(
        (p["from_frame"], p["to_frame"])
        for p in parts
        if p["worker"] == "footage_assignator" or p["output"] == f"shots/{sid}.mp4"
    )
    stop = 0
    for start, end in spans:
        require(start <= stop, f"{sid} unassigned output frame {stop}")
        stop = max(stop, end)
    require(stop == count, f"{sid} unassigned output frame {stop}")
    if scene["mode"] in ("2d", "3d"):
        worker = "motion_" + scene["mode"]
        require((worker, f"shots/{sid}.mp4") in outputs, f"{sid} missing final mp4 part")
        if scene["mode"] == "2d":
            require((worker, f"shots/{sid}.motion.json") in outputs, f"{sid} missing motion part")
        if scene["mode"] == "3d":
            require((worker, f"shots/{sid}.scene.json") in outputs, f"{sid} missing scene part")


def verify_values(part, document):
    """Compare exact director-specified fields without evaluating expressions."""
    for control in part["values"]:
        actual = document
        for key in control["path"]:
            if (
                isinstance(actual, list)
                and type(key) is int
                and 0 <= key < len(actual)
                or isinstance(actual, dict)
                and key in actual
            ):
                actual = actual[key]
            else:
                raise ValueError(f"{part['id']} missing approved control {control['path']}")
        require(
            digest(actual) == digest(control["value"]),
            f"{part['id']} differs from Astra's approved value at {control['path']}",
        )
