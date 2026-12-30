# TRUTHBOOK v0.1.7 — implementation reference (+ agreed concept)

Code: `/opt/data/projects/studio/truthbook/tb.py` (PyYAML); spec `truthbook/SPEC.md` (v0.1.4 built); house
pack `house/` at studio repo root (`tb.py HOUSE_SRC = STUDIO / "house"`). Tests: `truthbook/tests/test_tb.py`
(34 tests, ~1.5 min). Core headless; studio web views optional enhancement.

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
- `propose <soul|fact|rule|breakdown> (--file|--json|--text) [--title]` — proposal card. **Payload shapes:**
  soul accepts a string (`--text "…"`) or a JSON/YAML mapping `{text: "…"}` — a `.md` passed to `--file`
  fails with `bad JSON`; `fact`/`rule` need a structured YAML/JSON mapping (`id`, `statement`, `type`,
  `scope`, …); `breakdown` validates
  asset ids (`chr|prp|loc|fx-slug`), scene ids `scNNN`, shot refs `sqNNN/shNNNN`, uniqueness, scene asset refs
  ⊆ batch assets, and injects `project_id` + current `script_revision` (errors if project has none); it refuses
  a batch whose `script_revision` differs from the project's current revision.
- `intake/questionnaire.md` is project-owned markdown the crew may rewrite: replace the generic blanks with
  the pitch's concrete questions (who/age/look, locations, props/vehicles, palettes, scale). Answers go to
  `intake/answers.md` (write them verbatim, block by block, as he answers in chat; flag ambiguous readings
  instead of fixing them); canon facts are proposed only from answers the director gave — never seed canon
  with crew-invented creative choices. Use `tb reject <pid> --note …` to clear such proposals; rejected is
  terminal.
- Canon fact types (all `scope: production` unless narrowing): `fact` (world, law, places, time), `palette`,
  `style`, `scale` (these three are protected prompt slots — canon wins), `ban` (optional `terms` /
  `forbid_terms` linted against prompt bodies). One fact per idea, ids like `palette-act1`, `scale-booster`.
- **Check a re-proposed payload before voting.** To fix a pending proposal: `tb reject` the old pid, write the
  corrected payload to a NEW scratch filename, `tb propose --file` it, then read the proposal back
  (`truthbook/proposals/p-NNNN.yml` or the propose output) and confirm the text. `write_file` refuses to
  overwrite a path it has not re-read in the task (even one written earlier in the same session) and leaves
  the old bytes in place — `tb propose --file` will then silently propose the stale draft.
- `approve <pid> [--note]` / `reject <pid> [--note]` — soul replaces soul.md; fact/rule upsert by id (bump
  version); breakdown: approval recorded FIRST (refuses if `script_revision` no longer matches project's
  current), batch written, `qm expand` attempted, `apply_status` recorded
  (applied/not-needed/failed). Failed apply exits 1 with proposal approved + `apply_status: failed`; retry
  `tb apply <pid>`. `retract <pid> [--note]` retracts an approved breakdown (proposal status retracted +
  batch retracted_at) so truthbook-approved breakdown fails; the TRUTHBOOK-side undo for that gate.
- **Changing an approved canon fact:** `tb reject` refuses an approved proposal (`is approved, not
  proposed`). Propose a new fact with the SAME `id` and the corrected statement; `tb approve` upserts it
  (`canon fact '<id>' updated — canon vN`). An extra approved proposal for the same id is harmless.
  There is no CLI op that deletes a canon fact — when the director orders a fact removed, patch
  `truthbook/canon.yml` directly (drop the entry) and confirm `tb doctor` says healthy.
- **Production-scope canon applies to EVERY compile.** Act-level looks (palette/style/place/time) approved
  with the default `scope: production` all land in the same prompt (a dry-run pulled all three acts'
  palettes and styles together). Scope them `shot:<sq>/*` per act (act→sequence ids recorded in the
  project's `project.md`), put asset properties on `asset:<id>`, and never leave tone/shooting language on
  the production scope. `compile --asset` also errors `asset not found in ARK` until the ARK asset record
  exists — for a pre-asset dry run pass `--slot`s only.
- **Keep banned words out of other canon statements.** A `ban` fact's `terms`/`forbid_terms` are linted
  against the prompt body, so a production-scope `style`/`fact` statement that contains one of those words
  (e.g. `never shaky-cam` alongside a ban term `shaky-cam`) makes every compile fail lint. State the
  positive rule in the canon statement (`steady, composed camera`), and keep the banned words in the ban
  fact's `terms` only.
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
  only with matching `--shot`; wildcard `<prefix>/*` (`shot:sq010/*` = every shot in sequence sq010;
  `shot:*` = all shots). `compile --asset chr-ava` gets production + chr-ava facts, not chr-jill's.
  **Shot context = shot + its assets:** `compile/lint --shot sq/sh` builds context
  `[shot:<sq>/<sh>, asset:<id>, …]`. The asset ids come from the shot record's own
  `assets{cast,props,locations}` block when present (v0.1.7 — the authority for what is in that
  storyboard frame), else the union of its scenes' `requirements.cast|props|locations`
  (`shot.json scene_refs` → `breakdown.json`), so asset-scoped properties (scale, sheets) enter
  whenever the shot calls for the asset; per-act tone & shooting language lives in `shot:<sq>/*`
  facts and never reaches asset sheets. (`breakdown.json` shot entries cannot carry `assets` — its
  schema rejects extra shot properties.)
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
- Gate progression on a fresh bootstrap: approving the soul flips `dev-kickoff` and `dev-brief` (its gate
  is ark-validated L1, already clean after bootstrap); each approved canon fact bumps canon vN and closes
  `dev-canon` once ≥1 fact is approved. `dev-script` then waits for the director's attestation of the real
  script revision — never lock or attest a placeholder skeleton; get the script text from Jay or his go.
- Crew creates ARK placeholders (`assets/<id>/asset.json` + `asset.md`, shot records with
  `scene_refs`/`beats`/`assets{cast,props,locations}`) from approved batch, reconciles breakdown.json
  both ways, validates L1 — QM/tb never create them.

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
