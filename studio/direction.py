"""Script-driven scene plans and independent review before visual production."""

import json
import re
from importlib.resources import files

from .plan import digest, fields, film, intersects, number, read, require, save, sheet, validate

DIRECTOR = "scene_director"
REVIEWER = "scene_director_reviewer"
MODEL = "gpt-6.3-astra"
CATALOG = json.loads(files("studio").joinpath("pyramid.json").read_text(encoding="utf8"))
INDEX = {
    (code, technique): group
    for code, category in CATALOG.items()
    for group, techniques in category["groups"].items()
    for technique in techniques
}
CHECKS = ("fit", "selection", "integrity", "continuity")
ROUTING = (
    "parts",
    "technique",
    "mode",
    "movement",
    "choices",
    "source_plan",
    "incoming",
    "outgoing",
    "disclosure",
    "icons",
    "spatial",
    "look",
)


def describe():
    for code, category in CATALOG.items():
        print(code, category["name"])
        for group, techniques in category["groups"].items():
            print("  " + group + " — " + ", ".join(techniques))


def specific(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "",
        "pass",
        "approve",
        "yes",
        "no",
        "ok",
        "good",
        "tbd",
        "n/a",
        "none",
        "todo",
        "pending",
        "looks good",
        "fine",
        "unknown",
    }


def details(row, context, *names):
    require(isinstance(row, dict), f"{context} must be an object")
    for name in names:
        require(specific(row.get(name)), f"{context} needs a specific {name}")


def lookup(item, sid):
    details(item, sid, "category", "technique", "why")
    key = (item["category"], item["technique"])
    require(key in INDEX, f"{sid} unknown category/technique {key}. See python -m studio pyramid")
    return key


DEPTH = {"3D reconstructions", "3D reconstruction", "3D animation", "3D object showcases"}
SPATIAL_FIELDS = ("depth_reason", "geometry", "materials", "blocking", "lighting", "camera")


def visual(key):
    # A sound, narrative device, cut or grade alone does not say what to build.
    return key[0] not in ("07", "10", "11", "12") and INDEX[key] != "Editing Techniques"


def validate_scene(row, section):
    sid = row["id"]
    details(
        row,
        sid,
        "narrative",
        "information",
        "emotion",
        "why",
        "movement",
        "incoming",
        "outgoing",
        "source_plan",
        "acceptance",
    )
    choices = row.get("choices")
    require(isinstance(choices, list) and choices, f"{sid} needs a pyramid selection")
    selected = set()
    reasons = set()
    for item in choices:
        key = lookup(item, sid)
        details(item, sid, "how")
        fields(item, "cue")
        at = item.get("at")
        require(number(at) and row["start"] <= at < row["end"], f"{sid} cue time outside scene")
        cue = re.escape(item["cue"].strip())
        require(
            re.search(rf"(?<!\w){cue}(?!\w)", section["text"]),
            f"{sid} cue must quote its narration",
        )
        require((key, at) not in selected, f"{sid} duplicate technique at that time")
        selected.add((key, at))
        reason = " ".join(item["why"].casefold().split())
        require(reason not in reasons, f"{sid} justify each technique separately")
        reasons.add(reason)
    require(
        any(key[1] == row["technique"] for key, _ in selected),
        f"{sid} primary technique missing from choices",
    )
    require(
        any(visual(key) and key[1] == row["technique"] for key, _ in selected),
        f"{sid} primary must be a visual treatment",
    )
    other = lookup(row.get("alternative"), sid + " alternative")
    require(
        visual(other) and other[1] not in {key[1] for key, _ in selected},
        f"{sid} compare a different alternative visual treatment",
    )
    spatial = any(key[1] in DEPTH for key, _ in selected)
    require(
        spatial == (row["mode"] == "3d"),
        f"{sid} pair a 3D technique with mode 3d for Three.js production",
    )
    if spatial:
        brief = row.get("spatial")
        details(brief, f"{sid} spatial brief", *SPATIAL_FIELDS)
        require(
            len({" ".join(brief[k].casefold().split()) for k in SPATIAL_FIELDS})
            == len(SPATIAL_FIELDS),
            f"{sid} give each spatial specialist distinct instructions",
        )
    else:
        require("spatial" not in row, f"{sid} route the spatial brief to mode 3d")
    if row["mode"] == "3d" or any(
        key[1]
        in {
            "Historical reenactments",
            "Historical recreations",
            "Silhouette recreations",
            "Investigative reconstruction",
            "Artistic recreation",
            "Cinematic AI recreations",
            "Photorealistic AI videos",
            "3D reconstructions",
            "3D reconstruction",
            "AI-generated images",
        }
        for key, _ in selected
    ):
        details(row, sid, "disclosure")
    require(
        isinstance(row.get("responses", {}), dict),
        f"{sid} responses must map correction IDs to replies",
    )


def snapshot(root, *, scenes=None):
    from .assets import voice_file
    from .spotting import checksum

    story = film(root)
    takes = {}
    for section in story["sections"]:
        path = voice_file(root, section)
        require(
            path.is_file() and path.stat().st_size,
            f"Missing {path.name}. Provide the section take before scene review.",
        )
        takes[section["id"]] = checksum(path)
    from .references import verify

    scenes = read(root, "techniques") if scenes is None else scenes
    references = verify(root, scenes, story)
    from . import parts
    controls = {}
    for scene in scenes:
        parts.validate(scene, controls)
    return {
        "references": references,
        "model": MODEL,
        "director": DIRECTOR,
        "catalog": digest(CATALOG),
        "film": story,
        "research": checksum(root / "research.md") if (root / "research.md").exists() else None,
        "voice": takes,
        "scenes": scenes,
    }


def current(root):
    require(
        (root / "direction/current.json").is_file(), "Run scene-review before sealing techniques"
    )
    version = read(root, "direction/current")["version"]
    require(
        isinstance(version, str)
        and len(version) == 64
        and all(x in "0123456789abcdef" for x in version),
        "Invalid scene review version",
    )
    folder = root / "direction" / version
    packet = read(folder, "plan")
    require(digest(packet) == version, "Scene review packet changed")
    return folder, packet


def treatment(scene):
    routed = {k: scene.get(k) for k in ROUTING}
    # Changing a search result or its timecode alone cannot resolve a direction note.
    routed["look"] = {k: scene.get("look", {}).get(k)
                      for k in ("movement", "lighting", "type", "overlays", "build")}
    routed["look"]["studies"] = [
        {**{k: study.get(k) for k in ("choice", "anchor_frame", "observed", "fit", "transfer", "do_not_copy")},
         "evidence": [entry.get("visible") for entry in study.get("evidence", [])]}
        for study in scene.get("look", {}).get("studies", [])
    ]
    return digest(routed)


def require_corrections(scenes, requests):
    """Renaming an unchanged scene or just editing its reply cannot close a defect."""
    rechecks = {s["id"]: [] for s in scenes}
    for issue in requests:
        targets = [s for s in scenes if s["id"] == issue["scene"]]
        if not targets:
            targets = [s for s in scenes if intersects(s, issue)]
        require(targets, f"Missing replacement for {issue['id']}")
        for scene in targets:
            sid = scene["id"]
            require(
                treatment(scene) != issue["treatment"], f"{sid} must change the rejected treatment"
            )
            require(
                specific(scene.get("responses", {}).get(issue["id"])),
                f"{sid} must respond to {issue['id']} before resubmission",
            )
            rechecks[sid].append(issue["id"])
    return rechecks


def prepare(root):
    validate(root, "techniques")
    inputs = snapshot(root)
    from . import execution
    execution.check_plan(root, inputs)
    parent = None
    requests = []
    if (root / "direction/current.json").exists():
        old, packet = current(root)
        if packet["inputs"] == inputs:
            print("Continue existing scene review in", old)
            return old
        parent = old.name
        # Capture a reviewer's requests even if the coordinator has not run seal yet.
        state = evaluate(old, packet)
        if state["status"] != "approved":
            # A second return of the same scene must not discard an earlier unresolved test.
            requests = [*packet["requests"], *state["requests"]]
    rechecks = require_corrections(inputs["scenes"], requests)
    packet = {"inputs": inputs, "parent": parent, "requests": requests, "rechecks": rechecks}
    version = digest(packet)
    directory = root / "direction" / version
    report = {"version": version, "reviewer": REVIEWER, "model": MODEL, "scenes": {}}
    for sid, ids in rechecks.items():
        report["scenes"][sid] = {
            "parts": {p["id"]: "" for p in next(s for s in inputs["scenes"] if s["id"] == sid)["parts"]},
            "decision": "pending",
            **dict.fromkeys(CHECKS, ""),
            "fix": "",
            "retest": "",
            "rechecks": dict.fromkeys(ids, ""),
        }
    save(directory / "plan.json", packet)
    save(directory / "review.json", report)
    save(root / "direction/current.json", {"version": version})
    print("Independent scene review required in", directory)
    return directory


def assess(directory, packet, prior_requests=()):
    """Recompute eligibility from the Astra form without editing production files."""
    report = read(directory, "review")
    require(
        isinstance(report, dict)
        and report.get("version") == directory.name
        and report.get("reviewer") == REVIEWER
        and report.get("model") == MODEL,
        "Wrong scene plan or reviewer. The director cannot approve a plan.",
    )
    rows = report.get("scenes")
    require(
        isinstance(rows, dict) and set(rows) == set(packet["rechecks"]),
        "Independent review must cover the exact set of scenes",
    )
    issues = {issue["scene"]: issue for issue in prior_requests}
    pending = []
    observations = set()
    for scene in packet["inputs"]["scenes"]:
        sid = scene["id"]
        row = rows[sid]
        require(isinstance(row, dict), f"Invalid review for {sid}")
        decision = row.get("decision")
        if decision == "revise":
            details(row, sid, "fit", "fix", "retest")
            issues[sid] = {
                "id": directory.name[:12] + "/" + sid,
                "worker": DIRECTOR,
                "scene": sid,
                "section": scene["section"],
                "start": scene["start"],
                "end": scene["end"],
                "problem": row["fit"],
                "fix": row["fix"],
                "retest": row["retest"],
                "treatment": treatment(scene),
            }
            continue
        if decision != "approve":
            pending.append(sid)
            continue
        if row.get("fix") or row.get("retest") or not all(specific(row.get(k)) for k in CHECKS):
            pending.append(sid)
            continue
        part_notes = row.get("parts")
        if (not isinstance(part_notes, dict) or set(part_notes) != {p["id"] for p in scene["parts"]}
                or not all(specific(v) for v in part_notes.values())
                or len({" ".join(v.casefold().split()) for v in part_notes.values()}) != len(part_notes)):
            pending.append(sid)
            continue
        rechecks = row.get("rechecks", {})
        if (
            not isinstance(rechecks, dict)
            or set(rechecks) != set(packet["rechecks"][sid])
            or not all(specific(t) for t in rechecks.values())
        ):
            pending.append(sid)
            continue
        observation = " ".join(row["fit"].casefold().split())
        if observation in observations:
            pending.append(sid)
        observations.add(observation)
    return {
        "version": directory.name,
        "review": digest(report),
        "status": "returned" if issues else "pending" if pending else "approved",
        "pending": pending,
        "requests": list(issues.values()),
    }


def evaluate(directory, packet):
    """Collect decisions and persist rejected treatments for their original owner."""
    previous = read(directory, "result") if (directory / "result.json").exists() else {}
    state = assess(directory, packet, previous.get("requests", []))
    save(directory / "result.json", state)
    columns = ("id", "worker", "scene", "section", "start", "end", "problem", "fix", "retest")
    sheet(
        directory / "corrections.csv", columns, [[r[k] for k in columns] for r in state["requests"]]
    )
    return state


def clearance(root, *, submit=False):
    directory, packet = current(root)
    require(
        packet["inputs"] == snapshot(root),
        "Missing or stale techniques review. Run scene-review again.",
    )
    from . import execution
    planner = execution.check_plan(root, packet["inputs"])
    execution.check_review(directory, REVIEWER, {planner})
    if not submit:
        validate(root, "techniques")
    if submit:
        result = evaluate(directory, packet)
        print("Scene plan", result["status"], directory)
        if result["requests"]:
            print("Return to scene_director:", directory / "corrections.csv")
        if result["pending"]:
            print("Pending scene reviews:", ", ".join(result["pending"]))
    else:
        require(
            (directory / "result.json").is_file(),
            "Production blocked. Submit the scene review with seal PROJECT techniques.",
        )
        result = read(directory, "result")
    require(
        result["version"] == directory.name
        and result["status"] == "approved"
        and not result["pending"]
        and not result["requests"]
        and result["review"] == digest(read(directory, "review"))
        and result == assess(directory, packet),
        "Production blocked. Independent scene approval is missing, rejected or changed.",
    )
    return digest(result)
