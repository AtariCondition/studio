# Review — PRODUCTION-SPEC v0.5 — greybeard round 5 (fresh-operator final check)

- Date: 2026-12-28
- Reviewer: greybeard (gpt-6.2-sol)
- Target: repo `main` at `f007e1e` (PRODUCTION-SPEC v0.5; QM v0.1.14; TB v0.1.4; house v0.1.3)
- Pass criterion: error-free replication of intended results; edge cases are backlog notes, not blockers.
- Verdict: **DO NOT SIGN OFF** — 154/154 tests passed; fresh run followed README/SPEC to 21/21 steps done,
  no gate overrides or manual publish dirs; annotations 20/20 accurate; two documented contracts still
  disagreed with the tools:
- Delegation: `deleg_b3ddf761`

## Blockers

1. **ARK STANDARD §9 steps 3–5 — finalisation + validation ordering.**
   Normal second publish stamped manifest `v002` but left the payload named `…_v001.png`; the public `v002`
   directory was visible when validation started, validation failed, and the version was burned. Retry
   succeeded only when the caller supplied the `v003` filename. Direction: finalize payload names inside
   staging, validate the staged package before exposing the allocated version.
2. **PRODUCTION-SPEC §3.2 step 5 — materialization wording.**
   Before materialization `dev-breakdown` showed done/system (correct), but `dev-brief` was **actionable**
   with an L1 error hint, not **locked** as the round-4 wording claimed; later phases did stay locked.
   Inline `ark/validate.py --level L1` also exits 2 without the project path. Direction: describe the
   actual board state and show `python3 ark/validate.py <project> --level L1`.

## Confirmed
- Fresh-operator run followed README/SPEC + linked ARK instructions from a minimal tree to 21/21 steps
  done; first publishes created `publish/<step>/` from external staging; ARK L1/L2, both doctors, handoff
  (relocated verify + decode), OTIO reopen + pinned media all passed. Fixtures only, no paid renders.
- Explicit roots, IDs p-0001/p-0002/p-0003, script sign-off before breakdown, close-edge gate test,
  compile JSON fields on pass and fail — all verified.
- Minor: README literal `--prompt "..."` fails lint (placeholder) — label placeholder or lint compiled prompt.
