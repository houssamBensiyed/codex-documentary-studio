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
        require(
            role == profile["name"] and model in allowed and effort in ("low", "medium"),
            f"Invalid model or effort for {role}. Expected {sorted(allowed)} at low or medium effort.",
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
    """One file per scene and one assignment per role, even for a long film."""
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
        path = folder / f"{sid}.json"
        if not path.exists() or read(folder, sid) != brief:
            save(path, brief)
        roles = BRANCHES[scene["mode"]]
        if scene.get("icons") or (root / "shots" / f"{sid}.art.json").exists():
            roles = ("component_designer", *roles)
        for role in roles:
            batches.setdefault(role, {**routes[role], "briefs": []})["briefs"].append(
                str(path.relative_to(root))
            )
    return batches
