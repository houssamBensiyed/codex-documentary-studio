# Scene direction and independent review

The script determines what to communicate. The director chooses how to show it. An independent reviewer can return any scene to the director before the visual team starts work.

## Read the complete pyramid

Run `python -m studio pyramid` or read [the master catalog](../studio/pyramid.json). It preserves all 12 categories, 63 groups and 276 technique entries from the Documentary Production Techniques Pyramid. Both the director and reviewer use the same catalog. These questions guide the choice in each category.

| Code | Category | Question for the current line |
| --- | --- | --- |
| 01 | Visual Assets | What can a real source show? What would need to be illustrated? |
| 02 | Cinematography | Where should the viewer look, and when should focus or viewpoint change? |
| 03 | Visual Animation | Which change of state or spatial relationship needs movement? |
| 04 | Motion Graphics | Would a measured comparison, route, timeline or diagram explain the claim? |
| 05 | Evidence Presentation | Which original passage or comparison lets the viewer check the claim? |
| 06 | Documentary Scenes | Does the beat need a place, person, object, interview, investigation or concept? |
| 07 | Storytelling and Narrative | Which question, discovery or resolution moves the story forward? |
| 08 | Typography and Text | Which words or figures must stay readable across the room? |
| 09 | Editing and Composition | What should the viewer see together or in sequence? |
| 10 | Transitions | How does the viewer follow a change of time, location or medium? |
| 11 | Visual Styling | Which treatment distinguishes archive, illustration and interpretation? |
| 12 | Audio and Sound Design | How should the sound support the voice, action and emotion? |

Consider the full range for each beat. Record only relevant choices. A single purposeful shot can be enough. Techniques can have more than one function. For example, `Match cut` belongs to both 09 and 10, `Morphing` to 03 and 10, and `Quotation reveals` to 05 and 08. The catalog preserves the original wording, including `Visual metaphors` in 06 and `Visual metaphor` in 07. If two uses help, record each with its own reason.

## Choose the medium before the effect

Use [documentary-motion](../.agents/skills/documentary-motion/SKILL.md) and [documentary-three](../.agents/skills/documentary-three/SKILL.md) for the relevant branches. The reviewer should independently describe what the words establish before judging the proposed treatment.

| Viewer question | First candidate | Reason to change it |
| --- | --- | --- |
| What does the original record show? | Evidence with an exact passage, source and highlight | Use two aligned views if the viewer must compare records |
| What actually happened on camera? | Verified footage at the correct place and time | Where footage is missing, label any illustrative reconstruction and preserve uncertainty |
| Which route, number or relationship changed? | A 2D route, timeline, comparison or diagram with a stable reference | Use 3D if height, sightline or contact determines the answer |
| How could an obstacle, distance or spatial mechanism explain this? | Three.js geometry with a motivated change of viewpoint | Choose a flat diagram if the same fact reads faster there. Never invent unsupported detail |

Name the simplest useful alternative. Test both against evidence, what changes at the spoken phrase, reading time, continuity and the cost of inventing detail. A transition, styling, editing operation, sound or narrative device may support a visual primary. It cannot substitute for one. Use a different visual treatment for the alternative.

## Direct a scene

The director is also the scene marker. First write the timed draft and `reference_queries`. Then follow the [scene reference skill](../.agents/skills/documentary-references/SKILL.md). The scout screens the returned motion and the director writes the final `look`. A draft can pass `check` without media. The independent review needs an actual selected reference per mark, including on existing projects. A new query, changed section, timing, mode or claim requires rechecking suitability.

The coordinator supplies `scene_director` with `research.md`, `film.json` and the actual section takes. The director owns `techniques.json`. Read the full [three-scene example](../examples/harbour/techniques.json) alongside [its script](../examples/harbour/film.json).

1. Listen to the section in sequence. Write what changes in the viewer's knowledge and feeling. Separate fact, inference and uncertainty.
2. Find the categories that serve that change. Compare individual techniques and consider a plausible alternative. Choose the simplest combination that makes the point clear.
3. Describe what appears on screen, what changes when a phrase is spoken and what remains still long enough to read. Keep neighboring geography, time, scale, viewpoint and evidence consistent.
4. Test the cut. Would the same picture work just as well over unrelated narration? If so, find a more specific action or source. Avoid decorating every sentence or repeating interchangeable footage.

Use a consecutive array of scenes spanning the film. Split at narration section boundaries. Keep an ID stable across revisions whenever possible.

| Field | What to record |
| --- | --- |
| `id`, `section`, `start`, `end` | Unique scene ID, narration section ID and absolute film seconds. Start is inclusive and end is exclusive. |
| `narrative`, `information`, `emotion` | The role of the beat, what the viewer learns and the intended feeling. |
| `mode` | Production assignment. Use `2d`, `3d`, `footage` or `evidence`. |
| `technique`, `why`, `movement` | Primary catalog technique from the choices, why the composition fits and the timed action or deliberate hold. |
| `source_plan`, `disclosure` | Source or research locator, provenance and limits. Specify visible disclosure for reconstruction, AI media and any potentially misleading illustration. |
| `incoming`, `outgoing` | Opening state, connection to adjoining shots and the last readable state. |
| `choices` | One or more applications. Supply a visual treatment even when narrative and sound choices matter. |
| `reference_queries`, `look` | Short public search terms and an executable shot plan. `look.studies` covers each non-audio choice with a compatible moving reference, exact source time range, three timed visible observations, source anchor_s and corresponding local anchor_frame, scene fit, transfer to output frames and controls, and elements to exclude. A visual choice with its own reference_query requires a result from that search. See the reference skill for the schema. |
| `alternative` | A different `technique`, its `category` and a `why` explaining the tradeoff. The category can be the same. |
| `acceptance` | Describe a specific visible test including the cue frame and final hold. This follows the assignment into independent review. |
| `spatial` | Required only for mode `3d`. Supply the six fields below. |
| `parts` | Final plan only. Assign every distinct output, layer, cue and integration step to a named worker as described below. |
| `responses` | On a return, map each full correction ID to the change made. |

A 3D selection and `mode: 3d` must agree. Choose at least one of `01 / 3D reconstructions`, `03 / 3D reconstruction`, `03 / 3D animation` or `04 / 3D object showcases`. A low-poly styling choice alone does not request a 3D build. Give each `spatial` field a distinct instruction. Use [V01](../examples/harbour/techniques.json) as a worked handoff.

- `depth_reason` identifies the sightline, contact, distance or change of scale that justifies the cost.
- `geometry` establishes metres, axes, anchor coordinates and measured versus illustrative dimensions.
- `materials` specifies finish, wear, contrast and where the viewer should look.
- `blocking` places the pieces in order and assigns action frames and contact points.
- `lighting` specifies sources, direction, fill, shadow and exposure intent.
- `camera` gives opening and closing vantage, lens, occlusion, focus target and hold.

Each item in `choices` has a two-digit category, exact technique label, verbatim phrase from that section, absolute time inside the scene, concrete application and individual justification. For example, the planned route in the harbour story carries no passenger identity.

```json
{
  "category": "04",
  "technique": "Route animation",
  "cue": "where the ferry was going",
  "at": 14,
  "how": "Follow a dotted line labelled Planned destination to an unnamed harbour.",
  "why": "The ferry symbol explains the ticket's destination without tracing a person's travel."
}
```

Category 12 and audio-driven transitions describe intent. The music specialist still watches the finished narrated picture before selecting tracks. The SFX specialist watches the scored cut before choosing effects. Follow the [screening order](sound.md).

## Specify every part before building

The director returns a complete array in film order. A draft can omit `parts`. A final plan must cover every non-audio choice at its cue, each declared icon, every worker for that mode and the final output. Include separate instructions for independently moving objects, lighting, camera, text, masks, overlays, transitions and holds whenever they occur. Several parts may share an output file. Keep their targets, steps and observable tests distinct. A second Astra reviewer returns scenes with missing or ambiguous instructions.

For a 240-frame 3D shot, the camera assignment could read as follows.

```json
{
  "id": "camera",
  "worker": "camera_3d",
  "choices": [0, 1],
  "from_frame": 0,
  "to_frame": 240,
  "target": "Desk lip and ticket plane",
  "steps": [
    "Set the entry focus to 0.52 m on the desk lip and frame the ticket behind it.",
    "Reach the ticket plane at f78 with a 28 degree vertical field of view. Hold the final pose from f190."
  ],
  "output": "shots/V01.camera.json",
  "values": [
    {"path": ["keys", 1, "frame"], "value": 78},
    {"path": ["keys", 1, "fov"], "value": 28}
  ],
  "test": "At f78 the complete title is sharp. From f190 the upper edge stays level."
}
```

Use zero-based `choices` and optional `icons` indexes. Keep frames local at 24 fps with an exclusive `to_frame`. Assign the entire final output from frame zero through the last hold, with no gaps. Scenes using the same style token must agree on its value. A component_designer part must cover each declared icon using its `icons` list. Give each part at least two ordered steps. Use a project-relative `output` from the [worker file table](motion.md#who-owns-each-file). For each JSON output include `values` with the exact fields that determine the result. Paths traverse object names and zero-based array indexes. Specify numeric settings, coordinates, colors, words and frame numbers explicitly wherever relevant. Files with missing or different approved values fail validation. Other outputs use the worker test and independent visual review.

For 2D include style, frame, motion tracks and the final MP4. For 3D split motion_3d into the initial scene file and the final MP4, with separate lighting_3d and camera_3d parts between them. A footage_assignator part names the actual licensed source or cut in the shot record. See [all three scenes](../examples/harbour/techniques.json) and [the validation rules](../studio/parts.py). If a worker needs a new component or a design change, return it to Astra for a new plan and review.

## Submit and return decisions

Run `python -m studio run "$P" mark` for Astra to create the timed draft. After the reference scout, run `python -m studio run "$P" plan` to produce the final techniques and parts. Run `python -m studio run "$P" plan-review` to prepare the packet and launch a separate read-only Astra reviewer. The runtime seals automatically or returns corrections. On returns rerun plan and plan-review until clearance. See [parts](../studio/parts.py) and the [example](../examples/harbour/techniques.json). Low-level commands remain available for inspection and recovery, but hand-edited forms cannot clear without runtime records.

First derive what the words establish and what remains uncertain. Then assess the proposal. Write a decision for every scene. Leave unavailable checks `pending`. Use `approve` only when all four scene checks and each part pass and any previous defects have been retested.

| Review field | Required observation |
| --- | --- |
| `fit` | Connect this spoken claim to the proposed picture. Name any mismatch or missing information. |
| `selection` | Assess each chosen technique, cue, time, compatibility, TV readability and the alternative. |
| `integrity` | Check sources, labels and uncertainty. Look for changes in place, date, person, scale or cause. |
| `parts` | Map every part ID to a distinct assessment of the target, executable steps, exact controls and acceptance test. |
| `continuity` | Check both sides of the cut, repetition, premature answers and the intended sound. |

Use `revise` for an identifiable defect. Specify a problem in `fit`, a concrete replacement in `fix` and an observable acceptance test in `retest`. A valid technique can still tell the wrong story. For example, this review would return an unsuitable proposal for V03.

```json
{
  "decision": "revise",
  "fit": "A stadium crowd cannot establish whether the ferry ticket holder boarded.",
  "selection": "A wide shot conveys crowd size. This line needs a comparison of two claims.",
  "integrity": "The sports venue introduces a place absent from the example.",
  "continuity": "The cut discards the unanswered boarding question in V02.",
  "fix": "Keep the ticket on the left. Pair it with Purchase and reveal Passenger list? on Perhaps.",
  "retest": "At the end we can identify what was bought and a possible source, but no passenger.",
  "rechecks": {}
}
```

A return creates timecoded requests in the current direction folder. The director changes the rejected treatment and puts a reply under each request ID in `responses`. The reviewer repeats the checks and records each retest under `rechecks`. Changes to the script, takes, research, catalog or scene plan require a new review. Preserve review history and provide actual playback. The [final-film reviews](review.md) still check the encoded result.

## Review the completed shot

Plan approval authorizes visual production. It does not approve the eventual render. Preserve each selected Pinterest video and its exact asset identity with the scene's detailed analysis and treatment so an independent `visual_reference_reviewer` can compare the moving reference with the completed moving shot. Follow the per-shot review and revision loop in [motion](motion.md#independent-completed-shot-review) before assembly. An unavailable reference or playback leaves the relevant review pending. Final-film reviews remain independent and required.
