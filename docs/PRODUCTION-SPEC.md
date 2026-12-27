# Production Studio — full production spec (v0.1 draft)

Working document for the cloneable per-project production spec and the studio method it runs on.
Normative detail lives in the component specs — this document ties them into one coherent whole for a new
production, and for an agent running it with Hermes.

- Component specs: `ark/STANDARD.md` (file rules, normative) · `quartermaster/SPEC.md` · `truthbook/SPEC.md`
- Companion guides: `README.md`, `docs/DEV-GUIDE.md`, `docs/adr/*`
- Conventions: RFC 2119 style — **MUST / MUST NOT / SHOULD / MAY**.

---

## 1. What this is

Production Studio is a three-layer method for making a film with generative tools:

| Layer | Owns | Never owns |
|---|---|---|
| **ARK** (the kernel) | Project file tree, naming grammar, publish/work contract, receipts, verdicts, deliveries, validation | Plans, prose, truth |
| **QM** (Quartermaster) | The plan: phases, steps, unlocks, progress, handoff readiness, audit of who marked what | Files/bytes/verdicts |
| **TRUTHBOOK** | What is true (soul, canon, scale), how we do things (rules, model profiles, recipes), intake, breakdown batches, compile+lint | Files/bytes, plan steps, progress |
| **HOUSE** (`house/`) | Studio-wide baked-in best-practice assumptions (rules, profiles, recipes, flow) pinned into every project truthbook | Per-film canon |

One sentence per layer: *ARK stores what exists; QM tracks what to do; TRUTHBOOK says what is true and how
we do it.*

**Core vs enhancements:** the CLI tools, stores, specs and house pack are the product and are headless.
UIs (inline chat board, studio.lucasai.fyi tabs, forms, deploy plumbing) are optional reference
enhancements — §14. A new input/output layer MUST consume the CLI/JSON/YAML contract; it MUST NOT become a
second source of truth.

---

## 2. Roles, authority, and the approval rule

- **Director** (the human, Jay): shapes the film; **the only one who approves**.
  - Approves: soul, canon facts, breakdown batches, project rules, asset verdicts (approved/rejected in ARK),
    optional step flags, attest/override marks, model switches for finals.
  - Speaks in intent and scene descriptions — NOT in generative prompts (TRUTHBOOK §6b).
- **Crew** (agents / workers, with the Studio skill): propose, draft, compile, render, publish, verify.
  - Agents MAY write proposals, work runs, drafts, receipts, publish packages through ARK's publisher.
  - Agents MUST NOT: write canon, approve verdicts, mark attest steps, overwrite director marks, write into
    ARK `publish/`, `deliverables/` or `registries/` outside the ARK publish protocol.
- **Proposal rule (universal):** agents propose; the director approves; rejection is terminal (a rejected
  proposal stays rejected and MUST NOT be re-applied by another path); every change is versioned, dated,
  carrying the approver and optional note. One fact has one canonical home.

---

## 3. A new production, end to end

### 3.1 Bootstrap (clone)

A new production starts as a copy of the studio project skeleton (ARK seeds + spec docs + `house/`), then:

1. `python3 quartermaster/qm.py --root <project> init` — boards the plan from template `starter@0.1` and
   the ARK entities currently on disk.
2. `python3 truthbook/tb.py --root <project> init` — creates `truthbook/` and pins a copy of the studio
   house pack into `truthbook/_house/` (so the project is self-contained and reproducible). `truthbook.json`
   records `house.id` + `house.version`.
3. Optional: `truthbook/tb.py intake --kickoff @notes.md` — stores kickoff notes as markdown in the project.

A new production MUST NOT be created without the director's go; fixtures/demos run on scratch copies.

### 3.2 Development flow (in order)

1. **Kickoff / pitch meeting** — concept, major beats/acts; who/what/when/where/why/how. The agent interviews;
   notes land in `truthbook/intake/kickoff.md`; the generated questionnaire lives in
   `truthbook/intake/questionnaire.md` and answers in `answers.md` (all markdown in the project — no
   external form service; TRUTHBOOK §4).
2. **Soul + canon + rules proposals** — the crew drafts soul prose (`tb propose soul`), canon facts
   (`tb propose fact`), project rules (`tb propose rule`); the director approves (`tb approve p-NNNN`) or
   rejects. Canon facts carry scope, type (`fact|scale|palette|style|ban|continuity`, extensible) and stable
   ids; scale facts carry value/unit/compare/cue (§5.3).
3. **Script** — the script revision is locked in ARK (`writing/script/vNNN/script.md`), recorded in
   `project.json.script_revision`; QM step `dev-script` (attest).
4. **Breakdown** — the master guide: `breakdown.json` at the project root (scenes `scNNN` with cues, beats,
   requirements, shots; ARK STANDARD is normative).
5. **Breakdown batch proposal** — a machine-readable batch from the breakdown: new/changed assets (ids,
   types, names, descriptions), scenes (id, title, assets list, shots list). Proposed via
   `tb propose breakdown --file batch.yml`; the director approves.
6. **QM expansion** — approving a breakdown batch writes `truthbook/breakdowns/p-NNNN.yml` and, if `.qm/qm.json`
   exists, runs `qm expand --batch <that file>` automatically (or run it explicitly). Expansion is idempotent:
   it adds asset steps (`sheet`, `design`, `voice` for characters), scene score steps, and shot steps
   (`brief → visual → slate → motion-draft → motion-final → qa → stems`), with `needs` edges (§4.3). Steps
   added carry `notes: from breakdown <id>`. No silent plan growth: nothing is added to QM except through an
   approved batch (or the director's explicit template/step actions).
7. **ARK placeholders** — the crew creates `assets/<id>/asset.json` (+ `asset.md`) placeholders for the new
   batch assets (valid per ARK schemas). QM gates treat missing ARK entities as not done; the batch text is
   the source of their descriptions.

### 3.3 Assets

Per asset (character `chr-`, prop `prp-`, location `loc-`, effect `fx-`):

1. `asset:<id>:sheet` (attest) — description sheet: look, wardrobe, era, marks, palette, scale (the TRUTHBOOK
   description is the source; the agent may draft it from canon/kickoff).
2. `asset:<id>:design` (gate `ark-approved` on the asset's `design` publish) — pre-render visualization
   (stills today; §13) approved by verdict in ARK `registries/verdicts.json`.
3. `asset:<id>:voice` (gate `ark-approved`, characters only) — voice takes published under `voice/`.

Rejected outputs are tombstoned/blocked and MUST NOT be fed back into prompts or selection; approved assets
are kept by hash (ARK verdicts). Alternate looks are separate **products** (never versions of each other).

### 3.4 Shots

Per shot (`sequences/sqNNN/shots/shNNNN/shot.json`; identity `(sequence_id, shot_id)`):

1. `brief` — shot brief + beat sheet (ARK validated L1).
2. `visual` — pre-render visualization (storyboard/keyframe stills today) approved via ARK; depends on the
   shot brief and the scene's asset `sheet` + `design` steps (§4.3).
3. `slate` — padded dialogue+foley audio (`sound` step, product `slate`) when the shot has sound; audio length
   equals clip length (house rule).
4. `motion-draft` — cheap motion pass (attest): draft on the cheap tier; the draft only proves staging/timing.
5. `motion-final` — final clip with baked sound (`motion` publish `picture`), gate `ark-approved`; depends on
   `visual` + `slate`; lip-sync on for dialogue shots; one speaker per clip; one physical prop beat per clip;
   no music/score/soundtrack/song in motion prompts; no model-family switch between draft and final without
   the director's explicit approval (recorded in ARK `registries/drafts.json`).
6. `qa` — picture + sync + beats checked (attest).
7. `stems` — dialogue/foley/ambience stems extraction (`sound` publish `stems`), gate `ark-approved`.

Any prompt used to produce an asset or shot MUST be compiled through TRUTHBOOK (`tb compile`) or recorded
with the same fields so provenance exists: prompt text + model + params + rule/profile/recipe versions
(§6.4; ARK run receipts hold the exact prompt today; linking the truthbook versions on the receipt is a
planned addition).

### 3.5 Finishing & close

- Per scene: `scene:<id>:score-sheet` (attest: what the score should do, where it enters/leaves) and
  `scene:<id>:score` (gate `ark-approved`, asset `fx-score` `sound` publish) — original score is generated
  separately, never baked into shots.
- `finish:handoff` — handoff package (finals by scene + stems + score + shot list + shot list/README),
  delivery verified by `ark/verify_delivery.py`, gate `deliverable-verified`.
- `close:archive` — archive, scratch prune check, ARK validation at level L2.

"Done" for the flow = the handoff package verifies; a human editor can cut.

---

## 4. QM — the plan layer

### 4.1 State and ownership

- State in `<project>/.qm/qm.json` (schema 1.0) + append-only `.qm/qm.events.jsonl`; lock file for writes.
  `qm apply` accepts one board draft op as JSON (used by clients).
- QM owns only plan choices: template projection, edits, cancels, attests, overrides, optional flags, added
  steps (from batches). Everything about *what is done* is **derived fresh on every render** from ARK files
  and TRUTHBOOK state — no hand-maintained twins, no agent tick.

### 4.2 Tools (CLI verbs)

`init` · `status` · `next` · `doctor` · `attest` · `done` (override) · `edit` · `cancel` · `reopen` ·
`history` · `optional on|off` · `apply <json>` · `expand --batch` · `board` (optional HTML).
Exit codes `0 ok · 1 failure · 2 usage/setup · 3 lock busy`. JSON output via `--json` before the verb.

### 4.3 Template and expansion

Template `starter@0.1` projects steps from ARK entities on disk: development (`dev-brief`, `dev-script`,
`dev-breakdown`, `dev-roster`, `dev-plan`), per-asset (`sheet/design/voice`), per-shot (`brief/visual/slate/
motion-draft/motion-final/qa/stems`), finishing (per-scene `score-sheet/score`, `finish:handoff`), close
(`close:archive`). Each step has id, phase, title, desc, gate, needs.

Dependency rules: earlier phases' required steps block later phases; a step also waits on explicit `needs`;
optional steps never block and are excluded from phase denominators; cancelling counts as resolved.
Expansion (`qm expand --batch`) adds asset/scene/shot steps idempotently and gives each shot `visual` needs on
its scene's asset sheet+design steps (so keyframes wait on characters/locations). Template is versioned;
boards record the template version.

### 4.4 Gates (what flips a step done)

`attest` (director) · `file-exists` · `ark-validated` (validator L1/L2 clean) · `ark-published` ·
`ark-approved` (published package + approved verdict on the selected payload sha) · `deliverable-verified`
(ARK delivery verifier) · `truthbook-approved` (`what`: `soul` | `canon` | `breakdown`; reads
`truthbook/truthbook.json` / `truthbook/breakdowns/`).

- System gates are re-derived from disk; evidence (payload path, package, sha256, verdict by/at/note) is
  attached to the step's resolution.
- `attest` steps are director-only; `done` overrides a file-gated step with a note (recorded as override).
- `reopen`/undo only applies to director marks (attest/override/cancel); system-done steps are undone in ARK
  (revoke verdict, publish replacement), never in QM.
- QM steps are **not** Kanban tickets and MUST NOT be mirrored or echoed into Hermes Kanban (ADR 0004).

### 4.5 Optional UI (not core)

The inline HTML board (`qm board`) in chat, its draft→Save bridge, "open in chat", studio.lucasai.fyi full
board etc. are reference enhancements (QM SPEC §2, §0). Core users can ignore them entirely.

---

## 5. TRUTHBOOK — the truth layer

### 5.1 Store (in the project)

`<project>/truthbook/`:

| Path | Content |
|---|---|
| `truthbook.json` | Meta: `schema_version`, project id, house pin, soul status/version/sha, canon version, rules_version |
| `soul.md` | Director prose; only approved text lands here (doctor checks sha vs approval) |
| `canon.yml` | Approved canon facts (list with ids, statements, scope, type, optional values/units/cue/forbid_terms) |
| `rules.yml` | Project/override rules (same record shape as house rules) |
| `refs.yml` | References with metadata |
| `intake/` | `kickoff.md`, `questionnaire.md`, `answers.md` — markdown, project-owned |
| `proposals/p-NNNN.yml` | Proposal cards: `{id, kind: soul\|fact\|rule\|breakdown, title, status: proposed\|approved\|rejected, payload, note}` |
| `breakdowns/p-NNNN.yml` | Approved breakdown batches (consumed by `qm expand --batch`) |
| `_house/` | Pinned copy of the studio house pack at `tb init` |
| `truthbook.events.jsonl` | Append-only event log (init, intake, propose, approve, reject, compile) |

Files are YAML/Markdown for the book (human/agent editable, diffable) and JSON for meta; `tb.py` writes
atomically. `tb doctor` checks meta/schema, YAML parse, duplicate fact ids, soul sha vs approval, house pack
presence, proposal readability.

### 5.2 Tools (CLI verbs)

`init` · `intake --kickoff|--questionnaire|--answers` · `propose <soul|fact|rule|breakdown>` · `approve <id>`
· `reject <id>` · `status` · `show <section>` · `compile` · `lint` · `log` · `doctor` (exit 0/1/2; `--json` on
status/log/doctor/compile/lint).

Approve is the only writer of soul/canon/rules/breakdowns. Approving a breakdown batch writes
`breakdowns/<id>.yml` and auto-invokes `qm expand` when a QM board exists. Rejected proposals cannot be
approved afterwards.

### 5.3 Canon facts, including scale

Canon fact fields: `id` (stable, unique), `type` (`fact` default; `scale`; `palette`; `style`; `ban`;
`continuity`; extensible), `statement`, `scope` (`production` or narrower), `forbid_terms` (checked by lint
and injected into negatives), `terms` (for `ban`), `cue` (short anchor phrase), `value`/`unit`/`compare`
(structured scale data). `type: scale` anchors are emitted by compile into the `scale` slot; `palette` into
`palette`; `style` into `style`; `fact`/`continuity` into `continuity`; banned terms into `negatives`.

Scale anchors exist because image/video models drift on relative size: people heights + relative heights,
props/vehicles/rooms real sizes or comparisons, scene-level frame relations. How verbose the anchors are is
TBD — start minimal (characters, recurring props, vehicles/locations), grow from observed failures.

### 5.4 Agent & worker rules (back-end), model profiles, recipes

A rule record: `id`, `statement`, `rationale`, `scope` (`{kind: studio}` or `{kind: step, steps: […]}`),
`enforcement` (`forbid_terms{terms}`, `require_negative{phrases}`, `cap{…}`, `recipe`, `must`, `guidance`),
`status` (`canon` etc.), `source`, `approved_at`, `proposal`.

Layering: **house rules** (studio-wide) → **model profiles** (per model/provider: `kind: image|video`,
`models`, `prompt_style`, `caps`, `forbid_terms`, `pose_guidance`, `scale_guidance`, `pitfalls`,
`recipes`) → **department/step rules** (`scope.kind: step`) → **project rules** (`truthbook/rules.yml`).
`compile` applies house + project rules applicable to the step and the selected profile; `lint` checks body
text (before any `Avoid:`/`Negative:` clause) against `forbid_terms` from applicable rules, the profile, and
canon bans, and checks `require_negative` phrases exist in the prompt.

**Prompt recipes** are `{id, model, steps, description, template, slots, status}`; the template has `{slot}`
placeholders; slots come from the brief (`key: value` lines or JSON), `--slot k=v`, the ARK asset record
(`display_name` → subject, `description` → preserve, sheet text → continuity) or shot record (`title` →
subject, `brief` → setting), and canon (`palette`, `style`, `scale`, `negatives`, `continuity`). Empty
labelled clauses are dropped; "no readable text" is always added if missing.

**Compile output:** prompt text + provenance block — step, context (`asset:<id>`/`shot:<sq>/<sh>`), house
id@version, profile id@version, recipe id@version, canon version, rule ids applied, lint result. Compile is
dry-run (no render, no spend); it logs a `compile` event. Lint failure exits 1 and prints errors; callers
MUST NOT send a prompt that failed lint.

**Model specificity is first-class:** prompt optimization is keyed by model + step (recipes per model), and
model pitfalls live in the profile. **Emergent rules:** an agent hitting a failure proposes a rule with
evidence (source run/asset, rationale) → director approves → new version; rejected stays rejected.

**Director interface:** the director speaks intent/story/dailies notes ("warmer, wider, more handheld", "hold
on her face"); the crew compiles the model prompt from the book. A request conflicting with the look gets a
proposal (canon/rule amendment) or a labelled exception on that shot — never a silent drift. Aesthetic rules
(palette, lighting, lens/framing language, camera grammar, aspect, texture/grain, motifs, banned looks) are
book rules so every scene inherits the same look (the production meeting happens once).

### 5.5 Intake and breakdown batches

Intake is markdown/YAML in the project (self-hosted; no Google Forms as system of record — a form front-end
MAY write these files). The questionnaire template covers story/tone, world canon, characters, locations,
props/vehicles/wardrobe, aesthetic rules, scale anchors, production notes; unanswered items stay open.

A breakdown batch payload: `{title?, assets: [{asset_id (chr|prp|loc|fx-slug), type?, display_name?,
description?}], scenes: [{scene_id, title?, assets?: [asset ids], shots?: [{sequence_id, shot_id}]}]}`.
`tb propose breakdown` validates ids; approval writes the batch and triggers QM expansion.

---

## 6. House pack (baked-in assumptions)

`house/` in the studio repo: `house.json` (id `house`, version `0.1.0`), `rules.yml` (10 studio rules),
`profiles/` (5 model profiles: flux-3-klein, flux-2-klein, gpt-image-2, minimax-h3, ltx25), `recipes/`
(5: still-sketch, still-edit, still-final, motion-lipsync, motion-animate), `flow.yml` (baseline production
flow: development → assets → shots → finishing → close, with assumptions and rules of thumb).

Current baked assumptions include (normative in house rules, not restated as new rules here): no
music/score/soundtrack/song in video/motion prompts; lip-sync on for dialogue; one speaker per clip with a
single-face still; audio length = clip length (padded bed); one physical prop beat per clip; no readable text
in images; anatomy pose guidance; repeat scale anchors; output aspect = still aspect; clip verification
before delivery. Model profiles carry the verified quirks and pose/scale pitfalls per model (H3 audio-driven
lip-sync behavior, LTX-2.5 native-dialogue limits, flux edit/sketch craft, gpt-image repair). `flow.yml`
records the baseline flow and the "director speaks intent / crew compiles prompts / model-specific prompt
optimization / emergent rules become proposals" assumptions.

**Versioning & evolution:** pack has id + version; every project pins a copy in `truthbook/_house/`.
Changing a rule/profile/recipe is a pack version bump; projects update deliberately (new pin) so old
prompts stay reproducible. Baked-in and per-project rules use the same record shape: project rules override
or add; house rules are the defaults.

**How to add a model or tool:** add `house/profiles/<id>.yml` (kind, models, prompt_style, caps,
forbid_terms, pose/scale guidance, pitfalls, recipes) and `house/recipes/<id>.yml` (id, model, steps,
template, slots) — no code change needed; compile/lint pick them up by step + model. Add a rule to
`house/rules.yml` when the lesson is studio-wide; propose a project rule when it is film-specific.

---

## 7. Prerender visualizations (stills now, other types later)

`design` (asset looks) and `visual` (shot keyframes) are pre-render visualizations: today approved stills
(or framesets). Later types — animatic, previz clip, turntable, contact sheet, 3D blockout, camera-path
diagram — are supported by design:

- recipes/profiles are keyed by output media (`kind: image|video|frameset`, recipe declares what it
  produces), so a new viz type = new profile+recipe on the same step; compile/lint/provenance unchanged;
- ARK carries any media type; alternate viz types are separate ARK products (`visual/storyboard` vs
  `visual/animatic`), never versions of each other;
- QM gates are media-agnostic (`ark-approved` passes on any approved product for that step); a distinct new
  type can be added as a step by template or breakdown batch without schema change.

---

## 8. Compile → render → publish loop (what the crew does for a step)

1. Read QM ready step + its desc/needs; read TRUTHBOOK canon/rules/profile and the ARK asset/shot record.
2. Translate the director's intent into a brief; `tb compile --step … --model … [--asset|--shot] --brief …`
   → prompt + provenance. Fix lint errors; never bypass (`lint` exit 1 = blocked).
3. Render via the media tools/plugins (paid jobs require the director's arm/explicit approval; renders spend
   real money — model-switch and cost rules apply).
4. Verify (e.g. clip contact sheet + transcript), then publish via ARK's publisher: work run receipt → publish
   package manifest → verdict approved by director → delivered.
5. QM re-derives the gate → step done with evidence (payload path, sha256, verdict). If rejected: record the
   verdict; rejected output is blocked from future prompts/selection; lesson may become a rule proposal.
6. `qm history <step>` shows resolution + evidence; the board and CLI reflect it.

Approval is always the director's: the agent may request a verdict, never record one.

---

## 9. Consistency invariants (must always hold)

1. **One source of truth per fact:** file rules/bytes/verdicts in ARK; plan/status in QM; truth/rules in
   TRUTHBOOK; no tool writes another's protected files (QM/TRUTHBOOK never write ARK publish/deliverables/
   registries; the agent creates placeholders under `assets/` only as the crew).
2. **Derivation, not duplication:** QM done-status is derived from gates at read time; never hand-edited to
   done. System-done steps have evidence; director marks have by/at/note.
3. **Approval gate:** only the director's approve/attest/verdict creates canon, done-attestations, approved
   verdicts, and breakdown batches; rejected proposals/verdicts stay rejected forever.
4. **Proposal → approval loop for all change:** new truth, new rules, new plan steps (breakdown batches),
   template evolutions; no silent growth.
5. **Dependencies are explicit:** a step never becomes actionable before its phase predecessors and `needs`;
   optional steps never block; cancelled counts as resolved.
6. **Ids and scopes are stable:** assets (`chr|prp|loc|fx-slug`), scenes (`scNNN`), shots (`(sequence_id,
   shot_id)`), canon fact ids unique; replacing a fact with the same id bumps canon version.
7. **Versioning everywhere:** `schema_version` on persisted JSON; house pack id@version pinned; template
   version recorded; recipe/profile versions in compile provenance; manifest/verdict lineage hashed.
8. **Compile provenance:** every prompt records model + rule/profile/recipe versions + canon version; no
   prompt is sent after a lint failure; all prompts compatible with the house rules (no music in motion
   prompts; no readable text; one speaker; padded audio = clip length; one prop beat; scale anchors).
9. **Director speaks intent; crew compiles prompts.** No one has to re-state the look per shot; conflicts
   become proposals or labelled exceptions.
10. **Prerender/publish product identity:** alternate looks/types are distinct products; rejected outputs are
    tombstoned and never reintroduced.
11. **Core is UI-agnostic:** every UI action maps to a CLI verb; removing all UIs leaves a working pipeline.
12. **No accidental state:** tools run against scratch/project copies; no project folder without Jay's go;
    no secrets in repo/logs; network calls only in media tools (never in the CLI tools' core logic).

---

## 10. Worked example (scratch demo, 2026-12-27)

Source: `ark/examples/example-project` copied to scratch; QM init (19 steps) + TB init; kickoff + answers
written; proposals: soul (approved v1), facts `era` (ban terms Tesla/smartphone/…), `palette`, `style-look`,
`scale-ava`, `scale-megan` (canon v5), breakdown batch `p-0007` (assets `chr-jill`, `chr-megan`,
`loc-megans-house`; scene `sc001` / `sq001/sh0001`) approved → QM expanded 19 → 36 steps, shot visual needs
the three assets' sheet+design. Compiled a motion prompt (minimax-h3/motion-lipsync) containing palette +
scale anchors + banned terms in negatives, and a visual prompt (flux-3-klein/still-edit, asset description
as preserve). `tb doctor` healthy, `qm doctor` healthy, ARK L1 clean. Artifacts under
`/opt/data/cache/scratch/tb-demo-project`.

---

## 11. Failure handling, stalls, human decisions

- Gate not satisfied → step stays actionable with a gate hint (e.g. "not published yet", "no approved
  verdict"); missing prerequisite → locked with reason.
- Stalls (blocked, stale, failed gates) are informational: reason + what unblocks it; "Needs you" is the
  human-decision queue (attest gates, override requests, proposals awaiting approval).
- A failed render/verification never marks a step done; it produces a receipt/verdict record; a repeated
  failure becomes a rule proposal (emergent rules) or a blocker note.
- Errors are explicit (exit code + message); tools never fail silently.

---

## 12. Evolution rules

- Template/step changes: versioned template (e.g. `starter@0.2`); required/optional decided from TRUTHBOOK +
  first project (issue #6); boards record template version.
- Schema changes: additive = minor; breaking = new `schema_version` + migration + test.
- House pack changes: bump version; projects re-pin deliberately; provenance keeps old outputs reproducible.
- Specs are normative per tool; cross-cutting changes go through ADRs; the full spec (this document) is the
  map, component SPECs are the law; where they differ, fix the laggard (spec-first rule in DEV-GUIDE).
- Review: greybeard passes on spec changes for **internal logical consistency** (not security), with a
  pause between rounds so each round is digested.

---

## 13. Open items / not built yet

- Studio web app (optional enhancement, issue #7): QM full board, TRUTHBOOK view/edit + proposal queue,
  ARK stats; "open in chat" creating a primed new chat; separate subdomain per ADR 0005.
- Per-asset sheet entries stored as truthbook facts/gates (today sheets are attested steps + ARK asset
  fields); truthbook-approved currently covers soul/canon/breakdown.
- ARK placeholder creation from a breakdown batch (crew does it by hand currently).
- Prompt provenance on ARK run receipts (today compile prints/provenance and logs an event; run receipts
  carry the exact prompt but not yet the truthbook rule versions).
- Score scoping to sequence/scene in ARK (ARK v1.1 candidate, issue #3); recipe store home; bible revision
  pinning; module wiring details (issue #4); template v0.2 (issue #6).
- Model provider/model inventory may grow; new profiles/recipes are data-only additions.

---

## 14. Optional enhancements (reference only)

- Inline chat board from `qm board` (`::preview` inside session cwd; draft→Save via hidden prompts
  `QM: apply <root> <json>`; `open in chat` sends `/compress …` then `QM: work <id>`).
- studio.lucasai.fyi subdomain (ADR 0005): full QM board, TRUTHBOOK view/edit, ARK stats; POST API running
  qm/tb verbs; auth same operator model as admin; deploy via `hermes-host-ops request-deploy` with Jay's
  approval.
- Forms (Google or other) as optional front-ends writing the same markdown in `truthbook/intake/`.
- Any other input/output layer following §1's contract.

---

## 15. Glossary

- **ARK** — the file/folder kernel and its rules; artifacts + verdicts.
- **QM** — Quartermaster; the plan/progress board and its CLI.
- **TRUTHBOOK / book** — the production book (soul, canon, rules, references, intake, batches).
- **house pack** — studio-wide defaults (rules, model profiles, recipes, flow) pinned into projects.
- **gate** — the check that makes a QM step done (attest/validated/approved/deliverable/truthbook).
- **attest** — director's sign-off on a human-decision step.
- **verdict** — director's approved/rejected/revoked record for a payload sha in ARK.
- **breakdown batch** — proposed set of assets/scenes/shots derived from the script; once approved expands QM.
- **pre-render visualization** — design/visual output before motion (stills today; other types later).
- **compile** — assembling a generation prompt from recipe + canon + ARK record + model profile, with lint.
- **provenance** — recorded model/recipe/profile/rule/canon versions for a prompt or output.
- **optional step** — a QM step not required for phase completion/blocking.
- **resolution record** — who/how/when/evidence a step got done.
