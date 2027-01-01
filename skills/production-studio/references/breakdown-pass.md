# Breakdown pass — raw beat sheet → applied breakdown → ARK records

Project-side recipe for the step between the director's beat sheet and shot work (studios:
`qm.py`, `tb.py`, `ark/validate.py` all run from `/opt/data/projects/studio` with `--root <project>`).

## What the director gives, what the crew owns

- Director: the beats in his own words, one per row/line — often a pasted, table-flattened text
  (`Shot · Time · Visual · Camera/Motion · Audio/VO · Notes`), or numbered lines. No ids, scene numbers,
  asset tags or columns from him.
- Crew: everything else — scene cuts, beat ids, shot ids, sequence per act, dialogue cues + speaker ids,
  asset tagging (cast/props/locations), conflict check against canon, the breakdown batch, ARK records,
  and the review artifact.
- Keep every row's detail verbatim (visual, camera/motion, audio, notes, dialogue). Never drop a detail;
  only edits are director-ordered conflict fixes.
- Conflicts with approved canon: list them before proposing (`car: Corolla vs canon Camry`; `son: 13 vs 15`;
  `fine: $1,000 vs $490`) and let him rule on each. Where he says "update to the shot list version",
  replace only the conflicting canon fact (same `id`, new statement) and KEEP the canon detail that the
  sheet lacks. Where canon text is more fleshed out, canon wins and the sheet line is rewritten to it.
- If he says timing happens in editing: drop the Time column, leave `planned_length_frames` at placeholder 1.

## 1. Lock the script (dev-script attest)

Write `writing/script/vNNN/script.md` as scene/beat descriptions (scene heading, synopsis, then per shot:
`**N. Title** — description`, `Camera: … Audio: …`, speaker lines — no lengths) and record the shot list
unchanged in order. Then:

```bash
python3 quartermaster/qm.py --root <root> attest dev-script --note "script v001 locked: scene descriptions from Jay's shot list"
```

The file's script revision must equal `project.json script_revision`; `dev-script` needs `dev-canon` done.

## 2. Build `breakdown.json` (ARK side)

`{"schema_version":"1.0","project_id":"…","script_revision":"v001","scenes":[…]}` — each scene:

```json
{"scene_id":"sc010","title":"Act 1a — …","order":1,"synopsis":"…",
 "cues":[{"cue_id":"cu001","speaker":"chr-mother","text":"…","beat_id":"bt001","script_ref":"sc010/sh0001"}],
 "requirements":{"cast":[],"props":[],"locations":[],
   "departments":[{"step":"visual","note":"first-frame still"},{"step":"motion","note":"motion clip"},{"step":"sound","note":"padded audio bed"}]},
 "beats":[{"beat_id":"bt001","note":"#1 Title: description"}],
 "shots":[{"sequence_id":"sq010","shot_id":"sh0001"}]}
```

Conventions that keep ids unique and traceable: shot id = `sh` + 4-digit source row number (`sh0001`…);
beat = `bt` + 3-digit same number; cues `cu001`… sequential project-wide; `order` 1..n per scene;
`editorial_order` = row number × 10. Sequences follow the project's act map recorded in `project.md`
(per-act look canon is `shot:<sq>/*` so the act→sequence split decides which look a shot compiles with);
when the sheet's own parts don't match 1:1, split acts by tone (the act-2 cool-tech product shot is its
own sequence even if the source calls it part of the ad).

## Inserting a beat/shot later — add ids, never renumber

When the director places a new beat mid-sequence after the breakdown is already applied ("new beat after 3,
slide the rest down"), do NOT shift the existing ids. `editorial_order` is a planning hint only (the schema
says so and the validator does not reconcile it with shot ids), so a new shot can sit between two existing
ones without touching any other file — and shot/beat ids are quoted in approved truthbook batches,
`work/voice/*` plans, asset sheets and the QM event log, so a renumber breaks references for no gain.

1. Take the **next free ids** (`bt032`, `sh0032` — one past the current max) and an `editorial_order`
   between the neighbours (e.g. 35 between 30 and 40). In `script.md` label the beat **`3a.`** so readers
   see where it sits without renumbering the beats after it.
2. `sequences/<sq>/shots/<new-sh>/shot.json` — same shape as any shot: `scene_refs`, `beats`, `assets`
   (cast/props/locations), `brief` (`<description> Camera: … Audio: … Notes: …`), `planned_length_frames: 1`.
3. `breakdown.json` — insert the new beat (`{beat_id, note: "#3a Title: …"}`) and the new
   `{sequence_id, shot_id}` entry at their **position in the scene's lists** (after the preceding beat/shot),
   not appended at the end.
4. `script.md` — insert the beat block right before the next existing beat heading; leave the following
   beats' numbers alone.
5. `boards/shot_composer.csv` — new row inserted after the preceding shot's row (brief + `assets` column
   `chr-…;prp-…;loc-…`). `writing/script/v001/shotlist-conformed.csv` — new row with the same position,
   `beat_id` = the new id, `shot_no` = the label (`3a`).
6. Wip ledger (`<project>-wip/shots/candidates.json` or the asset's ledger): point any already-accepted
   candidate at the new shot id (status "accepted — first frame for <shot> (beat <label>)"); update the
   asset sheet's Stills line if a still was published for it.
7. `python3 ark/validate.py <root> --level L1` → 0 errors. Then tell him ids stayed stable and offer a true
   renumber (everything after the insertion point +1) only if he asks for it.

## 3. Batch → propose → approve (QM expands)

Batch payload (`--file` JSON):

```json
{"title":"Breakdown pass 1 — shot list v1",
 "assets":[{"asset_id":"chr-mother","type":"chr","display_name":"Mother","description":"…"}],
 "scenes":[{"scene_id":"sc010","title":"…","assets":["chr-mother","prp-tv"],"shots":[{"sequence_id":"sq010","shot_id":"sh0001"}]}]}
```

- asset ids `chr|prp|loc|fx-slug`; every scene asset must be in the batch assets; scene ids `scNNN`;
  shots `sqNNN/shNNNN`. `tb` injects `project_id` + current `script_revision` and refuses a stale one.
- `python3 truthbook/tb.py --root <root> propose breakdown --file <batch.json> --title "…"` → `approve <pid>`.
  Approval writes `truthbook/breakdowns/<pid>.yml` and runs `qm expand` immediately (add-only; output shape:
  `expanded … added N · updated 0 · skipped K (A asset(s), S scene(s), H shot(s))`).
- A failed expand leaves the proposal approved with `apply_status: failed`; retry `tb apply <pid>`.

## 4. Materialize ARK records (crew does this — tools never do)

One record per asset and per shot from the batch (a 30-shot pass is roughly 30 assets × 3 QM rows + 31 shot
records; QM total jumps from a handful to ~300 steps):

- `assets/<id>/asset.json`: `{"schema_version":"1.0","asset_id","type","display_name","description","labels":[],"rights":{"status":"owned"},"created"}`.
  Leave `"sheet"` out until `asset.md` is actually authored (the sheet step). Real-person likeness assets:
  `rights: {"status":"unknown","notes":"parody impersonation; visible PARODY label required"}`.
- `sequences/<sq>/shots/<sh>/shot.json`: `{"schema_version":"1.0","shot_id","sequence_id","title","scene_refs":["sc010"],"beats":[{"scene_id":"sc010","beat_id":"bt001"}],"assets":{"cast":["chr-mother"],"props":[],"locations":["loc-apartment-int"]},"editorial_order":10,"planned_length_frames":1,"brief":"<description> Camera: … Audio: … Notes: …","inputs":[],"tasks":[],"acceptance_checks":[],"created"}`.
  `assets{cast,props,locations}` is the per-shot call list — the authority for what appears in that
  storyboard frame; `tb compile/lint --shot` uses it first and falls back to the scene union only when a
  shot has none. Do NOT put `assets` on the shot entries inside `breakdown.json`: that schema rejects extra
  shot properties (one L1 error per shot).
  `planned_length_frames` is schema-minimum 1 (placeholder when timing is deferred to editing); `brief` must
  be non-empty and the `shot-brief` gate also wants `beats` non-empty; `scene_refs` + `beats` must agree
  with `breakdown.json` (validator reconciles both ways).
- Assets that appear in only one shot or exist only as a voice (reporter, small props) still get records in
this pass; don't wait for a later "roster" edit.

## 5. Validate and deliver the conformed list

- `python3 ark/validate.py <root> --level L1` must read 0 errors. **Expected transient:** writing
  `breakdown.json` before the asset records makes `dev-brief` (ark-validated L1) report `required asset
  missing: assets/<id>/asset.json` — materialize the records and re-validate; nothing to fix in canon/spec.
- Review artifact for the director: the same table as the source sheet but with ids and tags — columns
  `sq/# · scene · beat · shot/description · camera · audio · dialogue · cast/props/locations` — written as
  `writing/script/vNNN/shotlist-conformed.csv` and an HTML copy in the chat cwd opened with
  `desktop_preview(action="open", url="<abs path>")`; `script.md` already holds the prose version.
- Next QM gate after this: `dev-roster` (attest), then `dev-plan` (attest — write `production-plan.md`: order of work + Spark budget estimate), then the per-asset sheet/design/voice and per-shot brief→visual steps. Asset sheets are drafted from the intake answers in the `project.sheets.*` template (text + pending Stills section, no tone/lighting/camera language) and shown as samples before writing the rest.
