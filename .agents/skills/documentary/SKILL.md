---
name: documentary
description: Use for a topic and duration alone or a request to create or resume a researched documentary with independent scene review before production, layered GPT Image assets, Three.js cinematography, scoring to picture, SFX against the scored cut and independent final reviews.
---

# Documentary production

For a production brief, execute the [master prompt](../../../MASTER_PROMPT.md) through delivery using the supplied topic and duration. Follow `AGENTS.md` and [production](../../../docs/production.md) from the repository root. When duration is omitted, default to 20 minutes in English for adults watching a 16:9 TV. Respect the brief and requested stopping point.

- Apply the [model routing policy](../../../AGENTS.md#assign-models-before-production). Verify live eligibility with `python -m studio routes --live`. Use Astra 6.3 for the entire script and all rewrites through story_editor, plus detailed scene planning, independent plan review, completed-shot comparison and independent sound selection review. Keep routine work on the named Terra or Luna profiles. Pass compact, role-specific inputs. Use the runtime build and review commands for scene execution and targeted repairs.
- Set MINUTES to the requested runtime in minutes. Start with `python -m studio init projects/SLUG --topic "TOPIC" --minutes "$MINUTES"` or inspect the existing project and run `python -m studio status projects/SLUG`.
- After research, script and narration, run `python -m studio run PROJECT mark`, follow the [reference skill](../documentary-references/SKILL.md), then run `python -m studio run PROJECT plan` and `python -m studio run PROJECT plan-review`. On returns repeat plan and plan-review. The runtime launches independent read-only Astra review and seals or returns corrections.
- After clearance run `python -m studio run PROJECT build`, then `python -m studio run PROJECT review`. For returns repeat build with `--shot ID` for each affected shot, then review. The runtime dispatches workers, validates and integrates shots and submits independent visual review. Actual playback remains required.

- Assemble moving scenes and narration with the picture command. Have music_marker watch every scene before scoring. Then preview the scored film and have sfx_marker watch every scene with the score before placing sounds. Use only OpenGameArt.org for music and effects. Follow [sound](../../../docs/sound.md). Run sound-review for music and again for sfx. Get independent Astra approval before each seal. Never simulate playback.
- Use [independent final review](../../../docs/review.md) after export. Route timecoded changes to the correct artists, including camera and lighting. Rebuild downstream cuts and repeat verification. Only a current successful `python -m studio verify PROJECT` permits a final quality pass.
- Report the last verified stage and any missing inputs or listening checks. No generation during setup or planning. Keep secrets in the environment and production files local. Do not publish without authorization.
