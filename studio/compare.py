"""Build local playback aids; never write reviewer decisions."""

import subprocess

from . import visual_review
from .plan import ID, local, number, require


def timing(item, study):
    """Return reference trim and placement on a common shot-relative timeline."""
    start, end = study.get("from_s"), study.get("to_s")
    anchor, frame = study.get("anchor_s"), study.get("anchor_frame")
    require(number(start) and number(end) and 0 <= start < end, "Invalid study range")
    require(number(anchor) and start <= anchor < end, "Study anchor_s must be inside the reference range")
    require(type(frame) is int and 0 <= frame < item["frames"], "Study anchor_frame must be a local shot frame")
    ref_start = max(0, start - 1)
    ref_end = end + 1
    ref_at = frame / 24 - (anchor - ref_start)
    origin = min(0, ref_at)
    return ref_start, ref_end, ref_at - origin, -origin, max(item["frames"] / 24, ref_at + ref_end - ref_start) - origin


def compare(root, shot, choice):
    require(isinstance(shot, str) and ID.fullmatch(shot) and type(choice) is int and choice >= 0,
            "Invalid comparison identifier")
    folder, packet = visual_review.current(root)
    items = packet["inputs"]["items"]
    require(shot in items, "Shot is not in the current visual review")
    require(visual_review.snapshot(root, set(items)) == packet["inputs"], "Visual review bindings are stale; prepare a new packet")
    return create(root, folder, shot, items[shot], choice)


def create(root, folder, shot, item, choice):
    """Use an already validated packet when preparing a whole review batch."""
    studies = [s for s in item["scene"]["look"]["studies"] if s["choice"] == choice]
    require(len(studies) == 1, "Unknown or duplicate study choice")
    study = studies[0]
    source = local(root, item["sources"][study["media"]]["clip"])
    render = local(root, item["shot"]["file"])
    voice = local(root, item["voice"]["file"])
    outdir = folder / "comparisons"
    outdir.mkdir(exist_ok=True)
    output = outdir / f"{shot}-choice-{choice}.mp4"
    render_pair(source, render, voice, item, study, output)
    print("Local comparison:", output)
    return output


def render_pair(source, render, voice, item, study, output):
    """Encode one aligned pair. Do not modify the reviewed originals."""
    a, b, ref_at, shot_at, duration = timing(item, study)
    n = item["frames"] / 24
    offset = item["shot"]["offset"]
    vstart = item["voice"]["from_s"]
    # Reset timestamps before trimming so MPEG-TS stream start times do not shift the study.
    graph = (
        f"color=c=0x181818:s=1920x600:r=24:d={duration:.9f}[base];"
        f"[0:v]setpts=PTS-STARTPTS,trim=start={a:.9f}:end={b:.9f},setpts=PTS-STARTPTS+{ref_at:.9f}/TB,"
        "scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[ref];"
        f"[1:v]setpts=PTS-STARTPTS,trim=start={offset:.9f}:duration={n:.9f},setpts=PTS-STARTPTS+{shot_at:.9f}/TB,"
        "scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[shot];"
        "[base][ref]overlay=x=(960-w)/2:y=60+(540-h)/2:eof_action=pass:repeatlast=0[tmp];"
        "[tmp][shot]overlay=x=960+(960-w)/2:y=60+(540-h)/2:eof_action=pass:repeatlast=0,"
        f"drawtext=text='REFERENCE  starts {a:.2f}s  /  study {study['from_s']:.2f}-{study['to_s']:.2f}s  /  event {study['anchor_s']:.3f}s':x=16:y=18:fontsize=22:fontcolor=white,"
        f"drawtext=text='RENDER  source offset {offset:.2f}s  /  shot starts {shot_at:.2f}s  /  event f{study['anchor_frame']}':x=976:y=18:fontsize=22:fontcolor=white,format=yuv420p[v];"
        f"[2:a]asetpts=PTS-STARTPTS,atrim=start={vstart:.9f}:duration={n:.9f},asetpts=PTS-STARTPTS,adelay={round(shot_at * 1000)}:all=1,apad,atrim=duration={duration:.9f}[a]"
    )
    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-y", "-protocol_whitelist", "file",
        "-i", str(source), "-i", str(render), "-i", str(voice), "-filter_complex", graph,
        "-map", "[v]", "-map", "[a]", "-t", f"{duration:.9f}", "-c:v", "libx264",
        "-preset", "veryfast", "-c:a", "aac", str(output),
    ], check=True, timeout=600)
