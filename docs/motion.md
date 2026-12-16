# Making the visual sequence

Run `python -m studio clearance "$P"` before production. Use the [independently approved plan](direction.md), [visual guide](visuals.md), timed narration and research. Finish the motion and footage before music selection. The examples below describe a possible production under `$P`. Run render commands on a real production that has its own assets. Setup and plan checks generate no pictures.

## Who owns each file

| Owner | Inputs | Files in the production |
| --- | --- | --- |
| style_2d | Audience, period, evidence, technique plan | `style.json`, `style-notes.md` |
| component_designer | Approved look, palette, component and pivot requests | `shots/ID.art.json`, generated PNGs and `out/ID.layers.json` |
| frame_2d | Style and the specific shot purpose | `shots/ID.frame.json` |
| motion_2d | Approved layout and registered layers | `shots/ID.motion.json`, rendered clip and shot record |
| motion_3d | Reconstruction brief and set dimensions | `shots/ID.scene.json`, optional GLB, integrated render and shot record |
| lighting_3d | Blocked geometry, scale and reveal | `shots/ID.lights.json` |
| camera_3d | Timed blocking, viewing direction and focus target | `shots/ID.camera.json` |
| cinematography_reviewer | Encoded master, adjacent cuts and intended reveal | The current review's `cinematography.json` |

The component designer prompts GPT Image for missing prop, icon and illustration layers. Agree on view, light direction, palette, transparent margins and intended size before generation. Keep the subject and movement specific to the story. Do not hand-code icons or illustrations in SVG or drawing primitives. Code can place labels, plot real data, animate masks or transform artwork. Use original or licensed geometry for spatial reconstructions.

## One bag, several moving parts

Suppose the narrator describes a satchel opening. The frame designer needs the body to stay still while the clasp turns and the flap lifts. Generate the complete object first. Inspect that reference for proportions, era and viewpoint. Then ask GPT Image to edit that same reference separately for each piece. Each result should contain one part at its original coordinates on a transparent full-size canvas.

The component designer places a request array in `shots/V02.art.json`. Omit `parts` for an object that moves as a whole. You can add the parts later without changing the original subject or its purpose.

```json
[
  {
    "id": "bag",
    "subject": "1940s tan leather satchel, straight-on, closed front flap, handle and brass clasp",
    "purpose": "Show which pieces move as the satchel opens",
    "parts": [
      {"id": "handle", "instruction": "Keep the arched handle and its two anchors only.", "pivot": [0.50, 0.26]},
      {"id": "body", "instruction": "Keep the open body and interior. Restore the leather behind the flap. Remove flap, handle and clasp."},
      {"id": "flap", "instruction": "Keep only the front flap with its upper seam. Restore leather behind the clasp.", "pivot": [0.50, 0.30]},
      {"id": "clasp", "instruction": "Keep only the brass latch that turns to release the flap.", "pivot": [0.50, 0.55]}
    ]
  }
]
```

An optional `view` string specifies perspective and framing for a generated subject. The approved `look.lighting` supplies light direction. The optional pivot is a pair of fractions of the original canvas measured from its top left. Adjust it to the actual hinge. One pivot applies to each layer. Order layers from back to front in the frame file. Check the closed reconstruction against the original. Look for missing surfaces, seams, edge halos and changes of scale. Test the fully opened position too. A generated edit can shift a piece even when the dimensions match. Request a corrected edit if it drifts.

### Use the GPT Image tool in Codex

```sh
python -m studio artwork "$P" --shot V02
python -m studio artwork "$P" --shot V02 --import-png KEY FILE.png --model "GPT Image"
```

The first command writes pending jobs to `out/V02.art-requests.json` without a provider call. For a generation use the supplied prompt and transparent background. For an edit pass the listed `reference` PNG to GPT Image along with the part prompt. Import each output using the current key and actual GPT Image model name. Importing the complete bag makes the part jobs available. Every part uses the same parent. The component designer can replace an output by importing it again under its key.

### Optional API route

```sh
python -m studio artwork "$P" --shot V02 --generate
```

With authorized API access and `OPENAI_API_KEY`, this generates the missing master and then submits a reference edit per missing part. The default is `gpt-image-1.5`. To inspect the master before spending on edits, start with an unsplit request, review it and then add `parts`. The API requests 1024 × 1024 transparent PNGs. Use that size for imported parents destined for API edits. The importer checks RGBA, margin, dimensions and matching canvases. It cannot verify visual registration.

The project keeps the original, layer files and provenance under `art/`. Changing the parent bytes invalidates its parts. The local `out/V02.layers.json` lists bindings when ready. In this example `bag` is reference-only and `bag.handle`, `bag.body`, `bag.flap` and `bag.clasp` are animatable. Each output stays inside the production.

## 2D design, composition and motion

**Style.** The style specialist selects licensed fonts and checks contrast and readability for TV. Set palette names, sizes and weights once. Document grid, safe areas, source labels and timing in the style notes. A minimal `style.json` looks like this.

```json
{
  "colors": {"paper": "#F4EFDF", "ink": "#162C3B", "accent": "#974421"},
  "type": {
    "label": {"font": "sources/heading.ttf", "size": 60, "color": "ink"}
  }
}
```

**Composition.** The frame designer plans how the viewer discovers the detail in the shot. Position each registered part with the same canvas origin and width. Coordinates are 1920 × 1080 pixels. Use one approved role per text layer. An optional licensed `plate` can replace the flat background. An example `shots/V02.frame.json` follows.

```json
{
  "background": "paper",
  "layers": [
    {"id": "handle", "art": "bag.handle", "xy": [940, 120], "width": 780},
    {"id": "body", "art": "bag.body", "xy": [940, 120], "width": 780},
    {"id": "flap", "art": "bag.flap", "xy": [940, 120], "width": 780},
    {"id": "clasp", "art": "bag.clasp", "xy": [940, 120], "width": 780},
    {"id": "label", "type": "label", "text": "The clasp", "xy": [220, 430]}
  ]
}
```

**Animation.** The animator uses the technique and actual spoken cue to choose frame times. This detail shot isolates the release of the clasp. Leave the bag fixed while it turns. Use a separate shot with a real depth axis when the flap must swing toward the camera. In `shots/V02.motion.json`, start each animated track at frame zero.

```json
{
  "tracks": {
    "clasp": [{"frame": 0}, {"frame": 32}, {"frame": 48, "angle": 85}],
    "label": [{"frame": 0, "opacity": 0, "dy": 12}, {"frame": 18, "opacity": 1}]
  }
}
```

Run `python -m studio.motion2d "$P" V02` after completing the artwork. The renderer interpolates translation in pixels, rotation in degrees about the layer pivot, scale and opacity. Unspecified values on each key reset to defaults. The last key holds. Check the moving shot at full speed, then inspect individual frames with the caption area visible. The [map utility](visuals.md) also supports progressive routes on an authored plate.

For measured horizontal marks and separators use a layer with `"rule": [width, height]`, `"color": "accent"` and an `xy` origin. The optional `wipe` track value reveals a fraction from the left, 0 to 1, without scaling the layer. The compositor checks transformed type against TV-safe bounds before encoding. See the [V03 frame](../examples/harbour/shots/V03.frame.json) and [motion](../examples/harbour/shots/V03.motion.json). Supply the three DejaVu fonts listed in [style.json](../examples/harbour/style.json) under the production's `sources/`, or use the chosen licensed type system and recheck the fit.

## Three.js production

Install the locked dependencies using `npm ci`. The text-only [harbour plans](../examples/harbour/shots) include a [scene](../examples/harbour/shots/V01.scene.json), [lights](../examples/harbour/shots/V01.lights.json) and [camera track](../examples/harbour/shots/V01.camera.json). Check those plans without rendering or requiring a GLB.

```sh
npm run render:3d -- examples/harbour V01 --check
```

1. **Stage the scene.** Follow the [spatial skill](../.agents/skills/documentary-three/SKILL.md). For complex sets the scene artist uses a self-contained local GLB with named meshes, animation clips, physical scale in metres and no embedded cameras or lights. The scene file points to the GLB with `file`, lists active clip names under `clips` and maps mesh names to artwork layers in `textures`. For example, `{"LatchMesh": "bag.clasp"}` binds the layer to a single-material mesh with matching UVs. Use genuine 3D geometry, joints and occlusion. Set a visible reconstruction label in the technique plan.

   For an original measured set use `materials` and ordered `objects` instead of `file`. See the [editable desk](../examples/harbour/shots/V01.scene.json). A material has a six-digit hex color and optional roughness and metalness from 0 to 1. Give every object a unique name, shape, position and optional rotation in radians. Use a named group as a pivot and declare it before its children. A box has width, height and depth in metres with optional bevel radius. A cylinder has top radius, height and bottom radius. Set the material on each mesh. Per-object `keys` start on frame zero. Each specifies a local `offset` and `turn` relative to the original pose, defaulting to zero. The final pose holds. A `linear` start key gives constant speed. Use GLB for skinned characters or detailed models.

2. **Light the set.** Give the lighting specialist the world coordinates, set dimensions and blocking. Choose hemisphere, directional, spot or point lights, positions, colors, intensity and exposure. Set targets on directional and spot lights. Use shadows where they clarify contact. Check changing silhouettes, dark detail and glare over the full camera path.
3. **Move the camera.** Start on frame zero. Set world-space `position`, `look` and vertical `fov` in degrees on every key. `focus` is a distance in metres and defaults to the distance to the look target. The BokehPass `aperture` and `maxblur` parameters control simulated blur. Keep the focus on the evidence, avoid excessive blur and inspect foreground edges. Smooth interpolation settles at each key. Set `linear` on a starting key for a constant-speed segment.
4. **Integrate.** Check both specialists' files against the set. Set `CHROMIUM_PATH` to the local Chromium executable when it is outside the system path. Use only trusted production files. The renderer loads the set or requested GLB, local modules and selected textures, advances the scene at 24 fps and pipes frames into FFmpeg.

```sh
npm run render:3d -- "$P" V01 --check
npm run render:3d -- "$P" V01 --proof
npm run render:3d -- "$P" V01
```

The dry check validates the solid set or GLB reference, camera track and lighting without loading external assets. After clearance, `--proof` captures the opening, each camera key, spoken cues and their preceding frames, and the last hold under `out/proofs/ID/`. Inspect those before encoding. Full rendering requires Chromium with WebGL2, FFmpeg, any referenced GLB and current texture layers. The renderer records the inputs and clip digest in `shots/ID.render.json` and reuses a matching clip. Use the emitted clip path with offset zero. Picture assembly rejects a stale 3D render. Keep the receipt with the editable files. Both motion branches deliver silent `shots/ID.mp4` clips and their source records to the finishing editor. Keep all assets project-local.

## Review the result

Watch camera moves at normal speed and inspect individual frames at the closest approach, fastest motion and focus transitions. The [final review protocol](review.md) assigns distinct tasks for lighting and camera on every 3D shot. A light leak goes to lighting_3d. A late focus pull goes to camera_3d. The scene artist rerenders, then the editor rebuilds the picture and downstream sound passes. The independent reviewer verifies the correction in the new encoded master.

### Controlling the 3D finish

Use [the editable example](../examples/harbour/shots/V01.lights.json) for scale. Lighting options are additive and preserve earlier rigs when omitted.

| Setting | Meaning and check |
| --- | --- |
| `environment` | Nonnegative intensity of a prefiltered studio environment. Try 0.08–0.15 for metal or dark wood, then compare the dark side to the unlit proof. |
| `haze` | Exponential fog density in inverse metres using the background color. Use zero for clear air. Scale to the actual set distance. |
| `near`, `far`, `radius` | Shadow camera planes in metres and PCF radius from 0 to 16. Keep the caster and receiver in range. A nonzero light distance defines far. Check contact before widening softness. |
| Light `keys` | Supply local frame and intensity starting at zero. Optional world-space `position` and directional or spot `target` vectors ease with intensity. Omitted vectors use the static rig value at that key. A moving window edge needs a change in geometry or beam direction. Inspect the cast edge against a fixed point on the desk at entry, cue and hold. |
| Material `grain` | From 0 to 1 for repeatable, mipmapped surface variation on solids. A registered color texture replaces this map. Check a moving crop for aliasing. |
| Camera `up` | Supply one world vector beside `keys`. A move from an oblique view to directly overhead can use `[0,0,-1]` so north stays at the top. Keep it away from the viewing axis. With focus omitted at both ends of a segment the lens follows the interpolated look point. Specify distances to direct a focus pull. |
| Scene `plane` | Give a named object `"shape":"plane","size":[0.19,0.09,0]` for a 19 × 9 cm label. It faces local +Z. Rotate by `[-1.570796,0,0]` above horizontal stock, in the same parent group. Keep a small gap above the face to prevent flicker. Map the name in `textures` to the approved GPT Image layer. Use a white material to retain ink colors. Check the four corners for flips and the smallest strokes for shimmer. |
| Scene `print` | Physical editable type on a named parent. Supply `text`, `color`, `width`, `height`, `position`, Euler `rotation` and optional `serif`. Place the plane just above the surface to avoid depth conflict. Use only for illustrative type. Keep factual documents intact and disclosures in screen space. |

Render the reveal and the nearest approach before the full sequence. Check shadow edges during motion and confirm that the viewer can distinguish at least two materials even with color removed.

## Independent completed-shot review

Before picture assembly, after `shots.json` is ready, run `python -m studio visual-review "$P"` and give the resulting packet to an independent `visual_reference_reviewer` on Astra 6.3. Include each exact named rendered clip and selected moving Pinterest video asset with its source time range, detailed analysis of each visual choice, approved treatment, narration cues, all selected techniques and the precise per-scene worker plan. The reviewer must actually play the render and each reference, and record observations and a decision for every technique, including movement, timing, composition, lighting, typography and overlays where relevant. References guide execution and never become film media. Missing or unplayable assets leave the affected decision pending; do not invent observations or approvals.

The review form records `watched` and `heard` for each scene, and requires a distinct `continuity` observation for every available incoming and outgoing cut. The packet identifies the narration take and section-relative interval, selected source clips, shot offset and adjacent clips. Use repeated `--shot ID` to add ready shots to a partial batch when the complete ordered `shots.json` exists. Partial batches cannot clear the whole picture. When a neighboring render changes, the related cut must be reviewed again; observations for unaffected comparisons remain available.

The reviewer identifies each defect with shot ID, time, observed mismatch, exact change and observable retest. Submit with `python -m studio visual-review "$P" --submit` and route returns to the responsible efficient worker. Keep the original references and review history, the worker's response keyed to each request in `shots.json` responses as `{"change": "...", "test": "..."}`, and the new render. Generate and submit a fresh review; the independent reviewer compares the response and actual new render against the same moving references and rechecks every technique. Repeat until passed. Do not assemble the film or proceed to sound screenings while required shots remain pending or returned. Final encoded-film reviews remain required.

For independent visual playback, run `python -m studio compare PROJECT --shot V02 --choice 1` after preparing the current visual review. Each study supplies `anchor_s`, a reference time inside its `[from_s, to_s)` interval, and `anchor_frame`, the corresponding zero-based frame within the 24 fps rendered shot. The local MP4 appears under the current `visual-review` packet's `comparisons/` directory. It aligns those events at original speed, preserves the full shot and its narration, and shows up to one second of reference context on either side. Dark areas mean one side has no material. This aid does not record playback, observations, or approvals.

After the independent visual reviewer submits a returned review, run `python -m studio dispatch PROJECT --corrections` to create repair briefs only for the workers named in the returned requests. Add `--shot V02` to select a returned shot. Each versioned brief carries the review binding, exact requests and retests, scene and voice context, reference studies and rejected render. A changed review or media requires a fresh review packet before dispatch. A repair dispatch does not approve a shot; the independent reviewer must check the replacement.
