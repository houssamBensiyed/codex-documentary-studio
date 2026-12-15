# Running a documentary in Codex

## Start from a short brief

When the user supplies a documentary topic and duration, even just “The Berlin Airlift, 12 minutes”, start the full [master prompt](MASTER_PROMPT.md) automatically. Read it and the [documentary skill](.agents/skills/documentary/SKILL.md) before production. Treat the short brief as a request to run all eleven phases with the separate specialist agents below. Use the requested runtime throughout. No skill tag or extra confirmation is needed. Honor explicit limits such as planning only. Do not start production for questions, examples, repository maintenance or tests. Assigned specialists perform only their delegated task.

Work as the coordinating editor. Read the user's brief and the relevant guides. Resume an existing production where appropriate. Keep all media, research, manifests and review history under `projects/<slug>/`. Use environment secrets and never paste credentials into files or tool output. Setup, tests and documentation work require no paid calls or generated pictures.

## Assign models before production

Use `python -m studio routes` once and compare the pinned profiles with the models the host offers. Match each assignment to its named Codex role and explicit model and effort. When launching manually, use a fresh specialist context and pass file paths, IDs, decisions and checks. Never inherit a frontier parent for execution.

- Assign the full script to **story_editor on Astra 6.3**. This includes the outline, hook, narration, transitions, ending and every rewrite. Return timing and factual corrections to the same writer by section ID. If Astra 6.3 is unavailable, keep scriptwriting pending and report the missing model. Never substitute a worker for the writer.
- Astra 6.3 plans the detailed visual treatments through scene_director. A separate Astra 6.3 scene_director_reviewer checks the plan and requests precise revisions. If the coordinator runs on Astra or Sol, restrict it to orchestration, planning, assessment and change requests. Delegate media work, command runs, file collection, tests, retries and delivery packaging to workers.
- Astra 6.3 also reviews the two sound selections as sound_director_reviewer. Terra 6.1 handles research, Pinterest screening, component design, animation, both sound markers and final playback reviews. Luna 6 handles narration operations, camera, lighting and finishing. For an unavailable Terra or Luna worker use another available efficient model with the required capabilities, disclose the substitution and preserve the independent roles. Never silently promote routine work to Astra or Sol. If delegation, a suitable model or playback is unavailable, report the affected assignments and leave those steps pending.
- Give each worker a concrete brief. Specify the claim, evidence limits, output path, object or layer positions, timing, motion, technique, exact build steps and observable acceptance test. Request a short return with paths, changed IDs, checks and blockers. Batch related scenes by role and reuse the same worker for revisions. Load only the assigned guide and files. Keep review independent.
- Have finishing_editor run local setup and status checks. After clearance use `python -m studio dispatch PROJECT`. Send the printed brief paths in dependency order. Omit empty branches. For a local repair use `--shot ID` and send only the relevant owner's task, then integrate and recheck affected work. Respect all mandatory screenings and independent playback. Before repeating a failed job, identify and change its cause. Preserve cached takes, artwork, searches and renders.
- Follow [2D motion design](.agents/skills/documentary-motion/SKILL.md) for explanatory graphics and [Three.js reconstruction](.agents/skills/documentary-three/SKILL.md) for spatial scenes. Read each relevant skill once per batch. Both music and SFX selections come exclusively from OpenGameArt.org. No track selection before the corresponding screening.

## Production order

Use the distinct roles in `.codex/agents/` for full productions. Give each the project path, allowed files, assignment IDs and acceptance checks. Wait for dependencies. Independent judgment requires a separate reviewer.

1. **researcher → story_editor → narrator**. Establish evidence, write and time the script, and generate one Gemini 3.8 Charon take per section. Reconcile timings with actual speech. Follow [production](docs/production.md).
2. **scene_director → reference_scout → scene_director → scene_director_reviewer**. Follow [scene direction and review](docs/direction.md) before any visual production.
   - Give the director the timed narration, evidence and [full pyramid](studio/pyramid.json). Consider all 12 categories and select individual techniques for each beat. The director owns `techniques.json`.
   - After marking the timed beats, follow the [scene reference skill](.agents/skills/documentary-references/SKILL.md). The Terra scout collects and screens Apify Pinterest videos per mark. Astra chooses a suitable example and records exact movement, light, type, overlay and build instructions under each scene’s `look`. Keep reference material out of the film.
   - Run `python -m studio scene-review PROJECT`. Give a separate reviewer the printed folder, research, pyramid and voice takes. Only the reviewer writes its `review.json`. The coordinator must never fill in approvals. If independent review is unavailable, leave the plan pending.
   - Run `python -m studio seal PROJECT techniques` to process the decisions, including partial reviews. On a return, send the complete timecoded `corrections.csv` to scene_director as a follow-up. Require each corrected treatment and a reply keyed by request ID. Submit a fresh scene review. The reviewer checks the changes, neighboring cuts and every scene again. Repeat until the seal succeeds.
   - Require `python -m studio clearance PROJECT` before assigning artwork, scene construction, footage or rendering. Keep sound ideas provisional until the two screenings.
3. Produce picture using [visual direction](docs/visuals.md) and [motion workflows](docs/motion.md). The branches can run in parallel. Never start music spotting during visual production.
   - **style_2d → frame_2d → motion_2d**. Define the style suite once. Compose each frame to its technique, then animate the approved layers.
   - **motion_3d → lighting_3d and camera_3d → motion_3d**. Block a Three.js set first. Pass its scale, timing and geometry to the two specialists. Integrate their lighting and camera plans and render the scene with its disclosure.
   - **footage_assignator** sources, verifies and cuts relevant footage and evidence.
   - Use existing licensed sources, geometry and registered art first. Send missing icons, illustrations, parts or textures to component_designer for GPT Image generation and the ready layer manifest. Use reference edits for matching moving parts and check registration. Keep artwork instructions in a shot-level file. Only component_designer writes art requests. Never draw substitute icons by hand or in SVG.
4. **finishing_editor** gathers silent clips and records, writes `shots.json` in timeline order and runs `python -m studio picture PROJECT`. Supply the exact `out/Picture.mp4` with narration to the music specialist.
5. **music_marker** watches every scene with voice before choosing tracks. Record scene-specific observations and cue IDs in the versioned form linked by `viewing/music.json`. Follow [sound](docs/sound.md). Audition options with picture. Run sound-review PROJECT music and obtain independent Astra approval before sealing. Seal music, run preview and watch the completed score against the cut.
6. **sfx_marker** watches the complete `out/Scored.mp4` with voice and music before spotting effects. Record each scene in the form linked by `viewing/sfx.json`. Include the reason for leaving scenes without added sounds. Run sound-review PROJECT sfx and obtain fresh independent Astra approval before sealing. Seal SFX and test the mix.
7. **finishing_editor** aligns subtitles, exports both versions and returns the final candidate to the coordinator.
8. **music_reviewer**, **sfx_reviewer**, **motion_2d_reviewer**, **motion_3d_reviewer** and **cinematography_reviewer** independently inspect the same encoded master following [the review protocol](docs/review.md). Skip only unassigned visual reviews. Never assume that rendering, hashing or measuring a file proves anyone watched or heard it.
9. Run `python -m studio verify PROJECT`. Send each timecoded fix to the worker named in `fixes.csv`. Require the request ID, exact change and test result. Fix picture first. Have the artists re-render after style, frame, light or camera changes. Rebuild affected screenings, export again and repeat independent verification on the new master.
10. Report the latest actual verdict, sources, captions, rights and any unresolved checks. Leave unavailable playback pending. Keep delivery local unless publication was requested.

## When work changes

Use `python -m studio status PROJECT`. Changed research, narration or treatments require a new independent scene review and techniques seal. Changed footage or animation requires a new narrated picture and both sound passes. A score change requires a new scored screening and effects pass. An effects-only edit requires the SFX seal, mix, export and final reviews. Retain existing review history.

## When editing the studio

Keep examples text-only. Run `python -m unittest discover -s tests -v`, `python -m studio check examples/harbour` and `npm test`. Never commit media, credentials, generated imagery or production data.
