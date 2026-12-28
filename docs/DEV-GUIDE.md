# Studio development guide — how we write software here

Audience: the agent(s) building Production Studio. Jay reviews outcomes, not code — so these rules exist so
"it works" is checkable, not a vibe. Keep this page current; changes go through an ADR if they alter a rule.

## 1. Repository layout

```
studio/
  README.md  LICENSE  CHANGELOG.md  run_tests.py
  docs/DEV-GUIDE.md          this file
  docs/adr/NNNN-*.md         decision records (context / decision / consequences)
  ark/                       kernel package — STANDARD.md, schemas/, validator, publisher, example, tests
  quartermaster/             qm.py, SPEC.md, CHANGELOG.md, schemas/, tests/
  truthbook/                 tb.py, SPEC.md, CHANGELOG.md, tests/
  house/                     studio best-practice pack: house.json, rules.yml, profiles/, recipes/, flow.yml
  skills/                    Hermes protocol skill entry points (production-studio/)
  tests/                     cross-package smoke/integration tests
```

Each tool is self-contained: `SPEC.md` (normative rules) + schemas/store + tests + implementation +
`CHANGELOG.md`. Cross-tool tests and the house pack live at the root.

## 2. Stack discipline

- Python 3 standard library only, plus `jsonschema` for schema validation and `PyYAML` for the book's
  human-readable YAML files. Nothing else without a written reason (record it in the ADR or SPEC).
- **Formats:** JSON for machine state and schemas (`qm.json`, `truthbook.json`, registries, manifests);
  YAML for human/agent-edited book files (`house/*.yml`, `truthbook/canon.yml`, `rules.yml`,
  `breakdowns/*.yml`, proposals); Markdown for prose (`soul.md`, intake, sheets). One format per job.
- CLI via `argparse`; `--json` gives machine output; human output is plain text.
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
  version they were built from; the house pack has an id + version pinned into each project.
- Each release gets a one-line compatibility note ("QM v0.1 works with ARK v1.0 schemas").

## 6. Decision log (ADR)

`docs/adr/NNNN-kebab-title.md`: Context · Decision · Consequences. One decision per file, never edited after
acceptance (supersede with a new ADR). Cards hold conversation; ADRs hold the durable why.

## 7. Definition of Done (per change)

- [ ] Rule written in SPEC (or ADR for architecture)
- [ ] Failing test/schema first, then green; full suite passes from a clean checkout (`python3 run_tests.py`)
- [ ] Example/fixture updated if behaviour is user-visible
- [ ] Docs + CHANGELOG updated
- [ ] ARK validator clean if the change touches a film project tree
- [ ] Independent review for standards/spec changes (greybeard pass — internal logical consistency; pause
      between rounds so each round is digested before the next)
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
- Thin vertical slice first per tool: smallest end-to-end thing that works, then expand.
- Timebox; if stuck twice, escalate with specifics. No project (film) folders are created without Jay's
  explicit go — the system is built and tested on fixtures in scratch.

## 10. Safety / guard interplay

- Each tool that persists validated files gets its own guard rules; never weaken ARK's `standards-guard`.
- Keys/approvals live with the human, never in the repo or logs.
- Outputs that go to the internet (repos, issues, mailing) need Jay's explicit approval first.

## 11. Core vs optional enhancements

- The CLI + stores + specs are the product. UIs (inline chat board, studio.lucasai.fyi tabs, forms, deploy
  plumbing) are optional reference enhancements — never let a UI choice become a backend requirement.
- A new output layer must consume the documented CLI verbs / JSON output; it never introduces a second
  source of truth.
