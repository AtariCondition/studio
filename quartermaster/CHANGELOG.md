# Changelog — QUARTERMASTER

## v0.1.14 — 2026-12-28 (spec round-4 fresh-operator fixes)
- Breakdown gate `_batch_rows_ok` also checks close-step needs derived from `_close_steps()`
  (close:archive→finish:handoff, close:validate→close:archive).
- Docs: ordering note (breakdown pass before materialization; dev-brief is the ARK L1 blocker),
  legacy-board recovery procedure, first-publish path note, template refs updated.
- ARK publisher first-publish path fixed alongside (creates publish/<step>/; checks entity record).
- Tests: 26/26.

## v0.1.13 — 2026-12-28 (spec round-3 fixes)
- `_verify_pin` matches delivery pin `payload_role` against ARK manifest payload `role`.
- Breakdown gate uses `_batch_rows_ok`: full projected rows + dependency edges rechecked at gate time.
- Single revision-aware marker path: dev-script attest + done store `script_revision`; QA attest snapshots
  approved motion/picture version+sha (`reviewed_motion`); derive fails QA when picture changes; schema
  allows these fields.
- Board/needs comments from round-3 annotation map added (comments only).
- Tests: 26/26.

## Unreleased — v0.1.12 (2026-12-27, spec round-2 fixes)
- Template `starter@0.3`: `shot:…:brief` gate `shot-brief` (brief prose/md + beats); slate described as
  audio bed (silence/room tone allowed, required for ARK draft_pair); `motion-draft` needs visual+slate;
  `qa` post-publish; `handoff` no needs (score cues deferred from v1 package); init/expand share step
  builders; init adds scene-asset needs to shot visuals.
- Derive: optional steps no longer auto-done (need own completion + prerequisites); dev-script attestation
  stores script_revision and fails when project revision changes.
- Gates: `truthbook-approved/breakdown` requires canonical approved batch + linked approved proposal +
  matching project_id/current script_revision + `qm_apply=applied` + board rows present; `shot-brief` added;
  `deliverable-verified` with package runs ARK verifier + studio-side handoff verification (inventory
  master/stem/edit-list/readme, source pins vs ARK manifests/verdicts, per-shot motion+stems coverage).
- Expand: canonical path + proposal link + project/script binding + template version check; scene ARK asset
  without board rows refused; shared builders; old-template boards refused; doctor flags template mismatch.
- `reopen` names TRUTHBOOK source (`tb retract`); board Needs-you = attest gates only.
- Tests: 23/23.

## Unreleased — v0.1.11 (2026-12-27, spec round-1 fixes)
- Template `starter@0.2`: adds `dev-kickoff` (truthbook-approved soul) and `dev-canon` (truthbook-approved
  canon ≥1); `dev-brief` needs dev-kickoff; `dev-script` needs dev-canon; `dev-breakdown` gate is
  truthbook-approved `breakdown` (applied batch) and needs dev-script; `motion-final` gate product
  `picture` + needs visual, slate, motion-draft; `stems` needs motion-final + qa; per-scene score is an
  attest needing its cue sheet; handoff gates `deliverable-verified{package: handoff}` and needs all scene
  score steps; close split into `close:archive` (attest) + `close:validate` (ARK L2).
- Done now requires prerequisites resolved (fixed point over phase/needs DAG): a passing gate or director
  mark on a step with open prerequisites stays locked ("completion condition met — waiting on
  prerequisites") and counts done only when prerequisites resolve. Next/actionable unchanged definition.
- `truthbook-approved/breakdown` passes only for an approved batch with `qm_apply.status` applied/not-needed.
- `deliverable-verified` accepts optional `package` selector (e.g. handoff); schema gate gains `package`.
- `qm expand` rewritten: requires approved batch (`id`+`approved_at`), binds project_id + script_revision
  (mismatch refused), validates ids/shots/scene asset refs before mutation, add-only reconciliation
  merging missing needs (union of scene assets for shots in multiple scenes), mirrors starter@0.2, writes
  `qm_apply` into in-project batches.
- Tests: 20/20 (added gate/dependency/package/pre-prerequisite tests).

## Unreleased — v0.1.10 (2026-12-27)
- `truthbook-approved` gate kind (`what`: soul | canon | breakdown) reads `<root>/truthbook/truthbook.json`.
- `qm expand --batch truthbook/breakdowns/p-NNNN.yml`: idempotent expansion from an approved TRUTHBOOK
  breakdown batch — adds asset steps (sheet/design/voice), scene score steps and shot steps (brief →
  stems); shot `visual` needs the scene's asset sheet+design steps (so stills lock until characters/
  locations are done). Steps carry `notes: from breakdown <id>`.
- BrokenPipe handled cleanly when output is piped. Tests: 18/18.

## Unreleased — v0.1.9 (2026-12-27)
- "open in chat" is an explicit small button on actionable rows (replaces clickable step titles); titles are
  plain text again. Removed duplicated locked-row block from the v0.1.8 edit.

## Unreleased — v0.1.8 (2026-12-27)
- Step titles are clickable ("work on this step"): inline stopgap sends `/compress QM step <id> at <root>`
  (refocus this chat's context on the step) then `QM: work <step> (root=…)`; Hermes replies with a primed
  brief for a new chat. Real open-new-chat lives in studio.lucasai.fyi (issue #7).

## Unreleased — v0.1.7 (2026-12-27)
- Chat board condensed: only phases with actionable steps are expanded (plus "Needs you" when non-empty);
  fully-locked/completed phases, done/removed groups and Stalls start collapsed. Full view moves to the
  future studio.lucasai.fyi app (ADR 0005).
- Tests: 18/18.

## Unreleased — v0.1.6 (2026-12-27)
- Frozen/done/removed rows are read-only: the optional note input disappears once a row is staged (frozen
  label shows the typed note) and done/removed rows have no input at all — the note (if any) is embedded
  as a plain `note: …` line in the row; no note → no line. Resolution line now shows who/how/when only.
- Tests: 18/18.

## Unreleased — v0.1.5 (2026-12-27)
- Row layout: step id badge moved to the left (title-like metadata); template steps now carry a `desc`
  one-line description (e.g. sheet: "tells reference models what the character looks like") rendered as the
  subtitle instead of only the gate hint; `desc` allowed in qm-state schema.
- Step notes re-added as OPTIONAL: each actionable row has a `note (optional)` input (also used as optional
  remove reason), shown as `note: …` once saved; CLI `qm edit --note` still available. No required notes.
- Tests: 18/18.

## Unreleased — v0.1.4 (2026-12-27)
- Row UX simplified: buttons are **done** / **remove**; once clicked the row freezes showing "done (unsaved)"
  or "marked remove (unsaved)" with **undo**; no note/reason inputs (notes optional via CLI --note); edit-note
  removed (undo covers edits); internal "attest" op never shown to the user.
- CLI relaxations: `qm attest` / `qm done` / `qm cancel` no longer require a note/reason (optional --note /
  --reason); schema `cancelled.reason` optional. Tests: 18/18.

## Unreleased — v0.1.3 (2026-12-27)
- Optional steps: `qm optional <step> on|off` sets `optional: true` on a step (schema updated). Optional
  steps are excluded from phase progress denominators, never block later phases or needs, keep an "optional"
  badge in board/CLI, and can still be done or cancelled. Tests: 18/18.
- Board: removed the encouragement banner ("assets locked and loaded…"); fully-locked phase cards lose their
  colour accent and locked step titles/gates are greyed so attention stays on what is next.
- SPEC §4b documents how done is decided (system gates re-derived from ARK, director-only attest/override,
  optional steps) and that the template evolves with TRUTHBOOK + the first project.

## Unreleased — v0.1.2 (2026-12-27)
- Draft→Save board: row actions (Mark done / Edit note / Cancel / Undo) only stage a client-side draft; a
  sticky bar shows unsaved count with **Save changes** and **Discard**. Save sends one hidden chat prompt per
  change via window.hermes.send (`QM: apply <root> <json>`, ≥1.15 s spacing, ≤490 chars each); nothing is sent
  without Save; bridge-unavailable message if not in a live preview frame.
- New CLI verb `qm apply <json>` mapping board ops {attest, done, edit, cancel, reopen} onto the existing
  verbs (tested). Row action prompts removed from static attributes in favour of draft/save.
- Inline bridge requirement documented (SPEC §2.0): ::preview live iframe only when the HTML is inside the
  session working directory; board copied there for display; prompts include the project root.
- Tests: 17/17.

## Unreleased — v0.1.1 (2026-12-27)
- Audit/undo: every done step resolves with a record (`how` attest/override/system/cancelled, `by`, `at`,
  `note`); system-done evidence lists the linked ARK payload path, package, sha256 and verdict (by/at/note)
  or verified delivery package. New `qm history <step>` (text or `--json`). `qm reopen` clears director marks
  only; system-done steps refuse reopen with the evidence and instruction to change ARK. Board Done list
  shows resolution lines and Undo buttons for director marks; cancelled rows show reopen.
- Board styling switched to the lucasai palette (light #f6f6f4 / dark #14161a, gold accent, emerald/amber/
  red/cyan/violet tokens) for consistency with lucasai.fyi; header/chips/flash/phase left-border accents.
- QM steps are explicitly NOT mirrored to Hermes Kanban (SPEC §3b, ADR 0004, test asserts qm.py has no
  kanban integration).
- Tests: 16/16 (adds evidence/history, attest resolution + undo, reopen-refusal for system steps, board
  resolution/undo/palette, no-kanban).

## v0.1 — 2026-12-27
- Built `qm.py` CLI (Python stdlib + jsonschema optional): `init/status/next/doctor/attest/done/edit/
  cancel/reopen/board`, `--root`, `--json`; exit codes 0/1/2/3.
- State: `<ark_root>/.qm/qm.json` (schema_version 1.0) under an OS advisory lock `.qm/.lock`, atomic
  temp+rename writes, append-only `qm.events.jsonl`; `schemas/qm-state.schema.json`; `doctor` self-check.
- Template "starter" v0.1 projected from ARK entities (assets, shots, scenes): 5 development steps,
  per-asset sheet/design(/voice for chr), per-shot brief/visual/slate/motion-draft/motion-final/qa/stems,
  per-scene score-sheet/score, handoff, close.
- Gates read ARK on disk (read-only): `ark-validated` (ARK validate.py --json L1/L2), `ark-approved`
  (publish package primary payload + approved verdict in registries/verdicts.json, latest version, any
  product unless named), `ark-published`, `file-exists`, `deliverable-verified` (verify_delivery.py),
  `attest` (needs note). Locking: earlier phases + `needs`; cancelled counts resolved; override requires note.
- Serverless inline board: `qm board` writes `.qm/board.html` — static HTML (no script/server), tabs as
  sections (Needs you / phases / Stalls), progress bar, phase chips, friendly banner; buttons use
  `data-hermes-send` prompts mapped to the CLI (`QM: mark done <id>`, `QM: edit <id> — `,
  `QM: cancel <id> reason: `). Works in the Hermes webapp anywhere.
- Hygiene verified: ARK L1/L2 stay clean with `.qm/` present; QM never writes ARK publish/deliverables/
  registries. Tests: 12/12 (init/state schema, ARK-still-valid after actions + board, gates read ARK and
  flip when verdict revoked, phase locking + attest, override, cancel/reopen/edit events, doctor healthy +
  detects unknown schema/orphan needs, lock busy exit 3, board static actionable HTML, next, no-ARK-root exit 2).

## Unreleased
- Spec draft v0.1 (this repo): views (Checklist / Needs you / Stalls), gate kinds, production task template
  v0.1, maintenance rules. Not built yet.
