"""Spot possible defects in the delivery encode and post-ducking reference stems."""

import subprocess

import numpy as np

from .plan import read, require
from .sound import HOP, RATE, db, decode, levels


def spans(mask, rate, minimum=1):
    """Yield contiguous half-open time ranges in seconds."""
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(np.int8)))
    for start, end in edges.reshape(-1, 2):
        if end - start >= minimum:
            yield round(float(start / rate), 4), round(float(end / rate), 4)


def blocks(path):
    return db(levels(decode(path), HOP))


def audio_flags(music, mono, effects, reference, encoded, cues, duration):
    hz = RATE // HOP
    times = (np.arange(len(music)) + 0.5) / hz
    scored = (times > 0.15) & (times < duration - 0.15)
    for cue in cues:
        if cue["category"] == "rest":
            scored &= (times < cue["start"] - 0.15) | (times >= cue["end"] + 0.15)
    result = []

    def mark(role, message, mask, minimum):
        for a, b in spans(mask, hz, minimum):
            result.append({"role": role, "start": a, "end": min(duration, b), "reason": message})

    mark("music", "Unexpected near-silence inside the score", scored & (music < -60), 3)
    mark("music", "Music loses over 12 dB in mono", scored & (music > -47) & (music - mono > 12), 5)
    delta = np.diff(music, prepend=music[0])
    mark(
        "music",
        "Abrupt music level change",
        scored & (np.abs(delta) > 15) & (music > -60) & (music - delta > -60),
        1,
    )
    mark(
        "sfx",
        "Effects overpower the music. Check speech and timing",
        (effects > -34) & (effects > music + 3),
        2,
    )
    # The delivery encoder can change gain. Large local losses against the
    # reference are suspicious even when narration hides a missing cue.
    require(abs(len(reference) - len(encoded)) <= 2, "Encoded audio length differs from the mix")
    n = min(len(reference), len(encoded))
    loss = (reference[:n] > -48) & (encoded[:n] < reference[:n] - 22)
    for role in ("music", "sfx"):
        mark(role, "Final audio drops sharply against the working mix", loss, 2)
    return result


def frame_flags(brightness, change, scenes):
    """Frame luminance and motion are screening signals. A still hold can be intentional."""
    result = []
    for scene in scenes:
        if scene["mode"] not in ("2d", "3d"):
            continue
        a, b = round(scene["start"] * 24), round(scene["end"] * 24)
        light = brightness[a:b]
        motion = change[a:b].copy()
        motion[0] = 0
        flash = np.zeros(len(light), bool)
        if len(light) > 2:
            jump = np.diff(light)
            flash[1:-1] = (
                (jump[:-1] * jump[1:] < 0) & (np.abs(jump[:-1]) > 42) & (np.abs(jump[1:]) > 42)
            )
        for mask, limit, reason in [
            (light < 3, 2, "Near-black frames"),
            (motion < 0.25, 30, "Possible freeze or intentional reading hold"),
            (flash, 1, "Single-frame brightness flash"),
        ]:
            for start, end in spans(mask, 24, limit):
                result.append(
                    {
                        "role": scene["mode"],
                        "start": max(scene["start"], round(a / 24 + start, 4)),
                        "end": min(scene["end"], round(a / 24 + end, 4)),
                        "reason": reason,
                        "shot": scene["id"],
                    }
                )
    return result


def inspect_picture(path, scenes, total):
    if not any(s["mode"] in ("2d", "3d") for s in scenes):
        return []
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        "scale=160:90:flags=area,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    light = []
    motion = []
    previous = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        while data := p.stdout.read(160 * 90):
            require(len(data) == 160 * 90, "Incomplete picture during review scan")
            current = np.frombuffer(data, dtype=np.uint8).astype("f")
            light.append(float(current.mean()))
            motion.append(0 if previous is None else float(np.mean(np.abs(current - previous))))
            previous = current
        require(p.wait() == 0 and len(light) == round(total * 24), "Final frame scan failed")
    return frame_flags(np.asarray(light), np.asarray(motion), scenes)


def inspect_export(root, duration):
    out = root / "out"
    master = out / "Film.mp4"
    music = decode(out / "music-bed.wav")
    rms = db(levels(music, HOP))
    mono = db(levels(music.mean(axis=1), HOP))
    del music
    flags = audio_flags(
        rms,
        mono,
        blocks(out / "effects.wav"),
        blocks(out / "mix.wav"),
        blocks(master),
        read(root, "music"),
        duration,
    )
    return flags + inspect_picture(master, read(root, "techniques"), duration)
