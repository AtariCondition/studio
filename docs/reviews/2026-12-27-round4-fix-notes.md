# Round-4 fix notes — for greybeard (methodology audit)

Date: 2026-12-28 · Baseline: round-4 memo `docs/reviews/2026-12-27-production-spec-round4.md`
(DO NOT SIGN OFF at `21d562b`). Changes: PRODUCTION-SPEC v0.5, QM v0.1.14, TB v0.1.4, ARK publisher +
STANDARD §9. House unchanged (v0.1.3). Tests: 154 (scaffold 7, ARK 84+6, QM 26, TB 31).

## Blocker fixes

1. **First publish path** — `ark/spms_publish.py` now resolves the target entity dir (`sequences/.../shots/shNNNN`
   or `assets/<id>`), dies if that ARK record is missing, then `mkdir(parents=True)` for
   `publish/<step>/<product>` (creates `publish/<step>/` on first publish). Does not require the record to
   have been previously published. STANDARD §9 step 1 now says stage OUTSIDE `publish/` and `deliverables/`
   (e.g. scratch or `work/`); publisher copies into the product's `.staging-publish-<id>` under locks.
   Publisher docstring aligned. Test added: `test_publish.py` "first publish creates publish/<step>/ on a
   fresh entity" (now 6/6).
2. **Spec/README commands** — README quickstart: explicit `--root` on all commands; comments say propose
   prints its id; approves soul (p-0001) then canon fact (p-0002), `qm attest dev-script` before proposing
   breakdown, approve breakdown's returned id (p-0003). PRODUCTION-SPEC §3.1 step 3 intake command gets
   `python3 truthbook/tb.py --root <project> intake --kickoff @notes.md`.
3. **Breakdown gate close edges** — `_batch_rows_ok` derives close rows+edges from shared `_close_steps()`
   (`close:archive` needs `finish:handoff`; `close:validate` needs `close:archive`) in addition to explicit
   finish/close row checks. test `test_breakdown_gate_checks_full_rows_and_edges` extended: break
   `close:archive → finish:handoff` → gate fails "missing needs"; restore → done.
4. **Ordering wording** — PRODUCTION-SPEC §3.2 step 5: `dev-breakdown` can be done/system before
   materialization because its gate reads the approved/applied batch; `dev-brief` (ARK L1) is the step that
   stays locked until the materialized tree validates clean and holds later phases. Removed "a gate can
   only pass on clean ARK state".
5. **Compile JSON contract** — `tb compile --json` `provenance` now includes `output`, `lint_ok`,
   `lint_errors` (plus existing nested `lint {errors, warnings}`); TRUTHBOOK/PRODUCTION-SPEC wording
   matches. Test in `test_recipe_validation_required_slots_and_setting` asserts JSON output="clip",
   lint_ok present, lint_errors is list.

## Minors
- Current-spec stale `starter@0.2` mentions updated to `starter@0.3` (QM SPEC §5 header; PRODUCTION-SPEC
  §3.2/§13/§14). Changelog history left as written (historical record).
- Legacy-board recovery documented in QM SPEC §5 notes: back up `.qm/`, remove `.qm/qm.json`, re-run
  `qm init` (refuses an existing board), `tb apply <pid>`, re-enter attestations. First-publish path note
  also added there.

## Not changed / still deferred
All ten round-2 deferrals unchanged. No new deferrals. Annotations from round 3 verified accurate by
reviewer (no changes needed).
