# Review — PRODUCTION-SPEC v0.7 — greybeard round 7 (final approval check)

- Date: 2026-12-28
- Reviewer: greybeard (gpt-6.2-sol)
- Target: `main` at `a1ebbf1` (PRODUCTION-SPEC v0.7; ARK publisher role-suffix fix; QM v0.1.14; TB v0.1.4)
- Pass criterion: error-free replication of intended results; edge cases backlog, not blockers.
- Verdict: **DO NOT SIGN OFF** — preview republish fixed; frameset republish still fails.
- Delegation: `deleg_6279b620`

## Blocker
- **ARK STANDARD §§6, 9, 16; PRODUCTION-SPEC §7 — frameset republish.** A valid two-frame frameset
  published as v001 and passed L2. Republishing untouched copy finalized `_v002_frames.json` + outer
  manifest path but left numbered frame files and embedded `frames[].path` at v001; validation rejected and
  burned v002. Framesets are documented supported today. Direction: finalize complete frame inventory;
  preserve approval for exact primary bytes — if rewriting the index changes its hash, require approval of
  the new hash rather than carrying old verdict forward; add unchanged-copy v001→v002 regression.

## Verified
- Preview republish passed (untouched copy → v002, both payload names/paths/hashes preserved, staging
  unchanged, L2 clean, stale `_v001_preview.png` did not fail validation).
- Docs/board matched; shadow-tree validation; TRUTHBOOK materialization command; before materialization
  dev-breakdown done/system, dev-brief actionable, later locked.
- README quickstart + fresh one-shot flow passed through compile, publish, verified handoff, L2 close:
  21/21 QM steps done without overrides. 156 tests passed; 20 annotation anchors accurate.

## Minor
- PRODUCTION-SPEC §§10, 12 still current-tense `starter@0.2`; active template `starter@0.3`.
  Repro files in `/opt/data/cache/scratch/studio-round7.jufukgpe/` (path exact:
  `/opt/data/cache/scratch/studio-round7.jufukgPe/`).
