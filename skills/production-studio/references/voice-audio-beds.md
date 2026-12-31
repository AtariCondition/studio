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
- **Conforming after a script edit:** the script is not the only place dialogue is quoted. After changing a line in
  `writing/script/v001/script.md` the same pass has to bring the downstream copies into line so the record does not
  contradict itself: `breakdown.json` → scene `cues` (cue_id/speaker/text/beat/script_ref),
  `truthbook/breakdowns/<id>.yml` (canon, tied to an approved proposal + `script_revision` — needs a new proposal to
  change), `boards/dialogue_cues.csv` and `boards/shot_composer.csv`, and any `shot.json` `brief` that quotes the line.
  Until then the validator passes but the cues still carry the old words and the voice match reads stale text.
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
  A friendly name like `chr-mother_stock_01.wav` fails L1 ("violates the work output grammar").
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
   `cues[].text`, `boards/dialogue_cues.csv`, the shot `brief` quotes. Flag them for a conform pass / new
   breakdown proposal — don't silently edit canon.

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

- **Duplicate takes are the actor's intensity range, not duplicates.** Jay (on-set practice): keep the calm
  read AND the shout; you decide in the edit which the cut needs — and parents escalate line after line when
  the kid isn't listening. So never discard a repeated line: label each take with a level band (measure per-clip
  RMS/peak: tertiles of the session → calm / raised / shout, store in the index as `rms_db`, `peak_db`,
  `intensity`), list alternates beside the matched take, and choose per shot by the escalation the scene wants.
