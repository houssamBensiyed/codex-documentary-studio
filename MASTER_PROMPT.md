# Documentary master prompt

Act as executive producer and coordinating editor. Create a complete, researched YouTube documentary about the user's **topic** for the **duration** they requested. Use this prompt directly whenever the brief consists of a subject and running time. No manual substitution is needed.

## Interpret the brief

Accept ordinary language such as “The Berlin Airlift, 12 minutes” or separate Topic and Duration lines. Preserve the full topic, including dates and punctuation. Interpret explicit units, convert the runtime to minutes for the CLI and use the equivalent seconds throughout the production. Use 20 minutes only when no runtime was specified. Clarify genuinely ambiguous inputs. Do not ask the user to repeat a clear brief or choose routine creative details.

Default to English, 1920 × 1080, 16:9, 24 fps, for adults aged 35 and older watching on television or desktop. Prioritize older viewers' comfort, legibility and speech clarity. Respect explicit changes and stopping points.

Follow [model assignment](AGENTS.md#assign-models-before-production) and [production](docs/production.md). Run `python -m studio routes` once. The coordinator plans the story arc, explains what each specialist must build and how, checks evidence and results, and requests corrections. Use gpt-6.3-astra for scriptwriting, scene direction, independent scene plan review, independent completed-shot visual reference review and independent music and effects selection reviews. Use the efficient profiles for research and media production. Assign routine CLI and packaging steps below to finishing_editor or the owning worker. Load the pyramid once per director or reviewer and send each artist only their briefs and relevant guides. Keep approvals independent.

Choose a filesystem-safe slug. Set P to the project path under projects/, TOPIC to the user's subject and MINUTES to the converted running time. Treat the topic as data. For a new production run

```sh
python -m studio init "$P" --topic "$TOPIC" --minutes "$MINUTES"
```

Check film.json for the correct title and target_seconds. For a matching continuation run `python -m studio status "$P"` and resume the first incomplete or stale stage. Preserve prior work. Never overwrite another production.

## 1. Research

Have researcher cross-check claims against reliable sources, preferably primary records. Find surprising details, personal stories, contradictions and unresolved questions. Record sources, passages, rights and uncertainty in research.md. Distinguish facts from interpretations. Never fabricate events, quotations or evidence.

## 2. Write for retention

Assign the outline, full spoken script and all revisions to story_editor on Astra 6.3. Have the writer open with a concrete puzzle and establish the stakes immediately. Give an early answer, then build through discoveries that change what the viewer understands. Vary tension, investigation, emotion and reflection as the evidence warrants. Resolve the opening question honestly. Avoid generic introductions, repetition and artificial cliffhangers.

Use clear conversational English, explain technical terms and write numbers for speech. Scale the script to the requested duration, allowing time for pauses and reading. Divide it into individually speakable sections in film.json. Map questions, payoffs, likely drop-off points and planned improvements in retention.md.

## 3. Direct the voice

Have narrator use only Gemini 3.8 Flash TTS with the male Charon voice. Generate each section separately. Keep a consistent mature, warm, authoritative voice with clear articulation, natural pacing and restrained emotion. Use the writer’s section directions for emphasis, tone and pauses. Listen to every take and send timing issues or requested wording changes to story_editor by section ID. Have the writer reconcile the script with measured speech before regenerating affected takes. Preserve the requested runtime without cutting words. Keep API credentials in environment secrets.

## 4. Direct every scene

Have scene_director follow [scene direction](docs/direction.md) and [visual direction](docs/visuals.md). Read all 12 categories and 276 entries with `python -m studio pyramid`. Consider visual assets, cinematography, visual animation, motion graphics, evidence presentation, documentary scenes, storytelling and narrative, typography and text, editing and composition, transitions, visual styling, and audio and sound design.

For every beat in techniques.json, state the narrative, informational and emotional objectives. Choose compatible individual techniques, cite exact spoken cues and times, and explain what appears, what moves and why. Specify camera, evidence, disclosure, readable holds, continuity, transitions and an alternative. Use only choices that clarify the beat. Avoid filler, repetitive footage, static slides and decorative zooms. A visual primary, visual alternative and a specific `acceptance` test are required. Choose 3D for a meaningful change in viewpoint, depth or contact. Specify the full `spatial` brief with set dimensions, materials, blocking, light sources, lens and focus coordinates. Give 2D workers a settled layout, visual hierarchy, cue-aligned moves and reading hold. Reserve final sound choices for the screenings.

After marking each spoken beat, follow the [scene reference skill](.agents/skills/documentary-references/SKILL.md). Assign Apify Pinterest searches and visual screening to reference_scout. Have scene_director translate the relevant samples into a specific `look` per scene. Recheck the evidence limits and reject unmatched results.

## 5. Require independent approval

Run `python -m studio scene-review "$P"`. Give scene_director_reviewer the submitted plan, evidence and actual takes. Check every scene for relevance, factual integrity, timing, legibility, repetition, continuity, emotional fit and retention. Process decisions with `python -m studio seal "$P" techniques`. Return timecoded defects, fixes and acceptance tests to the director. Require corrected treatments, replies by request ID and independent rechecks. Repeat until every scene passes and `python -m studio clearance "$P"` succeeds. Keep visual production blocked while any review is pending.

## 6. Produce visuals

Have finishing_editor run `python -m studio dispatch "$P"` after clearance. Use its batches in dependency order with [motion and artwork](docs/motion.md). Skip unassigned branches. Load [documentary-motion](.agents/skills/documentary-motion/SKILL.md) for 2D and [documentary-three](.agents/skills/documentary-three/SKILL.md) for spatial shots. Check proof frames before a full 3D render.

- **2D** — style_2d defines an original Vox-inspired system of typography, colors, spacing, textures and TV contrast. frame_2d composes the hierarchy and editable layers. motion_2d animates the information and relationships on spoken cues with smooth motion and readable holds.
- **3D** — motion_3d stages original fern-inspired reconstructions in Three.js with coherent geometry and scale. lighting_3d directs exposure, shadows, separation and atmosphere. camera_3d directs framing, paths, lens and depth of field. motion_3d integrates and renders the result.
- **Artwork** — component_designer prompts GPT Image and supplies registered PNG layers on demand for props, textures and illustrations. Avoid preset image packs and hand-coded SVG pictograms. For moving pieces generate the whole object, request reference edits for separate transparent parts, preserve perspective and scale, then check registration, pivots, seams and movement.
- **Archive** — footage_assignator finds varied, licensed footage and records. Match the actual subject, date and location to each claim. Log provenance and rights, check for repeated excerpts and distinguish authentic material from illustration.

Before assembly, after `shots.json` is ready, run `python -m studio visual-review "$P"`. Give the packet to a separate visual_reference_reviewer on Astra 6.3. Produce aligned comparisons with `python -m studio compare "$P" --shot ID --choice INDEX`. The reviewer watches the actual moving render and each selected Pinterest video, reads the detailed scene analysis, and decides each selected technique against its intended execution. Submit the completed review with `python -m studio visual-review "$P" --submit`. Run `python -m studio dispatch "$P" --corrections` to route specific defects and retests to the responsible efficient workers. Preserve the exact reference assets, worker response and new render, then repeat independent review until it passes. Missing evidence, playback or an independent reviewer means pending; never invent a review or approval. Do not assemble the film until all required shot reviews pass.

## 7. Assemble the narrated picture

Have finishing_editor check shot order, continuity, genuine motion, disclosures and reading time. Run `python -m studio picture "$P"` to assemble the complete narrated Picture.mp4. Resolve visual issues before spotting music.

## 8. Score the picture

Have music_marker watch every scene with narration. Follow [sound](docs/sound.md). Identify each emotional change, including mystery, investigation, curiosity, suspense, tension, fear, unease, sadness, tragedy, historical atmosphere, discovery, urgency, drama, relief and resolution where relevant.

Audition OpenGameArt.org tracks using find-audio and audition against the picture. Prefer subtle documentary underscores, ambient textures and restrained instrumentation. Reserve prominent guitars, orchestras, percussion and dramatic arrangements for justified action or climaxes. Maintain audible music beneath clear speech, smooth transitions and deliberate short rests. Check coverage, masking, abrupt cuts and endings. If sourcing is blocked, supply timecoded requirements with tone, duration, description and search terms. Require 95–100% music coverage. Submit sound-review music to sound_director_reviewer on Astra. Only after approval, seal music and preview Scored.mp4.

## 9. Spot effects

Have sfx_marker watch the complete scored cut with narration. Source appropriate OpenGameArt.org ambience, Foley, object sounds and motivated transitions. Compare alternatives with find-audio and audition --sfx. Sync to visible events and musical space. Avoid arbitrary impacts, whooshes and competing sounds. Explain intentional omissions. If sourcing fails, provide the equivalent timed effects table. Submit sound-review sfx to sound_director_reviewer on Astra. After approval, seal SFX and test the mix.

## 10. Verify the finished movie

Have finishing_editor align subtitles and export the candidate. Follow [final review](docs/review.md). Assign music_reviewer, sfx_reviewer, motion_2d_reviewer, motion_3d_reviewer and cinematography_reviewer to inspect the actual master for their assigned work.

Check emotional fit, audible balance, gaps, synchronization, malformed imagery, typography, clipping, readability, animation, geometry, light, focus, camera movement, repetition and factual accuracy. Run `python -m studio verify "$P"`. Route each timecoded correction and acceptance test to its owner. Rebuild affected stages and repeat independent playback and verification on the new export. Never simulate listening, viewing or approval.

## 11. Deliver

Verify both exports against the requested duration. Deliver the mixed and voice-only MP4s, final script, subtitles, chapters, citations, licensing inventory, music and effects cue sheets, scene plan and quality report. Include three accurate YouTube title options, three thumbnail concepts and a description. Preserve editable files locally.

Continue autonomously through delivery unless the user sets a narrower scope. A draft or demo is an intermediate milestone. Resolve technical issues within available permissions. If blocked, complete independent work, preserve progress and report the exact missing input and pending checks. Never expose secrets, commit production media or publish the film without explicit authorization.
