# TRUTHBOOK v0.1.4 — implementation reference (+ agreed concept)

Code: `/opt/data/projects/studio/truthbook/tb.py` (PyYAML); spec `truthbook/SPEC.md` (v0.1.4 built); house
pack `house/` at studio repo root (`tb.py HOUSE_SRC = STUDIO / "house"`). Tests: `truthbook/tests/test_tb.py`
(31, ~1–1.5 min). Core headless; studio web views optional enhancement.

## Store (`<ark_root>/truthbook/`)

```
truthbook.json   meta schema 1.0, project_id, house {id, version, sha256}, soul {file, status, version,
                 approved_at, approved_by, proposal, sha256, note}, canon {version, updated}, rules_version
soul.md          approved soul prose only (doctor checks sha vs approval)
canon.yml        {schema_version, facts: [{id, type, statement, scope, value?, unit?, cue?, forbid_terms?,
                 terms?, approved_at, approved_by, proposal, note?}]}
rules.yml        project/override rules (same record shape as house)
refs.yml         references with metadata
intake/          kickoff.md, questionnaire.md, answers.md (markdown, project-owned)
proposals/p-NNNN.yml  {id, kind soul|fact|rule|breakdown, title, status proposed|approved|rejected|retracted,
                      payload, approved_at?, approved_by?, note?, apply_status?, retracted_at?}
breakdowns/p-NNNN.yml approved batches {id, approved_at, approved_by, proposal, project_id, script_revision,
                      payload..., qm_apply {status, at, result|error}, retracted_at?}
_house/          IMMUTABLE pinned copy of studio house pack
_house_archive/<id>-<version>-<sha8>/   prior pins kept by `tb pin --upgrade`
truthbook.events.jsonl  init/pin/intake/propose/approve/reject/apply/retract/compile
```

Facts are approved canon only; proposals separate. Only `tb approve` writes soul/canon/rules/breakdowns.
Approval records carry `approved_by: director` (single-operator convention, not auth). Rejected stays rejected.

## House pin — enforced at use, retained

- `tb init` pins `_house` only when absent; if truthbook meta exists but `_house` is missing, init REFUSES
  (no silent re-pin). `tb pin [--upgrade]` — show or deliberately re-pin; `--upgrade` moves the old pack to
  `_house_archive/<id>-<version>-<sha8>/` first, then copies current `house/` and records the new version+sha.
- `house_dir()` verifies meta pin `sha256` == computed hash of `_house` and id/version match pinned
  `house.json` on EVERY read (compile/lint/status fail on tampered or missing pin — no fallback to studio
  pack). `tb doctor` reports the same checks plus meta/schema/yaml/soul sha/duplicate canon ids.

## CLI (`tb [--root ROOT] [--json] <verb>`; for tb `--json` comes AFTER the subcommand)

- `init` — create store, pin `_house` (immutability rules above), record `house.sha256`, seed intake
  templates + empty canon/rules/refs.
- `intake [--kickoff FILE|@file|TEXT] [--questionnaire] [--answers]` — markdown intake files.
- `propose <soul|fact|rule|breakdown> (--file|--json|--text) [--title]` — proposal card. Breakdown validates
  asset ids (`chr|prp|loc|fx-slug`), scene ids `scNNN`, shot refs `sqNNN/shNNNN`, uniqueness, scene asset refs
  ⊆ batch assets, and injects `project_id` + current `script_revision` (errors if project has none); it refuses
  a batch whose `script_revision` differs from the project's current revision.
- `approve <pid> [--note]` / `reject <pid> [--note]` — soul replaces soul.md; fact/rule upsert by id (bump
  version); breakdown: approval recorded FIRST (refuses if `script_revision` no longer matches project's
  current), batch written, `qm expand` attempted, `apply_status` recorded
  (applied/not-needed/failed). Failed apply exits 1 with proposal approved + `apply_status: failed`; retry
  `tb apply <pid>`. `retract <pid> [--note]` retracts an approved breakdown (proposal status retracted +
  batch retracted_at) so truthbook-approved breakdown fails; the TRUTHBOOK-side undo for that gate.
- `status` / `show <soul|canon|rules|refs|kickoff|questionnaire|status>` / `log` / `doctor`.
- `compile --step S [--model P] [--recipe R | --output still|clip] [--asset ID | --shot SQ/SH] --brief ...
  [--slot k=v ...] [--json]` — accepts recipe step keys or QM step ids (part after last `:`; motion-draft/
  motion-final → motion). Picks recipe by step → narrows by --model/--output/--recipe; conflicting
  `--recipe`/`--output` refused; ambiguity errors with candidates. Every selected recipe is validated:
  required canon slots (`palette/style/scale/continuity/negatives`) in slots+template, and `{setting}`
  required for `visual`/`motion` recipes. Default profile per step when no model:
  sketch→flux-2-klein, design/visual→flux-3-klein, motion→minimax-h3. Refuses no-recipe steps (sheet, voice,
  brief, slate, stems, score, qa, handoff, archive) clearly. Slots: brief (JSON or `key: value`), `--slot`,
  ARK asset record (display_name→subject, description→preserve, sheet→continuity), shot.json (title/brief —
  brief may be prose OR `{md: "brief.md"}` read from shot dir), canon. **Protected slots:** canon wins for
  palette/style/scale; negatives + continuity merge canon-first. Ensures `no readable text`; template cleanup
  drops empty labels. Prints prompt + provenance (house/profile/recipe versions, canon + project-rules
  versions, rule ids, context, output, lint); `--json` returns provenance with `output`, `lint_ok`,
  `lint_errors` plus nested `lint {errors, warnings}`; compile event logs those fields incl. `lint_errors` (not prompt
  text). Dry run only; exit 1 on lint errors.
- `lint --step S --prompt TEXT [--model P] [--asset|--shot] [--output still|clip] [--json]` — output defaults
  motion→clip else still; rules filtered by selected profile + output.

## House pack (`house/` v0.1.3, copied to `_house` at init)

- `house.json` id house version 0.1.3. `rules.yml` 10 studio rules; video rules (`house.video.no-music`,
  lip-sync-dialogue, one-prop-beat, audio-length, one-speaker, aspect-inherit) are media-scoped
  `{kind: media, outputs: [clip]}` so they cover ANY clip recipe on any step; `no-music` has
  `region: full` (banned anywhere incl. negatives).
- `profiles/*.yml`: flux-3-klein, flux-2-klein, gpt-image-2, minimax-h3, ltx25 — each with `version`, `kind`,
  models, prompt_style, caps, forbid_terms (checked over FULL prompt for the selected profile only),
  pose_guidance, scale_guidance, pitfalls, notes, recipes.
- `recipes/*.yml`: still-sketch, still-edit, still-final (output still), motion-lipsync, motion-animate
  (output clip) — each has `version`, `output`, and MUST carry the canon slots `palette`, `style`, `scale`,
  `continuity`, `negatives` in slots + template; recipes serving `visual`/`motion` must consume `{setting}`
  (shipped motion-lipsync and still-final include `Setting: {setting}.`).
- `flow.yml`: baseline flow assumptions — **descriptive only**; operative flow is QM template `starter@0.3`.

## Rules, canon scope, compile/lint

- **Rule precedence:** house + project; a project rule with the SAME id REPLACES the house rule.
  Applicability: `studio` always; `step{steps}` when step matches; `model{models}` only when that profile is
  selected; `media{outputs}` only when recipe output matches. Both compile and lint filter by profile + output.
- **Canon scope:** `production` (default) always; `asset:<id>` only with matching `--asset`; `shot:<sq>/<sh>`
  only with matching `--shot`. `compile --asset chr-ava` gets production + chr-ava facts, not chr-jill's.
- **Lint:** `forbid_terms` region `body` (default; strips `Avoid:`/`Negative:` clause) or `full`; profile
  `forbid_terms` check full prompt; canon ban terms (`forbid_terms` or type ban `terms`) check body (scoped);
  `require_negative` phrases anywhere. Lexical only — caps/pose/lip-sync/audio-padding are crew checks.
  Imported/legacy prompts must be lint-clean or carry a director-approved exception note, labelled with
  equivalent provenance.
- **Compile provenance:** step, context, house id@version, profile id@version, recipe id@version, canon
  version, project_rules version, applied rule ids, output, lint_ok, lint_errors. ARK run receipt
  authoritative for exact prompt/model/params; linking truthbook provenance onto receipts is pending.

## QM integration

- `truthbook-approved` gate: soul = approved; canon ≥ min_version; breakdown = canonical approved batch +
  linked approved proposal + project_id/current script_revision + `qm_apply.status == applied` + FULL
  projected rows and dependency edges present on the board (never `not-needed`; rechecked at gate time).
- `qm expand --batch` validates canonical path + proposal + project/script + template version, add-only
  reconciliation merging needs, writes `qm_apply`; `tb approve` attempts automatically, failure exit 1 retry
  `tb apply`; `tb retract` un-applies the gate without removing rows.
- Crew creates ARK placeholders (`assets/<id>/asset.json` + `asset.md`, shot records) from approved batch,
  reconciles breakdown.json both ways, validates L1 — QM/tb never create them.

## Agreed concept (don't re-litigate)

- Two registers: director-facing book (kickoff, intake, soul, canon, batches, proposals) vs crew rulebook
  (house/project rules, model profiles, recipes, emergent rules).
- Scale anchors: canon type `scale` (heights/relative, real object sizes/comparisons, vehicle/place
  proportions, frame relations); verbosity TBD — start minimal, grow from failures.
- Aesthetic rules live in the book once; director never writes generative prompts — speaks intent/dailies
  notes; crew compiles from book + profile; conflicts → amendment proposal or labelled per-shot exception.
- Intake self-hosted markdown in project (Google Form at most optional front-end writing same files).
- Breakdown: validated batch bound to project+script revision → approve → apply (retryable) → crew
  materializes ARK records → L1 validation. No silent plan growth.
- Model-specific prompt optimization first-class; emergent lessons → proposed rule with evidence → approve →
  version. Prerender viz types pluggable (recipe `output` + product gates; extra steps need template version
  or future batch extra_steps, ARK media kinds cover current types).
- Scratch demo pattern: copy example-project to scratch, qm init + tb init, propose/approve soul+facts+batch,
  placeholders, compile; verify tb doctor / qm doctor / ARK L1 clean.
