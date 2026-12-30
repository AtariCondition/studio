# Spreadsheet boards — a human-friendly pool + shot composer (round-trip with Jay)

Jay composes the shot list himself in a spreadsheet (Numbers/Excel) from a sorted, tagged media
pool — he does not want to go looking up ids. `studio/tools/media_pool.py` generates the boards
from the project's own data so the sheet never drifts from ARK/TRUTHBOOK.

## Where the boards sit in the pipeline

1. **Shot list first** — the breakdown's shots are only the beat seeds; the real shot list is Jay's
   composition pass and will be longer. He writes it (sheet or text) ordered by act/sequence → scene → shot.
2. **Stills next** — the approved still *is* the shot's frame; it is what conditions the video. One
   approved still per shot before any audio/video work.
3. **Audio bed per shot** (`voice_bed.py`), then **video** (still + bed → audio-to-video), then edit.

What Jay owes per shot is only: placement (which sequence/act), one or two lines of action, and the
line/`audio_ref` when it is a voice moment (be granular about audio timecodes — that is the only field
he has to look up). Ids, assets/refstills, prompts, slicing and beds are the crew's job. Anything that
does not resolve comes back as one short question list, never homework.

## Generate / refresh

```bash
cd /opt/data/projects/studio && python3 tools/media_pool.py --root /opt/data/projects/<slug>
# -> <root>/boards/{media_pool,shot_composer,dialogue_cues}.csv  (overwritten; re-run after any publish/breakdown change)
```

- **media_pool.csv** — every asset one row: `kind` (character|location|prop), `id`, `name`, `scenes`
  (from breakdown scene requirements), short `description` (first content lines of the asset.md
  section — physical for chr, description/look for loc, form/role for prp), `ref_status`
  (`approved vNNN` from `assets/<id>/publish/design/ref-sheet/<ver>/` or `pending`), `ref_path`.
  Sorted character → location → prop, then id. Voice-only assets (chr-reporter) show pending/no path.
  Also written as **one sheet per class** — `media_pool_characters.csv`, `media_pool_locations.csv`,
  `media_pool_props.csv` — because the class is already implied by the id prefix (`chr-`/`loc-`/`prp-`):
  never ask Jay to tag assets themselves; if he wants tabs, split from the prefix (no extra work for him).
- **shot_composer.csv** — one row per `sequences/sq*/shots/sh*/shot.json`: `sequence, shot, brief`
  and an auto `assets` column (cast;locations;props from `shot.json assets`, `;`-joined) prefilled +
  EMPTY columns for Jay: `refstill`, `line`, `audio_ref`, `offset_s`, `notes`
  (same vocabulary as `voice_bed.py`). Because `assets` is already on the row, `refstill` is optional —
  resolve refs from `assets` and only honour his override (`*` = shot's own still, or a specific id).
  He fills it in and returns the CSV.
- **dialogue_cues.csv** — every cue from breakdown scenes: `cue, speaker, text, scene, script_ref`.

## Accepted `refstill` / `audio_ref` values

- `refstill`: an asset id from media_pool (`chr-mother`, `loc-corolla-int`, `prp-booster`), or
  `*` = "the shot's own approved still — you resolve it". Flag anything unrecognized back to Jay
  as a question, do not guess.
- `audio_ref`: `<file>@<timecode>` (e.g. `judy.wav@0:23`) — resolves by exact clip start time in
  `voice_bed.py match`; `line` optional when `audio_ref` is given.
- `offset_s`: seconds (float); convert to `offset_ms` when building `shots_audio.json`.

## The text form Jay may write instead of a CSV

His own shorthand (also parsed by `voice_bed.py parse_shots`):

```
0:00 Judy sits with her arms crossed and face scrunched
0:04 [refstill *] CU she snears, "well that's what you think [aref judy.wav 0:23]" leaning forward.
```

- timecode at line start = shot start; shot length = next line's timecode − this one (last line:
  `--default-len-ms`); `[refstill X]` → `refstill`; `[aref …]`/`[audioref …]` → `audio_ref`;
  quoted text → `line`; optional `[offset 0.3]` in seconds → `offset_ms`.
- Jay's words never restate canon details — from a row like this the crew writes the full video
  prompt (action + approved ref still + dialogue line + audio ref).

## Asset id naming (what he types in refstill)

- characters `chr-*`, locations `loc-*`, props `prp-*`; sequences `sqNNN`; shots `shNNNN`
  (project-scoped: list them from media_pool.csv, do not recite the film's ids in the skill).
- `media_pool.csv` is the answer sheet for names — point him at it rather than making him memorize ids.
