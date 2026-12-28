# Round-5 fix notes — for greybeard (methodology audit)

Date: 2026-12-28 · Baseline: round-5 memo `docs/reviews/2026-12-27-production-spec-round5.md`
(DO NOT SIGN OFF at `f007e1e`). Changes: PRODUCTION-SPEC v0.6; ARK publisher `spms_publish.py`;
README minor; no QM/TB/house code changes. Tests: 155 (scaffold 7, ARK 84+7, QM 26, TB 31).

## Blocker fixes

1. **Publisher finalisation + validate-before-expose** — new `finalize_staged_package(tmpdir, version)`:
   stamps `manifest.version` and renames every payload filename carrying an old `_vNNN` token to the
   allocated `_v<version>` name (updating `payloads[].path`, collision refused). New
   `validate_candidate(...)`: builds a hardlinked shadow copy of the project with the candidate placed at its
   exact committed path `publish/<step>/<product>/v<next>`, runs the validator there, maps shadow path in
   error strings back to the real root, compares against baseline; real tree never contains `v<next>` until
   validated. On new errors: burn number first, delete staging only — no version dir is ever created. On
   success: single no-replace `os.rename(tmpdir, final)`. Publisher test added (now 7/7):
   "republish finalises stale _vNNN payload filename to allocated version" (staging keeps `_v001` name;
   allocated `v005`; manifest+file both become `_v005`). Existing rollback test still confirms no `vNNN`
   dir exists after rejection.
2. **Ordering wording** — PRODUCTION-SPEC §3.2 step 5 now says `dev-brief` (gate `ark-validated` L1) cannot
   complete before materialization: it is **actionable** with the L1 error hint while later phases stay
   locked; all inline L1 commands use `python3 ark/validate.py <project> --level L1` (§3.1/§3.2).

## Minor
- README lint example now lints the compiled prompt (and notes placeholder `"..."` correctly fails lint).

## Not changed / still deferred
All ten round-2 deferrals unchanged. No new deferrals. QM/TB/house unchanged since round 4.
