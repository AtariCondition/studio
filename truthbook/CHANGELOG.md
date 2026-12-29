# Changelog — TRUTHBOOK

## v0.1.7 — 2026-12-28 (per-shot asset calls)
- `shot.json` gains an `assets{cast,props,locations}` block (ARK allows extra shot fields): the per-shot
  calls are the authority for what appears in that storyboard frame. `tb compile/lint --shot` uses the
  shot's own assets when present, falling back to the scene requirements union otherwise.
- SPEC §5 updated; tests: 34/34.

## v0.1.6 — 2026-12-28 (shot context pulls its assets' canon)
- Compiling/linting for a shot now includes asset-scoped canon facts of every asset the shot's scenes
  require (`shot.json` scene_refs → `breakdown.json` scene requirements cast/props/locations), alongside
  the shot's own sequence-scoped facts — an asset's scale/sheet properties are referenced whenever a
  scene calls for that asset.
- SPEC §5 canon-scope notes the shot context; tests: 33/33.

## v0.1.5 — 2026-12-28 (sequence-wide canon scope)
- Canon scope accepts a trailing wildcard `<prefix>/*`: `shot:sq010/*` applies to every shot in
  sequence sq010 (and `asset:*` = any asset context). Enables per-act tone & shooting language
  (palette/style/place/time) to be sequence-scoped so it never lands on character/prop/location sheets.
- SPEC §5 canon-scope: tone & shooting language is sequence-scoped; character sheets describe the
  character only (no palette, tone, lighting, camera).
- Tests: 32/32.

## v0.1.4 — 2026-12-28 (spec round-4 fresh-operator fixes + round-6 doc fix)
- `tb --json compile` provenance now returns `output`, `lint_ok`, `lint_errors` (spec contract), keeping
  the nested `lint` object; tests cover the JSON fields.
- Docs: staging/publish path and quickstart aligned (README, PRODUCTION-SPEC v0.7); materialization
  validate example includes `<project>` (round-6 minor).
- Tests: 31/31.

## v0.1.3 — 2026-12-28 (spec round-3 fixes)
- `tb propose breakdown` refuses a non-current script_revision; `tb approve` refuses a breakdown batch
  whose script_revision no longer matches project current.
- Recipes validated at selection (`validate_recipe`): required canon slots in slots+template; shot-serving
  recipes (`visual`,`motion`) must consume `{setting}`. House v0.1.3: still-final + motion-lipsync consume
  `Setting: {setting}.`; flow.yml finishing line no longer lists score in handoff.
- Compile human output prints `output` + `lint` status; reviewers' round-3 annotation comments applied.
- Tests: 31/31.

## v0.1.2 — 2026-12-27 (spec round-2 fixes)
- House pin verified at use in `house_dir` (meta sha256/id/version vs pinned pack) — compile/lint fail on
  tampered/missing pin; `tb init` refuses to recreate missing pin; `tb pin --upgrade` archives prior pack
  under `_house_archive/<id>-<version>-<sha8>/`.
- Rules applicability: studio / step{steps} / model{models} (selected profile only) / media{outputs}
  (recipe output; `lint --output`, default inferred); project override by id retained.
- Recipes: required canon slots palette/style/scale/continuity/negatives (style added to motion-lipsync,
  motion-animate, still-final); `--recipe`/`--output` conflict refused; defaults documented.
- Shot brief `{md}` markdown refs read by compile; compile event logs `output`, `lint_ok`, `lint_errors`;
  provenance claims aligned.
- New `tb retract <pid>` (retracted breakdown proposal/batch fails truthbook-approved breakdown).
- House pack v0.1.2: video rules media-scoped `{kind: media, outputs: [clip]}`; recipes required slots;
  flow.yml corrections (ARK sheets, verdict-blocked rejects, manual ARK placeholders).
- Tests: 28/28.

## v0.1.1 — 2026-12-27 (spec round-1 fixes)
- Immutable house pin: `tb init` never replaces existing `_house`; meta records `house.sha256`; `doctor`
  verifies version+sha; missing/mismatched pin is an error (no silent fallback); `tb pin [--upgrade]` is
  the deliberate upgrade path.
- Approval records carry `approved_by: director` (proposals, soul meta, canon facts, rules, batches).
- Breakdown batches bind `project_id` + `script_revision`; validate asset/scene/shot ids, uniqueness and
  scene-asset references before propose; approval records `apply_status`; failed `qm expand` now exits 1
  and stays retryable via new `tb apply <pid>`; batch carries `qm_apply` status.
- Rules: project rule with the same id replaces the house rule; canon facts filtered by scope
  (`production` / `asset:<id>` / `shot:<sq>/<sh>`); protected canon slots (palette/style/scale win over
  brief/--slot; negatives + continuity merge canon-first).
- Lint: rule `enforcement.region` (`body` default, `full` for house motion audio ban); profile
  `forbid_terms` checked on the full prompt; `lint --asset/--shot` for context scoping.
- Recipes: `version`, `output` (still/clip), `continuity` slot consumed by templates; selection by
  `--recipe`, `--output`, `--model` with ambiguity errors; compile accepts QM step ids and refuses
  no-recipe steps (voice/slate/stems/score/brief/sheet) clearly; provenance adds project-rules version,
  profile/recipe versions, rule ids; compile event logs provenance fields (not prompt text).
- House pack v0.1.1 (versioned profiles/recipes, motion audio ban region full).
- Tests: 22/22 (added pin immutability/tamper, approver, rule override, canon scope/protected slots,
  recipe selection/aliases, batch binding/retry/mismatch).

## v0.1 — 2026-12-27 (first build)
- `truthbook/tb.py` — store init (pins `_house/`), intake files, proposal cards (soul | fact | rule |
  breakdown), director approve/reject, status/show/log/doctor, `compile` (recipe + canon + ARK asset/shot +
  model profile → prompt + provenance) and `lint` (forbidden terms, required negatives).
- House pack `house/` (repo root, copied into a project's `truthbook/_house` at init): 10 studio rules, 5 model profiles (flux-3-klein, flux-2-klein, gpt-image-2,
  minimax-h3, ltx25), 5 prompt recipes, `flow.yml` baseline production-flow assumptions (baked-in best
  practices so relaunches don't re-answer the same questions).
- QM wiring: `truthbook-approved` gate kind; `qm expand --batch` adds asset/scene/shot steps + `needs`;
  approving a breakdown batch auto-expands an existing QM board.
- Tests: 16/16 (`truthbook/tests/test_tb.py`); QM tests still 18/18.
- Scratch demo fill-in: kickoff → soul/canon/scale facts → breakdown batch p-1 → QM expanded 10→36 steps →
  two compiled prompts (motion lipsync H3, visual flux-3-klein) with provenance; ARK L1 clean.

## Unreleased
- Spec draft v0.1 (this repo): components (soul, world canon, department rules, references with metadata,
  intake→canon loop, compile+lint), boundaries, maintenance rules. Not built yet.
