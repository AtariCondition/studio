# ADR 0001 — Three tools, one package (Production Studio)

- Status: accepted
- Date: 2026-12-27
- Deciders: Jay Lucas, Hermes

## Context

A film production uses three different views of the same truth: the file structure (ARK), the production plan
and progress (QUARTERMASTER), and the project rules/instructions for AI (TRUTHBOOK). Agents get stuck and
need to pull information from another part of the tree to decide; separate repos would drift and make
cross-reads a scavenger hunt. Jay named the tools: ARK ("stored in the ark"), QUARTERMASTER/QM ("on the QM
board"), TRUTHBOOK ("the book").

## Decision

One repository/package ("Production Studio", working name) contains all three tools as subpackages
(`ark/`, `quartermaster/`, `truthbook/`) sharing one version line, one test suite for cross-links, and one
license. Each subpackage stays independently usable. Three skill entry points ship from the same repo.
Component names are internal agent↔user vocabulary; avoid "Hermes" in the product brand if commercialised.

## Consequences

- One repo/license/release; compatibility is enforced by cross-tool tests.
- ARK existing public repo `AtariCondition/studio-production-method` was made private; ARK package lives in
  `studio/ark/` from now on (canonical).
- Sub-standard drafts can proceed separately, then fold into this repo.
