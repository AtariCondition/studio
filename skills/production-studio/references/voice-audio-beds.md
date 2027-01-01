# Voice lines → per-shot audio beds (dialogue placement)

Sync-sound shoot: every motion shot needs an audio bed (`draft_pair` = still sha + audio sha).
Dialogue comes from Jay's pre-generated character line files. This is the pipeline for turning
"one WAV per character with all lines" into one shot-length WAV per shot with each line landing
at the right second.

## Division of labour (what Jay does vs what the crew does)

- **Jay**: hands over the master line files + (ideally) a timecoded transcript; confirms the
  split list (line → clip, length); gives or approves a per-shot offset; listens and says
  "faster / later / shorter". He does not cut or pad audio by hand.
- **Crew**: slice, match, place, render, re-render.

## Inputs

- Master audio per character (e.g. `voice/<chr>/lines.wav`).
- **Timecoded transcript — ask for this first.** Any shape with start → end per line works:
  `[00:04.120 → 00:05.420] "Well, that's not how it is."` or an SRT. With it the slice is
  deterministic (no ASR guessing, no drift); ASR is only a fallback check.
- Shot list with dialogue lines (shot ids + quoted line as written in the script).

## Procedure

1. **Split** — cut each master at the transcript timecodes into per-line clips
   (`voice/<chr>/<line-id>.wav`), trimmed to the speech edges (no baked silence).
   Fallback without a transcript: silence detection (ffmpeg `silencedetect` / numpy) to find
   the cut points, then ASR each chunk and match it to the script lines in order.
2. **Match** — pair each clip with the shot whose script line it is (ASR match ≥80%), and keep
   the ASR text in the split list so Jay can eyeball it.
3. **Flag unmatched clips** — a line in the audio with no shot in the list is a question, not a drop: ask where it goes.

### Matching is text similarity only — and a miss is a missing-audio request (2026-12-31)

- `voice_bed.py match` uses `difflib.SequenceMatcher` on the strings (threshold 0.80). It is **character similarity, not
  semantics** — it tolerates punctuation, case and small word changes, but two lines that mean the same thing with
  different words (“LET'S GO! NOW!” vs “Let's go. Now get in the car.” = 0.44) do not match. When a recorded line
  differs from the script, mapping it to a beat is a **human judgment call** — state the mapping you chose and why.
- **A script change without a matching clip is a pull request for a missing audio file.** Never fudge a fuzzy match,
  never silently drop the line and never remap a used clip. Record it as a *missing-audio request*: the shot id, the
  exact line the script now has, the best score + candidate take(s) and the unused takes. `voice_bed.py` already puts
  this in `audio_plan.json` → `questions`; surface those questions to Jay (a short list in chat, or a
  `work/voice/<chr>/missing-audio.md` if a written log is wanted).
- **Resolution options** (Jay's call, one per item): point the shot at an existing take (`audio_ref` timecode / take id),
  record the missing line and re-run `match`, or change the line back in the script. Then re-run `match` — the request
  closes only when it leaves `questions`.
- Unused takes with no shot (alt reads, extra drafts) are listed the same way, as questions — keep them as alt takes,
  do not delete them.
- **Conforming after a script edit (the conform pass — propose it and wait for Jay's GA; it edits the record, not
  just prose).** The script is not the only place dialogue is quoted; an edited line is not conformed until every
  downstream copy agrees. After editing `writing/script/v001/script.md`:
  1. `breakdown.json` scene `cues` — update `text` on the existing cue id (ids are stable, never renumber — drop the surplus ids when an edit removes lines; gaps are harmless). A shot
     that gained lines gets NEW cues with the next free sequential `cuNNN` ids, inserted in script order inside the
     beat; fill `beat_id` + `script_ref` (`<scene>/shNNNN`). Rebuild `boards/dialogue_cues.csv` from the cues
     (`cue,speaker,text,scene,script_ref`).
  2. `breakdown.json` beat `note` fields — they quote the beat description (`#N Title: <description>`), so they
     carry the old dialogue too; regenerate the description part from the shot brief, keeping the `#N Title: ` prefix.
  3. `shot.json` `brief` for every affected shot — the brief is what the model reads; edit the quoted line in place
     and keep the `Camera: … Audio: … Notes: …` tail.
  4. `boards/shot_composer.csv` `brief` column (same brief text) and `writing/script/v001/shotlist-conformed.csv` —
     `description` = the brief up to ` Camera: `; `dialogue` = that shot's cues joined `" | "` as `speaker: text`
     (asset ids, script order).
  5. `assets/<chr>/asset.md` — a `- Lines:` field can quote an old line verbatim.
  6. `truthbook/breakdowns/<id>.yml` carries only assets/scenes/shots — no dialogue text — so a dialogue-only
     conform needs no new truthbook proposal and no canon change.
  7. Verify: `grep -rn '<old wording>' --include=*.json --include=*.csv --include=*.md --include=*.yml <project>`
     returns only titles you deliberately kept, then `ark/validate.py --level L1` and `tb.py doctor`. L1 passing does
     NOT prove the conform — the validator does not cross-check cue text against the script; the grep is the check.
  Shot/beat titles derived from an old line (e.g. a beat named after the line it used to carry) stay unless Jay
  renames them: mention them as leftovers, don't silently rewrite titles.
4. **Place** — per shot, choose a local offset (ms) for the line (e.g. 0.2 s after the cut, or
   1.0 s when the action beat lands later). Propose offsets from the scene description and let
   Jay approve or nudge. **Silence is computed, never baked into the clip**: leading silence =
   offset, trailing silence = shot length − offset − clip length.
5. **Render the bed** — write a shot-length WAV (silence or room tone) with the clip pasted at
   the offset. One WAV per shot, plus an `audio_plan.json`:
   `{shot, line_id, clip, offset_ms, shot_len_ms, source_sha}`.
6. **Re-render on change** — a pacing change is an edit to `offset_ms` / `shot_len_ms` and one
   command; never re-cut the master and never hand-edit in an audio editor (Oceanaudio etc.).
   Same non-destructive pattern as the PIL head blocks: the clip is the block, the timeline is
   the shot.

## Tool: `studio/tools/voice_bed.py` (built 2026-12-30, tested)

Three subcommands, ffmpeg + stdlib only, deterministic:

```bash
# 1) slice the master at transcript timecodes -> clips/c001.wav… + clips.json (mono 48k wav, 15 ms fades)
python3 tools/voice_bed.py slice --audio lines/voice_chr-mother.wav \
    --transcript lines/voice_chr-mother.srt --out work/voice/chr-mother/clips

# 2) match shot dialogue to clips (SequenceMatcher >= 0.80) -> audio_plan.json + questions
python3 tools/voice_bed.py match --clips work/voice/chr-mother/clips/clips.json \
    --shots shots_audio.json --out work/voice/chr-mother/audio_plan.json

# 3) render one shot-length bed WAV per shot (clip at offset, silence computed)
python3 tools/voice_bed.py render --plan work/voice/chr-mother/audio_plan.json \
    --out work/voice/chr-mother/beds
```

- `--transcript` accepts SRT, `[mm:ss.mmm → mm:ss.mmm] "text"` lines, or `start,end,text` CSV rows.
- `shots_audio.json` input: `[{"shot":"sh0102","shot_len_ms":2000,"line":"Well, that's not how it is.","offset_ms":200}]`
  (`line: null` → silent bed of the shot length; `offset_ms` optional, default 0).
- **Preferred shortcut (Jay 2026-12-30): reference the clip instead of retyping the line** — a shot may carry
  `"audio_ref": "master.wav@00:04.120"` (or just `"00:04.120"`). `match` then resolves the clip by exact
  start time (±50 ms) and skips fuzzy text matching; the file part must match the master in `clips.json`.
  `line` is optional when `audio_ref` is given. Unresolvable refs go to `questions` (never silently dropped).
- **Text shot list input**: `parse_shots --shotlist list.txt --out shots.json` reads lines like
  `0:04 [refstill *] CU she snears, "well that's what you think [aref judy.wav 0:23]" leaning forward.`
  (optional `[offset 0.3]` in seconds; `[aref …]` = `[audioref …]`; `[refstill X]` is kept as `refstill`;
  a quoted line becomes `line`, with the `[aref]` tag stripped out of it)
  → shot entries (length = next line's timecode − this one; last line uses `--default-len-ms`).
- `match` never silently drops: unmatched shot lines and unused clips are listed under `questions`.
- Verified on a synthetic master: clip lands exactly at the offset (silencedetect 0.202 s / 1.002 s),
  beds are exact shot length.

## Practical notes

- Keep shot-length decisions in the shot record / edit list so the bed script can read them
  (`shot.json` planned length or `handles_frames` once lengths are decided).
- A shot with no dialogue still needs a bed: padded silence or room tone (ARK motion requires a
  draft_pair with an audio sha).
- One clip serves one shot unless reuse is explicitly intended; if the same line is needed twice,
  note it in the plan rather than duplicating silently.

## Ad-hoc supplied audio (raw mp3, no transcript)

Jay sometimes hands over one raw TTS mp3 — all the character's lines in one file, plus improvised takes and
non-word noises at the tail. Same pipeline, no transcript: transcribe, split by energy, label, ledger.

1. **Copy** the file into `<project>-wip/voice/<chr>/` (the native-inputs copy is read-only cache; ARK
   `work/voice/<chr>/` is the slate/voice-bed work dir and stays untouched until then).
2. **Transcribe for timings** — local whisper is not installed in the gateway env; DeepInfra's
   OpenAI-compatible endpoint is cheap and returns word times:
   `POST https://api.deepinfra.com/v1/openai/audio/transcriptions` (Bearer `$DEEPINFRA_API_KEY`), multipart
   `file`, `model=openai/whisper-large-v3-turbo`, `response_format=verbose_json`,
   `timestamp_granularities[]=word` (and `=segment`). Word times often start a word late or drop the
   leading word of a clip — treat the per-clip text as a hint, not a transcript.
3. **Split by energy, not by the ASR**: decode to 16 kHz mono PCM (`ffmpeg -f s16le -`), RMS in 10 ms
   frames (`hop=160`), speech = `20*log10(rms) > -35 dB`; merge gaps < 0.25 s, drop runs < 0.12 s; pad
   ±60 ms when cutting; export 48 kHz mono WAVs via `ffmpeg -ss/-to`. The −35 dB threshold trims quiet
   lead-ins (leading syllable of a line can be cut) — say so, and re-slice at −45 dB if the full head of
   the line matters.
4. **Ledger** `clips.json` beside the clips:
   `{asset_id, source, clips:[{id:"chr-mother-v2-01", file:"clips/…wav", start, end, dur, text, type}]}` —
   one row per clip, the ASR words that fall inside its window as `text`, `type: "line" | "nonword"`.
5. **Non-word noises are coverage, not garbage.** Huffs, breaths, "huh? / uh… / oof" tails get their own
   `type:"nonword"` clips — Jay deliberately collects them as safety (they are the actor's own mouth for a
   breath under a line, or foley in post). Don't fold them into the nearest line, don't discard them;
   offer to formalize them as an efforts shelf if he wants them named for slating.
6. **Check the audio against the script** (`grep '^MOTHER:' writing/script/v001/script.md`). Lines in the
   audio that are not in the script draft (improvised takes, another draft) are drift to flag for
   reconciliation — never silently map them to shots or drop them.
7. **Measure levels** — `ffmpeg -i f -af loudnorm=print_format=summary -f null -` → integrated LUFS, true
   peak, LRA; report them. TTS masters often sit quiet (≈ −23 LUFS is quiet for VO); normalizing at bed
   time is free and does not need a re-cut.

## Filing stock sounds as an ARK voice run (`stock-sounds`)

When Jay says to put the non-word clips in as stock sounds the character can use ("efforts/foley bank"):

- Folder: `<project>/assets/<chr>/work/voice/<run_id>/` (same `r-<8hex>` id style as design runs).
- **ARK work-output grammar** applies to every file in a run dir:
  `<asset_id>_<step>[_<product>]_<run_id>[_<label>].<ext>` — and `<label>` is `[a-z0-9]+` only (no dashes).
  For `step: voice`, `product: stock-sounds`: `chr-mother_voice_stock-sounds_r-9c1d2e3f_01.wav` … `_07.wav`.
  A friendly name like `chr-mother_stock_01.wav` fails L1 ("violates the work output grammar"). The validator builds the expected base from the receipt's own `product` field, so the `product` slug in `run.json` must be identical to the token in the filenames — a receipt saying `press-conference-short` with files named `…_press-short_…` fails L1 on every output; pick one short slug and use it in both places.
- **Every file in the run dir must be listed in `run.json` `outputs`** — including the index ledger JSON;
  rename it into the grammar (`…_index.json`) and declare it with `kind: "data"`, else L1 says
  "undeclared file in run directory". A run dir with no `run.json` at all is an L1 error too.
- `run.json`: `scope:"asset"`, `asset_id`, `step:"voice"`, `product:"stock-sounds"`, `status:"completed"`,
  `provider`/`model`/`mode` describing the source (e.g. `jay-tts` / `external-audio` / `provided`),
  `recipe:{id,version}`, `prompt` (one line saying what the bank is), `params` (pad, threshold, min gap),
  `timing` with `sample_rate` (or `duration_sec`) — audio outputs with no timing figure fail L1 —
  `inputs:[{role:"source", sha256, slot_index:-1}]` (the master mp3),
  `outputs:[{path, sha256, bytes, kind:"audio"|"data"}]`.
- Add a `## Stock sounds` section to `assets/<chr>/asset.md`: folder path, the file range, the ids, and that
  the labels are by ear. Then `validate.py --level L1` must be clean.
- The loose wip ledger (`<project>-wip/voice/<chr>/clips.json`, ids like `chr-mother-v2-NN`) stays put; the
  stock clips keep a `source_clip` + start/end reference back to it. The line takes are not filed unless
  Jay asks.

## Filing line takes as an ARK voice run (`line-takes`) and building the shot plan

When Jay wants the recorded lines filed so "the line loads when the shot comes up" (not kept loose in the
wip folder):

- Same mechanics as `stock-sounds` below but `product: "line-takes"` — files
  `chr-mother_voice_line-takes_r-<id>_01.wav` … `_NN.wav` plus an index `…_index.json` (declare it `kind:
  "data"` in `outputs`), `run.json` with `step:"voice"`, `product:"line-takes"`, `inputs` = the master mp3.
  Add a `## Line takes` section to `assets/<chr>/asset.md` (folder, file range, ids). L1 clean before moving on.
- The voice-bed work dir is `<project>/work/voice/<chr>/` (project-root `work/` — plain working files, not
  ARK; L1 stays clean). Put there:
  - `clips.json` in the shape `voice_bed.py` reads: `{asset_id, audio, clips:[{id, file, dur_s, text,
    start, end}]}`. The tool reads **`dur_s`**, not the wip ledger's `dur` — convert from the index; `file`
    must resolve to the ARK wav.
  - `shots_audio.json`: one entry per shot that has a spoken line — find those shots from the shot records
    (`shot.json` `brief` mentioning a line, plus the script's `SPEAKER:` lines mapped to shot titles).
    `shot_len_ms` stays a placeholder (e.g. 2000) and `offset_ms` 200 until the edit sets lengths; re-run
    `match` after lengths are fixed.
  - `python3 studio/tools/voice_bed.py match --clips work/voice/<chr>/clips.json --shots
    work/voice/<chr>/shots_audio.json --out work/voice/<chr>/audio_plan.json` → `{shots, questions}`.
- **Per-clip ASR before matching.** Transcribe each clip ALONE (convert to 16 kHz mono wav, DeepInfra
  whisper-large-v3-turbo, ~1 s per clip) and put that text in `clips.json` — text derived from the whole
  master's word timestamps drops leading words ("…into your booster seat") and fails the ≥0.80 match. With
  clean per-clip text re-run `match`.
- **Script drift is a question, never a tool failure.** The recording is often a different/longer dialogue
  pass than the script: lines split across several takes ("Get in the car." + "Now get in the car. Get in
  the car." + "You can't use that thing at school."), the same line said twice as alternate takes, or
  wording not in the script at all ("Can't you just listen?", "Sit down, please, just sit.", "I just can't
  anymore."). `match` leaves those shots empty and lists every unused clip under `questions`. Report both
  lists to Jay with the near takes/durations and offer the two reconciliations — rewrite the script lines to
  to the recorded wording (draft for approval) or point each shot at its take with `audio_ref`: the clip's
  start time in the master — never force a sub-threshold fuzzy match and never drop an unused take.
- **Multi-line shots — supported (voice_bed 2026-12-31):** a shot entry may carry
  `"lines": [{"line": "...", "offset_ms": 200}, {"line": "...", "offset_ms": 2100}]` (each item may also use
  `audio_ref` instead of `line`). `match` writes one plan entry with `clips: [{line_id, line, clip,
  clip_dur_ms, offset_ms, match}, …]` (legacy top-level fields mirror the first clip); `render` builds one bed
  and mixes every clip at its own offset (`adelay` + `amix normalize=0`, bed trimmed to `shot_len_ms`).
  Verified: sh0013 (two takes at 200/2100 ms) and sh0020 (200/1400 ms) rendered 4.0 s / 3.5 s beds.
  A shot with one line keeps the legacy single-clip shape.
- **clips.json keys for voice_bed:** `id`, `file`, `start_s`, `end_s`, `dur_s`, `text` (note `start_s` not
  `start`; `dur_s` not `dur` — an index built with the ledger's `start`/`dur` names breaks `audio_ref`
  resolution (`KeyError start_s`) and `clip_dur_ms`). Build `work/voice/<chr>/clips.json` from the ARK
  `_index.json` with those keys.
- **ARK run-dir edit pitfall:** any later edit to a file inside `assets/<chr>/work/voice/<run_id>/` — even
  adding a field to the `_index.json` (e.g. per-clip ASR) — makes the receipt's `outputs[].sha256` / `bytes`
  stale and L1 fails with "bytes mismatch" / "sha256 mismatch". Recompute and rewrite those fields in
  `run.json` after the edit, then re-validate.

## Reconciling a drifted script to the recordings (Jay's default)

When the recording is a fuller / newer dialogue pass than the script draft, Jay's instruction is to
**update the script to the recordings** — not to re-record, and not to force the match.

1. Map the takes to beats in recorded order (the session follows shot order): transcript text + the beat
   descriptions, plus `grep '^MOTHER:' writing/script/v001/script.md` and the shot `brief`s for which shots
   carry a line.
2. Edit `writing/script/<rev>/script.md` IN PLACE (don't bump the revision unless he says so — the QM
   `dev-script` attest is keyed to `script_revision`): update BOTH the beat-description quote
   (`**N. Title** — Mom: "…"`) and every `SPEAKER:` line under it; add lines to beats that had none. Keep
   the beat title (shot titles reference it) unless Jay renames it.
3. Re-run `voice_bed.py match` against the new lines — it should collapse to nearly every shot matched.
   Whatever stays unmatched is a real question (e.g. a line that only exists fused inside another take).
4. Downstream copies of the old dialogue are NOT touched by the script edit: `breakdown.json`
   `cues[].text` + beat `note`s, `boards/dialogue_cues.csv`, `boards/shot_composer.csv`, the shot `brief`
   quotes, `shotlist-conformed.csv`, `asset.md` `Lines:`. Propose the conform pass and run it on Jay's GA —
   full checklist above (→ Conforming after a script edit). A dialogue-only conform needs no truthbook
   proposal: the breakdown batch holds no dialogue text.

## Auditing voice coverage for a section (act / sequence) — before saying "we have everything"

A `work/voice/<chr>/audio_plan.json` is a snapshot; it goes stale the moment the script or breakdown
changes. Never read an old plan as the state of a section.

1. **Rebuild `shots_audio.json` from the CURRENT breakdown cues**, not from memory: for each scene in the
   section, group `cues` by speaker → `script_ref` shot id, lines in cue order, `lines:[{line, offset_ms}]`
   with placeholder offsets (200 ms, +1500 ms per extra line) and a placeholder `shot_len_ms`; then re-run
   `voice_bed.py match` for EVERY speaker who has a plan. After a conform an old plan still shows the
   now-resolved unmatched line and is missing the shots the script has since given that character (a plan
   built before a conform listed one miss and skipped two shots).
2. **Coverage check per scene**: every speaker in `scenes[].cues` needs a matched clip in their plan for
   each cue's shot; a speaker with no voice run at all (a voice-only character with no recording) is a
   gap, not a pass. Unmatched lines come from the plan's `questions` (mirror them in `missing-audio.md`).
3. **Asset check per scene**: for each id in `requirements.cast|props|locations`, the asset is ready if it
   has a published design still OR its `asset.md` Stills section says "no reference plate by design —
   text-only" (grep that phrase — it is the record of the decision; no plate is not a gap). An asset with
   neither is open.
4. **An unused clip is a placement question before it is an alternate.** Read the beat descriptions around that
   character: a leftover from `match` often belongs to a beat that has no dialogue yet. Do not report a section
   as covered while a leftover line fits an empty beat's action (→ Placing an unused take).
5. Report the gaps as a short list (one line each, with the proposed resolution) — not a wall of counts.

## A new character with no script lines yet (coverage recordings)

When Jay drops a new character's line file for someone the script doesn't speak for yet, run the same load
pipeline (slice by energy → per-clip ASR → `line-takes` ARK run → `asset.md` section → `work/voice/<chr>/clips.json`)
and expect **zero matches**: every take is new dialogue, so `match` has nothing to compare against.

1. **Propose the beat mapping from take order, then wait for confirmation.** The session is recorded in shot
   order, so lay the takes against the beat descriptions of the act the character belongs to (beat N → lines in
   the order recorded) and list it for Jay to confirm. Only after he confirms run the conform — this is the same
   GA gate as any script edit; don't write new cues unprompted.
2. **Speaker tag = the asset's short uppercase name** (`chr-admom` → `ADMOM:`, like `JOCK:`/`MOTHER:`). New cues
   take the next free `cuNNN` ids, inserted in script order inside the beat; shots may get two lines each (use
   `"lines": [...]` with placeholder offsets in `shots_audio.json`).
3. **Extra takes are deliberate coverage.** Jay records lines for background mixing and one-off comments — an
   exclamation like "Ah!" that fits no cue is not a missing-audio problem and not garbage: leave it unassigned,
   list it under `work/voice/<chr>/missing-audio.md` as unclaimed coverage (reaction / background), and never
   force it into a beat to make the match look complete.
4. Conform the same downstream copies as any script edit (cues, beat notes, shot briefs, `shot_composer.csv`,
   `shotlist-conformed.csv`, `dialogue_cues.csv`) and finish on `validate.py --level L1` clean.

## Long-take speech used as a background bed (coverage, not per-beat lines)

A recording can be a continuous speech (press conference, TV/radio broadcast, one-take address)
rather than a list of scripted lines. Do not slice it into per-beat lines to chase the script's
quoted snippets — those snippets were placeholders. The recording is a **bed under the whole scene**
(the TV/radio in the room), and the edit picks from it.

1. **Ask before mapping when it's a speech.** A 40–60 s take with 15+ consecutive sentences is
   coverage; confirm the intent (what plays, where it sits) instead of proposing a beat-by-beat cut.
   Jay's usual shape: the take runs in the background while the character moves through the space
   (settling in, picking up a mess, looking at mail), and one named line lands on a named beat
   ("the $1,000 fine line is going while she looks at her bills").
2. **Map by anchors, in recorded order.** Put takes 01..N across the beats where the broadcast plays;
   the anchor line Jay named pins its take to that beat. Beats that had no dialogue can take a line
   from the bed (the shot's audio note becomes `Room tone + <SPEAKER> VO`).
3. **Write the script/beat note as coverage:** "a long take for coverage, running under the scene —
   not all of it is read through; cut in the edit; <anchor line> lands on beat N".
4. **Drop scripted lines the recording doesn't have** (they were placeholders) and remove their cues;
   drop the surplus cue ids (ids are stable, gaps are harmless), or reuse a dropped id for a new line in the same beat.
5. **Lines the script has that this recording doesn't** stay open as missing-audio items — check
   whether they belong to another speaker (a reporter's question is not in the governor's file).
6. **Flag any spoken fact that conflicts with canon** (an age range, a number, a name): record it on
   `work/voice/<chr>/missing-audio.md` and ask Jay which wins — never silently rewrite canon or
   quietly keep the old number. **Satire exception (Jay):** a mismatch between the recording and the
   real-world statute / news text is NOT a question to raise — "stop bothering me about the law. this is
   a satire." Align canon to what the recording says (propose + approve a superseding fact by id, e.g.
   `law-ab435` → "teens up to 16 years old") and drop the conflict line from `missing-audio.md`.
   In-world canon facts (a character's age, the fine amount) still get the question.

**Two voice runs for one character (pitfall).** Build `clips.json` from every run index (promo +
press conference), giving each run its own id prefix. `match` scores text only, so a line whose text
exists in both runs can land on the wrong run's clip — read the plan back and confirm every clip id
belongs to the expected run. An "unused clip" question right after you typed the line list usually
means a line was clobbered (a copy/paste overwrote one entry), not a real spare take.

## Superseding a voice run when a shorter edit arrives

Jay sometimes re-edits a recording himself (a shorter cut of the same speech) and asks you to re-evaluate.

1. Slice the new master the same way (energy split → per-clip ASR → RMS/intensity band) and file it as its OWN
   run dir with its own `product` slug (e.g. `press-short`); the slug must match the filenames (pitfall above).
   Never overwrite or delete the earlier run — leave it in ARK and mark it superseded in the index and
   `missing-audio.md` ("superseded: not used by cues").
2. Re-run the conform (→ Conforming after a script edit) against the new segments: rewrite the beats' script
   text and rebuild the scene's cues, briefs, beat notes, `dialogue_cues.csv`, `shot_composer.csv`,
   `shotlist-conformed.csv`. A segment of the new cut can bundle two lines the script carried separately
   (the fine amount + "law enforcement will be on the lookout") — the shot takes the whole clip as its one
   line and the script line becomes the segment's full text.
3. Rebuild `work/voice/<chr>/clips.json` from the CURRENT runs only (new run + the other live runs such as
   promo). Leaving the superseded run in gives duplicate text and `match` can pick the wrong clip.
4. Re-run `voice_bed.py match`, update `missing-audio.md` (superseded run, still-open missing lines for other
   speakers, any canon conflict the new wording creates), then `ark/validate.py --level L1` clean.

## A line that only exists fused inside another take — slice it

- Before asking for a re-record, **grep every voice index for the phrase** (`work/voice/*/*_index.json`, regex like `let'?s go|time to go|go now|come on`): the line is often already on tape as the head or tail of a neighbouring take (chr-mother take-01 "…school. Let's go, now." 1.34–2.06 s; take-03 opens "Let's go.").
- Offer the occurrences, let Jay pick ("take it from the tail"); word-level times from DeepInfra whisper (`verbose_json` + `timestamp_granularities[]=word`) make the cut exact.
- File the slice as its OWN ARK voice run — `product: "line-slice"`, `provider: "local-ffmpeg"`, `mode: "post"`, `inputs` = parent clip sha256, `params: {start_s, fade_in_s: 0.015, fade_out_s: 0.015}`. Never edit the line-takes run in place (its receipt sha goes stale). Add the clip to `work/voice/<chr>/clips.json` (`id`, `file`, `start_s`, `end_s`, `dur_s`, `text`), re-run `match`, clear it in `missing-audio.md`, L1 clean.
- Leave the parent take unchanged — the slice is an extra clip; the full take still serves its own shot.

## Cutting a character (Jay: "no reporter")

Remove the cue from `breakdown.json` (drop the id, don't renumber), reword the beat description + note, the shot `brief`, `shot_composer.csv` / `shotlist-conformed.csv` / `dialogue_cues.csv`, drop the asset id from the scene's `requirements.cast`, clear the line from that character's `missing-audio.md`, and mark the asset `asset.md` "Cut from the film (<date>, Jay)" — keep the asset record, don't delete it. L1 clean.

## Video model audio — LTX notes (voice consistency)

- **Inside one generation**: LTX-2.5 multi-shot prompts (2–4 shots per generation) hold voice,
  character and lighting across the cuts of that clip — it is one sampling run.
- **Across separate generations**: no native guarantee; voice drifts the way faces do. Documented
  fixes: reference-audio conditioning (ID-LoRA, ~5 s reference clip, LTX-2.3) or a trained LoRA
  (2.5). Both are extra work.
- **Practical route for this studio**: supply the dialogue track (TTS / cloned per-character
  voice — consistent by construction) and run LTX audio-to-video (A2V) so lip sync follows your
  track. That is what the per-shot bed above is for. Only lean on LTX-generated dialogue inside
  clustered multi-shot chunks where cross-chunk identity is not needed.
- LTX-2.5 also keeps a voice consistent across cuts **within** one multi-shot clip, and an
  audio-to-video clip can be driven from a recording you supply — the two facts that make the
  "TTS track + A2V" plan safe.

## Placing an unused take — scene logic, not the matcher or recording order

`voice_bed.py match` compares text only, and `questions` calls every unused clip a spare. Before calling one an
alternate or reporting a section covered:

1. **Read the beats of that stretch of the scene.** A line names an action: "Sit down." answers a kid bouncing
   around the back seat before the cop lights — not the strap-in beat where recording order happened to put it.
2. **Look for a beat with no dialogue yet.** An unused line that fits an empty beat is a placement to fix, not an
   alternate to bank. Jay reads a leftover line as belonging to its beat and corrects "unused alternates" at once.
3. **Also re-check where you did put it.** A line assigned by take order can sit in a beat whose action doesn't
   motivate it; the move usually empties the old beat's dialogue to the one line that really belongs there.
4. **Re-placement is the conform pass on both beats:** script beat-description quote + `SPEAKER:` line moved;
   the cue keeps its id but takes the new `beat_id` + `script_ref` and is re-inserted in the scene `cues` array in
   script order; beat notes, shot `brief`s, `shot_composer.csv`, `shotlist-conformed.csv`, `dialogue_cues.csv`
   regenerated; re-run `match`; `ark/validate.py --level L1` clean. The new beat takes the best-fitting take (the
   shout for the back-seat beat) and the others stay alternates.

- **Duplicate takes are the actor's intensity range, not duplicates.** Jay (on-set practice): keep the calm
  read AND the shout; you decide in the edit which the cut needs — and parents escalate line after line when
  the kid isn't listening. So never discard a repeated line: label each take with a level band (measure per-clip
  RMS/peak: tertiles of the session → calm / raised / shout, store in the index as `rms_db`, `peak_db`,
  `intensity`), list alternates beside the matched take, and choose per shot by the escalation the scene wants.
