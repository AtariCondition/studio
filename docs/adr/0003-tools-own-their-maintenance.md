# ADR 0003 — Each tool owns its own maintenance lifecycle

- Status: accepted
- Date: 2026-12-27
- Deciders: Jay Lucas, Hermes

## Context

QUESTION (Jay): should QM own the processes for its own maintenance? The kernel should stay small; each tool is
a tenant with its own state.

## Decision

Each tool maintains itself: versioned state schema + migrations (refuse unknown newer versions), atomic
writes under locks, a `doctor`/self-check verb, append-only event log (pruned by policy), versioned
templates recorded on instantiated records, CHANGELOG + tests. ARK does not police other tools' internals;
tools do not police ARK's.

## Consequences

- QM state is rebuildable from ARK + TRUTHBOOK + its own small plan record; corrupt derived state is not fatal.
- Every new persisted file must ship a `schema_version` and a migration path from day one.
- `doctor` output is plain language, aimed at Jay, not developers.
