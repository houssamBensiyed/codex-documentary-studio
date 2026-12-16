# Codex Documentary Studio

A production workflow for researched YouTube documentaries made for TV viewing. The default brief is a 20-minute English-language film for adults 35 and older.

**Every scene gets an independent review before production.** The scene director chooses from the [complete pyramid](studio/pyramid.json) with 12 categories, 63 groups and 276 technique entries. The reviewer returns unsuitable scenes with a specific fix and a way to check it. A pending or rejected scene blocks visual production.

After approval, the visual team builds the shots. An independent Astra reviewer [compares each finished technique with its moving reference](docs/motion.md#independent-completed-shot-review). Returned shots go back to the named workers for correction and review before assembly. The music specialist watches the narrated picture cut. The effects specialist then watches the same cut with its score. Each records what happens on screen and why their choice belongs there.

## Model routing and design

Astra 6.3 writes the script and directs each scene at high reasoning effort for the visual plan. Separate Astra threads check the plan and the actual renders. Only eligible Terra 6.1 and Luna 6 workers build them. Each worker receives its assigned parts, exact settings and tests. Each review is tied to the files it checked.

Run `python -m studio routes --live` to inspect the local Codex app server without starting inference. The [production commands](docs/production.md) require the Codex CLI and model access. They launch real turns that consume quota. The first build times a short read-only probe on each eligible worker at each required effort. The winner is the fastest on that sample. Full task duration varies. The studio caches measurements for up to 24 hours and skips probes for a single candidate.

The [2D motion skill](.agents/skills/documentary-motion/SKILL.md) covers editorial layout, routes, quantitative graphics and reveal timing. The [Three.js skill](.agents/skills/documentary-three/SKILL.md) covers Fern-inspired reconstructions, real occlusion, staged geometry, lighting and camera motion. [Design sources](docs/design-sources.md) records the adaptations. The [scene reference skill](.agents/skills/documentary-references/SKILL.md) covers scene-specific Apify searches and includes [116 analyzed examples](.agents/skills/documentary-references/references/study.md). Music and effects come from OpenGameArt.org with separate search filters, audition tools and credit records.

## Start in Codex

Open the repository root in Codex and send just the topic and duration.

> The Berlin Airlift, 12 minutes

The [repository instructions](AGENTS.md) direct Codex to run the [master prompt](MASTER_PROMPT.md) with the specialist agents through final delivery. You can also use separate Topic and Duration lines. No skill tag is required. The requested duration overrides the 20-minute default. Production requires the tools, provider access and independent playback described below.

For a planning pass, add “Stop at the timed draft. Make no media provider calls.” For a continuation, give the production folder and the stage you want to revisit.

## Installation

Use Python 3.11+, FFmpeg with libx264, AAC and the drawtext filter for comparisons, and ffprobe. Projects with spatial scenes use the Three.js renderer with Node.js 20+, npm and a local Chromium browser. Run these commands from the repository root on macOS or Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m studio pyramid
python -m studio check examples/harbour
python -m unittest discover -s tests -v
npm ci
npm test
npm run render:3d -- examples/harbour V01 --check
python -m studio routes --live
```

The [30-second example](examples/harbour) is a fictional ticket puzzle. It contains text only. After installation the checks run offline without generating any artwork. Use `python -m studio --help` for all commands.

## The 24 specialist roles

| Stage | Who owns it | Result |
| --- | --- | --- |
| Research and narration | researcher → story_editor → narrator | Evidence, timed sections and individual male voice takes |
| Scene direction | scene_director | Script objectives, evidence, individual techniques, spoken cues and cuts |
| Visual studies | reference_scout → scene_director | Pinterest samples matched to each spoken cue and a detailed look plan |
| Components | component_designer | GPT Image masters, edits and named layers after approval |
| Sound selection | sound_director_reviewer | Independent Astra decisions before the music and SFX seals |
| Before production | scene_director_reviewer | Independent decisions, timecoded corrections for the director and rechecks |
| 2D | style_2d → frame_2d → motion_2d | Typography and colors, composed layers, then animation |
| Three.js | motion_3d → lighting_3d and camera_3d → motion_3d | Staged geometry, lights, camera movement, focus and depth of field, integrated render |
| Archive | footage_assignator | Verified footage and evidence |
| Completed shots | visual_reference_reviewer | Separate Astra assessment of every executed part, reference comparison, cut and repair |
| Assembly | finishing_editor | `Picture.mp4` with narration |
| Music | music_marker | Scored picture, cue comparisons and `Scored.mp4` |
| Sound effects | sfx_marker | Effects tied to visible events and the approved score |
| Export | finishing_editor | 1080p mixed and voice-only cuts, chapters, subtitles and source records |
| Review | music_reviewer, sfx_reviewer, motion_2d_reviewer, motion_3d_reviewer, cinematography_reviewer | Independent playback, timecoded repairs and rechecks |

[AGENTS.md](AGENTS.md) coordinates the [agent profiles](.codex/agents) and [documentary skill](.agents/skills/documentary/SKILL.md). The runtime launches the scene specialists and validates their handoffs. It cannot independently establish that a person or model watched a film.

## Production guides

- [Production and delivery](docs/production.md) gives the command sequence and guidance for existing projects.
- [Scene direction and review](docs/direction.md) shows how to submit a plan, return unsuitable scenes and check the corrections.
- [Visual direction](docs/visuals.md) explains how to choose a technique for each beat.
- [Motion and artwork](docs/motion.md) shows a satchel with separate moving pieces, 2D frame and animation files, and a Three.js lighting and camera setup.
- [Music and effects](docs/sound.md) covers watching each scene, OpenGameArt searches, auditioning and dialogue clarity.
- [Independent final review](docs/review.md) covers playback, visual defects, lighting and lens checks, corrections and approval.

## Services and privacy

The explicit `voice` command sends one section and its direction per request to Gemini 3.8 Flash TTS using `GEMINI_API_KEY`. After marking, `references --fetch` uses `APIFY_TOKEN` and an explicit per-batch `--max-usd` ceiling. It sends search terms and limits to the Apify actor, then samples Pinterest video streams. Review needs a current match for each scene. Use `component_designer` for GPT Image components during production. The optional `artwork --generate` path uses `OPENAI_API_KEY` and sends prompts with scene context, plus the parent PNG for each edit. Provider costs and quota depend on the account. Plain `artwork` lists tasks locally.

An explicit `find-audio` search sends the cue’s search terms and category to OpenGameArt. Keep credentials in an environment secret manager. Keep productions in ignored `projects/` directories. Download only authorized media and record license evidence. No stock library, generated art, API responses or completed film is included.

The original process drew on [Moh4696's cinematic skill](https://github.com/Moh4696/cinematic-skill). This repository includes its own instructions and needs no extra skill installation.
