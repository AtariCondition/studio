# Review — PRODUCTION-SPEC.md v0.2 — greybeard round 2

- Date: 2026-12-27
- Reviewer: greybeard (gpt-6.2-sol)
- Target: repo `main` at `e427172` (PRODUCTION-SPEC v0.2 + round-1 fixes)
- Scope: internal logical consistency only (not security)
- Verdict: **DO NOT SIGN OFF**
- Delegation: `deleg_5df11949`
- Note: all 138 shipped tests passed; independent scratch probes reproduced the gaps below.

## Remaining blockers

1. **Breakdown approval does not prove the current plan was applied** — Prod §§2, 3.2, 4.3–4.4;
   `qm.py:394–425, 1188–1220`; `tb.py:469–481, 548–600`. `qm expand` accepted a batch with no `project_id`
   or linked approved proposal. Gate passed for an old applied batch after the script revision changed,
   and after `qm init` for a pre-board `not-needed` batch whose rows were never created. Fix: require a
   canonical project+revision-bound approval; distinguish deferred from applied; recheck evidence at gate;
   define how a new script revision invalidates script sign-off / breakdown readiness.

2. **Starter and reconciliation can produce the wrong board** — Prod §§3.1, 3.4, 4.3–4.4; QM §§4b–5.
   Minimum tree fails L1 without `sequences/`; breakdown needs `project_id`+`script_revision`. `qm init`
   omits scene-asset needs on shot visuals; expansion silently drops them when referenced ARK asset has
   no board rows. Expanding an actual `starter@0.1` board mixed old/new gates under old version. An
   optional step with early completion condition showed `done` despite unresolved prerequisite. Fix:
   correct minimum tree; share projection logic between init and expand; migrate or reject old boards;
   separate "does not block" from "is done".

3. **Silent-shot and QA sequence not runnable as written** — Prod §§3.4, 8; QM §5; ARK §8. Cancelling
   slate removes the audio reference, but generated ARK motion needs a draft pair bound to a consumed
   audio hash; shipped no-audio LTX route cannot supply it. Draft unlocks before slate. QA text says
   "before the shot is approved" though it needs an already-approved publish. Whole-project L1 passed
   with the shot's brief/beats removed. Fix: conforming silent-shot path; draft's real input
   prerequisites; separate candidate review vs post-publish QA; name what proves the shot brief exists.

4. **A verified folder is not a verified editor turnover** — Prod §3.5; QM §5; ARK §13; `qm.py:427–457`.
   A designated `handoff` with only a master+README passed both QM gate and ARK L2. A bad source pin
   still passed the QM gate alone. Fix: define + check commissioned inventory and studio-side pins for
   the selected version; specify a v1 publish source for score cues or defer them from the package (cue
   attestation is not a source pin); distinguish editor readiness from L2 closure.

5. **House pin diagnosed, not enforced or retained** — Prod §§5.1, 6, 12; `tb.py:87–106, 261–335,
   766–783`. After modifying pinned bytes, doctor failed but compile/lint succeeded under old pin
   metadata. With pin missing, `init` silently recreated it; `--upgrade` replaced the only local copy.
   Fix: verify id/version/sha256 before use; refuse implicit re-pinning; retain or explicitly archive
   prior packs.

6. **Prompt rules do not follow the selected model or output** — Prod §§5.4, 6–7; TB §§5, 6c;
   `tb.py:816–841, 1006–1095`. A FLUX-only rule incorrectly failed a GPT Image compile. A legitimate new
   video profile + `visual` clip recipe compiled `Avoid: song` because the house video ban keys only on
   `motion`. Shipped recipes omit some canon slots (e.g. `style` in `still-final`); ARK markdown brief
   refs interpolated as dicts, not read. Fix: filter rules by selected profile and media; resolve both
   ARK brief forms; define required canon slots; align provenance claim with logged `lint_ok`; specify
   lint/evidence required for imported/legacy prompts.

## Minors

- `flow.yml` labelled descriptive but still assigns sheets to TRUTHBOOK, implies automatic ARK placeholder
  creation, and calls rejected stills tombstones.
- QM §4d still implies batches can add arbitrary viz rows; mention ARK product allowlists where new
  products are described.
- QM `reopen` tells TRUTHBOOK-gated users to change ARK; no TRUTHBOOK retraction verb shipped. QM §2
  promises one-click approval and stale-work tracking; renderer has neither; "Needs you" includes some
  non-attest gates.
- Direct-action audit wording vs fields stored; CLI wording vs manual ARK registry transactions.
  Document recipe defaults; reject or honor conflicting `--recipe`/`--output`.

## Round-1 fixes confirmed

- Approval/ownership authorities named; `approved_by: director`; rejected proposals terminal;
  verdict-before-promotion agrees with ARK.
- Breakdown/QM: soul and canon gates, required-step fixed-point ordering, ordinary add-only merges,
  explicit failure/retry work (held QM lock returned failure; retry applied the batch).
- Shots/turnover: `motion/picture`, final-after-draft, stems-after-QA, per-scene score attestations,
  named handoff selector, separate archive/L2 rows present.
- House/viz: same-ID rule replacement, canon scope filtering, full-prompt bans on motion, versioned
  recipe selection, named-product gates, current-vs-future viz distinction in place.
- Round-1 minors fixed (cross-refs, latest-primary/hash wording, optional notes/live evidence,
  chat-navigation scope, ARK v2 score scope, smoke-test label).
