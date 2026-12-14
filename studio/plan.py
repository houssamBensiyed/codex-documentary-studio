"""Validate the editorial timeline and pin the inputs each specialist reviewed."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import quote

STAGES = ("music", "sfx", "techniques")
MIN_SCORE = 0.90
MAX_REST = 5
RISK = re.compile(
    r"(?<![a-z])(?:guit+a+r|orchestr|symphon|trailer|epic|bombastic|brass|heavy drums|arena rock|shredding|loud|dramatic strings|powerful drums|rock anthem|distorted riffs)",
    re.IGNORECASE,
)
ID = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, name):
    return json.loads((root / (name + ".json")).read_text(encoding="utf8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8"
    )
    tmp.replace(path)


def digest(item):
    return hashlib.sha256(json.dumps(item, sort_keys=True, allow_nan=False).encode()).hexdigest()


def local(root, filename):
    require(
        isinstance(filename, str) and filename.strip() and not Path(filename).is_absolute(),
        f"Expected a project-relative file, got {filename!r}",
    )
    path = (root / filename).resolve()
    require(path.is_relative_to(root.resolve()), "Asset outside project")
    return path


def number(n):
    return type(n) in (float, int) and math.isfinite(n)


def fields(row, *keys):
    for key in keys:
        require(
            isinstance(row.get(key), str) and row[key].strip(),
            f"{row.get('id', 'project')} needs {key}",
        )


def rows(seq, end, *, contiguous=False, frame_grid=False):
    require(isinstance(seq, list), "Expected a list")
    cursor = 0
    seen = set()
    for r in seq:
        require(isinstance(r, dict), "Expected a row object")
        fields(r, "id")
        k = r["id"]
        require(ID.fullmatch(k) and k not in seen, f"Bad or duplicate ID {k}")
        seen.add(k)
        a, b = r["start"], r["end"]
        require(number(a) and number(b) and 0 <= a < b <= end, f"Bad timing at {k}")
        require(a >= cursor, f"Out of order at {k}")
        if contiguous:
            require(cursor == a, f"Gap or overlap before {k}")
        if frame_grid:
            require(round(24 * b) > round(24 * a), f"Shorter than a frame at {k}")
        cursor = b if contiguous else a
    if contiguous:
        require(cursor == end, f"Timeline ends at {cursor}, expected {end}")


def film(root):
    f = read(root, "film")
    fields(f, "title", "audience", "illustration_style")
    end = f["target_seconds"]
    require(
        number(end) and end > 0 and f["fps"] == 24 and abs(end * 24 - round(end * 24)) < 1e-6,
        "Use a positive duration on the 24 fps grid",
    )
    rows(f["sections"], end, contiguous=True, frame_grid=True)
    for r in f["sections"]:
        fields(r, "text", "direction", "tone", "evidence")
        require(r["intensity"] in ("low", "moderate", "action", "climax"), "Unknown intensity")
    fields(f["sections"][0], "chapter")
    return f


def check_asset(root, r, ready):
    path = local(root, r["file"])
    require(number(r["offset"]) and r["offset"] >= 0, "Invalid source offset")
    trim = r.get("trim_db", 0)
    require(number(trim) and -3 <= trim <= 3, f"{r['id']} trim_db must stay within ±3 dB")
    if ready:
        for key in ("source", "license", "review"):
            fields(r, key)
            require(
                r[key].strip().lower() not in {"pending", "unknown", "tbd", "todo"},
                f"Unresolved {key} on {r['id']}",
            )
        require(path.is_file() and path.stat().st_size, f"Missing {path.name}")


def intersects(r, q):
    return r["start"] < q["end"] and r["end"] > q["start"]


def score(root, f, m, ready=False):
    end = f["target_seconds"]
    rows(m, end)
    cursor = 0
    rest = 0
    silence = 0
    for j, r in enumerate(m):
        fields(r, "category", "why")
        a, b = r["start"], r["end"]
        require(
            a <= cursor and b > cursor, f"Gap or nested cue at {r['id']}. Mark deliberate rests."
        )
        overlap = cursor - a
        if overlap:
            require(
                j > 0
                and r["category"] != "rest"
                and m[j - 1]["category"] != "rest"
                and overlap <= 3
                and (j < 2 or a >= m[j - 2]["end"]),
                f"Invalid crossfade at {r['id']}",
            )
        if j and r["category"] != "rest" and m[j - 1]["category"] != "rest" and overlap < 0.5:
            require(
                isinstance(r.get("transition_reason"), str)
                and r["transition_reason"].strip().lower() not in {"", "pending", "tbd", "todo"},
                f"{r['id']} needs a 0.5 to 3 second crossfade or a transition_reason for an intentional short cut",
            )
        cursor = b
        if r["category"] == "rest":
            rest += b - a
            silence += b - a
            require(rest <= MAX_REST, "Unscored stretch exceeds five seconds")
            continue
        rest = 0
        fields(r, "search", "instrumentation")
        require(r["energy"] in ("low", "moderate", "high"), "Unknown music energy")
        check_asset(root, r, ready)
        desc = " ".join(
            str(r.get(k, ""))
            for k in ("search", "instrumentation", "title", "file", "source", "tags")
        )
        if r["energy"] == "high" or RISK.search(re.sub(r"[+_%-]", " ", desc)):
            fields(r, "exception")
            require(
                all(
                    v["intensity"] in ("action", "climax")
                    for v in f["sections"]
                    if intersects(r, v)
                ),
                f"{r['id']} has an intense or unsuitable arrangement outside action or climax",
            )
    require(cursor == end, "Score must reach the final frame")
    require(silence <= end * (1 - MIN_SCORE) + 1e-6, "Music coverage below 90 percent")
    return 1 - silence / end


def validate(root, through="techniques", ready=False):
    f = film(root)
    m = read(root, "music")
    coverage = score(root, f, m, ready)
    if through == "music":
        return coverage
    fx = read(root, "sfx")
    rows(fx, f["target_seconds"])
    for r in fx:
        fields(r, "category", "search", "why", "music")
        require(r["category"] != "rest", "Omit silent SFX entries")
        check_asset(root, r, ready)
        require(
            any(q["id"] == r["music"] and q["start"] <= r["start"] < q["end"] for q in m),
            f"Wrong music reference on {r['id']}",
        )
    if through == "sfx":
        return coverage
    v = read(root, "techniques")
    rows(v, f["target_seconds"], contiguous=True, frame_grid=True)
    for r in v:
        fields(r, "section", "technique", "why", "movement")
        require(
            any(
                s["id"] == r["section"] and s["start"] <= r["start"] < r["end"] <= s["end"]
                for s in f["sections"]
            ),
            f"Split {r['id']} at section boundary",
        )
        require(r["mode"] in ("2d", "3d", "footage", "evidence"), "Choose a visual mode")
        if r["mode"] == "3d":
            fields(r, "disclosure")
        require(isinstance(r["icons"], list), "icons must be an array")
        for icon in r["icons"]:
            fields(icon, "subject", "purpose")
            require(r["mode"] in ("2d", "3d"), "Put illustrative overlays in a separate animation")
    return coverage


def signature(root, stage):
    names = ("film",) + STAGES[: STAGES.index(stage) + 1]
    docs = [read(root, k) for k in names]
    hashes = {}
    for r in docs[1] + (docs[2] if len(docs) > 2 else []):
        if r.get("file"):
            with local(root, r["file"]).open("rb") as fp:
                hashes[r["id"], r["file"]] = hashlib.file_digest(fp, "sha256").hexdigest()
    from .assets import voice_file

    for section in docs[0]["sections"]:
        wav = voice_file(root, section)
        require(wav.is_file(), f"Missing narration take {wav.name}")
        with wav.open("rb") as fp:
            hashes["voice", wav.name] = hashlib.file_digest(fp, "sha256").hexdigest()
    return digest([docs, sorted(hashes.items())])


def locked(root, through):
    for s in STAGES[: STAGES.index(through) + 1]:
        p = root / "locks" / (s + ".json")
        require(
            p.exists() and json.loads(p.read_text())["signature"] == signature(root, s),
            f"Missing or stale {s} review. Review and seal {s} first.",
        )


def seal(root, stage):
    idx = STAGES.index(stage)
    if idx:
        locked(root, STAGES[idx - 1])
    if stage in ("sfx", "techniques"):
        name = "score-preview" if stage == "sfx" else "mix"
        previous = STAGES[idx - 1]
        preview = root / "out" / (name + ".wav")
        receipt = root / "out" / (name + "-lock.json")
        require(preview.is_file() and receipt.is_file(), f"Run and review {name} first")
        with preview.open("rb") as fp:
            require(
                json.loads(receipt.read_text())
                == {
                    "signature": signature(root, previous),
                    "audio": hashlib.file_digest(fp, "sha256").hexdigest(),
                },
                f"The {name} has changed. Render and review it again.",
            )
    validate(root, stage, True)
    if stage in ("music", "sfx"):
        from .sound import inspect_sources

        inspect_sources(root, stage)
    save(root / "locks" / (stage + ".json"), {"signature": signature(root, stage)})


def sheet(path, header, lines):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in lines:
            w.writerow(
                [
                    "'" + v
                    if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                    for v in row
                ]
            )


def briefs(root, music_only=False):
    f = film(root)
    for kind, folder in (("music", "music"), ("sfx", "sound-effects")):
        if kind == "sfx" and (music_only or not (root / "sfx.json").exists()):
            continue
        cues = read(root, kind)
        validate(root, kind)
        data = []
        for q in cues:
            a, b = q["start"], q["end"]
            src = q.get("offset")
            search = q.get("search", "")
            url = (
                "https://pixabay.com/" + folder + "/search/" + quote(search, safe="") + "/"
                if search
                else ""
            )
            names = " / ".join(s["id"] + " " + s["tone"] for s in f["sections"] if intersects(q, s))
            lines = " / ".join(s["text"] for s in f["sections"] if intersects(q, s))
            data.append(
                [
                    q["id"],
                    a,
                    b,
                    names,
                    lines,
                    q["category"],
                    q["why"],
                    q.get("music", ""),
                    search,
                    url,
                    src,
                    round(src + b - a, 3) if src is not None else "",
                    q.get("source", ""),
                    q.get("license", ""),
                    q.get("review", ""),
                    "",
                ]
            )
        sheet(
            root / "out" / (kind + ".csv"),
            [
                "Cue",
                "Start s",
                "End s",
                "Story beats",
                "Narration",
                "Category",
                "Reason",
                "Score cue",
                "Search terms",
                "Pixabay search",
                "Source in s",
                "Source out s",
                "Source",
                "License",
                "Review",
                "Replacement link or file",
            ],
            data,
        )
