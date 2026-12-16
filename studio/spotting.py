"""Bind music and sound decisions to the exact moving pictures each specialist saw."""

import hashlib

from .plan import digest, fields, intersects, local, number, read, require, save

CUTS = {"music": "Picture.mp4", "sfx": "Scored.mp4"}


def checksum(path):
    require(path.is_file(), f"Missing {path.name}. Rebuild the screening cut.")
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def inputs(root, role):
    source = "techniques" if role == "music" else "music"
    files = {"cut": checksum(root / "out" / CUTS[role]), "upstream": read(root, "locks/" + source)}
    if role == "music":
        from .visual_review import clearance as visual_clearance

        files["visual_review"] = visual_clearance(root)
        shots = read(root, "shots")
        files["shots"] = shots
        files["media"] = {n: checksum(local(root, n)) for n in sorted({s["file"] for s in shots})}
        # A rig or composition edit requires re-rendering before re-spotting.
        files["visual_plans"] = {
            path.name: checksum(path)
            for shot in shots
            for kind in ("art", "frame", "motion", "scene", "lights", "camera")
            if (path := root / "shots" / f"{shot['id']}.{kind}.json").is_file()
        }
        from .three import inputs as three_inputs

        files["sets"] = {
            scene["id"]: three_inputs(root, scene)[0]
            for scene in read(root, "techniques")
            if scene["mode"] == "3d"
        }
        from .assets import cached, jobs

        art = jobs(root)
        require(
            all(cached(root, j) for j in art),
            "Art changed. Finish the current artwork before picture assembly.",
        )
        files["layers"] = {j["file"]: checksum(local(root, j["file"])) for j in art}
        if (root / "style.json").exists():
            files["style"] = read(root, "style")
    else:
        files["score"] = checksum(root / "out/score-preview.wav")
    return digest(files)


def issue(root, role):
    """Create a separate response sheet per role and screening, preserving old notes."""
    cut = inputs(root, role)
    path = root / "viewing" / role / (cut + ".json")
    scenes = read(root, "techniques")
    if not path.exists():
        items = {
            s["id"]: {"watched": False, "at": s["start"], "seen": "", "decision": "", "cues": []}
            for s in scenes
        }
        save(path, {"cut": cut, "movie": CUTS[role], "role": role, "scenes": items})
    save(root / "viewing" / (role + ".json"), {"cut": cut, "form": str(path.relative_to(root))})
    print(f"Watch out/{CUTS[role]} in full. Complete each scene in {path}")
    return path


def viewing(root, role, complete=True):
    pointer = root / "viewing" / (role + ".json")
    require(pointer.is_file(), f"Build and watch {CUTS[role]} before {role}")
    receipt = read(root, "viewing/" + role)
    cut = inputs(root, role)
    require(
        receipt["cut"] == cut, f"Stale {role} viewing. Rebuild {CUTS[role]} and watch it again."
    )
    data = read(root, "viewing/" + role + "/" + cut)
    require(
        data["cut"] == cut and data["role"] == role and data["movie"] == CUTS[role],
        "Wrong screening form",
    )
    scenes = read(root, "techniques")
    cues = read(root, role)
    require(set(data["scenes"]) == {s["id"] for s in scenes}, "Cover every scene exactly once")
    observations = set()
    for scene in scenes:
        key = scene["id"]
        row = data["scenes"][key]
        require(row.get("watched") is True, f"Watch {CUTS[role]} scene {key} first")
        require(
            number(row["at"]) and scene["start"] <= row["at"] < scene["end"],
            f"Use a time inside {key}",
        )
        fields(row, "seen")
        seen = " ".join(row["seen"].lower().split())
        require(
            seen not in observations
            and seen not in {"ok", "yes", "pass", "pending", "tbd", "todo", "none", "n/a"},
            f"Describe the specific moment and decision for {key}",
        )
        observations.add(seen)
        if not complete:
            continue
        from .direction import details

        details(row, key, "decision")
        active = [c["id"] for c in cues if intersects(c, scene)]
        require(
            row["cues"] == active, f"{key} must list all overlapping {role} cues in order: {active}"
        )
    return digest(data) if complete else cut
