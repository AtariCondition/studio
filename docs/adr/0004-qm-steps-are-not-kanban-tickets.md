# ADR 0004 — QM steps are not Kanban tickets

- Status: accepted
- Date: 2026-12-27
- Deciders: Jay Lucas, Hermes

## Context

ARQ/QM (Production Studio) work is tracked in GitHub Issues; Hermes Kanban carries session work tickets and
chat coordination. A production checklist step is neither: it is a production fact derived from ARK. Jay:
"make sure tasks in QM are not also tracked on the kanban or echoed there."

## Decision

QM steps are never mirrored to, created in, subscribed to, or echoed on Hermes Kanban. qm.py contains no
kanban integration (asserted by test). The QM board owns the production checklist; Kanban owns work tickets.

## Consequences

- Showing/refreshing the QM board in chat must not create or update kanban cards.
- If a QM step needs engineering work, that becomes a GitHub Issue (studio repo), not a card.
- Kanban notifications cannot be triggered by QM step transitions.
