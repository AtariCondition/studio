# Changelog — Production Studio

## 2026-12-27 — Docs: prerender visualizations future-proofing
- TRUTHBOOK SPEC §6c and QM SPEC §4d: stills today; animatic/previz/turntable/contact-sheet/3D blockout later
  as ARK products + recipes/profiles keyed by output media; QM gates stay media-agnostic; house flow.yml note.

## 2026-12-27 — Docs: core vs optional enhancements
- QM SPEC §0 and TRUTHBOOK SPEC §0 split the headless core (CLI + stores + house pack + gates) from optional
  enhancements (inline chat board, draft→Save, open in chat, studio.lucasai.fyi tabs/forms, deploy plumbing).
- QM SPEC refreshed to current behaviour (optional notes, no banner, condensed phases, open in chat, read-only
  done rows), gates list adds truthbook-approved, §4c documents expand --batch.

## 2026-12-27 — TRUTHBOOK v0.1 built; QM v0.1.10 (expand + gate)
- `truthbook/tb.py` + house pack (rules, model profiles, recipes, flow) + 16 tests; SPEC §7b build notes.
- QM `expand --batch` and `truthbook-approved` gate; approving a breakdown batch auto-expands QM.
- Scratch demo (`/opt/data/cache/scratch/tb-demo-project`): kickoff → canon → breakdown batch → QM 10→36
  steps → compiled motion/visual prompts; ARK L1 clean.

## Unreleased
- Scaffold created: layout, DEV-GUIDE, ADRs 0001–0003, ARK package copied in (canonical), QM/TRUTHBOOK spec
  drafts v0.1, scaffold smoke test.
- QUARTERMASTER v0.1 built + tested: qm.py CLI, state schema, gates reading ARK, serverless inline board (issue #1).
- QM v0.1.1: audit resolution records + `qm history` + undo (reopen for director marks; system done undone in ARK);
  lucasai palette on the board; QM steps never mirrored to Kanban (ADR 0004); 16/16 tests.
- QM v0.1.2: draft → Save board (client-side draft, Save sends `QM: apply <root> <json>` prompts, Discard clears);
  new `qm apply` CLI verb; inline-bridge cwd requirement documented; 17/17 tests.
- QM v0.1.3: optional steps (`qm optional`), encouragement banner removed, locked phases/steps greyed;
  SPEC §4b (how done is decided, no agent tick); 18/18 tests.
- QM v0.1.4: board row UX — done / remove buttons, frozen row + undo while drafted, no required notes,
  edit-note removed; CLI notes/reasons optional; 18/18 tests.
- QM v0.1.5: step id badge left + template desc subtitles; optional note input restored (notes optional);
  18/18 tests.
