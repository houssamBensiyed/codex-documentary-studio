"""Read Codex profiles and produce compact, approved handoffs without calling a model."""

import tomllib
from pathlib import Path

from .plan import film, locked, read, require, save

PLANNERS = {"scene_director", "scene_director_reviewer"}
ASTRA_ROLES = PLANNERS | {"story_editor", "sound_director_reviewer", "visual_reference_reviewer"}
WORKERS = {"gpt-6-luna", "gpt-6.1-terra"}
BRANCHES = {
    "2d": ("style_2d", "frame_2d", "motion_2d"),
    "3d": ("motion_3d", "lighting_3d", "camera_3d"),
    "footage": ("footage_assignator",),
    "evidence": ("footage_assignator",),
}


def profiles(directory=None):
    directory = directory or Path(__file__).resolve().parents[1] / ".codex/agents"
    routes = {}
    for path in sorted(directory.glob("*.toml")):
        profile = tomllib.loads(path.read_text(encoding="utf8"))
        role = path.stem
        model = profile.get("model")
        effort = profile.get("model_reasoning_effort")
        allowed = {"gpt-6.3-astra"} if role in ASTRA_ROLES else WORKERS
        efforts = ("high",) if role == "scene_director" else ("low", "medium")
        require(
            role == profile["name"] and model in allowed and effort in efforts,
            f"Invalid model or effort for {role}. Expected {sorted(allowed)} at {efforts} effort.",
        )
        routes[role] = {"model": model, "effort": effort}
    required = ASTRA_ROLES.union(
        *BRANCHES.values(),
        {
            "researcher",
            "component_designer",
            "reference_scout",
            "narrator",
            "finishing_editor",
            "music_marker",
            "sfx_marker",
            "music_reviewer",
            "sfx_reviewer",
            "motion_2d_reviewer",
            "motion_3d_reviewer",
            "cinematography_reviewer",
        },
    )
    require(
        required <= routes.keys(), "Missing Codex profiles. Run from an editable studio checkout."
    )
    return routes


def dispatch(root, only=None):
    """Give each specialist an exact subset of the approved scene parts."""
    locked(root, "techniques")
    routes = profiles()
    sections = {s["id"]: s for s in film(root)["sections"]}
    scenes = read(root, "techniques")
    from .references import verify

    references = verify(root, scenes, film(root))
    if only:
        require(set(only) <= {s["id"] for s in scenes}, "Unknown shot in dispatch")
    version = read(root, "locks/techniques")["signature"]
    folder = root / "out" / "dispatch" / version
    batches = {}
    for scene in scenes:
        sid = scene["id"]
        if only and sid not in only:
            continue
        start = round(scene["start"] * 24)
        count = round(scene["end"] * 24) - start
        brief = {
            "approval": version,
            "section": sections[scene["section"]],
            "scene": scene,
            "reference_studies": references[sid],
            "frames": count,
            "cue_frames": [
                min(count - 1, max(0, round(choice["at"] * 24) - start))
                for choice in scene["choices"]
            ],
            "deliver": f"shots/{sid}.mp4",
        }
        from .parts import by_worker
        roles = list(dict.fromkeys(p["worker"] for p in scene["parts"]))
        if (root / "shots" / f"{sid}.art.json").exists():
            require("component_designer" in roles, f"{sid} artwork needs Astra direction")
        for role in roles:
            path = folder / role / f"{sid}.json"
            assignment = {**brief, "worker": role, "assigned_parts": by_worker(scene, role)}
            if not path.exists() or read(path.parent, sid) != assignment:
                save(path, assignment)
            batches.setdefault(role, {**routes[role], "briefs": []})["briefs"].append(
                str(path.relative_to(root))
            )
    return batches


def dispatch_corrections(root, only=None):
    """Build immutable worker briefs from a submitted, still-current return."""
    from . import visual_review
    from .plan import digest

    folder, packet = visual_review.current(root)
    inputs = packet["inputs"]
    require(visual_review.snapshot(root, inputs["items"]) == inputs,
            "Stale visual review. Run visual-review again.")
    require((folder / "result.json").is_file(), "Submit visual-review before dispatching corrections")
    result = read(folder, "result")
    form = read(folder, "review")
    require(result.get("version") == folder.name and result.get("status") == "returned"
            and result.get("review") == digest(form), "Submitted visual review is changed or has no returns")
    # Recompute from the reviewer form. The saved result alone cannot authorize work.
    expected = visual_review.assess(folder, packet)["requests"]
    submitted = result.get("requests")
    require(expected and isinstance(submitted, list)
            and sorted(map(digest, submitted)) == sorted(map(digest, expected)),
            "Submitted correction requests changed")
    if only:
        require(set(only) <= {r["scene"] for r in expected}, "Shot has no returned corrections")
    routes = profiles()
    batches = {}
    # Include a content digest so a later submitted return never overwrites an earlier handoff.
    output = root / "out" / "dispatch" / "corrections" / folder.name / digest(result)
    grouped = {}
    for issue in expected:
        if only and issue["scene"] not in only:
            continue
        grouped.setdefault((issue["worker"], issue["scene"]), []).append(issue)
    for (role, sid), issues in grouped.items():
        item = inputs["items"][sid]
        brief = {"visual_review": folder.name, "review_digest": result["review"],
                 "result_digest": digest(result), "scene": item["scene"],
                 "section": item["section"], "voice": item["voice"],
                 "sources": item["sources"], "studies": item["scene"]["look"]["studies"],
                 "rejected_render": {**item["shot"], "sha256": item["sha256"],
                                     "frames": item["frames"]}, "requests": issues}
        path = output / role / f"{sid}.json"
        if path.exists():
            require(read(path.parent, sid) == brief, "Existing correction brief changed")
        else:
            save(path, brief)
        batches.setdefault(role, {**routes[role], "briefs": []})["briefs"].append(str(path.relative_to(root)))
    return batches
