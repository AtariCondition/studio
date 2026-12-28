# Round-2 fix notes — for greybeard review (audit of methodology)

Date: 2026-12-27 · Baseline for review: round 2 memo `docs/reviews/2026-12-27-production-spec-round2.md`
(verdict DO NOT SIGN OFF at `e427172`). This pass changes repo to spec v0.3, QM v0.1.12 (template
`starter@0.3`), TRUTHBOOK v0.1.2, house v0.1.2. Suite: 147 tests (scaffold 7, ARK 89, QM 23, TB 28) all
green via `python3 run_tests.py`.

## How to audit the methodology

Per blocker below: **What round 2 found → Decision / rule adopted → Code changes → Tests added → Spec
wording → Probes you can rerun**. Deferrals are stated explicitly so absence of implementation is a decision
you can challenge, not an oversight. Test names are in `quartermaster/tests/test_qm.py` and
`truthbook/tests/test_tb.py`.

## Blocker 1 — Breakdown approval must prove the current plan was applied

- **Decision:** a breakdown gate passes only for a *canonical, linked, current* batch actually applied to the
  board; `not-needed` (deferred) is not applied; a script-revision change invalidates both the script
  sign-off and any breakdown readiness; gate re-checks board rows at gate time.
- **Code (qm.py):** `cmd_expand` requires canonical path `truthbook/breakdowns/<id>.yml`, matching
  `id`, `approved_at`, linked proposal `truthbook/proposals/<id>.yml` status=approved kind=breakdown,
  non-empty/matching `project_id` and `script_revision`, and board template == current template.
  `check_gate("truthbook-approved","breakdown")` re-reads project/revision, proposal, `qm_apply.status ==
  "applied"`, and confirms asset/scene/score/shot-visual rows exist. `cmd_attest` stores
  `script_revision` for `dev-script`; derive fails its completion condition when project revision differs.
  `tb approve` records approval before attempting apply so expand sees approved; failure stays
  `apply_status: failed`, exit 1, retry `tb apply`.
- **Tests:** `test_expand_requires_approved_proposal_and_handoff_inventory` (unapproved batch refused;
  missing proposal refused); `test_retract_breakdown_undoes_truthbook_gate` (gate done with applied batch;
  script v002 invalidates; `tb retract` fails gate); `test_shot_brief_gate_and_dev_script_revision_invalidation`
  (dev-script attestation invalidated by revision change); `test_breakdown_binding_validation_and_retryable_apply`
  (proposal fields bind project+revision; retry; script mismatch refuses expand).
- **Spec:** PRODUCTION-SPEC §3.2/§4.4; QM SPEC §4/§4c.
- **Probes:** approve a batch with `tb approve`, then (a) change `project.json.script_revision` and check
  `dev-breakdown` hint; (b) delete a board row (e.g. `asset:<id>:sheet`) and check gate hint; (c) create a
  `not-needed` batch (approve with no `.qm`) then `qm init` — gate must stay false until `tb apply`.

## Blocker 2 — Starter and reconciliation can produce the wrong board

- **Decision:** minimum tree documented and verified against L1; init/expand share step builders; old
  boards refused; optional ≠ done.
- **Code (qm.py):** `discover_entities` returns `scenes[{scene_id, assets (breakdown requirements),
  shots}]`; shared `_asset_steps/_shot_steps/_score_steps/_close_steps` used by both `project_steps` and
  `cmd_expand`; both compute shot-visual `needs` = brief + union of scene assets' sheet/design steps.
  `cmd_expand` refuses a board whose template version ≠ `TEMPLATE["version"]` (doctor flags old boards as
  a problem); expand errors when a scene references an ARK asset that has no board rows and is not in the
  batch (no silent drop). Derive fixed point separates blocking-resolution from status: optional steps are
  resolved for blocking but show `done` only when their own completion condition + prerequisites hold.
- **Tests:** `test_optional_step_not_done_until_prerequisites_resolve`; `test_expand_requires...`
  (`template`/binding); init tests updated for starter@0.3; spec's minimum tree verified in a scratch probe
  (`ark/validate.py --level L1` 0/0 with `sequences/`; missing `sequences/` fails L1 — recorded in SPEC
  §3.1).
- **Spec:** PRODUCTION-SPEC §3.1 (explicit required dirs `sequences/`, breakdown project_id+script_revision,
  editorial optional), §4.3 (shared projection), §4.4 (optional not done); QM SPEC §4b/§4c/§5.
- **Probes:** build the minimum tree from §3.1 and run L1; `qm expand` a batch for a shot whose scene
  asset exists in ARK but not the batch/board → expect error; flip a step optional + attest before its need
  → state must stay locked.

## Blocker 3 — Silent-shot and QA sequence

- **Decision:** ARK v1 generated motion requires `provenance.draft_pair` bound to still+audio shas, so **every
  motion shot has an audio bed**; silent shots supply padded silent/room-tone slate (audio-less LTX route is
  deferred as an ARK spec change). Draft waits for slate; QA is explicitly post-publish; shot brief has its
  own gate.
- **Code (qm.py):** `_shot_steps`: `brief` gate `shot-brief` (shot.json brief non-empty prose or `{md:file}`
  readable file, and non-empty `beats`); `slate` desc/title say room-tone bed allowed/required for
  draft_pair; `motion-draft` needs `[visual, slate]`; `motion-final` needs `[visual, slate, motion-draft]`;
  `qa` renamed post-publish QA; `stems` needs `[motion-final, qa]`; schema gate enum adds `shot-brief`.
- **Tests:** `test_shot_brief_gate_and_dev_script_revision_invalidation` (beats empty, brief empty);
  `test_motion_final_product_and_dependencies` (draft locked on slate; cancel slate → actionable; final
  waits; stems waits QA).
- **Spec:** PRODUCTION-SPEC §3.4, §4.4, §13 (audio-less motion deferred); QM SPEC §4/§5 notes.
- **Probes:** remove `beats` or `brief` from shot.json → brief gate not done with specific hint; confirm
  `qm expand` draft step needs slate; run a silent-shot slate flow (cannot cancel slate as a shortcut in the
  spec's v1 flow — cancellation still exists as a QM operation but then ARK motion cannot publish).

## Blocker 4 — Verified handoff turnover

- **Decision:** editor-readiness = ARK `verify_delivery` + studio-side check (inventory, source pins
  against ARK manifests + approved verdicts, per-shot coverage). v1 defers score cues from the package
  (cue attestation is not a source pin); archive sign-off and L2 closure remain separate steps.
- **Code (qm.py):** `_verify_handoff`: runs `verify_delivery.py` on the version dir first; checks
  project_id; commissioned inventory ≥1 each of `master`, `stem`, `edit-list`, `readme`; `_verify_pin` for
  every `source_refs` pin and each content `source[]` pin (manifest exists at ref, payload_role sha matches,
  `_verdict_approved`); coverage requires each shot's `motion/picture` and `sound/stems` refs. Handoff step
  needs `[]` (phase gating covers shots; score deferred); `scene:<id>:score` desc says v1 track only.
- **Tests:** `test_expand_requires_approved_proposal_and_handoff_inventory` (master+README handoff copy
  fails inventory + source pins); `test_handoff_package_selector_and_finish_dependencies` (gate selector,
  no needs, brief locked initially).
- **Spec:** PRODUCTION-SPEC §3.5, §4.4, §13; QM SPEC §4/§5.
- **Probes:** copy `deliverables/pilot/v001` → `deliverables/handoff/v001` (rename package/version in
  delivery.json) and run the gate: expect inventory error (no stem/edit-list) + pin errors; corrupt a
  source pin sha → expect "not found … / no approved verdict".

## Blocker 5 — House pin enforced and retained

- **Decision:** pin verified at use; no silent re-pin; upgrades archive previous pack.
- **Code (tb.py):** `house_dir()` verifies meta pin `sha256` against computed hash and id/version against
  pinned `house.json` — raises on mismatch/missing for every read (compile/lint/status); `cmd_init` refuses
  to recreate a missing pin when truthbook meta exists; `cmd_pin --upgrade` moves old `_house` to
  `truthbook/_house_archive/<id>-<version>-<sha8>/` before copying the new pack and records the new hash;
  doctor keeps its explicit checks.
- **Tests:** `test_house_pin_enforced_at_use_and_no_silent_repin`; `test_pin_upgrade_archives_previous_pack`;
  existing tamper/doctor test.
- **Spec:** PRODUCTION-SPEC §5.1/§6; TRUTHBOOK SPEC §5/§7b.
- **Probes:** tamper `_house/rules.yml` → `tb compile`/`lint` fail with sha message; delete `_house` →
  `tb init` refuses; `tb pin --upgrade` creates archive.

## Blocker 6 — Rules follow selected model and output media

- **Decision:** rules can scope by studio / step / model{models} / media{outputs}; both compile and lint
  filter by selected profile + output; house video rules keyed on media `clip` (covers any clip recipe on
  any step); every recipe must carry palette/style/scale/continuity/negatives; shot brief md refs read;
  provenance logs lint_errors + output; conflicting recipe/output refused.
- **Code (tb.py):** `applicable_rules(rules, step, profile_id, output)` + `rules_for_step` merge overrides
  then filter; model-scope ignored unless profile matches; media-scope matched by recipe output;
  `lint_prompt(..., output)`; `cmd_lint --output` (defaults motion→clip else still); `pick_recipe` refuses
  recipe/output conflict; `_brief_slots` reads `{md}`; compile event logs `output`, `lint_ok`,
  `lint_errors`; rules_for_step used in provenance; `tb retract <pid>` added for breakdown gate undo.
- **House (v0.1.2):** rules.yml video rules scope `{kind: media, outputs: [clip]}`; recipes add style slot
  + template where missing; all recipes carry five required canon slots; flow.yml corrections (sheets in ARK
  records, no automatic placeholder implication, rejected = verdict-blocked not tombstoned).
- **Tests (tb):** `test_rules_filter_by_profile_and_output_media`; `test_recipes_carry_required_canon_slots`;
  `test_compile_reads_markdown_shot_brief`; existing music/full-region & override tests updated.
- **Spec:** PRODUCTION-SPEC §5.4, §6, §7, §8; TRUTHBOOK SPEC §5/§6c/§7b; QM SPEC §4d.
- **Probes:** FLUX-only model rule + GPT Image compile → no failure; `lint --step visual --output clip`
  with "song" → house.video.no-music fails; `--recipe still-final --output clip` → refused; markdown brief
  shot compiles with its text; compile log event has `lint_errors` array.

## Minors addressed

- flow.yml wording corrections; QM §4d/template wording on viz rows + product allowlists.
- `reopen` now names the TRUTHBOOK source (`tb retract`) vs ARK sources; `tb retract` verb exists.
- QM SPEC §2/§0: reference UI wording corrected (no one-click approval; Needs you = attest gates only —
  board filter updated to attest-only; Stalls = locked rows).
- Direct-action audit wording: QM records by/at/note; ARK verdicts via registry procedure; recipe defaults
  documented (`sketch→flux-2-klein`, design/visual→flux-3-klein, motion→minimax-h3`).
- PRODUCTION-SPEC §10 remains labelled an integration smoke test.

## Explicit deferrals / residual limitations (not blockers per round 2 unless you disagree)

1. Audio-less motion publish (LTX animate) — requires ARK v1 spec change; v1 uses silent/padded audio bed.
2. Per-scene score publishes — ARK v2 sequence-scope change; v1 score is attestation-only and excluded from
   handoff package inventory.
3. Extra visualization rows via batch (`extra_steps` / `qm add`) — not built; template version change
   required; named-product gates + recipe selection exist.
4. Blank starter generator for minimum tree — not built; tree documented and L1-verified.
5. TRUTHBOOK provenance linked onto ARK run receipts — compile log + receipt pair today.
6. Studio web app (issue #7), forms, deploy — optional enhancements, untouched.
7. `tb pin --upgrade` archives old packs as directories; no prune command (manual cleanup).
8. Handoff inventory check requires `edit-list` content role; ARK delivery schema supports it but no
   generator produces it yet — crews must include a shot-list file with role `edit-list`.
9. `_house_archive` tamper is not sha-checked (historical archive, not used for compile).
10. `qm expand` is idempotent add-only; it does not reconcile/remove steps from a retracted batch (retraction
    only fails the gate; rows remain — spec states add-only reconciliation, removal is out of scope v1).
