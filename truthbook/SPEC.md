# TRUTHBOOK — specification

Status: **draft v0.1** (not built). Working name; earlier alias "HOUSE RULES" / "production bible".
Owns: how we do things on this project — project soul, world canon, department rules, references with
metadata, and the instructions the AI executes to the generative models.
Does NOT own: file structure/hygiene (ARK) or the production plan/progress (QM). Assets and deliverables live
in ARK; the book links/references them (e.g. by ARK productRef pins).

## 1. Purpose

Keep the story world and everyone on set (props, lighting, costume design, actors, continuity) grounded in
who/what/when/why/how, and give agents the rules they must follow when turning the director's unstructured
pitches into prompts for generative models. "It's in the book."

## 2. Components

1. **Project soul** (prose) — what the project is, tone, references, what it must feel like / never feel
   like. Written in Jay's voice (kickoff interview may draft it).
2. **Story-world canon** (facts, machine-readable, checkable) — era (e.g. 1997 Southern California), vehicle
   condition (sun-faded, dusty, minor rust, no modern models), technology level, signage, palette, period/
   class markers, banned imagery. Anchored on established production-bible models; the AI-instruction level
   is new.
3. **Department rules** — props, lighting, costume, casting/actors, continuity conventions; **prompt
   discipline**: recipes/templates with slots, forbidden terms per step (e.g. motion: music/score/soundtrack/
   song), global negatives, per-model conventions, caps (one physical prop beat per clip), no text in image,
   lip-sync rules.
4. **References with metadata** — project-level references: links/pins to ARK products (productRef), external
   style refs, what each governs, provenance/authority. Actual files stay in ARK.
5. **Intake → canon loop** — kickoff interview drafts the book; hard facts get small forms; free-prose
   pitches become proposal cards ("I read this as era 1997, condition X — approve?"); only Jay's approval
   makes canon; agents write proposals, never canon; rejected proposals stay rejected.
6. **Enforcement by construction** — `compile prompt` assembles a generation prompt from a truthbook rule
   slice + referenced ARK asset record + shot brief + recipe, and lints it (contradictions like "Tesla" vs
   era 1997; forbidden terms like "music" in a shot prompt).

## 3. Out of scope / boundaries

- No file naming/hygiene rules (ARK owns them).
- No steps/scheduling/progress tracking (QM owns it; the book only reports approval status that QM gates on).
- No asset bytes or deliverables (ARK owns them; the book links by productRef + sha256).

## 4. Maintenance (ADR 0003)

Versioned store with schema_version + migrations; atomic writes; `doctor`; append-only change log; proposals
distinct from accepted canon; tests on fixtures.
