# Changelog — TRUTHBOOK

## v0.1 — 2026-12-27 (first build)
- `truthbook/tb.py` — store init (pins `_house/`), intake files, proposal cards (soul | fact | rule |
  breakdown), director approve/reject, status/show/log/doctor, `compile` (recipe + canon + ARK asset/shot +
  model profile → prompt + provenance) and `lint` (forbidden terms, required negatives).
- House pack `house/` (repo root, copied into a project's `truthbook/_house` at init): 10 studio rules, 5 model profiles (flux-3-klein, flux-2-klein, gpt-image-2,
  minimax-h3, ltx25), 5 prompt recipes, `flow.yml` baseline production-flow assumptions (baked-in best
  practices so relaunches don't re-answer the same questions).
- QM wiring: `truthbook-approved` gate kind; `qm expand --batch` adds asset/scene/shot steps + `needs`;
  approving a breakdown batch auto-expands an existing QM board.
- Tests: 16/16 (`truthbook/tests/test_tb.py`); QM tests still 18/18.
- Scratch demo fill-in: kickoff → soul/canon/scale facts → breakdown batch p-1 → QM expanded 10→36 steps →
  two compiled prompts (motion lipsync H3, visual flux-3-klein) with provenance; ARK L1 clean.

## Unreleased
- Spec draft v0.1 (this repo): components (soul, world canon, department rules, references with metadata,
  intake→canon loop, compile+lint), boundaries, maintenance rules. Not built yet.
