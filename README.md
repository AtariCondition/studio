# Production Studio

One package, three tools that work together on a single film production:

| Tool | Role | Status |
|---|---|---|
| **ARK** (`ark/`) | The kernel — file/folder structure, naming grammar, work/publish contract, locks, validation, versions, verdicts, receipts, deliveries. "Stored in the ark." | v1.0 shipped (signed off, 84+5 tests) |
| **QUARTERMASTER / QM** (`quartermaster/`) | Production mapping — the front-of-house checklist/progress board: phases, steps, what's unlocked, next steps, stalls, handoff readiness. "On the QM board." | Spec draft v0.1 — not built |
| **TRUTHBOOK** (`truthbook/`) | How we do things on this project — project soul, world canon, department rules, references with metadata; the instructions the AI executes to generative models. "It's in the book." | Spec draft v0.1 — not built |

- **Development rules:** [`docs/DEV-GUIDE.md`](docs/DEV-GUIDE.md) — read before writing code.
- **Decisions:** [`docs/adr/`](docs/adr/) — durable "why" behind architecture choices.
- **Standards:** each tool's `SPEC.md` is normative for that tool.

## Quick check

```bash
python3 -m unittest discover -s tests -v          # scaffold + cross checks
cd ark && python3 examples/run_tests.py           # ARK validator tests (84)
cd ark && python3 examples/test_publish.py        # ARK publisher tests (5)
cd quartermaster && python3 -m unittest discover -s tests   # QM tests (16)
# QM on the example (use a scratch copy — QM writes .qm/ into the project root):
#   cp -r ark/examples/example-project /tmp/p && python3 quartermaster/qm.py --root /tmp/p init
#   python3 quartermaster/qm.py --root /tmp/p board   # -> /tmp/p/.qm/board.html
```

## License

Business Source License 1.1 — see LICENSE. Free to use to make productions (works made with it are your own,
no obligations); selling the Licensed Work itself or a hosted/managed service built on it needs a commercial
licence — open a Licensing issue on the repository.

## Core and optional enhancements

The **core** of each tool is headless and portable: ARK (standards + validator + publisher), QM (`qm.py` +
JSON state + gates), TRUTHBOOK (`tb.py` + `truthbook/` store + house pack + compile/lint). The Studio skill
teaches an agent to run them with no UI.

Everything visual is an **optional enhancement**: the inline chat board and its Hermes bridge, draft→Save,
"open in chat", the studio.lucasai.fyi subdomain with its QM/TRUTHBOOK/ARK tabs, forms, deploy plumbing.
Other teams can skip all of it and use their own input/output (scripts, editor, another app) — the CLI acts,
JSON/YAML store and file rules are the contract. QM SPEC §0 and TRUTHBOOK SPEC §0 spell this out.

## TRUTHBOOK (v0.1)

```
cd truthbook && python3 -m unittest discover -s tests        # 16 tests
python3 truthbook/tb.py --root <ark_root> init                # create truthbook/ + pin house pack
python3 truthbook/tb.py --root <ark_root> status
python3 truthbook/tb.py --root <ark_root> propose soul --text "..."
python3 truthbook/tb.py --root <ark_root> propose fact --json '{"id":"era","type":"fact","statement":"..."}'
python3 truthbook/tb.py --root <ark_root> propose breakdown --file batch.yml
python3 truthbook/tb.py --root <ark_root> approve p-0001 --note "..."     # breakdown auto-expands QM
python3 truthbook/tb.py --root <ark_root> compile --step motion --brief "subject: ..."
python3 truthbook/tb.py --root <ark_root> lint --step motion --prompt "..."
```
House pack: `truthbook/house/` (rules.yml, profiles/, recipes/, flow.yml) — copied into each project at init.
