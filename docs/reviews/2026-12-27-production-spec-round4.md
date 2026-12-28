# Review — PRODUCTION-SPEC v0.4 — greybeard round 4 (fresh-operator verification)

- Date: 2026-12-28
- Reviewer: greybeard (gpt-6.2-sol)
- Target: repo `main` at `21d562b` (PRODUCTION-SPEC v0.4; QM v0.1.13; TB v0.1.3; house v0.1.3)
- Pass criterion (director): error-free replication of intended results — a fresh operator clones a
  project and runs the intended flow end-to-end without dead ends or misleading instructions; unlikely edge
  cases are backlog notes, not blockers.
- Verdict: **DO NOT SIGN OFF** (the fresh project reached archive, 22/22 QM steps done, but required
  command/staging corrections; 157 shipped tests passed; all 20 annotation anchors verified accurate)
- Delegation: `deleg_054e1c95`

## Blockers (intended path)

1. **First publish path** — staging under `publish/` as ARK §9 instructed is rejected by the publisher;
   staging outside fails on a fresh entity unless `publish/<step>/` already exists. Publisher + docs
   disagree; fix the CLI/docs first-publish path.
2. **Spec/README commands** — PRODUCTION-SPEC intake command omitted `--root`; README quickstart
   `approve p-0001` approved the soul, not the breakdown; canon/breakdown stayed proposed and the board
   stalled. Use explicit roots, approve returned IDs, show script sign-off before breakdown.
3. **Breakdown gate edges** — all row/edge probes passed except close edges: removing
   `close:archive → finish:handoff` or `close:validate → close:archive` still let the gate pass. Derive
   close edges from the shared builders for full coverage.
4. **Ordering wording** — spec implied a gate only passes on clean ARK state; `dev-breakdown` showed
   done/system before ARK materialization (L1 still failed for missing asset/shot). Clarify
   breakdown approval/application can precede materialization, and `dev-brief` (L1) blocks later phases.
5. **Compile JSON** — `tb --json compile` omitted `output` and did not expose documented `lint_ok`/
   `lint_errors` shape; only human output/event log had them.

## Confirmed
- Round-3 probes: valid handoff passes + isolated role/hash/missing-verdict fail; stale-revision
  propose/approve refused; dev-script attest/done revision persisted + doctor clean + invalidation on
  change; real v002 publish invalidates QA and locks stems; recipe slot/setting validation works; shipped
  still/motion prompts keep markdown setting. Only full breakdown-edge coverage failed.
- End-to-end: with command/staging corrections, a fresh one-shot scratch project passed ARK L1/L2, both
  doctors, handoff verification, relocated handoff folder checks + decode, OTIO reopen + pinned media match.
- Annotations: 20/20 present in substance and accurate.

## Minors/backlog
- Stale starter@0.2 mentions; document legacy-board recovery (`qm init` refuses an existing board).
  Repro scripts/fixtures under `/opt/data/cache/scratch/studio-round4.EOTNWU/`.
