---
name: documentary
description: Create or resume a researched, narrated documentary for TV or YouTube using separate Codex roles, music-first spotting, timed visual techniques, on-demand icons and verified exports. Use for full productions or a specific documentary stage.
---

# Documentary production

Work from the repository root. Follow `AGENTS.md` and [the project contract](../../../docs/production.md). Identify the requested topic, language, duration, audience, supplied sources and production stage. Default to a 20-minute, English-language 16:9 documentary for adults 35+ watching on TV. Respect user changes.

- For a new production, use `python -m studio init projects/SLUG --topic "TOPIC" --minutes 20`. Save the brief and sources there. For an existing production inspect `film.json`, decisions and `python -m studio status projects/SLUG` before resuming.
- Read only the guides and role files needed for the current stage. Use the distinct specialist roles as directed in `AGENTS.md`. Keep sound work ordered. Music precedes SFX, which precede visual technique selection. Handoff details are in [sound](../../../docs/sound.md) and [visuals](../../../docs/visuals.md).
- For a full production, run [independent final review](../../../docs/review.md) after export. Four separate reviewers watch or listen to the actual encoded result. Send timecoded defects back to the original specialists, re-export and repeat verification. Only a current successful `python -m studio verify PROJECT` permits a final quality pass. Leave unperformed checks pending.
- Stop at the stage requested. Planning, setup and validation require no paid calls or generated art. During production only fulfil missing, approved scene requests. Never ask for keys in chat.
- Report the last verified stage, available files, checks run, missing rights or inputs and next actionable step. Provide cue sheets if the editor wants to source music or effects personally. Do not publish the film without authorization.
