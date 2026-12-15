---
name: documentary
description: Use for a topic and duration alone or a request to create or resume a researched documentary with independent scene review before production, layered GPT Image assets, Three.js cinematography, scoring to picture, SFX against the scored cut and independent final reviews.
---

# Documentary production

For a production brief, execute the [master prompt](../../../MASTER_PROMPT.md) through delivery using the supplied topic and duration. Follow `AGENTS.md` and [production](../../../docs/production.md) from the repository root. When duration is omitted, default to 20 minutes in English for adults watching a 16:9 TV. Respect the brief and requested stopping point.

- Apply the [model routing policy](../../../AGENTS.md#assign-models-before-production). Verify `python -m studio routes` before assigning work. Use Astra 6.3 for the entire script and all rewrites through story_editor, plus detailed scene planning and independent plan review. Keep routine work on the named Terra or Luna profiles. Pass compact, role-specific inputs. Use `python -m studio dispatch PROJECT` after clearance and `--shot ID` for targeted repairs.
- Set MINUTES to the requested runtime in minutes. Start with `python -m studio init projects/SLUG --topic "TOPIC" --minutes "$MINUTES"` or inspect the existing project and run `python -m studio status projects/SLUG`.
- After research, script and section narration, have scene_director select individual techniques from the [full pyramid](../../../studio/pyramid.json). Submit the [scene plan](../../../docs/direction.md) to a separate scene_director_reviewer. Process returns with the techniques seal, route corrections to the director, then repeat review until every scene passes. Require `python -m studio clearance PROJECT` before production.
- Apply [documentary-motion](../documentary-motion/SKILL.md) for 2D and [documentary-three](../documentary-three/SKILL.md) for spatial staging and inspection. Use the approved [visual plan](../../../docs/visuals.md). Follow [the motion guide](../../../docs/motion.md) to delegate 2D style, composition and animation separately, and Three.js staging, lighting and camera direction separately. Let the artists request GPT Image props and reference edits themselves.
- Assemble moving scenes and narration with the picture command. Have music_marker watch every scene before scoring. Then preview the scored film and have sfx_marker watch every scene with the score before placing sounds. Use only OpenGameArt.org for music and effects. Follow [sound](../../../docs/sound.md). Never simulate playback.
- Use [independent final review](../../../docs/review.md) after export. Route timecoded changes to the correct artists, including camera and lighting. Rebuild downstream cuts and repeat verification. Only a current successful `python -m studio verify PROJECT` permits a final quality pass.
- Report the last verified stage and any missing inputs or listening checks. No generation during setup or planning. Keep secrets in the environment and production files local. Do not publish without authorization.
