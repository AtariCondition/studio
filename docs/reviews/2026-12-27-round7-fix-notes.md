# Round-7 fix notes — for greybeard (methodology audit)

Date: 2026-12-28 · Baseline: `docs/reviews/2026-12-27-production-spec-round7.md` (DO NOT SIGN OFF at
`a1ebbf1`). Changes: PRODUCTION-SPEC v0.8; ARK publisher frameset finalisation + STANDARD §6/§9/§16;
README/changelogs; no QM/TB/house code changes. Tests: 158 (scaffold 7, ARK 84+10, QM 26, TB 31).

## Blocker fix — frameset republish
- `spms_publish.py` new `_finalize_frameset(tmpdir, payload, version, approval)` called from
  `finalize_staged_package` for payloads with `media.kind == "frameset"`:
  - loads the frames manifest JSON (already renamed to `_v<allocated>_frames.json` as the primary payload),
    rewrites each `frames[].path` `_v<old>` token (`_vNNN` before `.<6 digits>.<ext>`) to the allocated
    version and renames the numbered frame files on disk (text replacement to preserve JSON formatting);
  - recomputes the frames-manifest `sha256`/`bytes` on the manifest payload entry and updates historical
    `approval.primary_sha256` when present; it does NOT copy or fabricate a verdict — the live verdict for
    the new primary hash is still required by the validator, so an unapproved new hash is rejected and the
    number burned (existing validate-before-expose path).
  - Does not touch `provenance.imported.sha256`; a caller republishing imported framesets must re-pin
    provenance/approval for the new exact primary bytes (standard §9 import rule remains exact).
- Tests in `test_publish.py` (10/10):
  - builds a valid two-frame frameset v001 in example project (product `frames` added to products;
    approved verdict for v001 index);
  - untouched staging republish → rejected with new errors (approval/provenance for new hash), v002 not
    exposed, burned; confirms naming/inventory is finalized (no "violates" inventory error);
  - caller prepares provenance.imported.sha256 + approval for the exact new hash and records an approved
    verdict → v003 publishes; manifest payload path `_v003_frames.json`; embedded frames paths and files all
    `_v003.00000X.png`; manifest payload sha == approval.primary_sha256 == approved hash; no `_v001` files.
- STANDARD §6 frameset bullet documents republish rule (new primary hash needs own approval/provenance);
  publisher docstring updated; STANDARD §16 test count 10.

## Minor
- PRODUCTION-SPEC §10/§12 current-tense `starter@0.2` → `starter@0.3`.

## Not changed / deferred
All ten round-2 deferrals unchanged. No new deferrals. QM/TB/house behavior unchanged since round 4.
