# Codex Documentary Studio

A reusable Codex project for researching, writing, scoring and editing a documentary. Give Codex a topic or resume a local production. The default brief is a 20-minute English-language YouTube film for adults watching on a TV.

**The score comes first after narration.** Compare music under the actual voice, listen to the transitions, then place sound effects. The picture team receives a timed script and sound decisions. After export, independent reviewers inspect the actual 1080p film, send timecoded repairs to the original specialists and check the revised cut.

## Start in Codex

Open the repository root in Codex. Use the project skill and explicitly request separate agents. For example, paste this prompt and change the topic.

> $documentary Create a 20-minute history documentary about the Berlin Airlift for adults 35+ watching on TV. Use separate agents in the order in AGENTS.md. Explain how a city stayed supplied through one winter. Verify the opening question and its answer. Use a mature male narrator, a continuous understated score, precise effects, animated maps and clearly labelled 3D reconstructions where useful. Generate icons only for scenes that request them. Have the independent reviewers play the final cut. Route any fixes to the workers and repeat verification after edits. Keep the production local and report any unavailable sources or listening checks.

For a free planning pass, add “Stop after research and a timed draft. Do not call any media providers.” For a continuation, give Codex the path under `projects/` and the stage you want it to revisit.

## Install and check

Use Python 3.11 or newer, FFmpeg with libx264 and AAC, and ffprobe on the system path. Blender 4.3 is optional for 3D work. These commands run from the repository root on macOS or Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m studio check examples/harbour
python -m unittest discover -s tests -v
```

The [30-second example](examples/harbour) is a fictional ticket puzzle. It demonstrates timing, an overlapping score transition, a deliberate rest, a sound tied to a cue and three picture treatments. It contains only text. Validation and tests need no credentials, network requests or generated pictures once dependencies are installed.

To start manually, create a new directory once and tell Codex to continue there.

```sh
python -m studio init projects/airlift --topic "The Berlin Airlift" --minutes 20
python -m studio status projects/airlift
python -m studio --help
```

## Who does what

| Order | Codex roles | Handoff |
| --- | --- | --- |
| 1 | researcher → story_editor → narrator | Verifiable claims, timed sections, retention review and individual male voice takes |
| 2 | music_marker | Tone map, Pixabay searches, stereo and mono auditions, reviewed music and narration preview |
| 3 | sfx_marker | Effects attached to score cues and verified combined mix |
| 4 | technique_marker | One visual decision for every interval and a reason for each choice |
| 5 | icon_artist, only when requested | Scene-specific transparent AI artwork, generated during production and reused by prompt |
| 6 | motion_2d, motion_3d and footage_assignator in parallel | Original Vox-inspired explanations, fern-inspired spatial reconstructions and sourced evidence |
| 7 | finishing_editor | Two exported candidates, captions, chapter markers and source records |
| 8 | music_reviewer, sfx_reviewer, motion_2d_reviewer, motion_3d_reviewer | Independent playback, timecoded fixes to workers and rechecks on the new cut |

[AGENTS.md](AGENTS.md) coordinates the [15 specialist profiles](.codex/agents). The [documentary skill](.agents/skills/documentary/SKILL.md) is the entry point. Codex coordinates the work. The Python CLI validates decisions, handles media and records review states. It does not start agents by itself.

## Review a finished cut

`python -m studio export projects/airlift` prepares a versioned checklist for the actual movie. Reviewers compare music to every spoken beat, check transitions and effects and inspect animated shots in motion. The scanner highlights short audio gaps, mono loss, near-black frames, flashes and potential freezes. Every flagged moment requires an observation.

`python -m studio verify projects/airlift` writes the current verdict and a CSV of corrections for the workers. It fails while reviews are missing, stale or unresolved. The CLI cannot judge emotional fit or watch a film on its own. Codex needs playback access or an independent human review.

## Production guides

- [Production and delivery](docs/production.md) covers the script, timing, voice generation, handoffs and exports.
- [Music and effects](docs/sound.md) covers tone-by-tone searches, auditioning, swaps and speech clarity.
- [Independent final review](docs/review.md) covers playback, timecoded corrections, worker handoffs and approval.
- [Visual direction](docs/visuals.md) covers technique selection, artwork on demand, the map animator and Blender camera rig.

## Services and privacy

Only the explicit `voice` command sends each spoken section and direction to Gemini 3.8 Flash TTS using `GEMINI_API_KEY`. Set credentials through your environment's secret manager. Codex can use an available AI image tool for a requested icon. The optional `icons --generate` path sends pending icon prompts and scene context to an image API using `OPENAI_API_KEY`. Provider access, quota and charges depend on your account. The plain `icons` command only lists requests.

Pixabay discovery uses targeted search links and editorial review. Source media from authorized downloads, check each license and keep proof locally. The repository includes no stock collection, icon pack, secrets or completed film. Production directories under `projects/` are ignored by Git.

The original production process drew on [Moh4696's cinematic skill](https://github.com/Moh4696/cinematic-skill). This repository includes its own workflow and requires no additional skill installation.
