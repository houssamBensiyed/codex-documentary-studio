"""Conform finished scene clips to one timeline. Audio always comes from the mixer."""

import json
import re
import subprocess as sp
import textwrap

import numpy as np

from .assets import artwork
from .plan import briefs, check_asset, film, local, locked, read, require, save, sheet
from .review import prepare
from .sound import capture, mix, wav
from .spotting import issue
from .three import verify as verify_three


def clock(t):
    ms = round(1000 * t)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def captions(root, f):
    manual = root / "captions.json"
    if manual.is_file():
        cues = read(root, "captions")
        require(
            " ".join(" ".join(c["text"].split()) for c in cues)
            == " ".join(" ".join(s["text"].split()) for s in f["sections"]),
            "Caption wording differs from narration",
        )
    else:
        cues = []
        for s in f["sections"]:
            lines = textwrap.wrap(s["text"], 40, break_long_words=False)
            start = s["start"]
            for j in range(0, len(lines), 2):
                part = "\n".join(lines[j : j + 2])
                stop = start + (s["end"] - s["start"]) * len(part.split()) / len(s["text"].split())
                cues.append({"start": round(start, 3), "end": round(stop, 3), "text": part})
                start = stop
    previous = 0
    chunks = []
    for j, c in enumerate(cues):
        lines = c["text"].splitlines()
        require(
            0 < len(lines) <= 2 and max(map(len, lines)) <= 42,
            "Use one or two caption lines, at most 42 characters each",
        )
        require(
            previous <= c["start"] < c["end"] <= f["target_seconds"] + 0.0005,
            "Caption times overlap or run long",
        )
        previous = c["end"]
        chunks.append(f"{j + 1}\n{clock(c['start'])} --> {clock(previous)}\n{c['text']}\n")
    (root / "out" / ("English.srt" if manual.exists() else "Draft.srt")).write_text(
        "\n".join(chunks), encoding="utf8"
    )
    if not manual.exists():
        print("Draft.srt uses word proportions. Align captions.json to the take before release.")


def probe(path):
    data = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-show_chapters",
            "-of",
            "json",
            str(path),
        ]
    )
    return json.loads(data)


def chapters(root, f):
    lines = [";FFMETADATA1"]
    markers = [s for s in f["sections"] if s.get("chapter")]
    for j, s in enumerate(markers):
        title = re.sub(r"[\n\r=;#\\]", " ", s["chapter"])
        end = markers[j + 1]["start"] if j + 1 < len(markers) else f["target_seconds"]
        lines += [
            "[CHAPTER]",
            "TIMEBASE=1/24",
            f"START={round(s['start'] * 24)}",
            f"END={round(end * 24)}",
            "title=" + title,
        ]
    (root / "out/chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    return len(markers)


def conform(root, scene, shot, out):
    check_asset(root, shot, True)
    src = local(root, shot["file"])
    meta = probe(src)
    require(
        any(
            s["codec_type"] == "video" and s.get("duration", meta["format"].get("duration"))
            for s in meta["streams"]
        ),
        f"Supply a finished moving clip for {shot['id']}",
    )
    count = round(scene["end"] * 24) - round(scene["start"] * 24)
    vf = "fps=24,scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-ss",
            str(shot["offset"]),
            "-i",
            str(src),
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            vf,
            "-frames:v",
            str(count),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-video_track_timescale",
            "24000",
            str(out),
        ],
        check=True,
    )
    v = probe(out)["streams"][0]
    require(int(v.get("nb_frames", 0)) == count, f"Short clip {scene['id']}. Supply more footage.")


def picture(root):
    locked(root, "techniques")
    from .visual_review import clearance as visual_clearance

    visual_clearance(root)
    require(not artwork(root), "Unresolved scene artwork. Run the artwork command.")
    f = film(root)
    scenes = read(root, "techniques")
    shots = read(root, "shots")
    require(
        [s["id"] for s in shots] == [s["id"] for s in scenes],
        "shots.json must match techniques.json in order",
    )
    for scene, shot in zip(scenes, shots):
        check_asset(root, shot, True)
        if scene["mode"] == "3d":
            verify_three(root, scene, shot)
    narration = capture(root, f)
    wav(
        root / "out/picture-voice.wav",
        narration * min(1.0, 0.88 / max(np.max(np.abs(narration)), 0.001)),
    )
    work = root / "build"
    work.mkdir(exist_ok=True)
    rows = []
    manifest = []
    for i, (scene, shot) in enumerate(zip(scenes, shots)):
        path = work / f"scene-{i:04}.mp4"
        conform(root, scene, shot, path)
        manifest.append(f"file '{path.name}'")
        rows.append(
            [
                scene["id"],
                scene["start"],
                scene["end"],
                scene["mode"],
                scene["technique"],
                scene["why"],
                scene["movement"],
                scene.get("disclosure", ""),
                shot["source"],
                shot["license"],
                shot["review"],
            ]
        )
    sheet(
        root / "out/shots.csv",
        [
            "Shot",
            "In",
            "Out",
            "Mode",
            "Technique",
            "Purpose",
            "Movement",
            "Label",
            "Source",
            "License",
            "Review",
        ],
        rows,
    )
    (work / "list").write_text("\n".join(manifest) + "\n")
    mux(root, "Picture", "picture-voice", concat=True)
    issue(root, "music")


def mux(root, name, stem, concat=False):
    f = film(root)
    total_chapters = chapters(root, f)
    work = root / "build"
    work.mkdir(exist_ok=True)
    video_input = (
        ["-f", "concat", "-safe", "1", "-i", str(work / "list")]
        if concat
        else ["-i", str(root / "out/Picture.mp4")]
    )
    path = work / f"{name}.mp4"
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-y",
            *video_input,
            "-i",
            str(root / f"out/{stem}.wav"),
            "-f",
            "ffmetadata",
            "-i",
            str(root / "out/chapters.txt"),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map_chapters",
            "2",
            "-map_metadata",
            "2",
            "-c:v",
            "copy",
            "-af",
            "loudnorm=I=-16:TP=-2:LRA=8",
            "-ar",
            "48000",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(path),
        ],
        check=True,
    )
    result = probe(path)
    require(
        abs(float(result["format"]["duration"]) - f["target_seconds"]) < 0.055
        and len(result["chapters"]) == total_chapters
        and int(result["streams"][0]["nb_frames"]) == round(f["target_seconds"] * 24),
        "Master timing mismatch",
    )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-i",
            str(path),
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    path.replace(root / "out" / path.name)


def preview(root):
    mix(root, True)
    mux(root, "Scored", "score-preview")
    issue(root, "sfx")


def export(root):
    locked(root, "sfx")
    save(root / "out/review-status.json", {"status": "export in progress or incomplete"})
    mix(root)
    briefs(root)
    captions(root, film(root))
    for name, stem in [("Film", "mix"), ("Voice-only", "narration")]:
        mux(root, name, stem)
    prepare(root)
