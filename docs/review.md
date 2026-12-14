# Independent review of the final cut

The [scene reviewer](direction.md) checks proposed treatments before production. These five final reviewers inspect the completed movie. An export is a **review candidate**. Only a successful verification for the current cut completes this quality review. Rights, factual accuracy and final caption alignment still need the finishing editor's release checks.

## Start a review

Run these commands from the repository root after completing [production](production.md).

```sh
P=projects/airlift
python -m studio export "$P"
python -m studio status "$P"
```

Export decodes the masters, scans for potential problems and creates a version directory under `reviews/`. Use the directory printed by the command. Its ID is also in `reviews/current.json`. Each version has a shared `manifest.json` and separate response forms.

The coordinator supplies each independent reviewer with the **same** `out/Film.mp4`, current version directory, relevant sources, captions and the plan. Keep the cut fixed during playback. The five reviewers can work in parallel after export. The coordinator gives each only their own response file to edit. Original workers never approve their own work.

| Reviewer | Response file | Send repairs to | What to inspect |
| --- | --- | --- | --- |
| music_reviewer | `music.json` | music_marker | Every intersection of a cue with spoken narration, rests, transitions, opening, ending and the emotional arc |
| sfx_reviewer | `sfx.json` | sfx_marker | Every event against the action, speech and current score, including missing or redundant sounds |
| motion_2d_reviewer | `2d.json` | style_2d, frame_2d or motion_2d | Every 2D shot, visible evidence, type, motion, adjacent cuts and TV readability |
| motion_3d_reviewer | `3d.json` | motion_3d | Every 3D shot, physical continuity, rendering and visible reconstruction labels |
| cinematography_reviewer | `cinematography.json` | lighting_3d and camera_3d | Separate lighting and lens observations for every Three.js reconstruction |

Edit the files **inside the version directory**. The similarly named plans in the production root belong to the workers. Music and SFX always have a whole-film review. A visual department without shots, flags or outstanding issues is marked inapplicable automatically.

## Play the film before judging it

1. Watch and listen to the encoded film at normal speed. Write down where the mood actually changes and what the viewer can infer from the images. For the first listening pass, avoid anchoring the judgment to the cue names.
2. Open the assigned items in the manifest. Times are in seconds on the master, with an exclusive end. Review each item in context. Check voice clarity at low volume, listen in mono and use the separate captions for readability. Record the viewing or listening conditions honestly.
3. For a disputed moment, replay the preceding and following edit. Inspect fast movement frame by frame at 24 fps. Use `out/Voice-only.mp4`, `out/score-preview.wav`, `out/music-bed.wav` and `out/effects.wav` to isolate the cause. Base the verdict on the actual master.

The following command makes a local replay of a specific item with up to two seconds on either side. Replace the example key with the one from the manifest. For an overview item, it points to the original film. Replay clips are re-encoded for inspection, so confirm possible audio or compression defects in the original.

```sh
python -m studio replay "$P" music-0003
```

Playback access varies across Codex environments. If a reviewer cannot see the motion or hear the relevant sound, record the limitation and keep that check pending. Give an independent human reviewer the master and the same form if needed. Never fill in a successful review solely from the plans, meters, isolated frames or a worker's account. The CLI validates the records and file hashes. It cannot establish who actually played the film.

## Review standards

**Music.** Name the emotion heard and explain how it fits the words, emphasis and pace. A thrilling rise under an intimate loss fails even when its level is perfect. Hear every outgoing tail and incoming attack across the sentence. Listen for missing notes, audible loops, pumping, dropouts, abrupt silence, clashing harmonies and a cue resolving before the answer. Recommend a texture and edit point if the track itself is wrong. Lowering it alone cannot repair a tone mismatch.

**SFX.** Identify the physical or narrative event, the exact sync point and the nearby musical attack. Check for duplicated beats, cut-off tails, masking of names, unsupported events and location ambience that jumps at a cut. Compare the passage without the effect. Ask for removal if it contributes nothing.

**2D.** Compare the map, chart, document or icon to its underlying source. Read labels aloud at their settled size before the shot changes. Inspect at full resolution and a smaller TV viewing size. Check caption clearance, line breaks, contrast, alpha edges, malformed shapes, label collisions, layer alignment, jitter, purposeful movement and the cut out.

**3D.** Check the geometry and camera path against the spatial claim. Inspect fast motion, silhouettes and contact points for warped meshes, sliding objects, clipping, intersections, missing shadows, texture shimmer or flicker. Check lighting continuity, focus, scale, speed and the visible reconstruction notice. Verify the final composite after rendering and encoding.

**Cinematography.** On every 3D shot review lighting and camera separately. For lighting inspect exposure, silhouette, key direction, shadow continuity and flicker across the whole move. For camera check the path, acceleration, field of view, focal plane, depth of field, background separation, horizon and the settled reveal. Report an offending frame and specific correction in each applicable item. A shot can have two different repairs.

For a 2D repair, set `worker` to `style_2d` for global typography or palette, `frame_2d` for layout and layer problems, or `motion_2d` for animation. Keep the assigned `lighting_3d` or `camera_3d` worker for individual cinematography items. The cinematography overview can address either.

## What the scanner flags

| Source | Screening signal |
| --- | --- |
| Post-ducking music in 50 ms windows | At least 150 ms below −60 dBFS inside scored time, an abrupt level step over 15 dB, or substantial mono cancellation |
| Combined effects stem | A strong effect more than 3 dB above music for at least 100 ms |
| Final encoded audio against the working mix | An unexpected fall of over 22 dB for at least 100 ms while the reference is active |
| Encoded 2D and 3D frames | Near-black frames, possible freezes of at least 30 frames, or a single-frame brightness flash |

Each flag creates a mandatory inspection item. The scanner uses downscaled luminance for motion screening. A dark reconstruction or a deliberate reading hold may be correct. Explain it in the observation. Check subtle problems such as incorrect text and a wrong musical mood through direct playback even if there are no flags.

## Complete the form

Keep the cut ID, assigned reviewer and all item IDs unchanged. Set `played_final` to true only after actual playback, describe the method in `playback_method`, and give each entry in `checks` a concrete observation. Keep `decision` pending while evidence is missing.

For each item, enter the exact master time in `at`, unique evidence and a decision of `pass` or `revise`. For a tone item, include `heard_tone` and `fit_to_words`. A revision needs a specific `fix` and a measurable `retest`. Leave both blank on a pass. Use the overview item to flag whole-film continuity problems or omissions. For a recheck include the worker's reply in `worker_response` and describe what changed in the new playback.

An illustrative rejected music observation might look like this.

```json
{
  "decision": "revise",
  "at": 18.42,
  "evidence": "The final piano chord resolves while the narrator is still asking who boarded.",
  "heard_tone": "Certainty and relief",
  "fit_to_words": "The passenger's identity is still unknown. The chord suggests an answer too soon.",
  "fix": "Hold the unresolved texture until the question ends. Bring in the softer motif on the next sentence with a one-second overlap.",
  "retest": "Replay 16–23 seconds in mono. The question should remain open through the last word with no break in the bed."
}
```

## Send fixes and verify the revision

```sh
python -m studio verify "$P"
```

The command writes `out/review-status.json` and the current version's `fixes.csv`, `requests.json` and `verdict.json`. An incomplete review or outstanding revision returns a nonzero exit. Read the report before continuing. A missing or changed input may instead require a new export.

1. The coordinator forwards each request ID, time, evidence, proposed correction and acceptance test to the named worker. Inspect the old cut before editing. The worker replies with the ID, what changed and their own test result.
2. Repair the affected visual components and render updated clips first. Rebuild picture after any visual change. Watch the narrated picture, reseal music and run preview before the SFX specialist watches the scored revision. For music-only changes start at the music stage. For effects-only changes start at the SFX stage.
3. Export a new cut. Identical output and inputs retain the existing review. Changing a rejected decision to pass on the same cut cannot close a recorded request. The new manifest carries outstanding requests into recheck items, including those for removed shots.
4. Repeat independent playback on the revised master. Check the original defect, both neighboring cuts and any new problem caused by the repair. Run verification again. Preserve all previous version directories.
5. Run `status` and `verify` again before delivery. A changed film, soundtrack, source shot, caption file, plan or review invalidates the previous verdict. Report specific pending checks honestly.

The coordinator handles delegation within Codex. The CLI writes local records and never messages people, contacts providers or publishes the film during review.
