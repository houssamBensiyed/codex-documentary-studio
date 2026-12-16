"""Pinterest motion studies, scoped to the scene director's timed beats."""

import io
import json
import math
import os
import re
import subprocess
from urllib.parse import urlencode, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener

import numpy as np
from PIL import Image

from .direction import details
from .plan import digest, film, number, read, require, save, validate

ACTOR = "automation-lab~pinterest-scraper"
API = f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items"
MEDIA = re.compile(r"https://v[0-9]+\.pinimg\.com/videos/[a-zA-Z0-9_./-]+")
LOOK = ("observed", "fit", "reject", "movement", "lighting", "type", "overlays", "build")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect while collecting references")


def request(url, limit, body=None):
    headers = {}
    if body is not None:
        token = os.environ.get("APIFY_TOKEN")
        require(url.startswith(API + "?") and token, "Set APIFY_TOKEN for --fetch")
        headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    else:
        require(MEDIA.fullmatch(url) and ".." not in url, "Expected a Pinterest video URL")
    with build_opener(NoRedirect).open(Request(url, body, headers), timeout=240) as response:
        data = response.read(limit + 1)
    require(0 < len(data) <= limit, "Reference exceeds size limit or is empty")
    return data


def excerpt(link):
    """Fetch bounded video bytes only. Never let FFmpeg follow a remote playlist."""
    if link.endswith(".mp4"):
        return request(link, 16_000_000)
    manifest = request(link, 100_000).decode().splitlines()
    versions = [s.strip() for s in manifest if s.strip().endswith(".m3u8")]
    require(versions, "No video variant")
    base = urljoin(link, next((s for s in versions if "360w" in s), versions[0]))
    lines = request(base, 500_000).decode().splitlines()
    parts = list(dict.fromkeys(s.strip() for s in lines if s and not s.startswith("#")))
    require(parts and all(s.endswith((".ts", ".cmfv")) for s in parts), "Unsupported HLS")
    data = bytearray()
    for part in parts[:6]:
        data.extend(request(urljoin(base, part), 16_000_000 - len(data)))
    return data


def sample(data):
    # Uniform samples retain the full frame. Only decode the expected containers.
    cmd = [
        "ffmpeg", "-v", "error", "-protocol_whitelist", "pipe", "-f",
        "mov" if b"ftyp" in data[:32] else "mpegts", "-threads", "1", "-i", "pipe:0",
        "-an", "-frames:v", "72", "-vf",
        "fps=6,scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(cmd, input=data, capture_output=True, timeout=35, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320, 3)
    require(len(frames) >= 6, "Need a second of motion")
    grey = frames.mean(axis=3)
    delta = np.abs(np.diff(grey, axis=0)).mean(axis=(1, 2))
    require(np.count_nonzero(delta > 0.6) >= 3, "Insufficient visible movement")
    grid = Image.new("RGB", (1280, 180 * math.ceil(len(frames) / 4)))
    for i, frame in enumerate(frames):
        grid.paste(Image.fromarray(frame), (320 * (i % 4), 180 * (i // 4)))
    buf = io.BytesIO()
    grid.save(buf, "JPEG", quality=90)
    return buf.getvalue(), {
        "samples": len(frames),
        "peak_change_s": round((int(delta.argmax()) + 1) / 6, 3),
        "quiet_pct": round(100 * float((delta < 3).mean()), 1),
    }


def mark(scene, section):
    sid = scene["id"]
    terms = scene.get("reference_queries")
    require(isinstance(terms, list) and 1 <= len(terms) <= 3 and
            all(isinstance(q, str) and 4 <= len(q.strip()) <= 120 for q in terms),
            f"{sid} needs 1–3 short reference_queries from the timed beat")
    targets = {}
    for i, choice in enumerate(scene["choices"]):
        if "reference_query" not in choice:
            continue
        term = choice["reference_query"]
        require(choice["category"] != "12" and isinstance(term, str)
                and 4 <= len(term.strip()) <= 120,
                f"{sid} choice {i} needs a short visual reference_query")
        targets[str(i)] = term.strip()
    return {
        "scene": sid, "section": section,
        "queries": list(dict.fromkeys([*terms, *targets.values()])),
        "choice_queries": targets,
        "claim": scene["information"], "purpose": scene["narrative"],
        "mode": scene["mode"], "range": [scene["start"], scene["end"]],
        "cues": [[c["category"], c["technique"], c["cue"], c["at"], c["how"]]
                 for c in scene["choices"]],
    }


def collect(root, *, fetch=False, max_usd=None, limit=6, only=None):
    validate(root, "techniques")
    sections = {s["id"]: s for s in film(root)["sections"]}
    marks = [mark(s, sections[s["section"]]) for s in read(root, "techniques")
             if not only or s["id"] in only]
    require(marks and (not only or len(marks) == len(set(only))), "Unknown reference scene")
    require(2 <= limit <= 30, "Choose 2–30 pins per query")
    queries = list(dict.fromkeys(q for m in marks for q in m["queries"]))
    key = "references/search/" + digest([ACTOR, queries, limit])
    if not fetch:
        return {"local_only": True, "marks": marks, "queries": queries}
    if (root / (key + ".json")).exists():
        pins = read(root, key)
    else:
        require(number(max_usd) and max_usd > 0, "Give a positive --max-usd for this batch")
        params = urlencode({"maxTotalChargeUsd": max_usd, "timeout": 180})
        body = {"searchQueries": queries, "searchType": "videos", "maxPins": limit}
        rows = json.loads(request(API + "?" + params, 20_000_000, json.dumps(body).encode()))
        require(isinstance(rows, list) and rows, "Apify returned no candidate videos")
        pins = []
        for row in rows:
            url = row.get("videoUrl") or ""
            pid = str(row.get("id") or "")
            sources = row.get("sourceQueries")
            if not isinstance(sources, list):
                continue
            matched = [q for q in queries if q in sources]
            if MEDIA.fullmatch(url) and re.fullmatch(r"[\w-]+", pid) and matched:
                pins.append({"pin": pid, "stream": url, "queries": matched})
        require(pins, "No attributable Pinterest video streams")
        save(root / (key + ".json"), pins)
    counts = {}
    for m in marks:
        sid = m["scene"]
        candidates = {}
        for pin in pins:
            if not set(m["queries"]).intersection(pin["queries"]):
                continue
            media = digest(pin["stream"])
            base = root / "references" / "samples" / media
            board = base.with_suffix(".jpg")
            stats = base.with_suffix(".json")
            clips = [base.with_suffix(".mp4"), base.with_suffix(".ts")]
            if not board.is_file() or not stats.is_file() or not any(p.is_file() for p in clips):
                try:
                    data = excerpt(pin["stream"])
                    jpg, metrics = sample(data)
                except (ValueError, OSError, subprocess.SubprocessError):
                    continue
                board.parent.mkdir(parents=True, exist_ok=True)
                board.write_bytes(jpg)
                clip = base.with_suffix(".mp4" if b"ftyp" in data[:32] else ".ts")
                clip.write_bytes(data)
                save(stats, metrics)
            clip = next(p for p in clips if p.is_file())
            candidates[media] = {**pin, **read(base.parent, media),
                                 "clip": str(clip.relative_to(root))}
        save(root / "references" / f"{sid}.json",
             {"mark": digest(m), "actor": ACTOR, "candidates": candidates})
        counts[sid] = len(candidates)
    return counts


def verify(root, scenes, story):
    from .spotting import checksum

    sections = {s["id"]: s for s in story["sections"]}
    selected = {}
    for scene in scenes:
        sid = scene["id"]
        m = mark(scene, sections[scene["section"]])
        require((root / "references" / f"{sid}.json").is_file(),
                f"Collect and study Pinterest references for {sid} before scene-review")
        report = read(root, "references/" + sid)
        require(report["mark"] == digest(m) and report["actor"] == ACTOR,
                f"Missing or stale reference search for {sid}. Run references again.")
        look = scene.get("look")
        details(look, sid, "media", *LOOK)
        media = look["media"]
        item = report["candidates"].get(media)
        require(item and digest(item["stream"]) == media and MEDIA.fullmatch(item["stream"])
                and set(item["queries"]).intersection(m["queries"]),
                f"{sid} choose a decoded reference from this scene")
        at = look.get("sample_s")
        require(number(at) and 0 <= at < item["samples"] / 6, f"{sid} invalid sample time")
        require(len({look[k].strip().casefold() for k in LOOK}) == len(LOOK),
                f"{sid} separate observation from build directions")
        studies = look.get("studies")
        require(isinstance(studies, list) and studies,
                f"{sid} needs timecoded reference studies for its visual techniques")
        # Sound choices are handled by the separate audio review.
        needed = {i for i, choice in enumerate(scene["choices"])
                  if choice["category"] != "12"}
        covered = set()
        sources = {}
        frames = round(scene["end"] * 24) - round(scene["start"] * 24)
        for study in studies:
            require(isinstance(study, dict), f"{sid} invalid reference study")
            index = study.get("choice")
            require(isinstance(index, int) and not isinstance(index, bool) and index in needed,
                    f"{sid} study must identify a visual choice index")
            require(index not in covered, f"{sid} duplicate visual choice study {index}")
            covered.add(index)
            key = study.get("media")
            source = report["candidates"].get(key)
            require(source and digest(source["stream"]) == key and MEDIA.fullmatch(source["stream"])
                    and set(source["queries"]).intersection(m["queries"]),
                    f"{sid} study must use a decoded reference from this scene")
            query = m["choice_queries"].get(str(index))
            require(not query or query in source["queries"],
                    f"{sid} choice {index} needs a reference from its own query")
            start, end = study.get("from_s"), study.get("to_s")
            require(number(start) and number(end) and 0 <= start < end <= source["samples"] / 6,
                    f"{sid} invalid reference study time range")
            anchor, frame = study.get("anchor_s"), study.get("anchor_frame")
            require(number(anchor) and start <= anchor < end,
                    f"{sid} choice {index} anchor_s must fall inside the reference study")
            require(type(frame) is int and 0 <= frame < frames,
                    f"{sid} choice {index} anchor_frame must be a local shot frame")
            details(study, sid + " reference study", "observed", "fit", "transfer", "do_not_copy")
            evidence = study.get("evidence")
            require(isinstance(evidence, list) and len(evidence) >= 3,
                    f"{sid} reference study needs at least three timed observations")
            times = []
            for observation in evidence:
                details(observation, sid + " reference evidence", "visible")
                t = observation.get("at_s")
                require(number(t) and start <= t < end, f"{sid} evidence time outside reference range")
                times.append(t)
            require(all(a < b for a, b in zip(times, times[1:])),
                    f"{sid} reference evidence times must increase")
            require(len({" ".join(row["visible"].casefold().split()) for row in evidence}) >= 3,
                    f"{sid} needs three distinct observations of the visual change")
            clip = source.get("clip")
            require(clip in (f"references/samples/{key}.mp4", f"references/samples/{key}.ts"),
                    f"{sid} missing local moving reference; collect again")
            if key not in sources:
                sources[key] = {**source, "clip_sha256": checksum(root / clip),
                                "board": checksum(root / "references/samples" / (key + ".jpg"))}
        require(needed == covered, f"{sid} missing reference studies for visual choices {sorted(needed - covered)}")
        require(media in sources, f"{sid} primary reference must be used in a visual study")
        require(any(study["media"] == media and study["from_s"] <= at < study["to_s"]
                    for study in studies), f"{sid} primary sample time must be inside a selected study")
        selected[sid] = {"primary": media, "sources": sources, "studies": studies}
    return selected
