"""Independent, timecoded reviews of a specific exported cut."""

import hashlib
import json
import subprocess

from .plan import digest, film, intersects, local, locked, number, read, require, save, sheet
from .signals import inspect_export

# Reviewer, worker, and checks to perform across the final film.
ROLES = {
    "music": (
        "music_reviewer",
        "music_marker",
        ("story_arc", "joins_and_tails", "speech_and_mono"),
    ),
    "sfx": ("sfx_reviewer", "sfx_marker", ("event_sync", "score_conflicts", "speech_and_tails")),
    "2d": (
        "motion_2d_reviewer",
        "motion_2d",
        ("tv_legibility", "geometry_and_sources", "movement_and_cuts"),
    ),
    "cinematography": (
        "cinematography_reviewer",
        "camera_3d",
        ("lighting_continuity", "camera_movement", "focus_and_depth"),
    ),
    "3d": (
        "motion_3d_reviewer",
        "motion_3d",
        ("spatial_continuity", "render_artifacts", "camera_and_disclosure"),
    ),
}


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fingerprint(root):
    locked(root, "sfx")
    out = root / "out"
    sub = "English.srt" if (root / "captions.json").exists() else "Draft.srt"
    outputs = {
        name: file_hash(out / name)
        for name in ["Film.mp4", "Voice-only.mp4", "music-bed.wav", "effects.wav", "mix.wav", sub]
    }
    shots = read(root, "shots")
    inputs = {
        "timeline": read(root, "locks/sfx"),
        "shots": shots,
        "sources": {
            name: file_hash(local(root, name)) for name in sorted({s["file"] for s in shots})
        },
        "captions": read(root, "captions") if sub == "English.srt" else None,
    }
    return {"inputs": digest(inputs), "outputs": outputs}


def assignments(root, flags, previous):
    f = film(root)
    duration = f["target_seconds"]
    music = read(root, "music")
    scenes = read(root, "techniques")
    items = {k: {} for k in ROLES}

    def add(role, kind, start, end, **details):
        key = f"{role}-{len(items[role]) + 1:04}"
        task = {"kind": kind, "start": start, "end": end, **details}
        task["listen_from"] = max(0, start - 2)
        task["watch_until"] = min(duration, end + 2)
        task["sections"] = [s["id"] for s in f["sections"] if intersects(task, s)]
        task["music"] = [q["id"] for q in music if intersects(task, q)]
        task["shots"] = [s["id"] for s in scenes if intersects(task, s)]
        items[role][key] = task

    for i, q in enumerate(music):
        for section in f["sections"]:
            if intersects(q, section):
                add(
                    "music",
                    "tone",
                    max(q["start"], section["start"]),
                    min(q["end"], section["end"]),
                    cue=q["id"],
                    line=section["text"],
                    intended=section["tone"],
                    category=q["category"],
                    intent=q["why"],
                )
        if i:
            prev = music[i - 1]
            add(
                "music",
                "transition",
                max(0, q["start"] - 1),
                min(duration, prev["end"] + 1),
                outgoing=prev["id"],
                incoming=q["id"],
                overlap=round(prev["end"] - q["start"], 3),
                reason=q.get("transition_reason", ""),
            )
    for event in read(root, "sfx"):
        add("sfx", "effect", event["start"], event["end"], event=event["id"], intent=event["why"])
    for shot in scenes:
        if shot["mode"] in ("2d", "3d"):
            add(
                shot["mode"],
                "shot",
                shot["start"],
                shot["end"],
                shot=shot["id"],
                movement=shot["movement"],
                purpose=shot["why"],
                acceptance=shot["acceptance"],
                disclosure=shot.get("disclosure", ""),
            )
        if shot["mode"] == "3d":
            for aspect, worker in (("lighting", "lighting_3d"), ("camera", "camera_3d")):
                add(
                    "cinematography",
                    aspect,
                    shot["start"],
                    shot["end"],
                    shot=shot["id"],
                    purpose=shot["why"],
                    direction=shot["spatial"][aspect],
                    acceptance=shot["acceptance"],
                    movement=shot["movement"],
                    worker=worker,
                )
    for role in ROLES:
        if items[role] or role in ("music", "sfx"):
            add(
                role,
                "overview",
                0,
                duration,
                reason="Full-cut continuity, omissions and recurring problems",
            )
    for flag in flags:
        add(
            flag["role"],
            "inspect",
            flag["start"],
            flag["end"],
            reason=flag["reason"],
            shot=flag.get("shot"),
        )
    for issue in previous:
        # When material has been removed, inspect the replacement and both sides of the cut.
        start = min(issue["start"], max(0, duration - 1))
        add(issue["role"], "recheck", start, min(duration, issue["end"]), original=issue)
    return items


def template(cut, role, tasks):
    reviewer, _, checks = ROLES[role]
    rows = {}
    for key, item in tasks.items():
        row = {"decision": "pending", "evidence": "", "at": item["start"], "fix": "", "retest": ""}
        if role == "2d":
            row["worker"] = item.get("original", {}).get("worker", "motion_2d")
        if role == "cinematography":
            row["worker"] = item.get("worker", item.get("original", {}).get("worker", "camera_3d"))
        if item["kind"] == "tone":
            row.update(heard_tone="", fit_to_words="")
        if item["kind"] == "recheck":
            row["worker_response"] = ""
        rows[key] = row
    return {
        "cut": cut,
        "reviewer": reviewer,
        "played_final": False,
        "playback_method": "",
        "checks": {k: "" for k in checks},
        "items": rows,
    }


def current(root):
    state = read(root, "reviews/current")
    cut = state["cut"]
    require(
        isinstance(cut, str) and len(cut) == 64 and all(c in "0123456789abcdef" for c in cut),
        "Invalid review version",
    )
    directory = root / "reviews" / cut
    packet = read(directory, "manifest")
    require(digest(packet) == state["manifest"] and packet["cut"] == cut, "Review manifest changed")
    return directory, packet


def check_current(root, packet):
    require(
        fingerprint(root) == packet["fingerprint"],
        "Review is stale. Export again and inspect the current cut.",
    )


def outstanding(directory, packet):
    """Carry open notes across exports even if an intermediate revision was never reviewed."""
    if (directory / "verdict.json").exists():
        verdict = read(directory, "verdict")
        if (
            verdict.get("status") == "passed"
            and verdict.get("cut") == packet["cut"]
            and verdict.get("reviews") == review_digest(directory)
        ):
            return []
    prior = [
        item["original"]
        for entries in packet["assignments"].values()
        for item in entries.values()
        if item["kind"] == "recheck"
    ]
    issues = read(directory, "requests") if (directory / "requests.json").exists() else []
    # A worker may re-export before the coordinator has compiled the feedback.
    # Keep any actionable notes already written to individual forms.
    recorded = {issue["id"]: issue for issue in issues}
    for role in ROLES:
        if (directory / (role + ".json")).exists():
            _, new = evaluate(role, read(directory, role), packet)
            recorded.update({item["id"]: item for item in new})
    replaced = {r["replaces"] for r in recorded.values() if r.get("replaces")}
    return [r for r in prior if r["id"] not in replaced] + list(recorded.values())


def prepare(root):
    """Called only after both masters have rendered and decoded successfully."""
    snapshot = fingerprint(root)
    parent = None
    previous = []
    if (root / "reviews/current.json").is_file():
        directory, old = current(root)
        parent = old["cut"]
        if snapshot == old["fingerprint"]:
            save(root / "out/review-status.json", {"cut": parent, "status": "pending verification"})
            print("Identical cut. Continue existing reviews in", directory)
            return directory
        previous = outstanding(directory, old)
        if previous:
            before = old["fingerprint"]["outputs"]
            changed_caption = any(
                name.endswith(".srt") and before.get(name) != value
                for name, value in snapshot["outputs"].items()
            )
            require(
                snapshot["outputs"]["Film.mp4"] != before["Film.mp4"]
                or (changed_caption and all(r["role"] in ("2d", "3d") for r in previous)),
                "Outstanding changes require a revised Film.mp4",
            )
    cut = digest([snapshot, parent])
    directory = root / "reviews" / cut
    total = film(root)["target_seconds"]
    flags = inspect_export(root, total)
    tasks = assignments(root, flags, previous)
    packet = {
        "cut": cut,
        "previous": parent,
        "fingerprint": snapshot,
        "master": "out/Film.mp4",
        "duration": total,
        "assignments": tasks,
    }
    save(directory / "manifest.json", packet)
    for role, items in tasks.items():
        if items or role in ("music", "sfx"):
            save(directory / (role + ".json"), template(cut, role, items))
    save(root / "reviews/current.json", {"cut": cut, "manifest": digest(packet)})
    save(root / "out/review-status.json", {"cut": cut, "status": "pending"})
    print("Review candidate only. Independent final playback required in", directory)
    return directory


def meaningful(value):
    return isinstance(value, str) and value.strip().lower() not in {
        "",
        "n/a",
        "none",
        "pass",
        "ok",
        "good",
        "pending",
        "tbd",
        "todo",
        "yes",
        "fine",
        "looks good",
    }


def evaluate(role, report, packet):
    """Validate coverage and turn actionable findings into assignments for workers."""
    tasks = packet["assignments"][role]
    reviewer, owner, checks = ROLES[role]
    require(
        report["cut"] == packet["cut"] and report["reviewer"] == reviewer,
        f"Wrong cut or reviewer for {role}",
    )
    require(
        isinstance(report["items"], dict) and set(report["items"]) == set(tasks),
        f"{role} review must cover the exact assigned items",
    )
    pending = []
    issues = []
    if report.get("played_final") is not True or not meaningful(report.get("playback_method")):
        pending.append("final playback")
    for name in checks:
        if not meaningful(report.get("checks", {}).get(name)):
            pending.append(name)
    observations = set()
    for key, task in tasks.items():
        row = report["items"][key]
        decision = row.get("decision")
        if decision not in ("pass", "revise"):
            pending.append(key)
            continue
        needed = ["evidence"]
        if task["kind"] == "tone":
            needed += ["heard_tone", "fit_to_words"]
        if task["kind"] == "recheck":
            needed.append("worker_response")
        assigned = task.get("worker", task.get("original", {}).get("worker", owner))
        if role == "2d":
            assigned = row.get("worker", assigned)
            require(assigned in ("style_2d", "frame_2d", "motion_2d"), "Unknown 2D repair owner")
        if role == "cinematography":
            if task["kind"] == "overview":
                assigned = row.get("worker", assigned)
            require(
                assigned in ("camera_3d", "lighting_3d") and row.get("worker") == assigned,
                "Route to the assigned camera or lighting specialist",
            )
        if decision == "revise":
            needed += ["fix", "retest"]
        elif row.get("fix") or row.get("retest"):
            pending.append(key + " has a change request marked pass")
            continue
        at = row.get("at")
        if (
            not number(at)
            or not task["start"] <= at < task["end"]
            or not all(meaningful(row.get(k)) for k in needed)
        ):
            pending.append(key + " incomplete")
            continue
        evidence = " ".join(row["evidence"].lower().split())
        if decision == "pass" and evidence in observations:
            pending.append(key + " needs its own observation")
            continue
        observations.add(evidence)
        if decision == "revise":
            issues.append(
                {
                    "id": packet["cut"][:12] + "/" + key,
                    "role": role,
                    "reviewer": reviewer,
                    "worker": assigned,
                    "start": task["start"],
                    "end": task["end"],
                    "at": at,
                    "target": task.get("cue") or task.get("event") or task.get("shot") or key,
                    "evidence": row["evidence"],
                    "fix": row["fix"],
                    "retest": row["retest"],
                    "replaces": task.get("original", {}).get("id"),
                }
            )
    return pending, issues


def review_digest(directory):
    return digest(
        {
            name: file_hash(directory / name)
            for name in [*(k + ".json" for k in ROLES), "requests.json"]
            if (directory / name).exists()
        }
    )


def status(root):
    directory, packet = current(root)
    check_current(root, packet)
    latest = read(root, "out/review-status")
    if latest.get("cut") != packet["cut"] or latest.get("reviews") != review_digest(directory):
        return "pending verification", directory
    return latest["status"], directory


def verify(root):
    directory, packet = current(root)
    out = root / "out/review-status.json"
    save(out, {"status": "unverified"})
    check_current(root, packet)
    state = {}
    pending = {}
    notes = read(directory, "requests") if (directory / "requests.json").exists() else []
    recorded = {row["id"]: row for row in notes}
    for role, items in packet["assignments"].items():
        if role not in ("music", "sfx") and not items:
            state[role] = "no applicable shots"
            continue
        try:
            report = read(directory, role)
            gaps, issues = evaluate(role, report, packet)
        except (OSError, KeyError, AttributeError, TypeError, ValueError) as exc:
            gaps, issues = [str(exc)], []
        for issue in issues:
            recorded[issue["id"]] = issue
        if gaps:
            pending[role] = gaps
        state[role] = "pending" if gaps else "passed"
    for issue in recorded.values():
        state[issue["role"]] = "revise"
    notes = list(recorded.values())
    save(directory / "requests.json", notes)
    columns = [
        "id",
        "worker",
        "at",
        "start",
        "end",
        "target",
        "evidence",
        "fix",
        "retest",
        "reviewer",
    ]
    sheet(directory / "fixes.csv", columns, [[issue[c] for c in columns] for issue in notes])
    status = "changes requested" if notes else "pending" if pending else "passed"
    result = {
        "status": status,
        "cut": packet["cut"],
        "reviews": review_digest(directory),
        "roles": state,
        "pending": pending,
        "changes": len(notes),
        "requests": str((directory / "fixes.csv").relative_to(root)),
    }
    save(out, result)
    save(directory / "verdict.json", result)
    print(json.dumps(result, indent=2))
    require(
        status == "passed",
        "Review incomplete. See out/review-status.json and the current fixes.csv",
    )
    return result


def replay(root, key):
    """Extract an accurate local review window with both adjacent edits and final audio."""
    directory, packet = current(root)
    check_current(root, packet)
    task = next((group[key] for group in packet["assignments"].values() if key in group), None)
    require(task is not None, "Unknown review item")
    if task["kind"] == "overview":
        print(root / "out/Film.mp4")
        return root / "out/Film.mp4"
    out = directory / "replays" / (key + ".mp4")
    out.parent.mkdir(exist_ok=True)
    start = task["listen_from"]
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-ss",
            str(start),
            "-i",
            str(root / "out/Film.mp4"),
            "-t",
            str(task["watch_until"] - start),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-map_chapters",
            "-1",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            str(out),
        ],
        check=True,
    )
    print(out, "starts at", start, "seconds in the master")
    return out
