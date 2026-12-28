# Review — PRODUCTION-SPEC v0.6 — greybeard round 6 (final approval check)

- Date: 2026-12-28
- Reviewer: greybeard (gpt-6.2-sol)
- Target: `main` at `9bf9afb` (PRODUCTION-SPEC v0.6; ARK publisher round-5 fix; QM v0.1.14; TB v0.1.4)
- Pass criterion: error-free replication of intended results; edge cases backlog, not blockers.
- Verdict: **DO NOT SIGN OFF** — primary-only production path passed end-to-end; the publisher still
  fails a documented republish case with a role-suffixed payload.
- Delegation: `deleg_b32e7658`

## Blocker
- **ARK STANDARD §§6, 9 — role-suffixed payload filename finalisation.** A valid still package with a
  `primary` + `preview` published as v001 and passed L2. Republishing an unchanged staging copy renamed
  the primary but left `…_v001_preview.png` unchanged; validation rejected and burned v002. §9 promises
  every payload finalized; a preview is a standard payload role, not an edge case. Finalize role-suffixed
  filenames + manifest paths before validation and add a regression for primary+preview republish.

## Verified
- Fresh README/SPEC run reached 21/21 QM steps done with no Studio command corrections or gate overrides;
  second `motion/picture` publish accepted an untouched v001 staging copy and produced matching v002
  manifest/payload names; compile/lint, ARK L1/L2, both doctors, relocated handoff + decode, OTIO
  relink all passed.
- Validate-before-expose works (validator saw invalid candidate only in shadow tree; filesystem watch saw
  no creation/move-in for rejected v003; number burned; next valid publish v004).
- §3.2 matches board: before materialization dev-breakdown done/system, dev-brief actionable with L1
  hint, later phases locked; `python3 ark/validate.py <project> --level L1` works.
- 155 shipped tests passed; 20 prior annotation anchors accurate.

## Minors
- ARK STANDARD §16 and publisher docstring described rename-before-validation; TRUTHBOOK SPEC
  materialization example omitted `<project>`. Repro files in
  `/opt/data/cache/scratch/studio-round6.FQ6YNd3k/`.
