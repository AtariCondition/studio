---
name: production-method
description: Use when running an SPMS v1 media production project.
version: 1.0.0
author: Jay / Hermes (lucasai.fyi)
license: Business Source License 1.1 (converts to Apache-2.0 on 2030-12-27)
metadata:
  hermes:
    tags: [production, film, media, standards, spms, pipeline, assets]
    homepage: https://github.com/AtariCondition/studio-production-method
---

# Studio Production Method v1 (SPMS)

Use this skill when starting, running or reviewing a media production that follows the
Studio Production Method v1 file standard: a shooting script broken down by department,
assets and shots as versioned product packages, immutable published versions, run receipts,
registries, and frozen delivery packages.

## The anatomy in one screen

```
<project>/
  project.json  project.md
  writing/script/vNNN/script.md
  breakdown.json                      # scenes, beats, shots (story truth)
  editorial/timeline.otio             # the cut (L2)
  registries/{verdicts,cast,drafts}.json
  assets/<asset>/{asset.json,asset.md,work/,publish/<step>/<product>/vNNN/}
  sequences/<sqNNN>/shots/<shNNNN>/{shot.json,brief.md,work/,publish/<step>/<product>/vNNN/}
  deliverables/<package>/vNNN/       # frozen delivery (delivery.json + payloads + README.md)
```

- **work/ is mutable scratch** (candidates, run receipts `work/<step>/r-xxxxxxxx/run.json`).
- **publish/ is immutable**: `publish/<step>/<product>/vNNN/` holds `manifest.json` +
  payloads (`{stem}_{step}_{product}_vNNN[_aux].ext`). `v000` = rejected tombstone; only
  `v001`–`v999` are real versions; numbers are never reused (`.burned`).
- **Validity rules live in `references/STANDARD.md`** (normative). JSON Schemas for every
  JSON document are in `schemas/`.

## Workflow rules for agents

1. Read `projects.…/project.json`, `breakdown.json`, the shot's `shot.json` + `brief.md`, and
   the asset sheets before writing prompts. `@asset-id` references resolve by folder.
2. Never write directly into `publish/`, `deliverables/` or `registries/`.
   - Candidates go in `work/<step>/r-<8hex>/` next to `run.json` (receipt: model, recipe,
     prompt, params, timing, inputs, outputs with sha256, cost).
   - Publish an immutable version by staging a complete package dir (manifest.json + payloads)
     and running:
     `python3 scripts/spms_publish.py <project_root> <staging_dir> --scope shot|asset ... --step S --product P`
     (it locks, allocates vNNN, renames, validates and rolls back + burns on new errors).
3. Validate before claiming anything is done:
   `python3 scripts/validate.py <project_root> --level L1` (or `--level L2` when the project
   has an editorial timeline and a delivery package). 0 errors required.
4. Approvals/verdicts are registry facts (`registries/verdicts.json` keyed by payload sha256);
   model/quality/approval never go in filenames. Draft→final model switches require the
   recorded `draft_pair` + `project.json model_families` mapping and the switch record in
   `registries/drafts.json`.
5. Delivery = copy the commissioned package into `deliverables/<package>/vNNN/` with
   `delivery.json` (source pins: ref + payload_role + sha256 + operation) + README.md with the
   folder-only checksum procedure; verify with `python3 scripts/verify_delivery.py <dir>`.

## Naming and companion tools

The three-piece studio system renamed the pieces; internal vocabulary an agent should use:
**ARK** = this file/folder structure and every operational / file-hygiene rule (ARK is the near-kernel of the system — anything about how files behave lives here and only here); **QUARTERMASTER (QM)** = the production checklist / progress board derived from ARK state (steps, next actions, stalls; gates read ARK, never restate its rules); **TRUTHBOOK** = the project truth + instructions the AI executes (soul prose, world canon facts incl. scale anchors and aesthetic rules, department rules/recipes, model profiles, references-with-metadata). Package name: Production Studio. The studio repo `/opt/data/projects/studio` ships ARK (`ark/`), QM (`quartermaster/`, v0.1.10) and TRUTHBOOK (`truthbook/`, v0.1) — use the `production-studio` skill when building/changing them or running the TRUTHBOOK house pack / compile+lint; this SPMS v1 skill stays authoritative for ARK rules and naming.

**Ask before scaffolding.** Do not create a new production's project folders (or a board/repo for it) until the user explicitly says to set it up — the idea stage is talk only.

## Enforcement tooling (Hermes)

- The optional `standards-guard` plugin (lives at `$HERMES_HOME/plugins/standards-guard`,
  also copied in the public repo under `plugin/`) detects an SPMS project root by `project.json`
  with `schema_version: "1.0"`. It **blocks** direct `write_file`/`patch` into `publish/`,
  `deliverables/` and `registries/`; for other writes it snapshots the file, records the L1
  error baseline, and rolls the write back if new errors appear; `terminal` commands naming a
  project are post-validated (no rollback). If a write is refused by `standards-guard`, do not
  retry around it — use the `spms_apply` tool (validate-before-commit file write; visible only
  in sessions started after the plugin was enabled) for truth files and `spms_publish.py` for
  `publish/`.
- `validate.py` loads schemas from whichever exists beside it: `scripts/schemas/`, `../schemas/`,
  `../references/schemas/`, or its embedded `_EMBEDDED_SCHEMAS` bundle (`build_schema_bundle.py`
  regenerates both the bundle and the embedded copy; a regression test keeps them in sync). A
  hub-installed copy therefore works without the `schemas/` directory.
- Source and updates: canonical copy now lives at `/opt/data/projects/studio/ark/` (private repo `AtariCondition/studio`, local `/opt/data/projects/studio`); the older upstream repo `AtariCondition/studio-production-method` is PRIVATE — do not send other agents to that URL. Studio development backlog is GitHub Issues on `AtariCondition/studio`; see the `production-studio` skill. Licence: Business Source License 1.1 — free production use including commercial; selling the tool itself or hosting it needs a licence from the licensor; converts to Apache-2.0 four years on.

## Failure handling

When the validator reports errors: fix the owning fact (manifest/project.json/schema), never
the validator or schema. Common causes: filename grammar mismatch, wrong sha256 pin, missing
verdict for an approved payload, version number reuse, provenance params not copied verbatim
from the receipt.

## References

- `references/STANDARD.md` — full normative spec (anatomy, naming grammar, work/publish
  contract, publishing protocol §9, conformance, pilot checklist §14).
- `references/ADOPTION.md` — 5-step adoption on a new project/environment.
- `schemas/*.schema.json` — JSON Schema 2020-12 contracts.
- Bundled schema files: `schemas/asset.schema.json`, `schemas/breakdown.schema.json`, `schemas/cast.schema.json`, `schemas/delivery.schema.json`, `schemas/drafts.schema.json`, `schemas/frames.schema.json`, `schemas/project.schema.json`, `schemas/publish-manifest.schema.json`, `schemas/run-receipt.schema.json`, `schemas/shot.schema.json`, `schemas/verdicts.schema.json`

- `scripts/validate.py`, `scripts/spms_publish.py`, `scripts/verify_delivery.py`.
