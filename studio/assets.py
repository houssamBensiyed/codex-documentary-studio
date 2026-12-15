"""Demand-driven image jobs and one spoken section per Google request."""

import base64
import hashlib
import io
import json
import os
import struct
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
        url,
        data=body if isinstance(body, bytes) else json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers},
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


def voice_pcm(part):
    """Return mono samples from a Gemini WAV container or a legacy raw PCM take."""
    data = base64.b64decode(part["data"], validate=True)
    mime = part.get("mime_type", "").partition(";")[0].strip().lower()
    if data.startswith(b"RIFF") or mime in {"audio/wav", "audio/x-wav", "audio/wave"}:
        try:
            with wave.open(io.BytesIO(data), "rb") as source:
                require(
                    (source.getnchannels(), source.getsampwidth(), source.getframerate())
                    == (1, 2, 24000),
                    "Expected mono 24 kHz signed 16-bit WAV narration",
                )
                count = source.getnframes()
                data = source.readframes(count)
                require(len(data) == count * 2, "Incomplete Gemini WAV narration")
        except (EOFError, wave.Error, struct.error, RuntimeError) as error:
            raise ValueError("Invalid Gemini WAV narration") from error
    else:
        require(mime in {"", "audio/pcm", "audio/l16"}, "Unsupported narration audio type")
    require(len(data) > 4800 and len(data) % 2 == 0, "Invalid or too short PCM narration")
    return data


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
        pcm = voice_pcm(parts[0])
        out.parent.mkdir(parents=True, exist_ok=True)
        temp = out.with_suffix(".partial")
        with wave.open(str(temp), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "NONE"))
            w.writeframes(pcm)
        temp.replace(out)
        print(out.name, round(len(pcm) / 48000, 2), "s")


def jobs(root, shot=None):
    """Resolve base art first, then edits tied to the exact approved parent bytes."""
    from .plan import ID, fields, number

    f = film(root)
    style = read(root, "style") if (root / "style.json").exists() else {}
    sections = {s["id"]: s for s in f["sections"]}
    scenes = read(root, "techniques")
    require(shot is None or any(v["id"] == shot for v in scenes), "Unknown shot")
    tasks = {}
    for scene in scenes:
        sid = scene["id"]
        if shot and shot != sid:
            continue
        entries = []
        for icon in scene.get("icons", []):
            # New layer requests live with component_designer.
            if icon not in entries:
                entries.append(icon)
        sidecar = "shots/" + sid + ".art"
        legacy = len(entries)
        if (root / (sidecar + ".json")).exists():
            specs = read(root, sidecar)
            require(isinstance(specs, list), "Art requests must be an array")
            entries += specs
        require(
            not entries or scene["mode"] in ("2d", "3d"), "Illustrations belong in animated shots"
        )
        names = set()
        for index, obj in enumerate(entries):
            fields(obj, "subject", "purpose")
            name = obj.get("id", f"icon{index + 1}" if index < legacy else "")
            require(
                ID.fullmatch(name) and name not in names,
                f"Invalid or duplicate artwork ID in {sid}",
            )
            names.add(name)
            parts = obj.get("parts", [])
            require(isinstance(parts, list), "Parts must be an ordered list")
            prompt = (
                f"Original editorial illustration of {obj['subject']}. Purpose: {obj['purpose']}. "
                f"Scene: {sections[scene['section']]['text']} Movement: {scene['movement']}. "
                f"Art direction: {f['illustration_style']}. Palette: {style.get('colors', {})}. "
                f"Lighting: {scene.get('look', {}).get('lighting', 'Follow the film style')}. "
                f"View and scale: {obj.get('view', 'Use the approved scene perspective')}. "
                "Single complete subject on a transparent square canvas. Keep all edges visible "
                "with clear margins. No labels, branding, ground plane, frame or shadows outside the subject."
            )
            key = digest(prompt)[:24]
            parent = tasks.setdefault(
                key,
                {
                    "key": key,
                    "operation": "generate",
                    "prompt": prompt,
                    "file": f"art/{key}.png",
                    "scenes": [],
                    "bindings": [],
                },
            )
            bind(parent, sid, name, [0.5, 0.5], bool(parts))
            parent_hash = (
                hashlib.sha256((root / parent["file"]).read_bytes()).hexdigest()
                if parts and cached(root, parent)
                else None
            )
            seen = set()
            for part in parts:
                fields(part, "id", "instruction")
                pid = part["id"]
                require(ID.fullmatch(pid) and pid not in seen, "Invalid or duplicate part ID")
                seen.add(pid)
                pivot = part.get("pivot", [0.5, 0.5])
                require(
                    isinstance(pivot, list)
                    and len(pivot) == 2
                    and all(number(n) and 0 <= n <= 1 for n in pivot),
                    "Use a normalized canvas pivot",
                )
                if parent_hash is None:
                    continue
                edit = (
                    f"Edit this exact reference. Return ONLY the {pid} layer. {part['instruction']} "
                    "Preserve the original canvas size, scale, coordinates, orientation, lighting, "
                    "materials and contour. Remove all other pieces to transparency. Restore hidden "
                    "surfaces of this piece where moving a joint would expose them. Do not center, "
                    "resize or crop the part. No text, extra props or contact sheet."
                )
                child_key = digest([key, parent_hash, edit])[:24]
                job = tasks.setdefault(
                    child_key,
                    {
                        "key": child_key,
                        "operation": "edit",
                        "reference": parent["file"],
                        "reference_sha256": parent_hash,
                        "file": f"art/{child_key}.png",
                        "prompt": edit,
                        "scenes": [],
                        "bindings": [],
                    },
                )
                bind(job, sid, name + "." + pid, pivot, False)
    return list(tasks.values())


def bind(job, scene, name, pivot, reference):
    if scene not in job["scenes"]:
        job["scenes"].append(scene)
    job["bindings"].append(
        {"scene": scene, "name": name, "pivot": pivot, "reference_only": reference}
    )


def verify_png(raw, reference=None):
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as image:
        require(
            image.format == "PNG" and min(image.size) >= 512 and image.mode == "RGBA",
            "Expected a transparent RGBA PNG at least 512 px on each side",
        )
        if reference:
            with Image.open(reference) as parent:
                require(parent.size == image.size, "Keep the original parent canvas dimensions")
        alpha = image.getchannel("A")
        require(
            alpha.getextrema()[0] < 10 and alpha.getextrema()[1] > 160,
            "Missing visible subject or transparent area",
        )
        x, y, r, b = alpha.point(lambda n: 255 if n >= 128 else 0).getbbox()
        require(x > 0 and y > 0 and r < image.width and b < image.height, "Subject touches frame")


def cached(root, job):
    p = root / job["file"]
    if not p.is_file() or not p.with_suffix(".json").is_file():
        return False
    record = json.loads(p.with_suffix(".json").read_text())
    return (
        record.get("prompt") == job["prompt"]
        and bool(record.get("model"))
        and record.get("reference_sha256") == job.get("reference_sha256")
        and record.get("sha256") == hashlib.sha256(p.read_bytes()).hexdigest()
    )


def store_art(root, job, raw, model):
    require(model and str(model).strip(), "Name the image model")
    reference = root / job["reference"] if "reference" in job else None
    if reference:
        require(
            hashlib.sha256(reference.read_bytes()).hexdigest() == job["reference_sha256"],
            "Parent artwork changed",
        )
    verify_png(raw, reference)
    path = root / job["file"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    save(path.with_suffix(".json"), dict(job, model=model, sha256=hashlib.sha256(raw).hexdigest()))


def edit_image(headers, params, raw):
    """Send one PNG reference and one part instruction to the image edits endpoint."""
    import uuid

    boundary = "studio" + uuid.uuid4().hex
    data = bytearray()
    for key, value in params.items():
        data.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
        )
    data.extend(
        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="reference.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
    )
    data.extend(raw)
    data.extend(f"\r\n--{boundary}--\r\n".encode())
    return post(
        "https://api.openai.com/v1/images/edits",
        {**headers, "Content-Type": "multipart/form-data; boundary=" + boundary},
        bytes(data),
    )


def generate_art(root, job, model):
    headers = {"Authorization": "Bearer " + secret("OPENAI_API_KEY")}
    params = {
        "model": model,
        "prompt": job["prompt"],
        "size": "1024x1024",
        "background": "transparent",
        "output_format": "png",
        "n": 1,
    }
    if job["operation"] == "edit":
        raw = (root / job["reference"]).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == job["reference_sha256"], "Parent source changed")
        reply = edit_image(headers, params, raw)
    else:
        reply = post("https://api.openai.com/v1/images/generations", headers, params)
    store_art(root, job, base64.b64decode(reply["data"][0]["b64_json"], validate=True), model)


def layer_index(root, scene):
    result = {}
    for j in jobs(root, scene):
        require(cached(root, j), f"Complete artwork for {scene} first")
        for binding in j["bindings"]:
            result[binding["name"]] = {**binding, "file": j["file"]}
    return result


def artwork(root, generate=False, imported=None, model=None, shot=None):
    locked(root, "techniques")
    if generate or imported:
        label = str(model or ("" if imported else "gpt-image-1.5")).lower().replace(" ", "-")
        require(label == "gpt-image" or label.startswith("gpt-image-"),
                "Use GPT Image for illustrated components and name the model")
    if imported:
        key, path = imported
        job = next((q for q in jobs(root, shot) if q["key"] == key), None)
        require(job, "No current scene requests that artwork")
        store_art(root, job, Path(path).read_bytes(), model)
    if generate:
        for operation in ("generate", "edit"):
            for job in jobs(root, shot):
                if job["operation"] == operation and not cached(root, job):
                    generate_art(root, job, model or "gpt-image-1.5")
    tasks = jobs(root, shot)
    pending = [j for j in tasks if not cached(root, j)]
    name = shot + ".art-requests" if shot else "art-requests"
    save(root / "out" / (name + ".json"), pending)
    for scene in read(root, "techniques"):
        sid = scene["id"]
        if scene["mode"] in ("2d", "3d") and (shot is None or sid == shot):
            ready = not any(sid in j["scenes"] for j in pending)
            save(
                root / "out" / (sid + ".layers.json"),
                {"ready": ready, "layers": layer_index(root, sid) if ready else {}},
            )
    print(f"{len(tasks)} current artwork jobs, {len(pending)} pending")
    return pending


icons = artwork  # Compatibility with earlier project scripts.
