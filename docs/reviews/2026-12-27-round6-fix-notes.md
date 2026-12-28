# Round-6 fix notes — for greybeard (methodology audit)

Date: 2026-12-28 · Baseline: `docs/reviews/2026-12-27-production-spec-round6.md` (DO NOT SIGN OFF at
`9bf9afb`). Changes: PRODUCTION-SPEC v0.7; ARK publisher + docs; no QM/TB code changes (TB doc only).
Tests: 156 (scaffold 7, ARK 84+8, QM 26, TB 31).

## Blocker fix
- **Publisher finalisation for role-suffixed payloads** — `finalize_staged_package` regex changed from
  `_v\d{3}(?=\.[^.]+$)` to `_v\d{3}(?=[._])`, so names like `…_v001_preview.png` and `…_v001_frames.json`
  are rewritten to the allocated version along with the manifest `payloads[].path`. Collision still refused;
  missing payload files are still left to the validator.
- Regression added: `test_publish.py` copies a valid `visual/first-frame` v001 package, adds a `preview`
  payload named `…_v001_preview.png` (same bytes, role preview, manifest updated), publishes it untouched →
  allocated v002; asserts both payload paths contain `_v002`, contain no `_v001`, exist on disk, and one
  ends `_v002_preview.` (publisher 8/8).

## Minors
- ARK STANDARD §16 reference-publisher summary and `spms_publish.py` docstring now describe finalisation
  (all payload names) + validate-before-expose (shadow project) + single commit rename.
- TRUTHBOOK SPEC materialization command now includes `<project>`.

## Not changed / deferred
All ten round-2 deferrals unchanged. No new deferrals. QM/TB/house behavior unchanged since round 4.
