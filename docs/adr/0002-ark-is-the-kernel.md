# ADR 0002 — ARK is the kernel (project file rules live only there)

- Status: accepted
- Date: 2026-12-27
- Deciders: Jay Lucas, Hermes

## Context

File hygiene, naming, structural validation, locking and the publish protocol have to have one owner. Jay:
"anything operational or rules about file hygiene are stored in the Ark because it's like the kernel of the
system."

## Decision

- ARK owns the project's files and all operational/file-hygiene rules (structure, naming grammar, work/publish
  contract, locks, atomic commits, validation, verdicts, receipts, deliveries).
- TRUTHBOOK owns the project's truth: soul, world canon, department rules, references-with-metadata, and the
  instructions the AI executes to the generative models. It contains no file rules.
- QM owns the production plan view: checklist/progress, phases, unlocks, stalls, handoff readiness. It holds
  only plan choices (steps, edits, cancels, attestations, notes) and derives everything else by reading ARK
  and TRUTHBOOK; its gates read ARK rules rather than restating them.

## Consequences

- A rule about files belongs in ARK's spec/validator — never in QM or TRUTHBOOK.
- QM/TRUTHBOOK never write ARK protected dirs (`publish/`, `deliverables/`, `registries/`); writes go through
  ARK's publish protocol or the tools' own areas.
- Integration tests assert the boundary (ADR 0004 / card t_14695a91).
