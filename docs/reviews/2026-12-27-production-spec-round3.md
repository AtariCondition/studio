# Review — PRODUCTION-SPEC v0.3 — greybeard round 3

- Date: 2026-12-28
- Reviewer: greybeard (gpt-6.2-sol)
- Target: repo `main` at `051aa9b` (PRODUCTION-SPEC v0.3 + round-2 fixes; template starter@0.3)
- Scope: core CLI path internal logical consistency only
- Verdict: **DO NOT SIGN OFF** (all 147 tests passed; independent CLI probes found 5 blockers)
- Delegation: `deleg_921ccef2`
- Annotation map written by reviewer: `docs/reviews/2026-12-27-round3-annotations.md` (20 anchors)

## Remaining blockers (as found)

1. **Handoff source pins** — `_verify_pin` matched `payload_role` against manifest payloads, but ARK manifests
   call the field `role`; a complete valid handoff failed QM and the bad-pin probe was a false reassurance.
   Direction: match ARK manifest `role`; test a valid handoff + isolated role/hash/verdict failures.
2. **Breakdown evidence** — gate caught missing `asset sheet` but stayed done after deleting `design`,
   `slate`, `score-sheet`, or a dependency edge; TB allowed proposing/approving a v002 batch while v001 was
   current, then applying after revision change. Direction: verify full projected rows + dependency edges;
   enforce current revision at propose and approve; drop component-spec claims that `not-needed` satisfies
   the gate.
3. **Script sign-off** — `qm attest dev-script` writes `script_revision`, rejected by the shipped state
   schema (`qm doctor` exits 1); `qm done dev-script` took attest path but omitted revision and exited 0
   without completing. Direction: one revision-aware write path + schema match.
4. **Post-publish QA** — QA attested for motion/picture v001 stayed done after v002 was published; stems
   unblocked. Direction: bind QA attestation to reviewed picture version/hash and re-derive on change.
5. **Prompt inputs** — a pinned recipe without `style` compiled cleanly and dropped approved style;
   `motion-lipsync`/`still-final` discarded resolved `setting`. Direction: validate required canon slots
   at selection; require shot-serving recipes to consume setting.

## Minors
- flow.yml still listed score in handoff; stale version references; compile human output did not print
  output/lint shape promised in Production §5.4.

## Confirmed / deferrals
- Round-2 blocker probes re-run and confirmed fixed (stale/deferred/unapproved/unbound breakdown rejection;
  old-template refusal; add-only reconciliation; optional-not-done; shot brief/beats; silent slate + paired
  motion publish; master-only rejection; pin tamper/missing/archive; rule filtering; recipe slots; md brief;
  retract without row removal).
- All ten deferrals audited; none needs reversal under stated scope.
