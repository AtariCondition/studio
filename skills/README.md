# Skills (Hermes entry points)

- `production-method/` — the Studio production method skill: ARK rules (file/folder anatomy, naming, work/
  publish, verdicts, receipts, deliveries), validator/publisher scripts, adoption guide. This is the skill an
  agent loads to run the stack from the CLI. Installed copy at `/opt/data/skills/production-method/`; this
  repo copy is the source of truth.
- **QM and TRUTHBOOK skills** — not written yet. Their CLI usage is documented in `quartermaster/SPEC.md` and
  `truthbook/SPEC.md` (and the README quick start). Add a skill per hat once the specs settle; an agent can
  already run both tools with the production-method skill + those specs.
