# From question to delivery

Read [AGENTS.md](../AGENTS.md) for ownership. Commands below assume a project path stored in the shell variable `P`. See [the example plans](../examples/harbour) for complete JSON files.

## Delegate economically

Use the [role policy](../AGENTS.md#assign-models-before-production). The scene runtime uses the live local Codex app-server catalog and fresh threads. Run `python -m studio routes --live` to inspect eligibility. The launcher pins `gpt-6.3-astra`. Model calls incur real cost and worker speed depends on sampled latency.

## 1. Create a production

```sh
P=projects/airlift
python -m studio init "$P" --topic "The Berlin Airlift" --minutes 20
```

Keep original research and every media file within the production folder. Preserve the sources behind a claim even if it is later cut. Record the publication, archive identifier or page number, access date and relevant passage. Distinguish documented fact, inference and unresolved accounts. Passage-level citations belong in `research.md` and the section's `evidence` field.

## 2. Write for someone watching across a room

Give the verified research to `story_editor` on Astra 6.3. The writer owns the narrative structure, spoken text, delivery directions and revisions. Send performance notes back to the writer by section ID and preserve unchanged takes.

Start with a concrete observation that produces a question. In the first half minute establish the people, place, stakes and what the viewer will learn. Give a small answer early. Each return to the main question should add a fact that changes the likely answer. State the consequences in ordinary language. Give the ending enough time to distinguish what was proven from what remains uncertain.

For an airlift story, begin with what a household needed to survive the winter. Connect that need to the capacity of a plane, then to the number of landings and the effect of weather. Verify every quantity and use the same time period and units. Let the final comparison answer the original question.

- Budget roughly 125–140 words per spoken minute. Time pauses and evidence holds separately. Use the measured performance to set the final length.
- Use short sentences. Introduce a person by their role and repeat the name after a scene change. Write numbers as you want them pronounced.
- In `retention.md`, track time, viewer question, new evidence, answer and the next consequence. Highlight unresolved promises, avoid fabricated cliffhangers and cut recap that adds no information. Retention is proven by audience analytics after publication.
- Check the first minute with sound alone. Then view it muted. The narration should be understandable on its own and the pictures should teach something additional.

## 3. Time the script and generate narration

`film.json` contains `title`, `audience`, `illustration_style`, `target_seconds`, `fps` (24) and ordered `sections`. A 20-minute production is 1,200 seconds or 28,800 frames. Use seconds from the beginning. Adjacent intervals share one boundary and the end is exclusive. Use stable IDs beginning with a letter and containing only letters, digits, underscores or hyphens.

Each section includes `id`, `start`, `end`, `text`, `direction`, `tone`, `intensity` and `evidence`. The first section requires a `chapter` title. Give later chapter openings titles too. Choose intensity from `low`, `moderate`, `action` and `climax` according to documented events. A sad or important fact alone does not justify a dramatic arrangement.

Use at least two separately speakable sections. Each direction should describe the listener's experience and a specific delivery choice, such as “A measured discovery. Pause after the place name and soften the final sentence.” The configured male narrator is Charon, using only `gemini-3.8-flash-tts`. Set `GEMINI_API_KEY` through the environment before requesting audio.

```sh
python -m studio voice "$P" --only S01
python -m studio voice "$P"
```

The second command requests only missing takes, one section per request. The cache key includes the spoken words, direction, voice and model. A quota or provider failure stops the run without changing providers. Resume with the same command when access is available. To redo a performance, revise that section's direction.

Listen for cadence, accents, names and omitted words. Record taken durations in `voice-review.md`. Move section boundaries or rewrite and regenerate an overlong take. The mixer never drops words to fit. A take occupying less than 60% of its slot needs a written `pause_reason` on that section.

## 4. Select techniques, build scenes and assemble picture

Run `python -m studio run "$P" mark` for Astra to write the timed draft. Follow the [scene reference skill](../.agents/skills/documentary-references/SKILL.md) for the scout and actual moving references. Run `python -m studio run "$P" plan` for Astra to produce final techniques including parts. Run `python -m studio run "$P" plan-review` for a separate read-only Astra review and automatic seal or corrections. Rerun plan and plan-review on returns.

After clearance, run `python -m studio run "$P" build`. The runtime creates worker-specific briefs, probes eligible Terra 6.1 and Luna 6 candidates with identical short timed read-only inference probes per effort, executes phases, validates results and writes ordered `shots.json`. Results are cached up to 24 hours for the same candidates. One candidate needs no probe. Run `python -m studio run "$P" review` for the actual visual-review packet and independent read-only Astra review with automatic submission. For returned shots, rerun build with repeated `--shot ID` flags, then review again. Keep playback and reference evidence available. Low-level commands support inspection and recovery. Hand-edited forms cannot clear without runtime records.

The project must be writable by the local Codex CLI. Model discovery and the ability to start a thread can differ. `routes --live` reports what is advertised. The launcher requests the exact Astra model, checks the thread response and rejects a failed turn or a reroute. An unavailable Astra role stays pending. It never falls back to a worker. The one-word speed probes measure elapsed response time and do not use a paid priority tier.

```sh
python -m studio run "$P" mark
python -m studio references "$P"
# Once public search terms and a budget are established, the scout collects and screens video.
python -m studio references "$P" --fetch --max-usd 0.25
python -m studio run "$P" plan
python -m studio run "$P" plan-review
python -m studio run "$P" build
python -m studio run "$P" review
```

Stop on any error. The sample budget is illustrative. Set it to the authorized ceiling. No automatic Apify calls are made by the launcher. A director or reviewer returns JSON through a read-only thread. Only implementation roles write output assets. The launcher records thread and turn IDs, role, model, speed selection, per-part tests and content bindings under `execution/` and in the review folders. The records guard against stale or mismatched work. They cannot prove playback or authenticate a project against someone able to rewrite all local files. Existing productions need a current plan run and independent review before building. Preserve the existing takes, licensed sources and reference cache.

Follow [the motion guide](motion.md), use licensed sources and GPT Image for missing artwork, and preserve provenance.

Every clip record needs `id`, project-relative `file`, `offset` in seconds, `source`, `license` and `review`. Document composite ingredients too. Each clip must supply at least `round(end * 24) - round(start * 24)` frames after its offset. Source audio is removed. Plan any essential synchronous sound in the later effects pass.

```sh
python -m studio picture "$P"
```

The command verifies required artwork, clip order and media length, then assembles the actual moving shots and voice as `out/Picture.mp4`. It creates the music specialist's per-scene form. The later exports copy this same video stream.

## 5. Screen the film twice for sound

Follow [the sound guide](sound.md). The music marker watches `Picture.mp4` before selecting tracks. Prepare `music.json`, audition against picture, complete the music viewing form and record sources.

```sh
python -m studio check "$P" --through music
python -m studio briefs "$P" --music-only
python -m studio sound-review "$P" music
# Stop here until sound_director_reviewer approves the printed form.
python -m studio seal "$P" music
python -m studio preview "$P"
```

Review `out/Scored.mp4` with all music and narration. Only then can the effects marker watch every scene, choose effects against the actual score, write `sfx.json` and complete the separate SFX viewing form.

```sh
python -m studio check "$P" --through sfx
python -m studio briefs "$P"
python -m studio sound-review "$P" sfx
# Stop here until sound_director_reviewer approves the printed form.
python -m studio seal "$P" sfx
python -m studio mix "$P"
```

`check` validates plans. `seal` records media and decision hashes. The viewing records establish which cut the observations refer to. Actual viewing remains a responsibility of the specialist.

### Existing productions

For projects created with the earlier sound-first workflow, retain the script, voice takes, licensed sources and usable finished shots. For each old treatment, replace free-form technique names with exact catalog entries, add objectives, source and continuity notes, timed choices, a visual alternative, an acceptance test and a spatial brief for each 3D shot as shown in the [example](../examples/harbour/techniques.json). Add scene queries and collect new references. Write a look for each beat. Run plan and plan-review for the migrated plan before rebuilding picture. Reassess the existing music against the narrated movie, seal it and run preview. Reassess effects against the scored movie. Re-render 3D shots with the current runner for a render record. Reuse only OpenGameArt cues with current source records and an audition comparison. Replace other cues before sealing. Old approvals cannot substitute for the two new screenings. The earlier `icons` command and technique-level `icons` list remain supported for compatibility. Use shot-level artwork for new props and parts.

## 6. Caption and export a review candidate

```sh
python -m studio status "$P"
python -m studio captions "$P"
python -m studio export "$P"
```

The first caption pass estimates timings by word count and writes `out/Draft.srt`. For release, align a `captions.json` array of `start`, `end` and `text` objects to actual spoken phrases. Preserve script wording. Use up to two lines of 42 characters each. Rerun captions and export for `out/English.srt`. Deliver subtitles alongside the video.

Export verifies the current picture, sound decisions and both viewing records. It keeps the conformed 1920 × 1080 picture at 24 fps, adds chapters, targets −16 LUFS and −2 dBTP with FFmpeg loudnorm, encodes AAC at 48 kHz and fully decodes both masters to check for errors. Measure final encoded loudness separately when a release requires a certified limit.

| Under `out/` | Use |
| --- | --- |
| `Film.mp4` | Full picture, narration, music and effects |
| `Voice-only.mp4` | Same picture with only narration |
| `music.csv`, `sfx.csv`, `shots.csv` | Timings, searches, selections and source checks |
| `score-preview.wav`, `mix.wav`, `narration.wav` | Listening references |
| `mix.json`, `mix-seconds.csv` | Summary and per-second measurements |
| `chapters.txt` | FFmetadata chapter timings |

Watch the actual masters at TV distance. Verify names and subtitles, cuts, disclosures, music continuity, mono playback and the final frame. Log which checks were performed in `delivery.md` along with any missing inputs. A successful encode alone is insufficient for release.

## 7. Inspect the exported result

Follow [independent final review](review.md). Use the current `reviews/<cut>/manifest.json` and the encoded `out/Film.mp4`. Once the reviewers return their forms, run `python -m studio verify "$P"`. Route timecoded corrections from `fixes.csv` to the workers. Repeat the required seals, re-export, and have the independent reviewers check the revision. A successful verdict applies only to the exact reviewed files.
