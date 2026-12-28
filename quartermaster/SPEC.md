# QUARTERMASTER (QM) — specification

Status: **v0.1.14 built** (2026-12-28, template starter@0.3). Working name; earlier alias "FLOW". Implementation: `qm.py`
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

`attest` (director decision) · `file-exists` · `ark-validated` (ARK validator clean for target level) ·
`ark-published` · `ark-approved` (latest version per product for the gate's step/product; published package +
approved verdict on its primary payload sha) · `shot-brief` (`shot.json` brief non-empty — prose or `{md:file}`
— and non-empty `beats`) · `deliverable-verified` (optional `package` selector; the `handoff` package runs
ARK `verify_delivery.py` plus the studio-side turnover check: project_id match, commissioned inventory
(≥1 master, ≥1 stem, ≥1 edit-list, ≥1 readme), every source pin resolved to an ARK manifest payload with
matching payload_role sha and approved verdict, and every shot's motion/picture + sound/stems pinned in
`source_refs`) · `truthbook-approved` (`what`: `soul` = soul approved; `canon` = canon version ≥
`min_version`; `breakdown` = an approved breakdown proposal + canonical batch whose project_id and
script_revision match the project's current values, `qm_apply.status == applied`, and whose full
projected rows + dependency edges exist on the board — rechecked at gate time). Gates read ARK/TRUTHBOOK on disk (ADR 0002); QM stores
only the gate reference, never file-hygiene logic. QM reads the manifest's recorded sha but does not
recompute payload hashes (ARK's validator/publisher own that).

## 4b. Done, starting, successors (three separate questions; no agent tick)

- **Completion condition**: a step is *eligible* to be done when its gate checks true on disk
  (`ark-approved`, `ark-validated`, `deliverable-verified`, `truthbook-approved`, `file-exists`) or when
  the director marks it (`attest`, `done` override). System gates are re-derived on every status/render;
  evidence is attached (payload path, sha256, verdict by/at/note where available). Attestations and
  overrides are persisted director events (`by: director`, `at`, optional note). Notes/reasons are
  optional.
- **Completion**: a step becomes `done` only when its completion condition is met **and its prerequisites
  are resolved** (all earlier-phase required steps resolved + every `needs` id resolved). If the condition
  is met while prerequisites are open, the step stays `locked` with gate_hint "completion condition met —
  waiting on prerequisites"; it counts as done the moment prerequisites resolve. A passing gate/director
  mark never counts out of order (fixed point over the phase/needs DAG).
- **Starting**: a step is `actionable` when its prerequisites are resolved and its completion condition is
  not yet met (gate hint says what is missing). `qm next` lists actionable steps only.
- **Successors** unblock when a step is resolved (done/cancelled/optional). Optional is **not** auto-done:
  an optional step needs its own completion condition + resolved prerequisites to show `done`; optional
  only means "never blocks, excluded from denominators".
- **Script invalidation**: the `dev-script` attestation (and its `done` path) stores `script_revision` (from
  project.json); if the project's script_revision later differs the completion condition fails with "script
  revision changed since sign-off — re-attest"; the breakdown gate likewise requires the batch's
  script_revision to be current. **Post-publish QA binding**: a `shot:…:qa` attestation snapshots the
  approved motion/picture version + sha it reviewed; publishing a later version fails QA until re-attested
  ("motion picture changed since QA").
- **Undo**: `reopen` clears director marks only; system-done evidence is changed at its source (ARK
  verdict/package; TRUTHBOOK via `tb retract <pid>` for breakdown or a superseding approved proposal) and
  QM re-derives.

The step template evolves with TRUTHBOOK + the first real project; additions and required-vs-optional are
recorded as template versions (current: `starter@0.3`, §5).

## 4c. Plan expansion from TRUTHBOOK breakdown batches

`qm expand --batch truthbook/breakdowns/p-NNNN.yml` (also attempted automatically by `tb approve` for a
breakdown batch; `tb apply <pid>` retries a failed attempt) reconciles the plan from an **approved** batch:

- **Binding/validation before any mutation:** batch must be the canonical approved file
  `truthbook/breakdowns/<id>.yml` (`id` + `approved_at`; a proposed-only batch or other path is refused);
  linked proposal `truthbook/proposals/<id>.yml` must exist with status approved / kind breakdown;
  `project_id` must be present and match the project; `script_revision` must be present and match
  `project.json.script_revision`; board template version must equal the current template version (older
  boards are refused — re-init); asset ids (`chr|prp|loc|fx-slug`), scene ids (`scNNN`), shot refs
  (`sqNNN/shNNNN`) validated; scene asset references must be in the batch's assets or existing ARK assets
  with board rows (an ARK asset referenced without board rows is an error, not silently dropped).
  Validation fails with no changes on any error.
- **Shared projection:** init and expand use the same step builders (no drift); both add scene-asset
  needs to shot `visual` steps (union across scenes citing a shot).
- **Add-only reconciliation (never removes):** adds missing asset steps (sheet, design, voice for
  characters), scene score steps (score-sheet; score render sign-off attest), shot steps (brief `shot-brief`
  gate → visual → slate → motion-draft → motion-final → qa → stems), handoff, close archive/validate; shot
  `visual` needs the shot brief + the scene's asset sheet+design steps; `motion-draft` needs visual + slate;
  `motion-final` needs visual + slate + motion-draft; `stems` needs motion-final + qa; `handoff` has no needs
  (finishing phase waits on shots; score cues are deferred from the v1 package). On re-apply, existing steps
  get missing `needs` merged; nothing is deleted or renamed. Added steps carry `notes: from breakdown <id>`.
- **Applied status:** `qm expand` writes `qm_apply: {status: applied, at, result}` into the batch file
  (in-project batches); `tb` records `apply_status` on the proposal. A failed expand leaves the proposal
  approved but `apply_status: failed` and `tb approve` exits 1 — retry with `tb apply <id>`; never silently
  claimed. `truthbook-approved/breakdown` passes only for an applied batch (not `not-needed`).
The core verb is CLI-only; any UI can expose it.

## 4d. Prerender visualizations (stills today, other types later)

Asset `design` and shot `visual` steps are **pre-render visualizations**: today approved stills (or a
frameset), later possibly an animatic, previz clip, turntable, contact sheet or 3D blockout. QM does not
care about the media type: `ark-approved` passes on any approved ARK product for that step, and alternate
viz types are separate ARK products (e.g. `visual/storyboard` vs `visual/animatic`). A new type becomes a
new recipe/profile in TRUTHBOOK (keyed by output media) and, where the production wants it tracked, an
extra step added by a template version (extra viz rows via batch `extra_steps`/`qm add` are deferred) — no
QM schema change; ARK product allowlists still bound which product names can be published.

## 5. Production task template starter@0.3

Anchored on standard production scheduling (WBS, stage gates, per-shot/asset rows, milestone/turnover
deliverables) and ARK steps (`design|voice|visual|motion|sound|edit`) + scoping (asset/shot).
Boards record the template version; templates evolve as versions (`starter@0.3`), never silently.

| Stage | Step id | Gate | Needs |
|---|---|---|---|
| Development | `dev-kickoff` — kickoff/pitch → soul approved | truthbook-approved `soul` | — |
| | `dev-brief` — project brief & format | ark-validated L1 | dev-kickoff |
| | `dev-canon` — world canon approved | truthbook-approved `canon` (v≥1) | dev-kickoff |
| | `dev-script` — script revision locked | attest | dev-canon |
| | `dev-breakdown` — breakdown approved & applied to QM | truthbook-approved `breakdown` | dev-script |
| | `dev-roster` — asset + cue roster | attest | dev-breakdown |
| | `dev-plan` — production plan & budget | attest | dev-roster |
| Assets (per asset) | `asset:<id>:sheet` — description sheet | attest | phase |
| | `asset:<id>:design` — prerender visual / look reference | ark-approved (asset design, any product) | sheet |
| | `asset:<id>:voice` — voice takes (chr only) | ark-approved (asset voice) | sheet |
| Shots (per shot) | `shot:<sq>/<sh>:brief` | shot-brief (brief + beats) | phase |
| | `shot:…:visual` — prerender visual (stills today) | ark-approved (shot visual) | brief + scene asset sheet/design |
| | `shot:…:slate` — audio bed (dialogue/foley or silent room tone, padded) | ark-approved (sound `slate`) | brief |
| | `shot:…:motion-draft` — cheap candidate | attest | visual, slate |
| | `shot:…:motion-final` — final clip baked sound | ark-approved (motion `picture`) | visual, slate, motion-draft |
| | `shot:…:qa` — post-publish QA (picture/sync/beats) | attest | motion-final |
| | `shot:…:stems` — stems extraction | ark-approved (sound `stems`) | motion-final, qa |
| Finishing | `scene:<id>:score-sheet` — score cue sheet | attest | phase |
| | `scene:<id>:score` — score render sign-off (per scene; deferred from v1 package) | attest | score-sheet |
| | `finish:handoff` — handoff package (verified turnover: inventory + pins + coverage) | deliverable-verified `package: handoff` | — (phase) |
| Close | `close:archive` — archive + scratch prune reviewed | attest | finish:handoff |
| | `close:validate` — ARK L2 validation clean | ark-validated L2 | close:archive |

**First-publish path:** stage outside `publish/`/`deliverables/`; the publisher checks the entity
record (`asset.json`/`shot.json`) exists and creates `publish/<step>/` itself. Legacy-template board
recovery: back up `.qm/`, remove `.qm/qm.json`, re-run `qm init` (it refuses an existing board), re-apply
the approved batch with `tb apply <pid>`, and re-enter any director attestations.

Notes: every shot that renders motion needs an audio reference (ARK v1 generated motion requires
`provenance.draft_pair` bound to still+audio shas) — silent shots supply a padded silent/room-tone slate;
audio-less motion publish is an ARK spec change (deferred). A passing draft attestation must be recorded in
ARK `registries/drafts.json` keyed `<still_sha>:<audio_sha>`; a same-family promotion is allowed,
cross-family needs the director's explicit `approved_model_switch`. Shot brief gate `shot-brief` reads
`shot.json` (brief prose or `{md:file}`, non-empty beats) — not whole-project L1. Per-scene score publishes
need a sequence-scope ARK target (an ARK v2 scope change per ARK §13; parked); v1 defers score cues from
the handoff package. `close:archive` (attest) and `close:validate` (L2) separate cleanup sign-off from
closure. "Done" for the flow = handoff package passes the verified turnover gate and all required steps
are done → a human editor can cut.

## 6. Maintenance (ADR 0003)

Versioned state + migrations; atomic writes under flock; rebuild derived state from ARK/TRUTHBOOK; `doctor`
verb; append-only event log; tests on fixture boards. No project folders created without Jay's go.
