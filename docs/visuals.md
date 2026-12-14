# Visual technique and motion direction

The scene director works first from the spoken words, evidence and actual voice timing. Use the [full selection and review process](direction.md) before starting visual work. Complete the visuals before music and effect choices. Decide what the viewer should understand at the end of each shot. Use original design and assets. Vox and fern are references for explanatory craft and spatial storytelling. Keep the film's own identity, palette, typography and composition.

## Choose a treatment for the question

| Viewer needs to understand | Primary mode | Shot idea |
| --- | --- | --- |
| Where did something go? | `2d` | Start wide on a dated map, reveal the route on a verb, label the destination and pause |
| How far apart were two events? | `2d` | Establish a shared time axis and bring in the second event on the comparison |
| Why did a number matter? | `2d` | Compare two bars from a common baseline with units and the period visible |
| What exactly does a record establish? | `evidence` | Show the page and provenance first. Move in to reveal one legible line, then hold |
| What was visible from that position? | `3d` | Reconstruct the documented geometry. Move the camera until the obstruction becomes clear |
| How did people experience the situation? | `footage` | Use a verified place, date and action with a clear link to the narration |
| What remains uncertain? | `evidence` or `2d` | Put competing accounts on a shared axis and explicitly mark the missing evidence |

Use real footage when its contents add evidence or context. When the voice describes a relationship the camera cannot show, assign an explanation. Inspect the timeline for long runs of interchangeable archive, repeating pans, rapid labels or the same animation in different colors. Replace them where a more precise technique can carry the claim.

## Apply the documentary techniques pyramid

Read every category, group and technique in the [master pyramid](../studio/pyramid.json) with `python -m studio pyramid`. These prompts help decide which techniques serve a beat. The four production modes only assign workers.

| Decision | What to decide |
| --- | --- |
| Visual assets | Match the claim to an original record, licensed footage, map, illustration or reconstruction |
| Cinematography | Choose a wide view for orientation, a close view for evidence or a point of view to establish a limitation |
| Visual animation | Decide which physical movement or change of state the viewer needs to see |
| Motion graphics | Bind position, distance, duration and quantity to actual data. Introduce labels progressively |
| Evidence presentation | Keep the archive reference, quotation boundaries, relevant line and uncertainty legible |
| Documentary scene | Establish the setting, reveal one action, then show its consequence |
| Storytelling and narrative | Mark the question, change in knowledge and payoff for every sequence |
| Typography and text | Limit the viewer to one main line of reading at a time. Keep units beside values |
| Editing and composition | Preserve screen direction, visual hierarchy and the next point of attention |
| Transitions | Cut on meaning or an action. Use a shared shape, location or sound to bridge changes |
| Visual styling | Establish a repeatable palette, scale, paper texture, contrast and lighting for the film |
| Audio and sound design | Time visual emphasis to the spoken words. Leave the choice of music and sound to the later screenings |

## Define the shot plan

Use the [scene contract](direction.md) and [complete example](../examples/harbour/techniques.json). Match each chosen technique to a spoken cue, time, action and purpose. Record the evidence limits and compare another plausible treatment. Include a visible `disclosure` for reconstructions or synthetic media, such as “Illustrative reconstruction”. The artist must composite the label into the picture. The exporter records the text for review.

At 1080p, start with 54–72 px for essential labels and 76–108 px for chapter titles. Keep essential type in the central 80% of the frame, preserve subtitle space and use a strong light-dark contrast. Test on a living room TV at normal viewing distance. Allow enough time to read the complete label aloud after it stops moving. Never rely on color alone.

## 2D editorial animation

Use the [layered motion workflow](motion.md) for typography, static composition, artwork and animation. The map utility below is a specialized option for geographic routes.

Use the clarity of a Vox-style explanation. Establish a visual reference, introduce one change and show its meaning. Build separate layers for real sources, route geometry, labels, data and optional illustrations. Preserve the viewer's bearings while introducing detail. Animate the information itself.

For a ten-second destination question, start on the edge of a verified ticket, reveal the printed place, match that edge to a map and trace the route. Hold at the destination as the speaker asks who actually boarded. Leave the passenger field empty until a source resolves it. A gentle zoom across one flattened illustration would miss the key point.

The included map helper animates a path at a distance-based speed with eased starts and stops. It moves a requested transparent icon along the route when one exists. It also reveals individual labels. Supply a licensed 16:9 plate, licensed local TrueType font and verified pixel coordinates at 1920 × 1080. For example, save the following illustrative configuration in `shots/V02.motion.json` for a ten-second 2D shot. Replace its placeholder positions and labels with verified geography.

```json
{
  "plate": "sources/map.png",
  "font": "sources/heading.ttf",
  "points": [[420, 650], [740, 490], [1260, 410]],
  "reveal": [1.4, 6.2],
  "accent": "#FFCA58",
  "labels": [
    {"text": "Departure", "xy": [300, 730], "at": 0.2},
    {"text": "Destination", "xy": [1150, 250], "at": 5.8}
  ]
}
```

Run `python -m studio.motion2d "$P" V02` after the techniques handoff and the artist has prepared the route symbol, if any. The output is `shots/V02.mp4`. Use a custom composition for multiple symbols, comparisons or complex source reveals. Review the movement frame by frame for clipping, overlapping labels and false geography.

## 3D spatial reconstruction

Use original fern-inspired spatial storytelling in Three.js. A measured camera move past a foreground obstruction can reveal why a sightline mattered. Choose documented dimensions or explicitly declare approximations. Use real perspective, grounded motion and contact shadows. Allow the camera to settle before the important line. Keep the reconstruction label visible and avoid speculative identifying details.

The scene artist builds and animates the set. The lighting specialist chooses light direction, exposure, separation and shadows. The camera specialist directs travel, field of view and depth of field. The artist integrates the two plans. See the [Three.js and GPT Image workflow](motion.md) for the handoff and executable tools.

## Footage and evidence

Build the archive inventory before cutting. Record a stable item URL and identifier, collection, depicted date and place, rights terms, source in and out, on-screen label and what the image establishes. Compare thumbnails, source ranges and neighboring cuts to catch repeated material across differently named files. Give a deliberate callback a written reason.

Keep the frame's original aspect ratio and essential details. Label period context, later footage, reenactment and uncertainty where the viewer could infer something false. For a document, reveal the real line and preserve its source. Put translations alongside the original. A manufactured record cannot serve as a historical source.

Return the clip, editable work and a [shot record](../examples/harbour/shots.json) to the finishing editor. Include the review of movement, evidence, rights, captions and adjacent transitions.

## Inspect the final composite

Follow [independent final review](review.md). The 2D, 3D and cinematography reviewers check each assigned shot after encoding, including the last frame of the preceding shot and the first frame of the next shot. Look at full-resolution details, then play through the reveal with speech and captions. Send specific fixes to the responsible animator and verify the revision in the finished movie.
