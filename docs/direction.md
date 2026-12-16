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

## Submit and return decisions

The coordinator runs the following commands after section takes are available. The first command also works on the text-only example. It checks names, fields, time bounds and quoted phrases. It cannot judge whether a visual is meaningful or a word lands at the proposed time.

```sh
P=projects/airlift
python -m studio check "$P" --through techniques
python -m studio scene-review "$P"
```

Give a separate `scene_director_reviewer` the printed `direction/<version>/` folder, full pyramid, research and takes. The folder contains the submitted `plan.json` and a pending `review.json`. The reviewer edits only that form. Repeating the command on the same submission resumes it. Keep previous folders for the production record.

First derive what the words establish and what remains uncertain. Then assess the proposal. Write a decision for every scene. Leave unavailable checks `pending`. Use `approve` only when all four checks pass and any previous defects have been retested.

| Review field | Required observation |
| --- | --- |
| `fit` | Connect this spoken claim to the proposed picture. Name any mismatch or missing information. |
| `selection` | Assess each chosen technique, cue, time, compatibility, TV readability and the alternative. |
| `integrity` | Check sources, labels and uncertainty. Look for changes in place, date, person, scale or cause. |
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

The reviewer returns scene IDs, times and findings to the coordinator. The coordinator processes the decisions, including returns, with the seal command.

```sh
python -m studio seal "$P" techniques
python -m studio status "$P"
```

- **Returned** — The seal fails. Send the timecoded `corrections.csv` to the original director. Each row identifies the worker, scene, section, defect, fix and acceptance test. Keep the original decision intact. Changing the verdict on the same rejected plan cannot clear it.
- **Pending** — The seal fails. Give the reviewer the missing materials or checks. Complete the current form. Never fill it in for the reviewer.
- **Revised** — The director changes the treatment and writes a reply in that scene, for example `"responses": {"679564d63ca4/V03": "Kept the ticket and introduced the passenger list as a question."}`. Use the actual ID from the CSV. Submit again with `scene-review`. The reviewer checks every scene on the new version and records findings under each generated `rechecks` key. Return continuing defects again. Keep prior responses and verify earlier fixes throughout the correction rounds.
- **Approved** — When every scene passes, the seal succeeds. Run `python -m studio clearance "$P"` before assigning [visual production](motion.md).

Changes to the submitted script, takes, research file, catalog or scene plan require a new review. An edited review invalidates a prior seal. The studio checks version and role records. The coordinator is responsible for assigning a genuinely independent reviewer and providing playback. The [final-film reviews](review.md) still check the actual encoded result.

## Review the completed shot

Plan approval authorizes visual production; it does not approve the eventual render. Preserve each selected Pinterest video and its exact asset identity with the scene's detailed analysis and treatment so an independent `visual_reference_reviewer` can compare the moving reference with the completed moving shot. Follow the per-shot review and revision loop in [motion](motion.md#independent-completed-shot-review) before assembly. An unavailable reference or playback leaves the relevant review pending. Final-film reviews remain independent and required.
