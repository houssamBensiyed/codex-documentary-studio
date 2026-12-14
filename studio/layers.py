"""Compose a frame designer's registered artwork and type with separate motion tracks."""

import math
import subprocess

from PIL import Image, ImageColor, ImageDraw, ImageFont

from .assets import layer_index
from .plan import fields, local, number, read, require

SIZE = (1920, 1080)
DEFAULT = {"dx": 0, "dy": 0, "angle": 0, "scale": 1, "opacity": 1}


def pose(keys, frame):
    if not keys:
        return DEFAULT
    a = keys[0]
    for b in keys[1:]:
        if frame <= b["frame"]:
            t = max(0, (frame - a["frame"]) / (b["frame"] - a["frame"]))
            u = t if a.get("linear") else t * t * (3 - 2 * t)
            return {k: (1 - u) * a.get(k, v) + u * b.get(k, v) for k, v in DEFAULT.items()}
        a = b
    return {**DEFAULT, **a}


def verify_tracks(layout, tracks, count):
    ids = [layer["id"] for layer in layout]
    require(len(ids) == len(set(ids)) and set(tracks) <= set(ids), "Unknown or duplicate layer")
    changed = False
    for keys in tracks.values():
        require(keys and keys[0]["frame"] == 0, "Begin each track on frame 0")
        previous = -1
        for key in keys:
            frame = key["frame"]
            require(
                type(frame) is int and previous < frame < count,
                "Unordered or out-of-range keyframe",
            )
            require(all(number(key.get(k, v)) for k, v in DEFAULT.items()), "Invalid pose")
            require(
                0 <= key.get("opacity", 1) <= 1 and key.get("scale", 1) > 0,
                "Invalid scale or opacity",
            )
            if any(key.get(k, v) != keys[0].get(k, v) for k, v in DEFAULT.items()):
                changed = True
            previous = frame
    require(changed, "At least one layer must move or change")


def inverse(origin, pivot, state):
    """Pillow samples source coordinates for each destination pixel."""
    rad = math.radians(state["angle"])
    a = math.cos(rad) / state["scale"]
    b = math.sin(rad) / state["scale"]
    px, py = pivot
    x = origin[0] + px + state["dx"]
    y = origin[1] + py + state["dy"]
    return a, b, px - a * x - b * y, -b, a, py + b * x - a * y


def prepare_layer(root, layer, style, art):
    x, y = layer["xy"]
    if "art" in layer:
        item = art[layer["art"]]
        require(not item["reference_only"], "Use the split parts, not the reference image")
        with Image.open(local(root, item["file"])) as im:
            w = layer["width"]
            image = im.convert("RGBA").resize(
                (w, round(im.height * w / im.width)), Image.Resampling.LANCZOS
            )
        pivot = item["pivot"]
    else:
        fields(layer, "text", "type")
        spec = style["type"][layer["type"]]
        font = ImageFont.truetype(str(local(root, spec["font"])), spec["size"])
        left, top, right, bottom = font.getbbox(layer["text"])
        require(
            190 <= x and 108 <= y and x + right - left <= 1730 and y + bottom - top <= 940,
            "Unsafe text placement",
        )
        image = Image.new("RGBA", (right - left + 8, bottom - top + 8))
        ImageDraw.Draw(image).text(
            (4 - left, 4 - top), layer["text"], font=font, fill=style["colors"][spec["color"]]
        )
        pivot = [0.5, 0.5]
    return image, (x, y), (image.width * pivot[0], image.height * pivot[1])


def render_layers(root, sid, frame, recipe, count):
    style = read(root, "style")
    layout = frame["layers"]
    tracks = recipe["tracks"]
    verify_tracks(layout, tracks, count)
    index = layer_index(root, sid)
    layers = [(r["id"], *prepare_layer(root, r, style, index)) for r in layout]
    if "plate" in frame:
        with Image.open(local(root, frame["plate"])) as image:
            require(image.width * 9 == image.height * 16, "Use a 16:9 background")
            base = image.convert("RGBA").resize(SIZE, Image.Resampling.LANCZOS)
    else:
        base = Image.new("RGBA", SIZE, ImageColor.getrgb(style["colors"][frame["background"]]))
    target = root / "shots" / (sid + ".mp4")
    tmp = target.with_suffix(".partial.mp4")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        "1920x1080",
        "-r",
        "24",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        str(tmp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        try:
            for i in range(count):
                output = base.copy()
                for name, source, origin, pivot in layers:
                    state = pose(tracks.get(name), i)
                    if state["opacity"] == 0:
                        continue
                    plane = source.transform(
                        SIZE,
                        Image.Transform.AFFINE,
                        inverse(origin, pivot, state),
                        resample=Image.Resampling.BICUBIC,
                    )
                    if state["opacity"] < 1:
                        plane.putalpha(
                            plane.getchannel("A").point(
                                lambda n, opacity=state["opacity"]: n * opacity
                            )
                        )
                    output.alpha_composite(plane)
                process.stdin.write(output.tobytes())
        finally:
            process.stdin.close()
        require(process.wait() == 0, "2D animation encoding failed")
    tmp.replace(target)
