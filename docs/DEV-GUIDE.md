# Studio development guide — how we write software here

Audience: the agent(s) building Production Studio. Jay reviews outcomes, not code — so these rules exist so
"it works" is checkable, not a vibe. Keep this page current; changes go through an ADR if they alter a rule.

## 1. Repository layout

```
studio/
  README.md  LICENSE  CHANGELOG.md
  docs/DEV-GUIDE.md          this file
  docs/adr/NNNN-*.md         decision records (context / decision / consequences)
  ark/                       kernel package (v1.0 shipped; canonical copy lives here)
  quartermaster/             SPEC.md, schemas/, tests/, implementation, CHANGELOG.md
  truthbook/                 SPEC.md, schemas/, tests/, implementation, CHANGELOG.md
  skills/                    Hermes skill entry points (one per hat)
  tests/                     cross-package smoke/integration tests
```

Each tool is self-contained: `SPEC.md` (normative rules) + `schemas/` (JSON Schema 2020-12) + `tests/` +
implementation + `CHANGELOG.md`. Cross-tool tests live in `tests/`.

## 2. Stack discipline

- Python 3 standard library only, plus `jsonschema` for schema validation. Nothing else without a written
  reason (record it in the ADR or SPEC).
- CLI via `argparse`; every verb supports `--json` for machine output; human output is plain text.
- JSON for machine state and schemas; Markdown for prose. No YAML (one format fewer).
- One file per concern; no framework, no build step, no package install for consumers.

## 3. Contract rules

- Exit codes: `0` ok · `1` validation/business failure · `2` usage/setup · `3` lock busy.
- Deterministic: same inputs → same outputs (tests depend on it). No timestamps in test fixtures.
- No network calls in tool code. No secrets read, printed or stored.
- Writes are atomic: temp file in the target directory + rename; state under a lock where concurrency exists
  (OS advisory lock on a persistent guard file, as ARK §9).
- A tool writes only its own files. Never write into ARK's protected `publish/`, `deliverables/`,
  `registries/` except through ARK's publish protocol (`ark/spms_publish.py` semantics).
- Unknown/newer `schema_version` → refuse with a clear message; never guess.
- Never fail silently: unreadable/unsafe path, missing dep → error text + non-zero exit.

## 4. Spec-first + tests-first

1. Write/adjust the rule in `SPEC.md` (or an ADR if it's architectural).
2. Add the schema and/or a failing test that expresses the rule.
3. Implement until green.
4. Update the example/fixture and `CHANGELOG.md`.
5. No feature lands without a gate/check or an explicit "informational" label in the SPEC.

## 5. Versioning

- Every persisted JSON has `schema_version` (string, e.g. "1.0"); breaking change → new version + migration
  script + migration test. Additive changes are minor.
- Tool semver in its `CHANGELOG.md`; templates have their own version and boards record which template
  version they were built from.
- Each release gets a one-line compatibility note ("QM v0.1 works with ARK v1.0 schemas").

## 6. Decision log (ADR)

`docs/adr/NNNN-kebab-title.md`: Context · Decision · Consequences. One decision per file, never edited after
acceptance (supersede with a new ADR). Cards hold conversation; ADRs hold the durable why.

## 7. Definition of Done (per change)

- [ ] Rule written in SPEC (or ADR for architecture)
- [ ] Failing test/schema first, then green; full test suite passes from a clean clone
- [ ] Example/fixture updated if behaviour is user-visible
- [ ] Docs + CHANGELOG updated
- [ ] ARK validator clean if the change touches a film project tree
- [ ] Independent review for standards/published packages (greybeard pass on SPEC changes, as ARK did)
- [ ] Committed: `type: summary` (types: `feat|fix|spec|docs|test|chore`)

## 8. Git

- `main` is the only branch; one logical change per commit; tags `vX.Y.Z` on releases.
- Repo stays private until Jay decides to publish. Never push secrets or personal data.
- Do not rewrite history that has been pushed.

## 9. Process

- **Development tracking for Production Studio lives in GitHub Issues** on `AtariCondition/studio`
  (private): feature requests, change requests, feedback/parked ideas, bugs use the issue templates and
  labels (`type:*`, `area:*`, `status:parked`). Issues are the durable backlog; close with the commit/PR
  that implements them. Kanban cards on `ai-media` stay for chat work and cross-project coordination.
- Thin vertical slice first per tool: smallest end-to-end thing that works (e.g. QM v0.1 = checklist from
  one template + one file-watch gate), then expand.
- Timebox; if stuck twice, escalate with specifics. No project (film) folders are created without Jay's
  explicit go — the system is built and tested on fixtures in scratch.

## 10. Safety / guard interplay

- Each tool that persists validated files gets its own guard rules; never weaken ARK's `standards-guard`.
- Keys/approvals live with the human, never in the repo or logs.
- Outputs that go to the internet (repos, issues, mailing) need Jay's explicit approval first.
