"""Measure decoded material, mix in the speech range, and check for masking AND inaudibility."""

import hashlib
import subprocess
import wave

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, minimum_filter1d
from scipy.signal import butter, sosfilt

from .assets import voice_file
from .plan import MAX_REST, MIN_SCORE, film, local, locked, read, require, save, sheet, signature

RATE = 24000
HOP = 1200


def db(value):
    return 20 * np.log10(np.maximum(value, 1e-8))


def gain(level):
    return np.power(10.0, level / 20)


def frames(a, b):
    return round(a * RATE), round(b * RATE)


def levels(x, n):
    """RMS per time block, including a possible short last block."""
    a = x.reshape(len(x), -1)
    p = (a * a).mean(axis=1, dtype=np.float64)
    idx = np.arange(0, len(x), n)
    return np.sqrt(np.maximum(0, np.add.reduceat(p, idx) / np.minimum(n, len(x) - idx)))


def envelope(x, curve):
    # Thirty-second windows keep peak allocation independent of film length.
    pos = (np.arange(len(curve)) + 0.5) * HOP
    for i in range(0, len(x), 30 * RATE):
        block = x[i : i + 30 * RATE]
        g = np.interp(i + np.arange(len(block)), pos, curve)
        block *= g[:, None] if x.ndim > 1 else g


def decode(path, offset=0, length=None, channels=2):
    require(path.is_file(), f"Missing media {path}")
    require(offset >= 0 and (length is None or length > 0), "Invalid source range")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(offset), "-i", str(path)]
    if length is not None:
        cmd += ["-t", str(length)]
    cmd += ["-vn", "-ar", str(RATE), "-ac", str(channels), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.check_output(cmd), dtype="<f4").reshape(-1, channels).copy()
    require(a.size and np.isfinite(a).all(), f"Empty or corrupt audio {path.name}")
    return a


def measure(x):
    level = db(levels(x, RATE // 2))
    active = level[level > -62]
    require(len(active), "Silent source excerpt")
    return {
        "peak_dbfs": round(float(db(abs(x).max())), 2),
        "typical_dbfs": round(float(np.percentile(active, 65)), 2),
        "steady_dbfs": round(float(np.percentile(active, 20)), 2),
        "high_dbfs": round(float(np.percentile(active, 95)), 2),
        "quiet_percent": round(100 * float((level < -62).mean()), 2),
    }


def excerpt(root, q):
    i, j = frames(q["start"], q["end"])
    a = decode(local(root, q["file"]), q["offset"], (j - i) / RATE)
    require(len(a) >= j - i - 2, f"{q['id']} exceeds source length. Choose another excerpt.")
    if len(a) < j - i:
        a = np.pad(a, ((0, j - i - len(a)), (0, 0)))
    return a[: j - i]


def inspect_sources(root, kind):
    rows = []
    for q in read(root, kind):
        if q["category"] == "rest" and kind == "music":
            continue
        report = measure(excerpt(root, q))
        if kind == "music":
            require(
                report["quiet_percent"] <= 10, f"{q['id']} has excessive silence inside the source"
            )
            require(
                report["high_dbfs"] - report["typical_dbfs"] <= 9 or q.get("swell_review"),
                f"{q['id']} has a large swell. Replace or document its listening test in swell_review",
            )
        rows.append({"id": q["id"], **report})
    save(root / "out" / (kind + "-sources.json"), rows)


def capture(root, f, start=0, end=None):
    # Auditioning a short cue should only decode takes within its time range.
    if end is None:
        end = round(f["target_seconds"] * RATE)
    v = np.zeros(end - start, np.float32)
    for s in f["sections"]:
        a, b = frames(s["start"], s["end"])
        if b <= start or a >= end:
            continue
        sample = decode(voice_file(root, s), channels=1)[:, 0]
        require(
            len(sample) <= b - a,
            f"{s['id']} narration runs long. Retiming required. No words trimmed.",
        )
        require(
            len(sample) >= (b - a) * 0.60 or s.get("pause_reason"),
            f"{s['id']} has unusually long trailing silence",
        )
        m = measure(sample)
        sample *= gain(-20 - m["typical_dbfs"])
        left, right = max(a, start), min(a + len(sample), end)
        if left < right:
            v[left - start : right - start] = sample[left - a : right - a]
    return v


def arrange(root, seq, total, fx=False):
    out = np.zeros((total, 2), dtype=np.float32)
    for j, q in enumerate(seq):
        if not fx and q["category"] == "rest":
            continue
        start, end = frames(q["start"], q["end"])
        x = excerpt(root, q)
        # Attenuate competing frequencies, then normalize to the excerpt, not its file peak.
        hp = butter(2, 65, btype="highpass", fs=RATE, output="sos")
        x = sosfilt(hp, x, axis=0).astype("f")
        band = butter(2, [850, 4000], btype="bandpass", fs=RATE, output="sos")
        x -= 0.29 * sosfilt(band, x, axis=0)
        target = -39 if fx else {"low": -32, "moderate": -31, "high": -30}[q["energy"]]
        x *= gain(target + q.get("trim_db", 0) - measure(x)["typical_dbfs"])
        left = right = 0.025 if fx else 0.46
        if not fx:
            # A documented direct cut needs only a de-click ramp. Two normal
            # end fades in a row would create a hole at the edit.
            if j and seq[j - 1]["category"] != "rest":
                left = seq[j - 1]["end"] - q["start"] or 0.008
            if j + 1 < len(seq) and seq[j + 1]["category"] != "rest":
                right = q["end"] - seq[j + 1]["start"] or 0.008
        for y, length in [(x, left), (x[::-1], right)]:
            n = min(len(y), round(length * RATE))
            y[:n] *= np.sin(np.linspace(0, np.pi / 2, n))[:, None]
        out[start:end] += x
    return out


def balance(voice, music, effects):
    # Anticipate speech. Release gently across a phrase rather than pumping at each word.
    v = levels(voice, HOP)
    hold = gaussian_filter1d(maximum_filter1d(np.clip((db(v) + 44) / 17, 0, 1), size=9), 4)
    envelope(music, gain(-3.0 * hold))
    envelope(effects, gain(-1.6 * hold))
    bed = music + effects
    lead = db(np.sqrt(gaussian_filter1d(v * v, 5))) - db(
        np.sqrt(gaussian_filter1d(levels(bed, HOP) ** 2, 4))
    )
    attenuation = gaussian_filter1d(
        minimum_filter1d(np.clip(lead - 13.5, -12, 0) * hold, size=5), 3
    )
    for x in (music, effects):
        envelope(x, gain(attenuation))
    # A word tail followed by a pause can slip through the short speech detector.
    # Protect only those seconds, with a short ramp on both sides.
    speech = db(levels(voice, RATE))
    backing = db(levels(music + effects, RATE))
    margin = speech - backing
    correction = np.where(
        (speech >= -32) & (margin < 10.5), np.clip(margin - 10.8, -10.0, 0.0), 0.0
    )
    if np.any(correction):
        curve = np.repeat(correction, RATE // HOP)[: len(v)]
        ramp = gaussian_filter1d(minimum_filter1d(curve, size=15), 2)
        for x in (music, effects):
            envelope(x, gain(ramp))
    return voice[:, None] + music + effects


def audit(voice, music, effects):
    v = db(levels(voice, RATE))
    m = db(levels(music, RATE))
    bed = db(levels(music + effects, RATE))
    audible = m >= -45
    active = (v >= -32) & (bed > -50)
    lead = v - bed
    quiet = 0
    gap = 0
    for a in audible:
        quiet = 0 if a else quiet + 1
        gap = max(quiet, gap)
    # Only count a partial final second proportionally.
    weights = np.minimum(RATE, len(voice) - RATE * np.arange(len(v)))
    coverage = float(weights[audible].sum() / len(voice))
    median = float(np.median(lead[active])) if np.any(active) else None
    problems = []
    if coverage < MIN_SCORE:
        problems.append("Score too quiet or absent for more than 5% of runtime")
    if gap > MAX_REST:
        problems.append("Music drops out for longer than five seconds")
    if median is None or not 13 <= median <= 19:
        problems.append("Median speech lead outside 13 to 19 dB")
    if np.any(active & (lead < 10)):
        problems.append("Speech lead below 10 dB in an active second")
    return {
        "audible_music_fraction": round(coverage, 5),
        "longest_quiet_run_s": gap,
        "median_lead_db": None if median is None else round(median, 2),
        "masked_seconds": np.flatnonzero(active & (lead < 10)).tolist(),
        "quiet_seconds": np.flatnonzero(~audible).tolist(),
        "problems": problems,
    }, zip(range(len(v)), v, m, bed, lead)


def wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setparams((x.shape[1] if x.ndim == 2 else 1, 2, RATE, 0, "NONE", "NONE"))
        for a in range(0, len(x), RATE * 30):
            w.writeframes(
                np.rint(np.clip(x[a : a + 30 * RATE], -1, 1) * 32767).astype("<i2").tobytes()
            )


def audition(root, cue, filename, offset, *, sfx=False):
    """Compare one proposed source against the same spoken line before committing it."""
    from .plan import ID, check_asset, digest, score
    from .spotting import CUTS, checksum, viewing

    kind = "sfx" if sfx else "music"
    locked(root, "music" if sfx else "techniques")
    cut = viewing(root, kind, complete=False)
    f = film(root)
    cues = read(root, kind)
    original = next((q for q in cues if q["id"] == cue and q["category"] != "rest"), None)
    require(ID.fullmatch(cue) and original is not None, "Unknown cue or intentional rest")
    proposal = dict(original, file=filename, offset=offset)
    check_asset(root, proposal, False)
    a, b = frames(original["start"], original["end"])
    require(0 <= a < b <= round(f["target_seconds"] * RATE), "Invalid cue range")
    if sfx:
        # Two seconds on each side reveal score attacks, missed contacts and cut tails.
        start = max(0, a - 2 * RATE)
        end = min(round(f["target_seconds"] * RATE), b + 2 * RATE)
        backing = decode(root / "out/score-preview.wav", start / RATE, (end - start) / RATE)
        require(len(backing) == end - start, "Short scored preview")
        q = dict(proposal, start=(a - start) / RATE, end=(b - start) / RATE)
        fx = arrange(root, [q], len(backing), fx=True)
        master = backing + fx
        report = {
            "effect": measure(fx[a - start : b - start]),
            "contact_s": q["start"],
            "preview": "Scored reference plus proposed effect before final ducking",
        }
    else:
        score(root, f, [proposal if r is original else r for r in cues])
        start, end = a, b
        v = capture(root, f, a, b)
        q = dict(proposal, start=0, end=(b - a) / RATE)
        m = arrange(root, [q], len(v))
        fx = np.zeros_like(m)
        master = balance(v, m, fx)
        report, _ = audit(v, m, fx)
    scale = min(1.0, 0.88 / max(abs(master).max(), 0.001))
    out = root / "out" / "auditions"
    out.mkdir(exist_ok=True, parents=True)
    key = cue + "-" + digest([kind, cut, proposal, checksum(local(root, filename))])[:12]
    wav(out / (key + ".wav"), master * scale)
    wav(out / (key + "-mono.wav"), master.mean(axis=1) * scale)
    save(out / (key + ".json"), {
        "cut": cut, "kind": kind, "cue": cue, "file": filename, "offset": offset,
        "start": original["start"], "end": original["end"],
        "trim_db": original.get("trim_db", 0), "source_hash": checksum(local(root, filename)),
        **report,
    })
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-ss",
            str(start / RATE),
            "-i",
            str(root / "out" / CUTS[kind]),
            "-i",
            str(out / (key + ".wav")),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_chapters",
            "-1",
            "-t",
            str((end - start) / RATE),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            str(out / (key + ".mp4")),
        ],
        check=True,
    )
    print(out / (key + ".mp4"), report)
    return report


def mix(root, preview=False):
    locked(root, "music" if preview else "sfx")
    out = root / "out"
    out.mkdir(exist_ok=True)
    f = film(root)
    v = capture(root, f)
    music = arrange(root, read(root, "music"), len(v))
    effects = np.zeros_like(music) if preview else arrange(root, read(root, "sfx"), len(v), True)
    master = balance(v, music, effects)
    report, data = audit(v, music, effects)
    name = "score-preview" if preview else "mix"
    sheet(
        out / (name + "-seconds.csv"),
        ["Second", "Voice RMS dBFS", "Music RMS dBFS", "Bed RMS dBFS", "Voice lead dB"],
        data,
    )
    save(out / (name + ".json"), report)
    # Preserve the balance into a separate, true-peak-aware delivery pass.
    scale = min(1.0, 0.88 / max(abs(master).max(), abs(v).max(), 0.001))
    wav(out / (name + ".wav"), master * scale)
    if not preview:
        wav(out / "narration.wav", v * scale)
        wav(out / "music-bed.wav", music * scale)
        wav(out / "effects.wav", effects * scale)
    print(name, {k: v for k, v in report.items() if not k.endswith("seconds")})
    require(not report["problems"], f"Review {name}.json and {name}-seconds.csv before delivery")
    with (out / (name + ".wav")).open("rb") as fp:
        save(
            out / (name + "-lock.json"),
            {
                "signature": signature(root, "music" if preview else "sfx"),
                "audio": hashlib.file_digest(fp, "sha256").hexdigest(),
            },
        )
    return report
