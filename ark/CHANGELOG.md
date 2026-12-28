# Changelog — ARK (kernel)

## 2026-12-28 — reference publisher round-7 fix
- Frameset republish finalises the complete inventory: frame files + embedded `frames[].path` entries
  re-versioned to the allocated version; frames manifest sha256/bytes recomputed; historical approval
  pointer updated; verdict for the NEW primary hash still required (never carried over).
  Tests: 10/10 (frameset republish rejected-until-approved + approved-success).
- STANDARD §6 documents the frameset republish hash/approval rule.

## 2026-12-28 — reference publisher round-6 fix
- Payload filename finalisation matches `_vNNN` followed by `.` OR `_` (role suffixes like
  `…_vNNN_preview.png`, `…_vNNN_frames.json`); manifest paths follow. Test 8/8 (primary + preview
  republish without caller renaming).
- STANDARD §16 + publisher docstring describe validate-before-expose accurately.

## 2026-12-28 — reference publisher round-5 fixes
- Staged package finalisation: manifests stamped to allocated version AND payload filenames carrying an old
  `_vNNN` token renamed to `_v<allocated>` (payload paths updated; collision refused).
- Validation runs on the exact committed shape inside a hardlinked shadow project BEFORE the allocated
  version is exposed in the real tree; on new errors the number is burned and only staging is removed; on
  success one no-replace rename commits the validated package.
- Tests: 7/7 (added stale-filename republish case).

ARK v1.0 was signed off in the earlier `studio-production-method` repo (private since 2026-12-27);
this package is the canonical copy inside Production Studio.

## Unreleased
- Moved into `studio/ark/` (no content change to the standard).

## v1.0
- STANDARD.md v1.0, ADOPTION.md, 11 schemas, seeds, validate.py (84 tests), spms_publish.py (5 tests),
  verify_delivery.py, deterministic example project. Signed off after six review rounds.
