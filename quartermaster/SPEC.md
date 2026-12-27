# QUARTERMASTER (QM) — specification

Status: **v0.1 built** (2026-12-27). Working name; earlier alias "FLOW". Implementation: `qm.py`
(stdlib CLI, `qm-state.schema.json`, fixtures tests in `tests/`).
Owns: the production plan view — phases, steps, unlocks, progress, stalls, handoff readiness.
Does NOT own: file rules (ARK) or project truth/rules (TRUTHBOOK).

## 0. Core vs enhancements (optional)

**Core (headless, portable):** `qm.py` + `qm-state.schema.json` + the ARK/TRUTHBOOK gates + the event log.
The core is a CLI/JSON store any agent with the Studio skill can drive directly — `init`, `status`, `next`,
`doctor`, `attest`, `done`, `edit`, `cancel`, `reopen`, `history`, `optional`, `apply`, `expand`, `board`.
Nothing in the core requires Hermes, a chat, a browser, lucasai.fyi, or any particular UI.

**Enhancements (optional, replaceable):** the inline chat board and its Hermes bridge (window.hermes.send /
`::preview` / `open in chat`), the draft→Save browser interaction, the studio.lucasai.fyi page/tab views
(full board, TRUTHBOOK view/edit, ARK stats), deploy plumbing (Cloudflare tunnel/host gate), and any other
input/output layer. They are specified here so the reference implementation is reproducible, **not** as
requirements: other teams may drive QM with their own scripts, a different board, a desktop app, a
ticketing front-end, or no UI at all. The CLI acts and the JSON store are the contract; every UI is a
client that runs CLI verbs (`qm apply`, `qm attest`, …) or reads `qm status --json`.

## 1. Purpose

QM is the front-of-house sheet a producer/director reads: "on the QM board". It shows the production's
checklist of steps by phase, what is unlocked and actionable now, what is locked and why, how far the
production has got, and when it is ready for a human editor. Most of its state is derived by watching ARK
(published products, verdicts, validation) and TRUTHBOOK (manifest/rule approvals). It owns only the plan
choices (steps for this production, edits, cancels, attestations, notes).

## 2. Enhancement: views (optional)

Reference UI only — skip entirely if you drive the CLI directly. One board, three tabs:

0. **Inline bridge note (Hermes):** the board is shown in chat with `::preview{file="…"}`. The
   interactive bridge (`data-hermes-send`) only works when the HTML file is inside the session's
   working directory — a file outside it falls back to a non-interactive preview card. That is why
   the board should be rendered inside the project tree (`<root>/.qm/board.html` when the chat's cwd
   is the project, else copy there). Each button prompt carries the project root:
   `QM: <verb> <step-id> (root=<abs path>)`; prompts are capped at 500 chars, 1/second per frame.

1. **Checklist** (default; the only interactive tab)
   - **Draft → Save interaction (no live backend writes per click):** row buttons only edit a
     client-side draft; nothing happens in the backend until the user presses **Save changes** (sticky bar
     shows "N unsaved changes"; **Discard** clears it). On Save the page sends one hidden chat prompt per
     change — `QM: apply <root> <json>` (ops: attest, done, edit, cancel, reopen) — through
     `window.hermes.send`, ≥1.15 s apart, each under the 500-char cap; Hermes runs
     `python3 qm.py --root <root> apply '<json>'` for each. If the bridge is unavailable the page says so
     and nothing is sent. Notes/reasons are optional (never required from the user).
   - Header: production name, overall progress bar, phase chips in waterfall order, a quiet status line
     (no encouragement banner; locked phases stay neutral so attention stays on what's next). Only phases
     with actionable steps are expanded by default; done/removed, stalled and fully locked phases start
     collapsed (the full view belongs to studio.lucasai.fyi or another UI).
   - Phases as sections in waterfall order. Within a phase: **actionable steps on top** (bright), **locked
     steps greyed underneath** with a lock reason ("needs: chr-ava design approved", "pre-production not
     finished in the book"). Done steps collapse to a ✓ count per phase.
   - Row: step id badge on the left, then title with a one-line **description** (what the step is for — e.g.
     "Character Sheet · tells reference models what the character looks like"), gate hint below, optional
     note input (`note (optional)`), then done/remove. Existing step notes show as `note: …`.
     Descriptions come from the template (`desc` field on each projected step; schema allows it).
   - Row actions: **done** and **remove**, plus **undo** (shown once an action is drafted, freezing the row
     and hiding its note input; a typed note is shown in the frozen label). **open in chat** on actionable
     rows asks for `/compress QM step <id> at <root>` (refocus) then `QM: work <id> (root=…)`. Done/removed
     rows are read-only: no input; a note, if any, is embedded as text (resolution line + `note: …`).
     Edit-note is gone (undo covers it). Attest vs override is internal (never a button label).
   - Pre-production lock: until pre-production is complete — including character manifests and worldbuilding
     which live in TRUTHBOOK (status shown only) — everything downstream is greyed.
2. **Needs you** — queue of steps waiting on a human decision (attest gates, override requests, stalls
   needing a call). Info + one-click approve.
3. **Stalls** — informative: blocked steps, stale in-progress, failed gates, reason + what unblocks it.

## 3. Who does what

- **User (director/producer):** approve/tick attest steps, mark-done overrides with note, cancel/edit/add/
  remove steps, read banners. Never touches ARK files from here.
- **Agents:** claim ready steps, do the work, publish via ARK, keep status honest. Gates flip a step done
  only when the underlying check is true. Agents raise stalls, put approval requests in "Needs you", never
  cancel user steps or overwrite user marks.

## 3b. Audit — who marked it done, and undo

Every done step carries a **resolution record**: `how` = `attest` (director sign-off), `override` (director
marked a file-gated step done with a note), `system` (a gate checked ARK) or `cancelled`; plus `by`, `at`,
`note`. For system-done steps the record lists the evidence: the linked ARK payload path, package path and
payload sha256, the ARK verdict (verdict, by, at, note) or the delivery package verified — e.g.
`system ✓ ark-approved · assets/chr-ava/publish/design/look-90s-skater/v001/chr-ava_design_look-90s-skater_v001.png ·
sha … · approved by director …`. `qm history <step>` prints the record, the live gate check and the step's
events. The board's Done section shows the same line, with an **Undo** button only for director marks
(`attest`/`override`/`cancelled`). System-done steps cannot be reopened from QM — undo them in ARK (revoke
the verdict, publish a replacement); QM re-derives.

**QM steps are NOT Kanban tickets.** They are never mirrored to or echoed in Hermes Kanban; QM has no
Kanban integration. Kanban carries work tickets and chat coordination; the QM board carries the production
checklist only.

## 4. Gate kinds (v0.1)

`attest` (human decision) · `file-exists` · `ark-validated` (ARK validate clean for target) ·
`ark-published` (ARK product published, payload sha matches) · `ark-approved` (published + approved verdict
in ARK verdicts) · `deliverable-verified` (ARK delivery package passes verification) ·
`truthbook-approved` (`what`: `soul` | `canon` | `breakdown`, reads `truthbook/truthbook.json`). Gates read
ARK/TRUTHBOOK on disk (ADR 0002); QM stores only the gate reference, never file-hygiene logic.

## 4b. How a step becomes done (no agent tick)

- **System gates** are re-derived on every render/status from ARK on disk: a step flips done the moment its
  gate checks true (e.g. `ark-approved` = published package + approved verdict on the selected payload;
  `ark-validated` = ARK validator clean; `deliverable-verified` = recipient verifier passes). Nothing for an
  agent to remember or tick; the evidence (payload path, sha256, verdict by/at/note) is recorded.
- **Attest steps** are director-only decisions (`qm attest <id> --note`); agents cannot attest.
- **Override** lets the director mark a file-gated step done with a note (recorded as override, undoable).
- **Optional steps**: `qm optional <step> on|off` — optional steps are excluded from phase progress
  denominators and never block later phases; they stay visible (badge "optional") and may still be done or
  cancelled. Cancelling any step counts as resolved for gating.

The step template is expected to evolve with TRUTHBOOK + the first real project (see GitHub issue: template
v0.1 → v0.2); QM asks/records additions and required-vs-optional as the work reveals them.

## 4c. Plan expansion from TRUTHBOOK breakdown batches

`qm expand --batch truthbook/breakdowns/p-NNNN.yml` (also run automatically when `tb approve` approves a
breakdown and `.qm/qm.json` exists) expands an existing board idempotently: adds asset steps (sheet,
design, voice for characters), scene score steps, and shot steps (brief → visual → slate → motion-draft →
motion-final → qa → stems); shot `visual` gets `needs` on the scene's asset sheet + design steps, so
keyframes lock until those characters/locations are done. Added steps carry `notes: from breakdown <id>`.
The core verb is CLI-only; any UI can expose it.

## 4d. Prerender visualizations (stills today, other types later)

Asset `design` and shot `visual` steps are **pre-render visualizations**: today approved stills (or a
frameset), later possibly an animatic, previz clip, turntable, contact sheet or 3D blockout. QM does not
care about the media type: `ark-approved` passes on any approved ARK product for that step, and alternate
viz types are separate ARK products (e.g. `visual/storyboard` vs `visual/animatic`). A new type becomes a
new recipe/profile in TRUTHBOOK (keyed by output media) and, where the production wants it tracked, an
extra step added by the template or a breakdown batch — no QM schema change.

## 5. Production task template v0.1

Anchored on standard production scheduling (WBS, stage gates, per-shot/asset rows, milestone/turnover
deliverables) and ARK steps (`design|voice|visual|motion|sound|edit`) + scoping (asset/shot).

| Stage | Task | Produces (ARK target) | Gate |
|---|---|---|---|
| Development | Project brief & format | project.json + project.md | ark-validated + attest |
| | Script revision locked | writing/script/vNNN/script.md | attest |
| | Breakdown (scenes/beats/shots) | breakdown.json | ark-validated |
| | Asset + cue roster | TRUTHBOOK entries/registry | attest |
| | Production plan & budget | this QM board | attest |
| Assets (per asset/entity) | Description sheet | TRUTHBOOK sheet | attest |
| | Design/reference stills (per look) | asset `design` publish | ark-approved |
| | Voice takes | asset `voice` publish | ark-approved |
| Shots (per shot) | Shot brief + beat sheet | shot.json + brief.md | ark-validated |
| | Storyboard/keyframes | shot `visual` publish | ark-approved |
| | Shot audio slate (dialogue+foley, padded) | shot `sound` slate product | ark-approved |
| | Motion draft (cheap pass) | work candidate | QA pass/attest |
| | Motion final (baked sound) | shot `motion` publish `picture` | ark-approved |
| | Shot QA (picture+sync+beats) | — | attest |
| Finishing | Stems extraction (per shot) | shot `sound` publish `stems` | ark-approved |
| | Score cue sheet (per scene) | TRUTHBOOK cue list | attest |
| | Score render (per cue) | sequence-level target (ARK v1.1 pending) | ark-approved |
| | Handoff package | deliverables (finals by scene + stems + score + shot list) | deliverable-verified |
| Close | Archive + scratch prune check | — | ark-validated |

Template is versioned; boards record the template version they were built from.
"Done" for the flow = handoff package complete → a human editor can cut.

## 6. Maintenance (ADR 0003)

Versioned state + migrations; atomic writes under flock; rebuild derived state from ARK/TRUTHBOOK; `doctor`
verb; append-only event log; tests on fixture boards. No project folders created without Jay's go.
