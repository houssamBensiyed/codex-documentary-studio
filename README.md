# Codex Documentary Studio

A production workflow for researched YouTube documentaries made for TV viewing. The default brief is a 20-minute English-language film for adults 35 and older.

**Every scene gets an independent review before production.** The scene director chooses from the [complete pyramid](studio/pyramid.json) with 12 categories, 63 groups and 276 technique entries. The reviewer returns unsuitable scenes with a specific fix and a way to check it. A pending or rejected scene blocks visual production.

After approval, the visual team builds the shots. The music specialist watches the narrated picture cut. The effects specialist then watches the same cut with its score. Each records what happens on screen and why their choice belongs there.

## Start in Codex

Open this repository at its root. Paste the prompt below and change the subject.

> $documentary Create a 20-minute documentary about the Berlin Airlift for adults watching on TV. Use separate agents in AGENTS.md. After narration, have the scene director use the full pyramid. Have an independent reviewer return weak scenes for correction and approve the revised plan before production. Make original Vox-inspired 2D explanations and fern-inspired Three.js scenes where they clarify the story. Let the motion artists generate and separate GPT Image props when needed. Have music watch the narrated picture and SFX watch the scored version. Send final review findings back to the workers and check the revised cut. Keep the production local.

For a planning pass, add “Stop at the timed draft. Make no media provider calls.” For a continuation, give the production folder and the stage you want to revisit.

## Installation

Use Python 3.11+, FFmpeg with libx264 and AAC, and ffprobe. The optional Three.js renderer uses Node.js 20+, npm and a local Chromium browser. Run these commands from the repository root on macOS or Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m studio pyramid
python -m studio check examples/harbour
python -m unittest discover -s tests -v
npm ci
npm test
```

The [30-second example](examples/harbour) is a fictional ticket puzzle. It contains text only. After installation the checks run offline without generating any artwork. Use `python -m studio --help` for all commands.

## The 20 specialist roles

| Stage | Who owns it | Result |
| --- | --- | --- |
| Research and narration | researcher → story_editor → narrator | Evidence, timed sections and individual male voice takes |
| Scene direction | scene_director | Script objectives, evidence, individual techniques, spoken cues and cuts |
| Before production | scene_director_reviewer | Independent decisions, timecoded corrections for the director and rechecks |
| 2D | style_2d → frame_2d → motion_2d | Typography and colors, composed layers, then animation |
| Three.js | motion_3d → lighting_3d and camera_3d → motion_3d | Staged geometry, lights, camera movement, focus and depth of field, integrated render |
| Archive | footage_assignator | Verified footage and evidence |
| Assembly | finishing_editor | `Picture.mp4` with narration |
| Music | music_marker | Scored picture, cue comparisons and `Scored.mp4` |
| Sound effects | sfx_marker | Effects tied to visible events and the approved score |
| Export | finishing_editor | 1080p mixed and voice-only cuts, chapters, subtitles and source records |
| Review | music_reviewer, sfx_reviewer, motion_2d_reviewer, motion_3d_reviewer, cinematography_reviewer | Independent playback, timecoded repairs and rechecks |

[AGENTS.md](AGENTS.md) coordinates the [agent profiles](.codex/agents) and [documentary skill](.agents/skills/documentary/SKILL.md). Codex delegates the work. The CLI renders and validates the handoffs. It cannot independently establish that a person or model watched a film.

## Production guides

- [Production and delivery](docs/production.md) gives the command sequence and guidance for existing projects.
- [Scene direction and review](docs/direction.md) shows how to submit a plan, return unsuitable scenes and check the corrections.
- [Visual direction](docs/visuals.md) explains how to choose a technique for each beat.
- [Motion and artwork](docs/motion.md) shows a satchel with separate moving pieces, 2D frame and animation files, and a Three.js lighting and camera setup.
- [Music and effects](docs/sound.md) covers watching each scene, Pixabay searches, auditioning and dialogue clarity.
- [Independent final review](docs/review.md) covers playback, visual defects, lighting and lens checks, corrections and approval.

## Services and privacy

The explicit `voice` command sends one section and its direction per request to Gemini 3.8 Flash TTS using `GEMINI_API_KEY`. Visual artists can use the available GPT Image tool during production. The optional `artwork --generate` path uses `OPENAI_API_KEY` and sends prompts with scene context, plus the parent PNG for each edit. Provider costs and quota depend on the account. Plain `artwork` lists tasks locally.

Keep credentials in an environment secret manager. Keep productions in ignored `projects/` directories. Download only authorized media and record license evidence. No stock library, generated art, API responses or completed film is included.

The original process drew on [Moh4696's cinematic skill](https://github.com/Moh4696/cinematic-skill). This repository includes its own instructions and needs no extra skill installation.
