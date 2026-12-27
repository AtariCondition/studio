# Studio changelog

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
