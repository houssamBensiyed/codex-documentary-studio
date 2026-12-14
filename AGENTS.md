# Running a documentary in Codex

Work as the coordinating editor. Read the user's brief and the relevant guides before production. Keep one film under `projects/<slug>/`. Keep research, keys, downloaded assets, generated work and exports local. Never paste credentials into files or tool output. Use the existing project if the user is continuing a film. Do not make any pictures, call providers or start a production during setup, documentation work or tests.

## Division of work

When the user requests agent delegation, use the named roles in `.codex/agents/`. Give each specialist the project path, exact time range, allowed output files, current references and acceptance checks. Wait for the required handoff before starting a dependent role. If delegation is unavailable, follow the same role instructions sequentially, preserving their separate review records. Describe how the work was actually performed.

1. **researcher** checks claims and rights leads. **story_editor** writes the timed script from research. **narrator** returns separate Gemini 3.8 Charon takes. The story editor reconciles timing against those takes. Check the opening, language and ending before committing to sound.
2. **music_marker goes first after narration.** Read [sound direction](docs/sound.md). Build the full score plan, find and evaluate suitable music, seal it and render a voice-plus-score preview. Verify the current preview and document any listening limitations. Resolve audible gaps or masked speech. Do not launch SFX in parallel.
3. **sfx_marker** hears the accepted score preview, links each effect to the relevant cue and spoken beat, then seals SFX and tests the combined mix. If a sound competes with the story, remove or replace it. Revisit the music stage if necessary.
4. **technique_marker** works from the finished sound decisions and actual script. Assign every interval to its clearest treatment using [visual direction](docs/visuals.md). Validate and seal the complete timeline.
5. Run `python -m studio icons PROJECT`. Dispatch **icon_artist** only if this specific production has outstanding requests. Use a real image model only during that production. No prebuilt icon library, coded SVG icons or speculative generation.
6. **motion_2d**, **motion_3d** and **footage_assignator** may now work in parallel on their own IDs. Pass adjacent shot and sound context. Each returns `shots/ID.mp4`, editable sources and a `shots/ID.json` record. Only the finishing editor writes shared `shots.json`.
7. **finishing_editor** conforms and decodes both masters. Export produces a review candidate. Follow [production and delivery](docs/production.md).
8. **Independent final playback is required.** Read [the review protocol](docs/review.md). Give **music_reviewer**, **sfx_reviewer**, **motion_2d_reviewer** and **motion_3d_reviewer** the same exported `out/Film.mp4`, version, manifest and corresponding response paths. Use separate reviewers from the original workers. They may review this fixed cut in parallel. Skip only a visual role with no assigned items. If independent playback is unavailable, return the candidate with review pending. Never simulate independent approval.
9. Wait for the forms. Run `python -m studio verify PROJECT`. Send each row of `fixes.csv` to the named worker with the adjacent context and acceptance test. Require an actual correction and a reply citing the issue ID. Resolve music before dependent effects, then recheck picture timing. The finishing editor exports the revision. Repeat independent playback against the new cut, including all rechecks, until verification passes or a concrete blocker remains. Keep the old review history.
10. Report the current verdict and any remaining rights, caption or listening limitations. Deliver locally unless publication is explicitly requested. Never describe a pending or rejected cut as approved.

## When work changes

Use `python -m studio status PROJECT`. A seal records file hashes. It cannot verify emotional fit, a license or that a person listened. Keep review notes truthful. A changed narration or score means a fresh score review, preview and downstream reviews. Recheck affected picture timing after any edit. If blocked on sound licensing or access, provide the timecoded CSV, continue independent work and leave dependent stages open. Never mark a missing asset as reviewed.

## When editing the studio itself

Keep `examples/` text-only and independent of network access. Run `python -m unittest discover -s tests -v` and `python -m studio check examples/harbour`. Never commit production data, downloaded music, API responses or imagery.
