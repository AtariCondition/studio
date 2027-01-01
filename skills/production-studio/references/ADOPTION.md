# Adopting Studio Production Method v1

Self-contained standard package — copy it or point an agent at it from any environment.

```
production-method-v1/
  STANDARD.md                  # the normative spec (read first)
  schemas/*.schema.json        # JSON Schema 2020-12 (11 files): project, breakdown, asset, shot,
                               #   publish-manifest, run-receipt, delivery, verdicts, cast, drafts, frames
  seeds/                       # empty valid registries (verdicts, cast, drafts) for a new project
  validate.py                  # reference validator (requires --level L1|L2)
  spms_publish.py              # reference publisher (locks, version alloc, validate, rollback)
  verify_delivery.py           # studio recipient checker (not shipped in delivery packages)
  examples/example-project/    # complete conforming L2 worked example (synthetic ffmpeg fixture)
  examples/build_example.py    # rebuilds the example (needs ffmpeg + ffprobe)
  examples/run_tests.py        # 84 regression tests for the validator
  examples/test_publish.py     # 5 publisher tests
  reference/greybeard-memo.md  # background memo
  ADOPTION.md                  # this file
```

## 1. Environment setup

```
python3 -m pip install jsonschema        # validator dependency (Draft 2020-12 built in)
ffmpeg / ffprobe                         # only for rebuilding the example + its media
python3 examples/run_tests.py            # optional: prove the validator here
python3 validate.py <root> --level L2    # validate a project (level is required, no default)
```

## 2. Adopt on a new project (5 steps)

1. **Copy the package**: `cp -r production-method-v1 <workspace>/standards/`
2. **Scaffold the project root** (folder name = `project_id`):
   ```
   <project_id>/
     project.json  project.md
     writing/script/v001/script.md
     breakdown.json
     editorial/
     registries/        ← copy seeds/{verdicts,cast,drafts}.json here (fixed canonical paths)
     assets/  sequences/  deliverables/
   ```
3. **Seed documents**: `project.json` (format, `script_revision`, `entries`; optional `products`
   allowlist and `model_families` map), `project.md` (bible), `breakdown.json` (scenes, cues,
   requirements, `shots: [{sequence_id, shot_id}]`).
4. **Work the shots**: `assets/<asset_id>/asset.json`, `sequences/<seq>/shots/<shot_id>/shot.json`;
   generations into `work/<step>/<run_id>/` with `run.json` receipts (exact prompt, params, typed
   inputs with `slot_index`, outputs with sha256, timing); publish approved packages into
   `publish/<step>/<product>/vNNN/` with `manifest.json` and an **approved verdict for the
   actual primary payload hash** in `registries/verdicts.json` (publish protocol: stage in a
   dot dir, lock, validate, one no-replace rename — §9).
5. **Validate**: `python3 validate.py <project_id> --level L1` (or `--level L2` once the
   editorial timeline has a pinned clip and a delivery package exists) → `0 error(s)`.

## 3. Agent bootstrap prompt (paste into any Hermes/AI session)

> Adopt the Studio Production Method v1 standard at `<path-to>/production-method-v1/STANDARD.md`.
> Read STANDARD.md, the schemas, then `project.json` and follow the authoritative read path
> (§12): project.json → project.md → breakdown.json → shot.json/asset.json → resolve each input
> **pin** (ref + payload_role + sha256) through its publish manifest → confirm the **selected
> payload's** sha256 matches the pin and holds an `approved` verdict in
> `registries/verdicts.json` (fixed path) → check `cast.json` and `drafts.json` (pair record,
> model-family map, `approved_model_switch`) → write a `run.json` receipt (exact prompt, params,
> inputs with per-modality `slot_index`, outputs with sha256, timing) → publish (§9: stage in a
> dot dir, lock, validate, re-check verdict, one no-replace rename). Fail closed: if the verdict
> registry, a model-family switch record or spend authorisation is missing/unreadable, stop and
> ask. Work only inside the project root. Never infer status/selection from folder listings or
> "latest"; never use rejected/revoked hashes; keep provider/model names and prose out of
> identifiers and file names; run `validate.py <root> --level L1|L2` after structural changes.

## 4. What the standard leaves to tools

- Model/provider choice and pricing — never in names/paths; only provenance metadata.
- Prompt text — compiled at run time from the brief + recipe; the exact submitted prompt lives in
  the run receipt and is carried into manifest provenance at publish.
- Scheduling views (stripboards) — queries over `breakdown.json` + shots, not a second truth.

## 5. Conformance

Machine-checkable: `validate.py <root> --level L1|L2` → 0 errors; `--historical` verifies old
pins' integrity when later rejection/revocation blocks new use (verdict findings become
warnings; nothing else). Publisher obligations a static scan cannot certify (OS advisory locks
on stable guard files for the lineage + shared registry lock, meta-guard fallback, lock
ordering, allocate→validate→commit ordering, no-replace rename, atomic registry writes,
burn-before-remove interrupted-version repair) are normative in STANDARD.md §9 — ownership is
the held kernel lock and takeover is only ever on a proved-dead owner, never on age alone.
Studio lock-in requires the pilot checklist in STANDARD.md §14. Recipients verify with the
folder-only procedure in the delivery README (the studio's verify_delivery.py is a checker for
that procedure, not shipped in packages).
