"""Hand rendered shots and moving reference excerpts to an independent reviewer.

A checksum binds an observation to media. Only the reviewer can supply the
playback observations or decide whether a transfer works.
"""

import re

from . import direction
from .assets import voice_file
from .plan import check_asset, digest, intersects, local, locked, number, read, require, save, sheet
from .routing import BRANCHES
from .spotting import checksum

REVIEWER = "visual_reference_reviewer"
MODEL = "gpt-6.3-astra"
COLUMNS = ("id", "scene", "part", "choice", "at", "worker", "problem", "fix", "retest")


def snapshot(root, only=None):
    locked(root, "techniques")
    from . import execution
    approval = read(root, "locks/techniques")["signature"]
    _, packet = direction.current(root)
    inputs = packet["inputs"]
    sections = {section["id"]: section for section in inputs["film"]["sections"]}
    scenes = inputs["scenes"]
    shots = read(root, "shots")
    ids = [scene["id"] for scene in scenes]
    require([shot["id"] for shot in shots] == ids, "Match shots.json to the approved scene order")
    require(only is None or (only and set(only) <= set(ids)), "Unknown visual review shot")
    excluded = [(root / directory).resolve() for directory in ("references", "visual-review")]
    reference_hashes = {source["clip_sha256"] for record in inputs["references"].values()
                        for source in record["sources"].values()}
    items = {}
    for scene, shot in zip(scenes, shots):
        sid = scene["id"]
        if only and sid not in only:
            continue
        check_asset(root, shot, True)
        path = local(root, shot["file"])
        require(not any(path.is_relative_to(parent) for parent in excluded),
                f"{sid} review and reference assets cannot be final shots")
        clip = checksum(path)
        sources = inputs["references"][sid]["sources"]
        section = sections[scene["section"]]
        require(clip not in reference_hashes,
                f"{sid} reference footage cannot be the finished shot")
        items[sid] = {
            "execution": execution.check_build(root, scene, shot, approval),
            "scene": scene,
            "section": section,
            "voice": {
                "file": str(voice_file(root, section).relative_to(root)),
                "sha256": inputs["voice"][section["id"]],
                "from_s": scene["start"] - section["start"],
                "to_s": scene["end"] - section["start"],
            },
            "sources": sources,
            "shot": shot,
            "sha256": clip,
            "frames": round(scene["end"] * 24) - round(scene["start"] * 24),
            "neighbors": {},
        }
    for i, sid in enumerate(ids):
        if sid not in items:
            continue
        for edge, j in (("incoming", i - 1), ("outgoing", i + 1)):
            if not 0 <= j < len(ids):
                continue
            neighbor = items.get(ids[j])
            cut = {"id": ids[j], "pending": neighbor is None}
            if neighbor:
                cut.update(file=neighbor["shot"]["file"], offset=neighbor["shot"]["offset"],
                           frames=neighbor["frames"], sha256=neighbor["sha256"],
                           start=scenes[j]["start"], end=scenes[j]["end"])
            items[sid]["neighbors"][edge] = cut
    return {"approval": approval, "ids": ids, "items": items}


def current(root):
    require((root / "visual-review/current.json").is_file(),
            "Run visual-review PROJECT before assembling picture")
    version = read(root, "visual-review/current")["version"]
    require(isinstance(version, str) and re.fullmatch("[a-f0-9]{64}", version),
            "Invalid visual review version")
    folder = root / "visual-review" / version
    packet = read(folder, "manifest")
    require(digest(packet) == version, "Visual review manifest changed")
    return folder, packet


def blank(item, requests):
    return {
        "binding": digest(item),
        "watched": False,
        "heard": False,
        "continuity": {edge: "" for edge, cut in item["neighbors"].items() if not cut["pending"]},
        "decision": "pending",
        "blocker": "",
        "acceptance": "",
        "comparisons": {
            str(study["choice"]): {
                "watched": False, "reference_s": None, "at": None,
                "reference": "", "rendered": "", "comparison": "", "decision": "pending",
            }
            for study in item["scene"]["look"]["studies"]
        },
        "parts": {p["id"]: {"frame": None, "observed": "", "decision": "pending"}
                  for p in item["scene"]["parts"]},
        "fixes": [],
        "rechecks": {issue["id"]: "" for issue in requests},
    }


def corrections(items, requests):
    rechecks = {sid: [] for sid in items}
    for issue in requests:
        targets = [issue["scene"]] if issue["scene"] in items else [
            sid for sid, item in items.items() if intersects(item["scene"], issue)
        ]
        require(targets, f"Missing replacement shot for {issue['id']}")
        for sid in targets:
            item = items[sid]
            # A renamed file, edited note or new path is not a new render.
            recut = (item["scene"]["mode"] in ("footage", "evidence")
                     and item["shot"]["offset"] != issue["offset"])
            require(item["sha256"] != issue["sha256"] or recut,
                    f"{sid} must replace the rejected render for {issue['id']}")
            replies = item["shot"].get("responses", {})
            require(isinstance(replies, dict), f"{sid} needs responses keyed by request ID")
            direction.details(replies.get(issue["id"]), issue["id"] + " response", "change", "test")
            rechecks[sid].append(issue)
    return rechecks


def prepare(root, only=None):
    """Add ready shots to the batch and carry forward only unchanged decisions."""
    old, prior = None, {}
    if (root / "visual-review/current.json").exists():
        old, prior = current(root)
        if only:
            only = set(only) | set(prior["inputs"]["items"])
    inputs = snapshot(root, only)
    if prior.get("inputs") == inputs:
        print("Continue visual review in", old)
        return old

    requests = []
    previous = {}
    if old:
        # Collect unsubmitted returns too, before a render can supersede them.
        state = evaluate(old, prior)
        unresolved = set(state["pending"]) | {r["scene"] for r in state["requests"]}
        outstanding = {key for sid in unresolved for key in prior["rechecks"].get(sid, [])}
        requests = [r for r in prior["requests"] if r["id"] in outstanding] + state["requests"]
        if prior["inputs"]["approval"] == inputs["approval"]:
            previous = read(old, "review")["scenes"]

    rechecks = corrections(inputs["items"], requests)
    packet = {"parent": old.name if old else None, "inputs": inputs, "requests": requests,
              "rechecks": {sid: [r["id"] for r in rows] for sid, rows in rechecks.items()}}
    version = digest(packet)
    folder = root / "visual-review" / version
    rows = {}
    for sid, item in inputs["items"].items():
        rows[sid] = blank(item, rechecks[sid])
        if sid not in previous:
            continue
        before = prior["inputs"]["items"][sid]
        if {**before, "neighbors": item["neighbors"]} == item and isinstance(previous[sid], dict):
            prior_row = previous[sid]
            if prior_row.get("binding") != digest(before):
                continue
            if before["neighbors"] == item["neighbors"]:
                rows[sid] = prior_row
            else:
                # The clip itself still matches. Only the changed cut needs new playback.
                edges = rows[sid]["continuity"]
                for edge in edges:
                    if item["neighbors"][edge] == before["neighbors"].get(edge):
                        edges[edge] = prior_row.get("continuity", {}).get(edge, "")
                rows[sid] = {**prior_row, "binding": digest(item), "decision": "pending",
                             "continuity": edges}
            if not rechecks[sid]:
                # Closed retests stay in the parent packet.
                rows[sid]["rechecks"] = {}
    save(folder / "manifest.json", packet)
    save(folder / "review.json", {"version": version, "reviewer": REVIEWER,
                                  "model": MODEL, "scenes": rows})
    save(root / "visual-review/current.json", {"version": version})
    print("Independent Astra playback and comparison required in", folder)
    return folder


def inside(at, scene):
    return number(at) and scene["start"] <= at < scene["end"]


def inspect_row(sid, item, row, rechecks, observations):
    scene = item["scene"]
    require(isinstance(row, dict) and row.get("binding") == digest(item),
            f"{sid} wrong render or reference binding")
    require(row.get("watched") is True and row.get("heard") is True and not row.get("blocker"),
            f"{sid} playback pending")
    edges = {edge for edge, cut in item["neighbors"].items() if not cut["pending"]}
    notes = row.get("continuity")
    require(isinstance(notes, dict) and set(notes) == edges, f"{sid} check each adjacent cut")
    direction.details(notes, sid, *edges)
    direction.details(row, sid, "acceptance")
    comparisons = row.get("comparisons")
    studies = scene["look"]["studies"]
    require(isinstance(comparisons, dict) and set(comparisons) == {str(s["choice"]) for s in studies},
            f"{sid} compare every visual choice with its reference")
    rejected = set()
    for study in studies:
        choice = study["choice"]
        pair = comparisons[str(choice)]
        context = f"{sid} choice {choice}"
        direction.details(pair, context, "reference", "rendered", "comparison")
        ref = pair.get("reference_s")
        require(pair.get("watched") is True and number(ref) and study["from_s"] <= ref < study["to_s"]
                and inside(pair.get("at"), scene), f"{context} needs playback and valid timecodes")
        notes = [" ".join(pair[key].casefold().split())
                 for key in ("reference", "rendered", "comparison")]
        require(len(set(notes)) == 3 and notes[1] not in observations,
                f"{context} needs a distinct observation of the render")
        observations.add(notes[1])
        require(pair.get("decision") in ("approve", "revise"), f"{context} decision pending")
        if pair["decision"] == "revise":
            rejected.add(choice)

    parts = {p["id"]: p for p in scene["parts"]}
    assessments = row.get("parts")
    require(isinstance(assessments, dict) and set(assessments) == set(parts),
            f"{sid} assess every part")
    rejected_parts = set()
    part_observations = set()
    for pid, part in parts.items():
        assessment = assessments[pid]
        direction.details(assessment, f"{sid} part {pid}", "observed")
        frame = assessment.get("frame")
        note = " ".join(assessment["observed"].casefold().split())
        require(type(frame) is int and part["from_frame"] <= frame < part["to_frame"]
                and note not in part_observations and assessment.get("decision") in ("approve", "revise"),
                f"{sid} part {pid} needs a distinct observation and valid frame")
        part_observations.add(note)
        if assessment["decision"] == "revise":
            rejected_parts.add(pid)

    replies = row.get("rechecks")
    require(isinstance(replies, dict) and set(replies) == set(rechecks)
            and all(direction.specific(reply) for reply in replies.values()),
            f"{sid} recheck each worker correction")
    fixes = row.get("fixes")
    require(isinstance(fixes, list) and row.get("decision") == ("revise" if rejected or rejected_parts else "approve"),
            f"{sid} resolve the visual comparison decisions")
    owners = (*BRANCHES[scene["mode"]], "component_designer")
    for fix in fixes:
        direction.details(fix, sid, "worker", "problem", "fix", "retest")
        require(fix["worker"] in owners and inside(fix.get("at"), scene)
                and type(fix.get("choice")) is int and fix["choice"] in rejected
                and fix.get("part") in rejected_parts
                and fix["worker"] == parts[fix["part"]]["worker"]
                and fix["choice"] in parts[fix["part"]]["choices"],
                f"{sid} name a responsible worker, failed choice and film time")
        part = parts[fix["part"]]
        frame = round(fix["at"] * 24) - round(scene["start"] * 24)
        frame = min(item["frames"] - 1, max(0, frame))
        require(part["from_frame"] <= frame < part["to_frame"],
                f"{sid} correction time must fall inside part {part['id']}")
    require({fix["choice"] for fix in fixes} == rejected, f"{sid} return each rejected choice")
    require({fix["part"] for fix in fixes} == rejected_parts, f"{sid} return each rejected part")
    return fixes


def assess(folder, packet, prior_requests=()):
    """Validate the bound reviewer form without changing the submitted state."""
    form = read(folder, "review")
    require(isinstance(form, dict) and form.get("version") == folder.name
            and form.get("reviewer") == REVIEWER and form.get("model") == MODEL,
            "Wrong Astra visual reviewer or version")
    rows = form.get("scenes")
    items = packet["inputs"]["items"]
    require(isinstance(rows, dict) and rows.keys() == items.keys(), "Review the exact shot set")
    requests = {issue["id"]: issue for issue in prior_requests}
    pending = {sid: "Awaiting render" for sid in packet["inputs"]["ids"] if sid not in items}
    observations = set()
    for sid, item in items.items():
        try:
            fixes = inspect_row(sid, item, rows[sid], packet["rechecks"][sid], observations)
        except ValueError as error:
            pending[sid] = str(error)
            continue
        for i, fix in enumerate(fixes):
            request_id = f"{folder.name[:12]}/{sid}/{i + 1}"
            issue = {**fix, "id": request_id, "scene": sid, "sha256": item["sha256"],
                     "offset": item["shot"]["offset"], "start": item["scene"]["start"],
                     "end": item["scene"]["end"]}
            require(requests.setdefault(request_id, issue) == issue,
                    f"Do not overwrite submitted correction {request_id}")
    return {"version": folder.name, "review": digest(form), "pending": pending,
            "requests": list(requests.values()),
            "status": "returned" if requests else "pending" if pending else "approved"}


def evaluate(folder, packet):
    prior = read(folder, "result") if (folder / "result.json").exists() else {}
    state = assess(folder, packet, prior.get("requests", []))
    save(folder / "result.json", state)
    sheet(folder / "corrections.csv", COLUMNS, [[r[k] for k in COLUMNS] for r in state["requests"]])
    return state


def clearance(root, *, submit=False):
    folder, packet = current(root)
    inputs = packet["inputs"]
    require(snapshot(root, inputs["items"]) == inputs, "Stale visual review. Run visual-review again.")
    from . import execution
    plan_folder, plan_packet = direction.current(root)
    director = execution.check_plan(root, plan_packet["inputs"])
    plan_reviewer = execution.check_review(plan_folder, direction.REVIEWER, {director})
    workers = {r["thread"] for item in inputs["items"].values()
               for r in item["execution"].values()}
    execution.check_review(folder, REVIEWER, workers | {director, plan_reviewer})
    if submit:
        result = evaluate(folder, packet)
        print("Visual review", result["status"], folder)
        if result["requests"]:
            print("Return to workers", folder / "corrections.csv")
        for sid, reason in result["pending"].items():
            print(sid, reason)
    else:
        require((folder / "result.json").exists(), "Run visual-review PROJECT --submit")
        result = read(folder, "result")
    require(result["version"] == folder.name and result["status"] == "approved"
            and not result["pending"] and not result["requests"]
            and set(inputs["ids"]) == set(inputs["items"])
            and result["review"] == digest(read(folder, "review"))
            and result == assess(folder, packet),
            "Picture blocked. Independent visual approval missing, returned or changed.")
    return digest(result)
