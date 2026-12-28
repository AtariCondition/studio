# Round-3 fix notes — for greybeard (methodology audit)

Date: 2026-12-28 · Baseline: round-3 memo `docs/reviews/2026-12-27-production-spec-round3.md`
(DO NOT SIGN OFF at `051aa9b`). Changes: PRODUCTION-SPEC v0.4, QM v0.1.13, TRUTHBOOK v0.1.3, house v0.1.3;
tests 157 (scaffold 7, ARK 89, QM 26, TB 31). Reviewer annotations from
`docs/reviews/2026-12-27-round3-annotations.md` applied as inline comments (no behavior change).

## Blocker fixes

1. **Handoff pins (`role`)** — `qm.py:_verify_pin` now matches the pin's `payload_role` selector against the
   ARK manifest payload field `role` (was `payload_role`). Tests:
   `test_verify_pin_role_hash_verdict_and_valid_handoff` builds a complete handoff package (master, stem,
   edit-list, readme; valid source_refs incl. stems publish+verdict) → gate passes; corrupt role / sha /
   missing version each fail; flipping one stems pin hash fails gate with a source_refs error.
2. **Breakdown evidence** — new `_batch_rows_ok(state, doc)` re-checks **full** projected rows and edges:
   asset sheet/design(+voice chr), scene score-sheet/score with need; shot brief/visual/slate/draft/final/
   qa/stems with all needs (visual needs brief + scene asset sheet/design; draft needs visual+slate; final
   needs visual+slate+draft; qa needs final; stems needs final+qa); finish/close rows. Gate calls it.
   `tb propose breakdown` refuses explicit non-current script_revision; `tb approve` refuses breakdown
   batches whose script_revision no longer matches current project. Component spec wording that
   `not-needed` satisfied the gate removed (QM SPEC §4c; TB SPEC §6). Tests:
   `test_breakdown_gate_checks_full_rows_and_edges` (delete design row → fail; break stems→qa edge → fail),
   `test_breakdown_proposal_and_approval_enforce_current_revision`.
3. **Script sign-off** — `_record_marker` is the single revision-aware write path: for `dev-script` it adds
   `script_revision` for both attest and done override; QA attestations snapshot reviewed motion here too.
   State schema allows `script_revision` + `reviewed_motion` on `attest`/`done_override`. Derive checks the
   live revision for both attest and override records. Tests:
   `test_dev_script_signoff_schema_doctor_and_done_path` (attest → doctor 0; reopen → done → attest record
   has revision, doctor 0; revision change → not done with message).
4. **Post-publish QA binding** — `_motion_picture_snapshot` reads latest approved motion/picture evidence;
   `_record_marker` requires an approved motion/picture at QA attest time and stores `reviewed_motion`
   `{package, version, product, sha256, payload}`; derive re-derives current snapshot and fails QA when
   version or sha differs ("motion picture changed since QA"), keeping stems locked. Tests:
   `test_post_publish_qa_bound_to_reviewed_picture_version`.
5. **Prompt inputs** — `validate_recipe(recipe, step)` called in `pick_recipe` (both explicit-id and
   auto paths): requires canon slots `palette/style/scale/continuity/negatives` present in slots+template;
   requires `{setting}` for recipes serving `visual`/`motion`. Shipped `motion-lipsync` and `still-final`
   gained `Setting: {setting}.` + setting slot. Human compile output now prints `output: … · lint: …`.
   Tests: `test_recipe_validation_required_slots_and_setting` (bad recipe raises; visual without setting
   raises; shipped shot recipes contain setting).

## Minors
- flow.yml finishing line no longer includes score in handoff (noted deferred from v1 package); house
  version 0.1.3; review-history / template / tool versions updated; compile prints output + lint status.

## Annotations applied
The 20 annotation anchors from `round3-annotations.md` were added as comments near the relevant functions
in `quartermaster/qm.py` and `truthbook/tb.py` (comments only, no behavior change; tests re-run unchanged).

## Probes you can rerun
- Valid handoff: `_verify_pin` on fixture motion/picture primary → [] ; `check_gate` handoff with complete
  package → True; corrupt role/sha → errors (unit test above constructs the package).
- Gate: approve breakdown → inject dev-breakdown gate → done; delete `asset:chr-jill:design` row or
  `shot:…:stems`→qa edge → gate fails with missing rows / missing needs.
- Script: `qm attest dev-script`; `qm --json doctor` exit 0; `project.json.script_revision=v002` → step not
  done; `qm done dev-script` records script_revision too.
- QA: after QA attested, copy `publish/motion/picture/v001`→`v002` (rename payload + manifest path) → QA
  fails "motion picture changed since QA", stems locked.
- Recipes: recipe missing `style` or `{setting}` (visual/motion) → compile error at selection.

## Not changed / still deferred
All ten round-2 deferrals unchanged (audited by reviewer as acceptable). No new deferrals.
