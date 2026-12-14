"""Blender camera helper for a production's authored 3D scene. No render on setup."""

import argparse
import sys
from pathlib import Path

import bpy


def add_rig(scene, frames, lens):
    if frames < 2 or not 18 <= lens <= 120:
        raise ValueError("Use at least two frames and an 18 to 120 mm lens")
    start, end, focus = (scene.objects[name] for name in ("DollyStart", "DollyEnd", "Focus"))
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = frames
    data = bpy.data.cameras.new("Dolly lens")
    camera = bpy.data.objects.new("Documentary camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.lens = lens
    data.dof.use_dof = True
    data.dof.focus_object = focus
    data.dof.aperture_fstop = 5.6
    track = camera.constraints.new(type="TRACK_TO")
    track.target = focus
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.frame_set(1)
    for frame, marker in ((1, start), (frames, end)):
        camera.location = marker.matrix_world.translation
        camera.keyframe_insert(data_path="location", frame=frame)
    scene.frame_set(1)
    return camera


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--frames", required=True, type=int)
    cli.add_argument("--lens", type=float, default=45)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.output.resolve()
    if out.exists() or out.suffix != ".blend":
        raise ValueError("Choose a new .blend path")
    add_rig(bpy.context.scene, args.frames, args.lens)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
