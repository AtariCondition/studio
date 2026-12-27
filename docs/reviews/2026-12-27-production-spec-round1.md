# Review — PRODUCTION-SPEC.md v0.1 — greybeard round 1

- Date: 2026-12-27
- Reviewer: greybeard (gpt-6.2-sol)
- Target: `docs/PRODUCTION-SPEC.md` v0.1 draft, repo `main` at `2dd4bca`
- Scope: **internal logical consistency only** (not security)
- Verdict: **DO NOT SIGN OFF**
- Delegation: `deleg_dbd9284d`

## Blockers

### 1. Approval and ownership
- Universal proposal rule vs direct director plan actions and bootstrap projection from ARK; ARK "never
  owns truth" conflicts with ARK owning script/breakdown facts; per-asset TRUTHBOOK description called
  authoritative while §13 says those entries aren't built; TRUTHBOOK records date + proposal id but not the
  approver promised by §2.
  *Direction:* define authority and write path by record type; separate editable drafts from approved
  values; name the authoritative asset-sheet location now; distinguish stored approver identity from the
  director-only operating convention.
- §8 puts the director's verdict after publication, but ARK requires an approved verdict on the package
  primary and consumed payloads **before** promotion. "Rejected = tombstone" misreads ARK: ARK keeps
  published history and blocks new use by hash (incl. revoked).
  *Direction:* review candidate → record verdict via ARK registry → promote; exact role/version/hash pins
  for consumption; distinguish terminal proposal rejection, payload rejection/revocation, and retained
  historical packages.

### 2. Bootstrap, breakdown and QM gates
- Bootstrap refers to an unnamed project skeleton; `ark/seeds/` only has registries, yet `qm init` requires
  `project.json`. Breakdown is written before placeholders; ARK requires referenced assets/shots to exist
  with two-way scene/shot membership.
  *Direction:* name a clean starter / minimum initial tree; stage breakdown+batch against a named script
  revision; specify when crew creates asset/shot records and validates the reconciled ARK state.
- `qm expand` accepts batch-shaped YAML without checking approved proposal/project; `tb propose breakdown`
  checks asset-id syntax + scene id presence, not shot ids/cross-refs. Expansion only adds missing step
  ids: doesn't update existing visual deps, silently omits unknown asset steps. A simulated QM lock failure
  still left proposal approved with exit 0.
  *Direction:* bind batches to project + source revision + approved proposal; validate ids/refs before
  applying; specify add-only vs reconciliation semantics incl. shots in multiple scenes; give unapplied
  approvals an explicit retryable status.
- `starter@0.1` has no `truthbook-approved` gate. Available checks are soul status, min canon version, or
  existence of any batch YAML — not approval of the required revision or successful expansion. Shot briefs
  use whole-project L1. QM resolves passing gates/director marks before checking prerequisites; fixture
  reports `dev-breakdown` done while `dev-script` actionable.
  *Direction:* specify separately what proves completion, what permits starting, what unblocks successors;
  name required TRUTHBOOK approvals + target revisions in the template; define behavior when evidence or a
  prerequisite changes.

### 3. Shot production and turnover
- Stated shot chain != implemented: motion-final does not depend on draft attestation; stems do not depend
  on QA; final accepts any approved `motion` product, not specifically `picture`. Slate step created for
  every shot while prose says conditional. ARK still requires an approved draft record bound to exact
  still/audio pair for generated motion, even same-family.
  *Direction:* define silent-shot audio-pair policy; bind draft approval to actual inputs + family map
  before final spend; align product gate and dependency graph with intended draft/review/stems order.
- Every scene score row checks the same unconstrained `fx-score/sound` target and doesn't depend on its
  score sheet. Handoff has no finishing deps or package selector. Fixture delivery with only a master+README
  marks handoff done; L2 marks close done with no archive/prune evidence.
  *Direction:* choose a v1-compatible per-cue target or defer the gate; require the designated turnover
  package + commissioned inventory + studio-side source-pin validation; separate archive/prune sign-off
  from L2 conformance.

### 4. House pack and prompt contract
- `tb init` replaces an existing `_house`; compile/doctor fall back to studio pack if `_house` missing while
  compile reports pin from metadata; doctor doesn't compare metadata with pack used. `flow.yml` describes
  flow but doesn't drive QM's hard-coded template.
  *Direction:* verified immutable pin + separate upgrade op retaining old inputs; refuse missing/mismatched
  project pin; mark flow.yml descriptive; version actual projection/expansion rules separately.
- Project rules are concatenated with house rules, not overrides. Canon scope ignored; brief/slot inputs can
  replace canon-derived slots; shipped recipes don't consume `continuity`. Lint checks terms in body and
  required phrases anywhere; doesn't verify semantic/render constraints; motion prompt with `song` in
  `Avoid:` passed lint.
  *Direction:* specify scope, precedence, protected slots, how exceptions are recorded; separate lexical
  checks from crew checks + explicit render params; state whether motion bans cover full prompt or only
  positive body.
- §3.4 permits recording instead of compiling; §8 says never bypass. `--step` takes recipe key (`motion`)
  not QM's `motion-final`; `--model` takes profile id not actual route. No recipe for `voice`. Compile emits
  rule ids but no project-rules revision, exact render model/params; log doesn't retain full provenance.
  *Direction:* define QM→recipe mapping and manual/imported paths incl. required lint/evidence; distinguish
  compile output from run receipt; mark durable linkage pending until specified.

### 5. Future visualizations
- Recipes selected by step+profile, not output media; shipped recipes don't declare `output`; adding a
  recipe under same step/profile gives callers no way to select it. Batch expansion can't add arbitrary
  visualization rows. ARK has enumerated steps/media kinds + optional product allowlists.
  *Direction:* distinguish schemas-can-represent from current-CLI-can-configure; define recipe selection and
  named-product gates for extra visualization rows; reserve ARK changes for genuinely new media/scope
  contracts.

## Minors
- §3.3 ref should point to §7 not §13; §3.4 provenance ref should point to §5.4 not nonexistent §6.4;
  §3.5 repeats "shot list".
- §4.4 should document latest-version-per-product primary selection; QM reads manifest hash without
  recomputing; `truthbook-approved` can only be undone at TRUTHBOOK source, not ARK.
- §4.4 notes/reasons are optional; separate live system evidence from persisted director events; not every
  gate supplies payload/timestamp/verdict.
- §11/§14 separate shipped behaviour from UI plans: inline "Needs you" lists actionable attestations, not
  TRUTHBOOK proposals; "Stalls" lists locked rows, not tracked stale work; scope CLI-mapping invariant to
  production-state changes, not chat navigation.
- §12–13 reconcile ARK v1.1 sequence-scope with ARK §13 (new sequence/project publish scope = v2). §10 label
  worked example as integration smoke test, not proof of fresh production through handoff.

## Summary
Round 1 reviewed main at 2dd4bca; no files changed. Scratch demo reproduced 36-row board + healthy doctors.
Read-only probes confirmed gates resolve out of order, a master-only package satisfies handoff, accepted
breakdowns can fail to reach/update the board. Resolve those contracts, ARK approval sequence, and provenance
guarantees before round 2.
