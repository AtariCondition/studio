# ADR 0006 — Names: Production Studio (PSHA), ARK, and the retired SPMS name

- Status: accepted
- Date: 2026-12-31
- Deciders: Jay Lucas, Hermes

## Context

The project's first conception was a **file-system-only** standard: *Studio Production Method*,
abbreviated **SPMS** (the acronym never expanded past those three words — the trailing S was a
relic). Through iteration that file-system spec became the kernel, **ARK**; QUARTERMASTER and
TRUTHBOOK were added alongside it, and the whole bundle became **Production Studio for Hermes
Agent** (**PSHA**).

The old name was not fully swept. It survives in a few **contract identifiers** that validation
depends on, and in **historical records** that should not be rewritten. A reader who meets one of
these later must be able to tell a retirement from a live name.

## Decision

- **Production Studio for Hermes Agent (PSHA)** = the bundle: ARK (`ark/`), QUARTERMASTER
  (`quartermaster/`), TRUTHBOOK (`truthbook/`), the house pack (`house/`), docs, tools, tests,
  `skills/production-studio/`.
- **ARK** = the kernel and the standard — the file rules, validator, publisher, delivery checker.
  Its normative document is **ARK — Standard v1.0** (`ark/STANDARD.md`); schema titles read
  "… — ARK v1".
- **"Studio Production Method" / SPMS is retired.** Do not use it in new prose, filenames, titles
  or docstrings. New writing says *Production Studio* (or PSHA) for the bundle and *ARK* for the
  kernel.
- **The retired name stays where it is a contract, on purpose:**
  - `metadata.spms` — the pin block every clip carries in timeline metadata (schema, validator,
    example project, tests); the validator error text is asserted in tests
    ("missing metadata.spms pin block").
  - `spms_publish.py` — the publisher filename and its `spms_publish:` output prefix.
  - `.spms-generated` — the marker `build_example.py` writes and refuses to overwrite without.
  - `spms_apply` — the tool name in the `standards-guard` plugin.
  - temp-dir prefixes and test module names (`spms-tests-`, `spms_schemas_bundle`, …).
  - schema `$id` URLs still point at `…/production-method/v1/…` (identifiers only; no `$ref`
    resolves to them). They were left alone with the rest of the contract names.
- **Historical records stay as written:** `CHANGELOG.md` files, `docs/reviews/*`,
  `docs/production-method-v1-memo.md`, `ark/reference/greybeard-memo.md`. The old standards copy
  at `ai-media/standards/production-method-v1/` is legacy and not part of this repo.

## Consequences

- Seeing `metadata.spms` or `spms_publish.py` in an ARK project means "the ARK pin block" /
  "the ARK publisher" — not the retired standard.
- **Do not sweep these identifiers.** Changing any of them is a versioned change with a migration
  (schema, validator messages, existing projects, tests), not a rename.
- Sweeping prose, titles and paths to the new names is safe and was done (2026-12-31); the sweep
  and the reason for what remained are recorded in the root `CHANGELOG.md`.
