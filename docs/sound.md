# Scoring the narrated cut and adding effects

The music marker answers one question for every passage. What changed for the viewer, and how should it feel? A soft sustained line can keep a question open while leaving room for names and dates. A change of instrumentation should signal a change of meaning.

## Watch the complete picture

The scene director, independent reviewer and visual team finish the picture first. Category 12 in the [scene plan](direction.md) records the intended sound. Judge that intention against the actual cut before committing cues and document any changes. Watch every scene of `out/Picture.mp4` with narration before searching for tracks. Check the timed script against visible movement, the exact moment a clue appears, and how much time the audience needs to read it. Mark the line where each feeling begins, what brings it to an end and what the next passage needs. Use specific tone names. The following searches are starting points. Add categories when the story needs them and omit unused ones.

| Story event | Intended tone | OpenGameArt music search | What to listen for |
| --- | --- | --- | --- |
| An unexplained detail appears | Mystery | [minimal mystery felt piano](https://opengameart.org/art-search-advanced?keys=felt+piano&field_art_type_tid%5B%5D=12) | A short unresolved phrase and wide spaces |
| A record provides a clue | Investigation | [subtle investigative pulse](https://opengameart.org/art-search-advanced?keys=investigative+pulse&field_art_type_tid%5B%5D=12) | Soft regular motion under a clear explanation |
| Place, dates and scale are introduced | Orientation | [neutral documentary ambient](https://opengameart.org/art-search-advanced?keys=documentary+ambient&field_art_type_tid%5B%5D=12) | Stable tonal bed with few attacks |
| A person makes a difficult choice | Intimacy | [warm sparse piano](https://opengameart.org/art-search-advanced?keys=sparse+piano&field_art_type_tid%5B%5D=12) | Close, human performance without a big melody |
| An answer is delayed | Suspense | [quiet suspense drone](https://opengameart.org/art-search-advanced?keys=suspense+drone&field_art_type_tid%5B%5D=12) | Gradual harmonic movement across the wait |
| Time is running out | Tension | [muted ticking pulse](https://opengameart.org/art-search-advanced?keys=ticking+pulse&field_art_type_tid%5B%5D=12) | Contained rhythm, no competing countdown effect |
| Familiar information becomes unsettling | Unease or dread | [eerie subtle ambient](https://opengameart.org/art-search-advanced?keys=subtle+ambient&field_art_type_tid%5B%5D=12) | Faint tonal instability without a jump scare |
| A documented danger becomes immediate | Fear or horror | [dark minimal soundscape](https://opengameart.org/art-search-advanced?keys=minimal+soundscape&field_art_type_tid%5B%5D=12) | Narrow texture and a restrained rise, especially around victims |
| People are moving under pressure | Urgency or action | [restrained percussive pulse](https://opengameart.org/art-search-advanced?keys=percussive+pulse&field_art_type_tid%5B%5D=12) | Controllable momentum that can stop on the exact consequence |
| An assumption proves false | Surprise or revelation | [soft discovery ambient](https://opengameart.org/art-search-advanced?keys=discovery+ambient&field_art_type_tid%5B%5D=12) | A change of chord or texture at the reveal |
| A loss becomes personal | Grief or remembrance | [sparse low cello](https://opengameart.org/art-search-advanced?keys=low+cello&field_art_type_tid%5B%5D=12) | Gentle sustained notes and a quiet ending |
| Danger recedes | Relief | [warm calm ambient](https://opengameart.org/art-search-advanced?keys=calm+ambient&field_art_type_tid%5B%5D=12) | A little more air without triumphal fanfare |
| The film returns to its opening question | Reflection | [minimal reflective piano](https://opengameart.org/art-search-advanced?keys=reflective+piano&field_art_type_tid%5B%5D=12) | A related opening motif with a settled ending |

Plan roughly 95–100% scored time. Carry a motif through adjacent beats while it still fits. Use different musical material for real narrative turns. Choose the quiet middle of a piece when an intro is empty or its ending swells. Keep room tone or a natural tail at an intentional rest. Never insert arbitrary filler just to pass a meter.

## Record each screening

The music form path is in `viewing/music.json` after `picture`. The SFX form path is in `viewing/sfx.json` after `preview`. Edit the file referenced by `form`, inside the production directory. Keep the cut ID and role. Each scene needs a distinct observation. For example, a music entry could read as follows.

```json
{
  "watched": true,
  "at": 18.42,
  "seen": "The route reaches the harbour but the passenger name is still blank.",
  "decision": "Carry the unresolved pulse under the question. Ease into the softer piano without a resolving chord.",
  "cues": ["M01", "M02"]
}
```

Use master seconds inside the scene. Include every intersecting cue ID in timeline order, including rests and both sides of a crossfade. In the SFX form list overlapping **effect** IDs. If a sound would duplicate the piano or obscure the word, describe that and use an empty array. Each effect in `sfx.json` also points to the active music cue. Watch the complete cut again if the screening changes. Marks remain pending without playback.

## Build the music sheet

Write a chronological array in `music.json`. Every row needs `id`, `start`, `end`, `category` and a scene-specific `why`. Use `category` of `rest` only for intentional unscored moments. Explain the word or event that earns the pause.

For music, add `search`, `instrumentation`, `energy` (low, moderate or high), `file` relative to the production, and `offset` in seconds inside that file. Record the title, tags and work page when known. Include `source`, `license` and `review` for every selected source. During planning the source fields may be blank. Fill the additional selection fields below before sealing. The excerpt runs from offset to offset plus the duration of the cue.

- Aim for a one- to two-second crossfade where the mood changes. Two musical cues require a 0.5 to 3 second overlap. For a deliberate shorter join or direct cut, record the exact audible motivation in `transition_reason` on the incoming cue. A zero-overlap edit gets a short de-click ramp. Avoid three-way overlaps. An explicit rest must adjoin its neighbors.
- Reject loud arrangements, prominent guitar, dramatic orchestras, trailer drops, busy percussion and competing vocals. Check the entire excerpt. A quiet file can still be emotionally wrong.
- An exceptional dramatic arrangement requires an `exception` explaining the action, the precise cut out and why a lighter alternative failed. Every overlapping spoken section must be marked `action` or `climax`. Keep the same speech protection. Never reclassify calm exposition to admit a track.
- A high-to-typical level difference over 9 dB requires replacement or a documented `swell_review`. Listen to the loudest phrase against the softest word it overlaps. The metadata filter and signal measurements cannot identify instruments reliably by ear.

Run `python -m studio briefs "$P" --music-only` to get `out/music.csv`. It includes narration, tone, time range, source in and out, reason, search link and a replacement column. If access is unavailable, hand the sheet to the editor. Store returned selections in the production and update the JSON. Regenerating the CSV overwrites edits, so keep the returned sheet separately.

## Compare candidates under speech

Use [OpenGameArt](https://opengameart.org/) for every selected track and effect. Keep terms short, usually one instrument or material and a mood or action. Before using either command, complete `watched`, `at` and a unique `seen` observation for every scene in the corresponding form and create the proposed cue. Final decisions and overlapping IDs are required at seal. The first uses the music category. The second uses sound effects.

```sh
python -m studio find-audio "$P" music M01
python -m studio find-audio "$P" sfx F01
```

The command sends only the search phrase and category. It lists up to six work pages and caches the list by query under `out/search/`. Use `--refresh` to repeat a search. Open the actual work pages. Check the original audio in the download, recording quality, duration, file variant and terms. Shortlist two plausible excerpts. If direct access fails, use the OpenGameArt links in the CSV, keep the cue pending and report the missing selection. Never invent a result, use a preview as the master, or switch libraries.

**At selection** fill out the additional fields on every active row in both files. Leave intentional music rests and omitted effects alone.

| Field | Required record |
| --- | --- |
| `source`, `title`, `creator` | HTTPS OpenGameArt work page under `/content/`, work name and credited author. Record the specific filename for a pack in the notes. |
| `license`, `license_file`, `credit` | Chosen terms and version, project-relative local copy of the work page or terms, and the credit line including required attribution and edits. Note acquisition date and any distribution limits. Verify the intended use. |
| `review` | The observed time, visible event, vocal or musical space and what actually worked in the selected excerpt. |
| `comparison` | Name the alternative and the specific audible difference that decided the choice. Compare an effect with leaving it out when silence is the better alternative. |

A seal binds the local evidence and audio bytes. A valid URL and a file alone cannot establish permission or listening. Include the credits from both CSVs in delivery.

**Selection test.** For music, compare emotional timing, tonal density under words, swells, loop seams, mono intelligibility and the tail into the next passage. For effects, compare the actual surface, source distance, onset frame, space between musical attacks and decay. Reject clipped, noisy or misleading options. Prefer an unobtrusive bed across adjacent related scenes. Keep the scene quiet when another sound would only repeat the music.

With the narrated picture available, compare at least two plausible tracks for a new motif when possible. The paths below are examples for a 19-second cue. Replace them with real files.

```sh
python -m studio inspect "$P/audio/option-a.mp3" --offset 12 --seconds 19
python -m studio audition "$P" M01 audio/option-a.mp3 --offset 12
python -m studio audition "$P" M01 audio/option-b.mp3 --offset 24
```

The command writes a synchronized MP4 audition, a stereo WAV, a mono fold-down and a report per option in `out/auditions/`. It leaves the plan unchanged. Keep the speaker level fixed. Check whether the cue anticipates a reveal too early, suggests triumph during a loss, distracts from names, disappears in mono or grows tiring. Log rejected choices in `music-notes.md`. Update the selected cue's file, offset, actual instruments, source and listening notes before sealing.

```sh
python -m studio sound-review "$P" music
# Stop here until sound_director_reviewer approves the printed form.
python -m studio seal "$P" music
python -m studio preview "$P"
```

Watch `out/Scored.mp4` across transitions, especially with quiet TV speakers. Record the exact preview reviewed. If you cannot play audio, label the listening review pending. Do not infer an audition from a successful command.

## Independent selection review for both passes

The marker runs `sound-review` after the relevant screening, OpenGameArt search, comparison and completed decisions. Every selected source must appear under its own category and search terms in the local `find-audio` results. Run two distinct auditions for each active cue with the final timing, trim and screening. One must use the selected source bytes and offset. The form lists the corresponding file stems under `auditions`. Keep both paths and the rejected option in the marker’s notes. If a search fails, leave the cue pending. Do not switch libraries.

Assign the printed form and those auditions to a separate **sound_director_reviewer on Astra 6.3**. Review adjacent transitions, the quietest words and both stereo and mono. Record the cue IDs, timing and reason in `fit`, what maintains interest or earns a rest in `retention`, and an intelligibility observation in `speech` for every scene. Set `decision` to `approve` with an empty `fix`, or `revise` with a time, change and retest. Leave unheard scenes pending. The marker makes the changes and re-submits. Cue, file, license or screening changes need a new review. The CLI checks records and hashes. It cannot authenticate the listener or replace the later independent master playback.

Aim for a continuous audible score with purposeful changes of instrumentation, rhythm and space. Mark contacts, room changes and accents across the film. Leave occasional gaps for vulnerable speech and avoid doubling musical attacks. The effects marker returns any music revision to music_marker for a new approval and scored screening.

## Place effects against the accepted score

The SFX specialist starts here. Watch every scene in `out/Scored.mp4` with narration and music. Match the exact visible contact frame to the nearest score attack. In each scene mark the physical event or change of location. Identify gaps between notes and consonants. Omit effects that duplicate the score or imply unsupported events. If nothing helps a passage, leave the score alone.

| Effect family | Search terms for OpenGameArt | Place it when |
| --- | --- | --- |
| Room and air | quiet interior room tone | A location change needs acoustic continuity |
| Exterior | distant harbour water light wind | The location is established and documented |
| Paper | single page turn soft desk | The viewer sees the relevant line uncovered |
| Mechanical | soft projector start | A projector is actually introduced |
| Human movement | distant footsteps stone | Distance or arrival matters to the story |
| Transition | gentle fabric movement | A motivated match cut needs a brief link |

Use `sfx.json` with `id`, `start`, `end`, `category`, `why`, `search`, `file`, `offset`, `source`, `license`, `review` and `music` set to the cue ID active at onset. Check both tracks across crossfades. An empty array is valid when no effects are warranted. Use `briefs` for `out/sfx.csv` and the music sheet together. After changing music, regenerate the preview and revisit affected effects.

```sh
python -m studio audition "$P" F01 audio/paper-a.wav --sfx
python -m studio audition "$P" F01 audio/paper-b.wav --offset 0.3 --sfx
python -m studio briefs "$P"
python -m studio sound-review "$P" sfx
# Stop here until sound_director_reviewer approves the printed form.
python -m studio seal "$P" sfx
python -m studio mix "$P"
```

Effects auditions use the current scored picture and the score-preview WAV with up to two seconds of context on each side. The candidate is mixed in before final speech ducking. Check the finished mix again after sealing. Neither audition mode edits the cue file.

## Read the mix report

The mixer normalizes each selected portion separately, reduces competing frequencies, applies gentle speech ducking and adds local correction where soft words lose clarity. Use optional `trim_db` between −3 and +3 on an individual cue for a measured adjustment. Recheck the transition and update all affected handoffs.

| Check | Project default | If it fails |
| --- | --- | --- |
| Timed music coverage | At least 95%, rests no longer than 5 seconds | Find a suitable passage or extend a compatible phrase |
| Music after mixing | At least 95% of runtime at or above −45 dBFS RMS in one-second windows, no more than five consecutive quiet windows | Inspect `quiet_seconds` and listen for hollow intros, fades or weak excerpts |
| Narrator over combined music and effects | Median lead 13–19 dB in active windows, minimum 10 dB | Inspect `masked_seconds`, remove a competing sound or change the excerpt |
| Source integrity | Full source duration, valid audio, at most 10% near-silence in music | Replace truncated downloads and long empty passages |

Meters describe the working mix before common peak scaling and final encoding. Active windows use voice RMS of at least −32 dBFS and combined background above −50 dBFS. The thresholds are practical defaults. Validate the result with real listeners, especially at low volume. Check each written cue against what is actually heard. Preserve any unresolved listening limitations in the delivery notes.

After export, the independent music and effects reviewers use [the final playback protocol](review.md). Give them the master, post-ducking `music-bed.wav` and `effects.wav`, the voice-only comparison and the accepted score preview. Check every join and every change of tone with the picture playing. Compare a suspect passage against its reference stem, then make the decision on the encoded film.
