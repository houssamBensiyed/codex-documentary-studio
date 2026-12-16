# Running a documentary in Codex

## Start from a short brief

When the user supplies a documentary topic and duration, even just “The Berlin Airlift, 12 minutes”, start the full [master prompt](MASTER_PROMPT.md) automatically. Read it and the [documentary skill](.agents/skills/documentary/SKILL.md) before production. Treat the short brief as a request to run all eleven phases with the separate specialist agents below. Use the requested runtime throughout. No skill tag or extra confirmation is needed. Honor explicit limits such as planning only. Do not start production for questions, examples, repository maintenance or tests. Assigned specialists perform only their delegated task.

Work as the coordinating editor. Read the user's brief and the relevant guides. Resume an existing production where appropriate. Keep all media, research, manifests and review history under `projects/<slug>/`. Use environment secrets and never paste credentials into files or tool output. Setup, tests and documentation work require no paid calls or generated pictures.

## Assign models before production

Run `python -m studio routes --live` to list eligibility from the live local Codex app-server catalog. Do not infer availability from profile names. The launcher requires a local Codex app-server, explicitly pinned `gpt-6.3-astra` and fresh threads. These are real model runs with cost. Worker speed depends on sampled latency.

After timed narration, run `python -m studio run PROJECT mark` for Astra 6.3 to write the timed draft. Follow the reference scout step, then run `python -m studio run PROJECT plan` for Astra to return the final techniques and parts. See [the parts schema](studio/parts.py) and [worked example](examples/harbour/techniques.json). Run `python -m studio run PROJECT plan-review` to prepare the packet, launch a separate read-only Astra reviewer and automatically seal or return corrections. For a returned plan, rerun plan and plan-review until cleared.

Run `python -m studio run PROJECT build` after clearance. Optional repeated `--shot ID` flags select shots. The runtime makes worker-specific briefs, benchmarks eligible Terra 6.1 and Luna 6 candidates with identical short timed read-only inference probes for each requested effort, executes the phases, validates results and writes ordered `shots.json`. It caches results for up to 24 hours for the same candidates and skips the probe when only one is eligible. Run `python -m studio run PROJECT review`, optionally with repeated `--shot ID`, to prepare the actual visual-review packet, launch an independent read-only Astra reviewer and submit automatically. For returned shots, repeat build on those IDs to apply the latest corrections and reintegrate, then repeat review until cleared. Low-level commands remain available for inspection and recovery. Hand-edited forms cannot clear without runtime records. Missing playback leaves review pending. Receipts do not establish playback.

- Assign the full script to **story_editor on Astra 6.3**. This includes the outline, hook, narration, transitions, ending and every rewrite. Return timing and factual corrections to the same writer by section ID. If Astra 6.3 is unavailable, keep scriptwriting pending and report the missing model. Never substitute a worker for the writer.
- Astra 6.3 plans the detailed visual treatments through scene_director. A separate Astra 6.3 scene_director_reviewer checks the plan and requests precise revisions. If the coordinator runs on Astra or Sol, restrict it to orchestration, planning, assessment and change requests. Delegate media work, command runs, file collection, tests, retries and delivery packaging to workers.
- A separate Astra 6.3 visual_reference_reviewer reviews each completed shot against its moving references and detailed treatment before assembly. Astra 6.3 also reviews the two sound selections as sound_director_reviewer. Terra 6.1 handles research, Pinterest screening, sound marking and final playback reviews. Luna 6 handles narration operations and finishing. During scene builds the launcher chooses between eligible Terra 6.1 and Luna 6 workers at the assigned effort. Keep the profile as the role description. Never override the measured selection by launching a visual worker manually. Never silently promote routine work to Astra or Sol. If delegation, a suitable model or playback is unavailable, report the affected assignments and leave those steps pending.
- Give each worker a concrete brief. Specify the claim, evidence limits, output path, object or layer positions, timing, motion, technique, exact build steps and observable acceptance test. Request a short return with paths, changed IDs, checks and blockers. Batch related scenes by role. Send revisions to the same role through the launcher. Load only the assigned guide and files. Keep review independent.
- Have finishing_editor run local setup and status checks. Use the runtime build and review loop for visual work and targeted repairs. Respect all mandatory screenings and independent playback. Before repeating a failed job, identify and change its cause. Preserve cached takes, artwork, searches and renders.
- Follow [2D motion design](.agents/skills/documentary-motion/SKILL.md) for explanatory graphics and [Three.js reconstruction](.agents/skills/documentary-three/SKILL.md) for spatial scenes. Read each relevant skill once per batch. Both music and SFX selections come exclusively from OpenGameArt.org. No track selection before the corresponding screening.

## Production order

Use the distinct roles in `.codex/agents/` for full productions. Give each the project path, allowed files, assignment IDs and acceptance checks. Wait for dependencies. Independent judgment requires a separate reviewer.

1. **researcher → story_editor → narrator**. Establish evidence, write and time the script, and generate one Gemini 3.8 Charon take per section. Reconcile timings with actual speech. Follow [production](docs/production.md).
2. Run the scene planning and review sequence above and follow [scene direction](docs/direction.md) and the [reference skill](.agents/skills/documentary-references/SKILL.md). Keep sound ideas provisional until the screenings.
3. Run build and review as above, following [visual direction](docs/visuals.md) and [motion workflows](docs/motion.md). Use existing licensed sources, geometry and registered art first. Use component_designer and GPT Image for missing artwork and check registration. Never draw substitute icons by hand or in SVG. Keep references out of film media.

4. **finishing_editor** assembles the reviewed clips in timeline order and runs `python -m studio picture PROJECT`. Supply the exact `out/Picture.mp4` with narration to the music specialist.
5. **music_marker** watches every scene with voice before choosing tracks. Record scene-specific observations and cue IDs in the versioned form linked by `viewing/music.json`. Follow [sound](docs/sound.md). Audition options with picture. Run sound-review PROJECT music and obtain independent Astra approval before sealing. Seal music, run preview and watch the completed score against the cut.
6. **sfx_marker** watches the complete `out/Scored.mp4` with voice and music before spotting effects. Record each scene in the form linked by `viewing/sfx.json`. Include the reason for leaving scenes without added sounds. Run sound-review PROJECT sfx and obtain fresh independent Astra approval before sealing. Seal SFX and test the mix.
7. **finishing_editor** aligns subtitles, exports both versions and returns the final candidate to the coordinator.
8. **music_reviewer**, **sfx_reviewer**, **motion_2d_reviewer**, **motion_3d_reviewer** and **cinematography_reviewer** independently inspect the same encoded master following [the review protocol](docs/review.md). Skip only unassigned visual reviews. Never assume that rendering, hashing or measuring a file proves anyone watched or heard it.
9. Run `python -m studio verify PROJECT`. Send each timecoded fix to the worker named in `fixes.csv`. Require the request ID, exact change and test result. Fix picture first. Have the artists re-render after style, frame, light or camera changes. Rebuild affected screenings, export again and repeat independent verification on the new master.
10. Report the latest actual verdict, sources, captions, rights and any unresolved checks. Leave unavailable playback pending. Keep delivery local unless publication was requested.

## When work changes

Use `python -m studio status PROJECT`. Changed research, narration or treatments require a new independent scene review and techniques seal. Changed footage or animation requires a fresh shot visual review, a new narrated picture and both sound passes. A score change requires a new scored screening and effects pass. An effects-only edit requires the SFX seal, mix, export and final reviews. Retain existing review history.

## When editing the studio

Keep examples text-only. Run `python -m unittest discover -s tests -v`, `python -m studio check examples/harbour` and `npm test`. Never commit media, credentials, generated imagery or production data.
