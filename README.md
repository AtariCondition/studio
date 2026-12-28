# Production Studio

One repo for the studio production method — how a film is structured, planned, and kept in truth, from
first pitch to archive. Three tools that work together, plus the house pack that bakes in our best-practice
assumptions.

| Tool | Role | Status |
|---|---|---|
| **ARK** (`ark/`) | The kernel — file/folder structure, naming grammar, work/publish contract, locks, validation, versions, verdicts, receipts, deliveries. *"Stored in the ark."* | **v1.0 shipped** (84 + 10 tests) |
| **QUARTERMASTER / QM** (`quartermaster/`) | The plan — phases, steps, unlocks, progress, stalls, handoff readiness, expandable from breakdown batches. *"On the QM board."* | **v0.1.14 built** (26 tests) |
| **TRUTHBOOK** (`truthbook/`) | The truth & how we do things — soul, world canon (incl. scale), rules, model profiles, prompt recipes, intake → breakdown batches, compile + lint. *"It's in the book."* | **v0.1.4 built** (31 tests) |
| **HOUSE** (`house/`) | Studio-wide best-practice pack — house rules, model profiles, prompt recipes, baseline production flow. Pinned into each project's `truthbook/_house` at init. | **v0.1.3** |

- **Development rules:** [`docs/DEV-GUIDE.md`](docs/DEV-GUIDE.md) — read before writing code.
- **Decisions:** [`docs/adr/`](docs/adr/).
- **Normative specs:** `ark/STANDARD.md`, `quartermaster/SPEC.md`, `truthbook/SPEC.md`.
- **Full production spec:** [`docs/PRODUCTION-SPEC.md`](docs/PRODUCTION-SPEC.md) — the whole method in one
  document (cloneable project flow, roles, invariants, house assumptions).

## Repository layout

```
studio/
  README.md  LICENSE  CHANGELOG.md  run_tests.py
  docs/       DEV-GUIDE.md, adr/
  ark/        STANDARD.md, schemas/, validate.py, spms_publish.py, verify_delivery.py,
              examples/ (example-project, build_example.py, run_tests.py, test_publish.py)
  quartermaster/  qm.py, SPEC.md, CHANGELOG.md, schemas/qm-state.schema.json, tests/test_qm.py
  truthbook/      tb.py, SPEC.md, CHANGELOG.md, tests/test_tb.py
  house/      house.json, rules.yml, profiles/, recipes/, flow.yml
  skills/     Hermes protocol skill (production-studio/)
  tests/      cross-package scaffold tests
```

Each tool is self-contained: SPEC (normative rules) + schemas/store + tests + implementation + CHANGELOG.
Cross-tool tests and the house pack sit at the root.

## Quick check

```bash
python3 run_tests.py                      # everything (scaffold + ARK + QM + TRUTHBOOK)
# or individually:
python3 -m unittest discover -s tests     # scaffold
python3 ark/examples/run_tests.py         # ARK validator (84)
python3 ark/examples/test_publish.py      # ARK publisher (10)
cd quartermaster && python3 -m unittest discover -s tests   # QM (26)
cd truthbook && python3 -m unittest discover -s tests       # TRUTHBOOK (31)
```

## A production in one page (scratch copy example)

```bash
cp -r ark/examples/example-project /tmp/p
python3 quartermaster/qm.py --root /tmp/p init     # plan from template starter@0.3
python3 truthbook/tb.py    --root /tmp/p init      # book + pinned house pack

python3 truthbook/tb.py --root /tmp/p intake --kickoff @notes.md
python3 truthbook/tb.py --root /tmp/p propose soul --text "..."        # prints its proposal id
python3 truthbook/tb.py --root /tmp/p propose fact --json '{"id":"era","type":"fact","statement":"1997 SoCal"}'
python3 quartermaster/qm.py --root /tmp/p status                       # check which approval is needed next
# approve the ID returned by each propose command (soul then canon fact; ids increment):
python3 truthbook/tb.py --root /tmp/p approve p-0001 --note "soul approved"
python3 truthbook/tb.py --root /tmp/p approve p-0002 --note "canon approved"
python3 quartermaster/qm.py --root /tmp/p attest dev-script --note "script locked"  # sign off script before breakdown
python3 truthbook/tb.py --root /tmp/p propose breakdown --file batch.yml   # prints its id, e.g. p-0003
python3 truthbook/tb.py --root /tmp/p approve p-0003 --note "breakdown approved"  # auto-expands QM if .qm exists

python3 truthbook/tb.py --root /tmp/p compile --step motion --brief "subject: ..."
# lint the compiled prompt (or pass your own real prompt — placeholder "..." correctly fails lint):
python3 truthbook/tb.py --root /tmp/p lint --step motion --prompt "$(python3 truthbook/tb.py --root /tmp/p compile --step motion --brief 'subject: Jill' | head -1)"
python3 quartermaster/qm.py --root /tmp/p status
python3 quartermaster/qm.py --root /tmp/p board    # optional inline HTML board
```

## Core and optional enhancements

The **core** of each tool is headless and portable: ARK (standards + validator + publisher), QM (`qm.py` +
JSON state + gates), TRUTHBOOK (`tb.py` + `truthbook/` store + `house/` pack + compile/lint). The Studio
skill teaches an agent to run them with no UI.

Everything visual is an **optional enhancement**: the inline chat board and its Hermes bridge, draft→Save,
"open in chat", the studio.lucasai.fyi subdomain with its QM/TRUTHBOOK/ARK tabs, forms, deploy plumbing.
Other teams can skip all of it and use their own input/output — the CLI acts, JSON/YAML store and file
rules are the contract. `quartermaster/SPEC.md §0` and `truthbook/SPEC.md §0` spell this out.

## House pack — baked-in assumptions

`house/` holds what every production starts with so a relaunch never re-answers the same questions:
- `rules.yml` — studio rules (no music in video prompts, lip-sync for dialogue, one prop beat per clip,
  padded audio = clip length, one speaker per clip, scale anchors, no readable text, aspect follows still, …)
- `profiles/*.yml` — model profiles (prompt style, limits, pose/scale pitfalls, forbidden terms)
- `recipes/*.yml` — prompt skeletons keyed by step + model
- `flow.yml` — baseline production flow (development → assets → shots → finishing → close) and rules of thumb
- `house.json` — id/version; every project pins a copy at `tb init`

## Skills

`skills/production-studio/` is the Hermes **Production Studio protocol** skill — the operative entry point
for running a production (ARK rules, QM checklist, TRUTHBOOK truth+prompts, house pack) and for building or
changing the tools. It bundles `references/STANDARD.md` + `references/ADOPTION.md`, the QM/TRUTHBOOK
references, and `scripts/` (validate.py, spms_publish.py, verify_delivery.py, schemas_bundle.py). Install it
with Hermes or load it directly. The older SPMS `production-method` skill is retired and removed.

## License

Business Source License 1.1 — see LICENSE. Free to use to make productions (works made with it are your own,
no obligations); selling the Licensed Work itself or a hosted/managed service built on it needs a commercial
licence — open a Licensing issue on the repository.
