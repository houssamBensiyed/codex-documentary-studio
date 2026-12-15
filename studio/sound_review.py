"""Independent Astra selection pass, before each downstream sound handoff."""

from .direction import details
from .plan import digest, local, locked, read, require, save, validate

REVIEWER = "sound_director_reviewer"
MODEL = "gpt-6.3-astra"


def comparisons(root, kind):
    """Give the reviewer current, distinct excerpts and identify the selected one."""
    from .spotting import checksum

    cut = read(root, "viewing/" + kind)["cut"]
    auditions = root / "out/auditions"
    index = {}
    for path in sorted(auditions.glob("*.json")):
        entry = read(auditions, path.stem)
        if (entry.get("kind") == kind and entry.get("cut") == cut
                and entry.get("cue") and path.with_suffix(".mp4").is_file()):
            index.setdefault(entry["cue"], []).append((entry, path.stem))
    result = {}
    for cue in read(root, kind):
        if cue["category"] == "rest":
            continue
        cid = cue["id"]
        options = {}
        for entry, stem in index.get(cid, []):
            if (entry["start"], entry["end"], entry["trim_db"]) != (
                    cue["start"], cue["end"], cue.get("trim_db", 0)):
                continue
            options[entry["source_hash"], entry["offset"]] = stem
        winner = (checksum(local(root, cue["file"])), cue["offset"])
        require(winner in options and len(options) >= 2,
                f"Audition the selected {cid} and a distinct alternative on this cut")
        result[cid] = {"selected": options.pop(winner), "alternatives": list(options.values())}
    return result


def prepare(root, kind):
    from .plan import audio_inputs
    from .sound import inspect_sources

    locked(root, "techniques" if kind == "music" else "music")
    validate(root, kind, ready=True)
    key = audio_inputs(root, kind)
    inspect_sources(root, kind)
    clips = comparisons(root, kind)
    path = root / "sound-review" / kind / (key + ".json")
    if not path.exists():
        save(path, {
            "auditions": clips,
            "version": key, "kind": kind, "reviewer": REVIEWER, "model": MODEL,
            "scenes": {
                scene["id"]: {"decision": "pending", "fit": "", "retention": "",
                              "speech": "", "fix": ""}
                for scene in read(root, "techniques")
            },
        })
    print("Independent Astra review required in", path)
    return path


def approval(root, kind, key, *, submit=False):
    name = f"sound-review/{kind}/{key}"
    require((root / (name + ".json")).is_file(),
            f"Missing or stale {kind} review. Run sound-review PROJECT {kind}")
    form = read(root, name)
    require(form.get("reviewer") == REVIEWER and form.get("model") == MODEL
            and form.get("version") == key and form.get("kind") == kind,
            "Wrong Astra sound selection review")
    if submit:
        options = comparisons(root, kind)
        reviewed = form.get("auditions", {})
        require(set(reviewed) == set(options), "Missing reviewed auditions")
        for cid, clips in options.items():
            row = reviewed[cid]
            require(row.get("selected") == clips["selected"] and row.get("alternatives")
                    and set(row["alternatives"]) <= set(clips["alternatives"]),
                    f"Stale auditions for {cid}. Review the current options.")
    scenes = form.get("scenes")
    require(isinstance(scenes, dict) and set(scenes) == {s["id"] for s in read(root, "techniques")},
            "Review every scene including rests and omitted effects")
    notes = set()
    for sid, row in scenes.items():
        require(isinstance(row, dict) and row.get("decision") == "approve" and not row.get("fix"),
                f"{kind} selection pending or returned at {sid}. Check {name}.json")
        details(row, sid, "fit", "retention", "speech")
        fit = " ".join(row["fit"].casefold().split())
        require(fit not in notes, f"Describe the specific {kind} decision at {sid}")
        notes.add(fit)
    return digest(form)
