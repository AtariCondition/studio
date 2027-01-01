# Studio changelog

## 2026-12-31 — Naming: Production Studio (PSHA) and ARK; the SPMS name retired

- ADR 0006 records the naming history: the original file-system-only standard was **Studio
  Production Method (SPMS)**; through iteration that spec became the kernel **ARK**, and with
  QUARTERMASTER and TRUTHBOOK added the bundle is **Production Studio for Hermes Agent (PSHA)**.
- LICENSE: Licensed Work restated as Production Studio for Hermes Agent (PSHA) — as released
  2026-12-31: ARK v1.0, QUARTERMASTER v0.1.14, TRUTHBOOK v0.1.4, HOUSE v0.1.3; Change Date set to
  December 31, 2030 (four years from publication).
- Swept the retired name from prose: schema titles → "… — ARK v1", `ark/STANDARD.md` → "ARK —
  Standard v1.0", ADOPTION/paths → `ark/`, docstrings and the example project title.
- Left on purpose (contract identifiers, see ADR 0006): `metadata.spms`, `spms_publish.py`,
  `.spms-generated`, `spms_apply`, test/temp names, schema `$id` paths; and historical records
  (CHANGELOGs, reviews, memos).

## 2026-12-28 — Production Studio protocol is the operative skill; SPMS skill removed

- Installed Hermes skill is now **`production-studio`** ("Use when running a Production Studio
  production."): ARK rules + QM + TRUTHBOOK + house pack + cloneable flow; bundles
  `references/STANDARD.md`, `references/ADOPTION.md`, QM/TRUTHBOOK refs, and canonical scripts
  (`validate.py`, `spms_publish.py`, `verify_delivery.py`, `schemas_bundle.py`).
- Retired and removed the old SPMS `production-method` skill (installed copy and repo `skills/`);
  `skills/production-studio/` is the vendored source of truth. Other skills' pointers updated to the
  Production Studio repo; `standards-guard` plugin relabelled for Production Studio / ARK.
- GitHub: TRUTHBOOK v0.1 (#2) and integration wiring (#4) closed as delivered; issue #8 signed off earlier.

## 2026-12-28 — Sign-off v0.8; review loop closed

- Director accepted `75a5b3d` (PRODUCTION-SPEC v0.8, 158 tests). Greybeard loop closed after round 7;
  round 8 was stopped mid-run. Remaining items are backlog, not blockers.
- Process failure recorded in `docs/reviews/2026-12-27-signoff.md`: rounds were chained past the agreed
  pause-after-each-round and beyond the intended-path sufficiency point; the director states he feels
  betrayed by the unbudgeted reserve-model spend/time. Future review rounds require one explicit go each,
  pause after every round, and stop once the stated pass criterion is met.

## 2026-12-28 — PRODUCTION-SPEC v0.8 (greybeard round 7 fixes)

- Round-7 blocker fixed + minor; memo `docs/reviews/2026-12-27-production-spec-round7.md`,
  notes `docs/reviews/2026-12-27-round7-fix-notes.md`.
  - ARK publisher finalises complete frameset inventory on republish: numbered frame files and embedded
    `frames[].path` re-versioned with the frames manifest; payload hash/bytes recomputed and historical
    approval.primary_sha256 pointed at the new hash — verdict never carried over, so a new primary hash
    must be approved (and provenance re-pinned) before promotion. Publisher 10/10 (two new frameset tests).
  - STANDARD §6/§9/§16 + publisher docstring document frameset republish hash/approval rule.
  - PRODUCTION-SPEC §10/§12 `starter@0.2` → `starter@0.3`.
- Tests: QM 26, TRUTHBOOK 31, ARK 84+10, scaffold 7 (158 total).

## 2026-12-28 — PRODUCTION-SPEC v0.7 (greybeard round 6 fixes)

- Round-6 blocker fixed + minors; memo `docs/reviews/2026-12-27-production-spec-round6.md`,
  notes `docs/reviews/2026-12-27-round6-fix-notes.md`.
  - ARK publisher finalisation regex now handles role-suffixed payload names (`…_vNNN_preview.ext`,
    `…_vNNN_frames.json`), not only extension-adjacent tokens; published primary+preview package keeps
    both names/manifest paths aligned on republish. Publisher test 8/8 (added primary+preview republish).
  - ARK STANDARD §16 + publisher docstring updated to validate-before-expose wording.
  - TRUTHBOOK SPEC materialization example now `python3 ark/validate.py <project> --level L1`.
- Tests: QM 26, TRUTHBOOK 31, ARK 84+8, scaffold 7 (156 total).

## 2026-12-28 — PRODUCTION-SPEC v0.6 (greybeard round 5 fixes)

- Two round-5 blockers fixed + minor; memo `docs/reviews/2026-12-27-production-spec-round5.md`,
  notes `docs/reviews/2026-12-27-round5-fix-notes.md`.
  - ARK publisher finalises staged manifest + payload filenames to the allocated version, validates the
    staged candidate at its exact committed path in a hardlinked shadow project BEFORE exposing `vNNN`
    in the real tree, then single no-replace rename; burn/staging cleanup on rejection. Publisher 7/7
    (new stale-filename republish test).
  - PRODUCTION-SPEC §3.2 materialization wording corrected: `dev-brief` is actionable with L1 hint (not
    locked) before materialization; `python3 ark/validate.py <project> --level L1` shown in all examples.
  - README lint example lints a compiled prompt (placeholder note).
- Tests: QM 26, TRUTHBOOK 31, ARK 84+7, scaffold 7 (155 total).

## 2026-12-28 — PRODUCTION-SPEC v0.5 (greybeard round 4 fresh-operator fixes)

- Five round-4 blockers fixed + minors; memo `docs/reviews/2026-12-27-production-spec-round4.md`,
  notes `docs/reviews/2026-12-27-round4-fix-notes.md`.
  - ARK publisher: checks entity record exists and creates `publish/<step>/` (first-publish path);
    STANDARD §9 staging text aligned (stage outside publish/deliverables); publisher test 6/6.
  - README quickstart + PRODUCTION-SPEC: explicit `--root`, approve returned IDs, script sign-off before
    breakdown; breakdown-before-materialization ordering note (`dev-brief` is the L1 blocker).
  - Breakdown gate close edges (`close:archive→finish:handoff`, `close:validate→close:archive`) derived
    from shared `_close_steps()` and tested.
  - `tb --json compile` provenance now includes `output`, `lint_ok`, `lint_errors` (plus nested lint).
  - Minors: stale `starter@0.2` current references → `starter@0.3`; legacy-board recovery documented
    (QM SPEC §5).
- Tests: QM 26, TRUTHBOOK 31, ARK 84+6, scaffold 7 (154 total).

## 2026-12-28 — PRODUCTION-SPEC v0.4 (greybeard round 3 fixes)

- Five round-3 blockers fixed + minors; reviewer memo `docs/reviews/2026-12-27-production-spec-round3.md`,
  fix notes `docs/reviews/2026-12-27-round3-fix-notes.md`, annotation map
  `docs/reviews/2026-12-27-round3-annotations.md` applied as code comments (comments only).
  - Handoff source pins matched against ARK manifest payload field `role` (was `payload_role`); valid
    handoff test added.
  - Breakdown gate re-checks full projected rows + dependency edges; TB refuses propose/approve at stale
    script revision; `not-needed` not accepted (spec wording fixed).
  - One revision-aware sign-off write path for `dev-script` (attest + done) with schema fields; doctor clean.
  - QA attestation snapshots reviewed motion/picture version + sha; superseding publish re-locks QA/stems.
  - Recipes validated at selection: required canon slots + `{setting}` for shot-serving recipes; shipped
    motion-lipsync/still-final consume setting; compile output prints output/lint. House v0.1.3.
- Tests: QM 26, TRUTHBOOK 31, ARK 84+5, scaffold 7 (153 total).

## 2026-12-27 — PRODUCTION-SPEC v0.3 (greybeard round 2 fixes)

- All 6 round-2 blockers fixed + minors; methodology notes for review in
  `docs/reviews/2026-12-27-round2-fix-notes.md`.
  - Breakdown gate: canonical linked approved batch, project+current script revision, applied (not
    `not-needed`), board rows rechecked; dev-script attestation revision invalidation.
  - Starter/reconciliation: minimum tree fixed (sequences/ required; L1-verified), init/expand share
    step builders, old-template boards refused, optional ≠ done, scene-asset needs union preserved.
  - Shots: `shot-brief` gate; every motion shot has an audio bed (silence bed allowed) because ARK v1
    draft_pair needs audio; draft needs visual+slate; QA is post-publish; stems need QA.
  - Handoff: ARK verify_delivery + studio-side inventory (master/stem/edit-list/readme), source pin checks
    against ARK manifests + approved verdicts, per-shot motion+stems coverage; score cues deferred from v1
    package; archive attest vs L2 closure.
  - House pin: verified at use (sha256), no silent re-pin on init, `tb pin --upgrade` archives old pack.
  - Rules: model{models}/media{outputs} scoping + filtering by profile/output; lint --output; recipes carry
    palette/style/scale/continuity/negatives; shot brief md refs read; provenance logs lint_errors; recipe/
    output conflict refused. House v0.1.2; template starter@0.3.
  - Minors: flow.yml wording; QM §4d/§2, reopen wording, `tb retract`, board Needs-you attest-only,
    recipe defaults, import/legacy prompt rules.
- Tests: QM 23, TRUTHBOOK 28, ARK 84+5, scaffold 7 (147 total).

## 2026-12-27 — PRODUCTION-SPEC v0.2 (greybeard round 1 fixes)

- Spec + code fixes for the 5 blocker groups from `docs/reviews/2026-12-27-production-spec-round1.md`:
  - Authority/write paths by record type; approver recorded (`approved_by: director`); verdict-before-publish
    flow; rejection = blocked verdict, history retained (no filesystem tombstone).
  - Bootstrap minimum tree specified; breakdown batches bound to project + script revision, validated
    (ids/refs/shots), applied status explicit/retryable (`tb apply`, `qm_apply`); `qm expand` add-only
    reconciliation merging missing needs; template `starter@0.2` adds `dev-kickoff`/`dev-canon` gates and
    `dev-breakdown` requires an applied batch; done now requires prerequisites (fixed point over DAG).
  - Shot chain: `motion-final` needs visual+slate+motion-draft and gates product `picture`; `stems` needs
    QA; slate cancel for silent shots; per-scene score = attest (sequence scope is ARK v2); handoff gates
    `package: handoff` and needs scene scores; `close:archive` attest + `close:validate` L2.
  - House pin immutable + sha256 verified, `tb pin --upgrade`; `flow.yml` marked descriptive; project rules
    override house by id; canon scope filtering; protected canon slots; recipes carry `output`/`version`/
    `continuity`; recipe selection by `--recipe`/`--output`; lint `region: full` for motion audio bans;
    compile provenance adds project-rules version; QM-step-id compile mapping; clear no-recipe errors.
  - Prerender viz: representable vs configurable stated; named product gates + recipe selection work now.
- Tests: QM 20/20, TRUTHBOOK 22/22, ARK 84+5, scaffold 7. House pack v0.1.1; template `starter@0.2`.
- Minors fixed: cross-refs, latest-version-per-product selection, optional notes/evidence wording,
  Needs-you/Stalls scoped to reference UI, ARK v2 score scope, worked example labelled smoke test.

The repo was clean-rewritten on 2026-12-27 into the final package layout (ARK kernel, QM, TRUTHBOOK, house
pack, skill, docs). Full per-commit history remains in git log; per-tool changes live in each tool's
`CHANGELOG.md`. Current state of the package:

## 2026-12-27 — Production Studio package v1 layout

- **ARK v1.0** (`ark/`) — shipped: STANDARD.md, 11 schemas, validator, publisher, delivery verifier, worked
  example, 84 + 5 tests. Greybeard-reviewed; example validates L2 clean.
- **QUARTERMASTER v0.1.10** (`quartermaster/`) — CLI + state schema + 18 tests; derived gates from
  ARK/TRUTHBOOK; resolution/audit records; optional steps; `apply` + `expand --batch`; `truthbook-approved`
  gate; condensed optional inline chat board (ENHANCEMENT in SPEC §2).
- **TRUTHBOOK v0.1** (`truthbook/`) — store + CLI + 16 tests; intake (kickoff/questionnaire/answers markdown),
  soul/canon/rule/breakdown proposals with director approve/reject; compile + lint from canon + ARK asset/shot
  + model profile + recipe, with provenance; scratch demo fill-in done.
- **House pack v0.1.0** (`house/`) — 10 studio rules, 5 model profiles (flux-3-klein, flux-2-klein,
  gpt-image-2, minimax-h3, ltx25), 5 prompt recipes, `flow.yml` baseline production flow; pinned into each
  project at `tb init` (`truthbook/_house/`).
- **Docs** — README rewritten; DEV-GUIDE updated (layout, formats allowance, DoD, process); QM & TRUTHBOOK
  specs separate core from optional enhancements and cover prerender visualization future types.
- **Tests consolidated** — `python3 run_tests.py` runs scaffold + ARK + QM + TRUTHBOOK.
- **Skills** — `skills/production-method/` is the Hermes skill for the stack.

Next (not in this rewrite): the full cloneable production spec document (greybeard logical-consistency
check), and the optional studio.lucasai.fyi app (issue #7).
