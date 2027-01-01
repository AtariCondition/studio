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
unchanged in order. When the director hands his own screenplay-shaped draft instead, that text is the
script and is filed verbatim (see the screenplay-shaped paste section). Then:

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

## Screenplay-shaped paste = the script (file it; do not map it)

A numbered list from the director that carries scene headings (`EXT.`/`INT.`), camera directions (CU, POV,
reverse, jump cut), action and quoted dialogue is **script copy**, even when the sentence around it sounds
like a task ("there are inserts we need to fill in too, lets do the opening shot"). An existing breakdown and
its shot ids being in context does NOT make the paste a change-request against them — mapping it into a
"your # → sh00xx" table and going off to render is the failure this section exists to stop.

1. Split the message: the prose is content; only the imperative words around it are the task.
2. Write it as the next `writing/script/vNNN/script.md` — his beat order and headings, spelling tidied only,
   acts he did not touch carried over verbatim from the previous revision. Bump `project.json`
   `script_revision` only if the crew is asked to; the file lands at the next version either way.
3. Attach the recorded dialogue lines to the beats they belong to. Where his quoted line differs from the
   take on file, keep the recorded wording and flag the difference in one line; a quoted line with no
   recording is marked NEW (needs a read).
4. `python3 ark/validate.py <root> --level L1` → 0 errors, then STOP. Conforming `breakdown.json`, shot
   ids, briefs and cues to the new revision is the next step and waits for his go.

## Confirming pass — only when he asks to merge a beat list into the existing breakdown

When the director hands a numbered list as an explicit revision request ("merge with what's existing
without taking away") rather than as script copy, it is a proposed re-description to reconcile — not new
inserts and not a replacement. If the list is screenplay-shaped, it is the script (section above) and the
merge is not run at all:

1. **Map his items to existing shot ids**, one row per item: `his # | existing shot(s) | merge`. One item
   often folds several existing beats (a pickup beat + the yell beat + the LET'S GO beat become one item)
   and one item can split across two beats (a POV of the stack of letters + a reverse close-up).
2. **New inserts** where no existing shot covers the item: next free `shNNNN`/`btNNN`, `editorial_order` in
   the gap, lettered script label (`1a.`, `1b.`) — never renumber (see the insert section below).
3. **Existing content his list omits stays.** List the lines/beats he did not mention (scripted cues,
   coverage beats) and say plainly they are kept — "merge without taking away".
4. **Flag missing audio.** A line he quotes that no recording contains is written down as a missing-audio
   request, not silently added to the shot.
5. **Apply only on his go.** Update `script.md` (title + beat text), the beat `note` in `breakdown.json`,
   and the shot `title`/`brief` in `shot.json` for the mapped shots; `ark/validate.py --level L1` → 0
   errors. Do not batch-render first frames from the old shot list while the merge is still open — he may
   restructure the act again.

Once the premise is locked the fact-check voice stops: this is satire — do not re-flag legal or factual
accuracy while beats are being written or conformed; when a recording's wording differs from canon, update
canon to the recording instead of raising a conflict.

## First frames (shot `visual` stills) — the still is the shot's START state

- **The first frame is the shot's START state, never its summary.** It is fed to the video model as frame
  0, so anything that ARRIVES during the shot — the car pulling into the parking space, a person entering,
  the TV switching on — must be ABSENT from the still and named in the brief as happening later in the shot
  ("First frame has no car in it — the Corolla arrives later in the shot"). A car already parked in the
  still kills the entrance beat. Check the prompt for this before rolling.
- **Roll ONE candidate for the opening shot, show it, wait.** On "let's do the opening shot", render a
  single candidate for that shot (not the whole shot list), register it in the wip shots ledger
  (`<project>-wip/shots/candidates.json`, id like `shNNNN-FF-01`, status candidate), and present it by ID
  with what it does and does not contain. The rest of the list waits for his look.
- **Establishing wide from a location plate:** passing the approved location plate(s) as `reference` holds
  the building/lot look (same stucco, tile, plants, light). Watch the angle: a "bird's-eye" asked off a
  location plate can come back as an elevated 3/4 (roof + lot visible, horizon not) rather than a true
  top-down — say which one you got when presenting it; for a true overhead write "straight down 90
  degrees, looking straight at the ground, no horizon" and expect a re-roll.
- **Don't render first frames in bulk off a shot list the director is still re-describing** — run the
  confirming pass above first.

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

## Removing a line or a character (director's cut — "no reporter")

A removal is a conform in reverse: every downstream copy of the line goes, and the ids of what remains
never move (gaps in `cuNNN` are harmless — do not renumber).

1. `script.md` — delete the `SPEAKER:` line(s) and the quoted mention inside the beat description; fix the
   `Audio:` tail if it named the speaker ("Governor + reporter VO" → "Governor VO") and reword the
   description so it reads naturally without the exchange. Keep the beat title and number.
2. `breakdown.json` — drop the cue(s) for that speaker, rewrite the beat `note` to the new description,
   and remove the asset from the scene's `requirements.cast|props|locations` (and from any `shot.json`
   `assets` block that names it).
3. Downstream boards: rebuild `boards/dialogue_cues.csv` from cues; update `boards/shot_composer.csv`
   (`brief`, `description`, `dialogue`) and `writing/script/v001/shotlist-conformed.csv` the same way.
4. Asset sheet: add `## Status` → "Cut from the film — no voice recorded; the <speaker> line is removed
   from script beat N" (keep the record and the asset directory; don't delete the ARK record unless Jay
   asks). Clear the speaker's open item out of the relevant `missing-audio.md`.
5. `ark/validate.py --level L1` → 0 errors, then grep the removed wording across `*.json *.csv *.md *.yml`
   — L1 does NOT cross-check cue text against the script, so the grep is the proof nothing is left.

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
