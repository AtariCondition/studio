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
3. **Flag unmatched clips** — a line in the audio with no shot in the list is a question, not a
   drop: ask where it goes.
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
