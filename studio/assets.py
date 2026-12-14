"""Demand-driven image jobs and one spoken section per Google request."""

import base64
import hashlib
import io
import json
import os
import urllib.error
import urllib.request
import wave
from pathlib import Path

from .plan import digest, film, locked, read, require, save

VOICE_MODEL = "gemini-3.8-flash-tts"
NARRATOR = "Charon"
DIRECTION = (
    "Mature male British documentary narrator. Speak to one listener in a warm, "
    "natural lower register. Use clear consonants, measured pacing and a breath "
    "between ideas. Let the words carry the drama. "
)


def post(url, headers, body):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers}
    )
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise ValueError(
            f"Provider returned HTTP {error.code}. Check access, quota and model availability."
        ) from None


def secret(key):
    require(os.environ.get(key), f"Set {key} in the environment for this opt-in operation.")
    return os.environ[key]


def voice_request(section):
    item = {
        "type": "text",
        "text": section["text"],
        "annotations": [{"type": "speech_metadata", "style": DIRECTION + section["direction"]}],
    }
    return {
        "model": VOICE_MODEL,
        "store": False,
        "input": [{"type": "user_input", "content": [item]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": NARRATOR}]},
    }


def voice_file(root, section):
    return root / "voice" / (section["id"] + "-" + digest(voice_request(section))[:16] + ".wav")


def narrate(root, only=None):
    sections = film(root)["sections"]
    require(only is None or any(s["id"] == only for s in sections), "Unknown section")
    for section in sections:
        if only and section["id"] != only:
            continue
        out = voice_file(root, section)
        if out.is_file():
            continue
        require(len(sections) > 1, "Divide the script into at least two spoken sections before TTS")
        reply = post(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            {"x-goog-api-key": secret("GEMINI_API_KEY")},
            voice_request(section),
        )
        parts = [
            p
            for s in reply["steps"]
            if s["type"] == "model_output"
            for p in s.get("content", [])
            if p["type"] == "audio"
        ]
        require(
            len(parts) == 1,
            "Expected exactly one audio part. Review the response format before continuing.",
        )
        pcm = base64.b64decode(parts[0]["data"], validate=True)
        require(
            len(pcm) > 4800 and len(pcm) % 2 == 0 and not pcm.startswith(b"RIFF"),
            "Expected raw 24 kHz signed 16-bit PCM",
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        temp = out.with_suffix(".partial")
        with wave.open(str(temp), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "NONE"))
            w.writeframes(pcm)
        temp.replace(out)
        print(out.name, round(len(pcm) / 48000, 2), "s")


def jobs(root):
    """An empty icon list does no image work. Prompts are built from current scenes only."""
    f = film(root)
    sections = {s["id"]: s for s in f["sections"]}
    tasks = {}
    for v in read(root, "techniques"):
        for icon in v["icons"]:
            s = sections[v["section"]]
            prompt = (
                f"One isolated illustration of {icon['subject']}. "
                f"Editorial purpose: {icon['purpose']}. Scene context: {s['text']} "
                f"Art direction: {f['illustration_style']} Use a simple readable silhouette, "
                "transparent background, no ground plane, no labels, no logo, no frame. "
                "One icon only, centered with 12 percent clear padding. Original editorial art."
            )
            key = digest(prompt)[:24]
            job = tasks.setdefault(
                key, {"key": key, "prompt": prompt, "scenes": [], "file": f"icons/{key}.png"}
            )
            if v["id"] not in job["scenes"]:
                job["scenes"].append(v["id"])
    return list(tasks.values())


def verify_png(raw):
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as image:
        require(
            image.format == "PNG" and min(image.size) >= 512 and image.mode == "RGBA",
            "Expected a transparent RGBA PNG at least 512 px on each side",
        )
        alpha = image.getchannel("A")
        require(
            alpha.getextrema()[0] < 10 and alpha.getextrema()[1] > 160,
            "Missing visible subject or transparent area",
        )
        x, y, r, b = alpha.point(lambda n: 255 if n >= 128 else 0).getbbox()
        require(
            x > 0 and y > 0 and r < image.width and b < image.height,
            "Subject touches the frame. Request more margin.",
        )


def cached(root, job):
    p = root / job["file"]
    if not p.is_file() or not p.with_suffix(".json").is_file():
        return False
    record = json.loads(p.with_suffix(".json").read_text())
    return (
        record.get("prompt") == job["prompt"]
        and bool(record.get("model"))
        and record.get("sha256") == hashlib.sha256(p.read_bytes()).hexdigest()
    )


def store_icon(root, job, raw, model):
    require(str(model).strip() and model, "Identify the image model used")
    verify_png(raw)
    path = root / job["file"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    save(path.with_suffix(".json"), dict(job, model=model, sha256=hashlib.sha256(raw).hexdigest()))


def icons(root, generate=False, imported=None, model=None):
    locked(root, "techniques")
    tasks = jobs(root)
    if imported:
        key, path = imported
        job = next((q for q in tasks if q["key"] == key), None)
        require(job, "No current scene requests that icon")
        store_icon(root, job, Path(path).read_bytes(), model)
    for job in tasks:
        if generate and not cached(root, job):
            image_model = model or "gpt-image-1"
            reply = post(
                "https://api.openai.com/v1/images/generations",
                {"Authorization": "Bearer " + secret("OPENAI_API_KEY")},
                {
                    "model": image_model,
                    "prompt": job["prompt"],
                    "size": "1024x1024",
                    "background": "transparent",
                    "output_format": "png",
                    "n": 1,
                },
            )
            store_icon(
                root,
                job,
                base64.b64decode(reply["data"][0]["b64_json"], validate=True),
                image_model,
            )
    pending = [j for j in tasks if not cached(root, j)]
    save(root / "out/icon-requests.json", pending)
    print(f"{len(tasks)} requested, {len(pending)} pending")
    return pending
