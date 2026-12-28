# Production Studio — full production spec (v0.8)

Working document for the cloneable per-project production spec and the studio method it runs on.
Normative detail lives in the component specs; this document ties them into one coherent whole for a new
production, and for an agent running it with Hermes.

- Component specs: `ark/STANDARD.md` (file rules, normative) · `quartermaster/SPEC.md` · `truthbook/SPEC.md`
- Companion guides: `README.md`, `docs/DEV-GUIDE.md`, `docs/adr/*`
- Review history: `docs/reviews/2026-12-27-production-spec-round1.md`,
  `docs/reviews/2026-12-27-production-spec-round2.md`, `docs/reviews/2026-12-27-round3-annotations.md`,
  `docs/reviews/2026-12-27-round3-fix-notes.md`, `docs/reviews/2026-12-27-production-spec-round4.md`,
  `docs/reviews/2026-12-27-round4-fix-notes.md`, `docs/reviews/2026-12-27-production-spec-round5.md`,
  `docs/reviews/2026-12-27-round5-fix-notes.md`, `docs/reviews/2026-12-27-production-spec-round6.md`,
  `docs/reviews/2026-12-27-round6-fix-notes.md`, `docs/reviews/2026-12-27-production-spec-round7.md`,
  `docs/reviews/2026-12-27-round7-fix-notes.md`, and the round-2 fix notes
  `docs/reviews/2026-12-27-round2-fix-notes.md` (what changed, decisions, probes to rerun).
- Conventions: RFC 2119 style — **MUST / MUST NOT / SHOULD / MAY**.

---

## 1. What this is

Production Studio is a three-layer method for making a film with generative tools:

| Layer | Owns | Never owns |
|---|---|---|
| **ARK** (the kernel) | Project file tree, naming grammar, script/breakdown files, publish/work contract, receipts, verdicts, deliveries, validation | Plans, prose, canon/rules |
| **QM** (Quartermaster) | The plan: phases, steps, unlocks, progress, handoff readiness, audit of who marked what | Files/bytes/verdicts |
| **TRUTHBOOK** | What is true (soul, canon, scale), how we do things (rules, model profiles, recipes), intake, breakdown batches, compile+lint | Files/bytes, plan steps, progress |
| **HOUSE** (`house/`) | Studio-wide baked-in best-practice assumptions (rules, profiles, recipes, flow) pinned into every project truthbook | Per-film canon |

One sentence per layer: *ARK stores what exists; QM tracks what to do; TRUTHBOOK says what is true and how
we do it.*

**Record authority (what wins where):**

- **Files, bytes, script text, `breakdown.json`, shots, manifests, receipts, verdicts** → ARK. The script
  and breakdown are ARK facts (ARK STANDARD); TRUTHBOOK references them by revision, never copies them.
- **Asset descriptions / sheets** → the ARK asset record (`assets/<id>/asset.json` `description` +
  `asset.md`). TRUTHBOOK canon may carry related project facts (scale, era, wardrobe rules) but is not a
  second copy of a sheet.
- **Soul, canon facts, project rules** → TRUTHBOOK (`truthbook/`), written only by `tb approve`.
- **Plan/steps/marks** → QM (`.qm/qm.json`), written by QM verbs.
- **Preview/evaluation outputs** (UI state, board files) are disposable; they never become a source of truth.

**Core vs enhancements:** the CLI tools, stores, specs and house pack are the product and are headless.
UIs (inline chat board, studio.lucasai.fyi tabs, forms, deploy plumbing) are optional reference
enhancements — §14. A new input/output layer MUST consume the CLI/JSON/YAML contract; it MUST NOT become a
second source of truth.

---

## 2. Roles, authority, and the approval rule

- **Director** (the human, Jay): shapes the film; **the only one who approves**.
  - Approves: soul, canon facts, breakdown batches, project rules via `tb approve`; verdicts via the ARK
    registry; QM attestations/overrides/step edits/cancels/optional flags via QM verbs; model switches
    for finals.
  - Speaks in intent and scene descriptions — NOT in generative prompts (TRUTHBOOK §6b).
  - Direct plan actions (attest/override/cancel/edit/optional) and ARK verdicts are **director actions**,
    recorded with `by: director`, `at`, optional note/evidence — they do not go through `tb propose`.
- **Crew** (agents / workers, with the Studio skill): propose, draft, compile, render, publish, verify.
  - Agents MAY write proposals, work runs, drafts, receipts, publish packages through ARK's publisher,
    and ARK asset/shot records for an approved breakdown batch.
  - Agents MUST NOT: write canon/rules/soul, record verdicts, mark attest steps, overwrite director marks,
    or write into ARK `publish/`, `deliverables/` or `registries/` outside the ARK publish protocol.
- **Proposal rule:** every change to *truth or plan structure* — soul, canon facts, project rules, breakdown
  batches — is proposed by the crew and approved by the director (`tb propose` → `tb approve`). Rejection
  is terminal for that proposal (stays rejected, never applied by another path). Initial QM projection
  from ARK entities at `qm init` and template steps are deterministic projections, not proposals; breakdown
  batches are the only path that adds asset/scene/shot steps after init.
- **Approver identity:** approval records store `approved_by: director` (and `by: director` for QM marks).
  This is a single-operator local convention, not authentication; there is no second user to spoof.
- **Verdicts before promotion:** a candidate is reviewed in ARK `work/`; the director approves it; the
  approved verdict is recorded in ARK `registries/verdicts.json` for the actual payload sha; only then
  does the ARK publisher promote the package (it requires an approved verdict on the package primary and
  consumed payloads). A rejected/revoked verdict blocks **new use** by hash; ARK keeps published history
  and historical pins intact (a rejected candidate in `work/` is blocked by the verdict registry, not
  deleted; "tombstone" here means `v000`-style rejection marking in the media layer, not rewriting ARK
  history).

---

## 3. A new production, end to end

### 3.1 Bootstrap (clone)

There is no separate starter bundle yet; the minimum initial tree a new ARK project needs is:

```
project.json            schema 1.0: project_id, title, format, products allowlist?, model_families?,
                        script_revision, entries{breakdown, (optional) editorial}, created, updated
project.md              non-empty description
writing/script/vNNN/script.md   the script revision named in project.json
breakdown.json          schema 1.0: project_id + script_revision required; scenes[] (may start empty)
assets/                 required (holds asset folders; may start empty)
sequences/              required by ARK L1 even before the first shot (may start empty)
registries/             verdicts.json, cast.json, drafts.json (seeds in ark/seeds/)
deliverables/  editorial/   create when the first delivery / timeline exists
```

(Verified against `ark/validate.py <project> --level L1`: missing `sequences/` fails L1; a tree with the above and no
editorial entry validates 0 errors / 0 warnings. `entries.editorial` is only declared once a timeline
exists.) `ark/examples/example-project` is the worked fixture, not a blank starter; a generator for this
minimum tree is an open item (§13). Then:

1. `python3 quartermaster/qm.py --root <project> init` — boards template `starter@0.3` from ARK entities
   currently on disk.
2. `python3 truthbook/tb.py --root <project> init` — creates `truthbook/` and pins the studio house pack
   into `truthbook/_house/` (immutable; records `house {id, version, sha256}` in `truthbook.json`).
3. Optional: `python3 truthbook/tb.py --root <project> intake --kickoff @notes.md` — writes kickoff notes/answers as markdown in
   the project.

A new production MUST NOT be created without the director's go; fixtures/demos run on scratch copies.

### 3.2 Development flow (in order, per template `starter@0.3`)

1. **Kickoff / pitch meeting** — concept, major beats/acts; who/what/when/where/why/how. The agent
   interviews; notes go to `truthbook/intake/kickoff.md`; the generated questionnaire is
   `truthbook/intake/questionnaire.md`, answers in `answers.md` (markdown in the project — no external
   form service as system of record; TRUTHBOOK §4). Output: soul prose proposal → approved
   (`dev-kickoff` gate = truthbook-approved `soul`).
2. **Brief + canon** — the crew drafts project brief (ARK L1) and canon facts (`tb propose fact`) /
   project rules (`tb propose rule`); the director approves. Canon facts carry ids, scope and type
   (`fact|scale|palette|style|ban|continuity`, extensible). `dev-canon` gate = truthbook-approved `canon`
   (v≥1).
3. **Script** — lock the revision in ARK (`writing/script/vNNN/script.md`, `project.json.script_revision`);
   `dev-script` (attest). The attestation records the `script_revision` it signed off; a later change to
   `project.json.script_revision` invalidates it (QM shows "script revision changed since sign-off —
   re-attest") and also fails the breakdown gate until a batch for the new revision is approved and
   applied. Script and `breakdown.json` are ARK facts.
4. **Breakdown pass** — draft `breakdown.json` (scenes `scNNN` with cues/beats/requirements/shots) and a
   **breakdown batch** from it: `{title?, assets:[{asset_id, type?, display_name?, description?}],
   scenes:[{scene_id, title?, assets?:[ids], shots?:[{sequence_id, shot_id}]}]}`. `tb propose breakdown`
   validates ids/scene refs/shot refs and binds `project_id` + current `script_revision`; proposing against
   a non-current revision or approving a batch after the revision moved is refused. The director
   approves → `truthbook/breakdowns/p-NNNN.yml` written → `qm expand` attempted (applied/failed recorded).
   `qm expand` accepts only the canonical approved file `truthbook/breakdowns/<id>.yml` whose linked
   proposal `truthbook/proposals/<id>.yml` is an approved breakdown, with matching project_id and current
   script_revision; boards built with an older template version are refused (re-init the board).
5. **ARK materialization** — for the approved batch the crew creates `assets/<id>/asset.json` + `asset.md`
   placeholders and `sequences/sqNNN/shots/shNNNN/shot.json` records, makes `breakdown.json` membership
   match both ways, and runs `python3 ark/validate.py <project> --level L1` clean before asset/shot work relies on the board.
   QM may already hold the steps (expansion is not gated on ARK files). `dev-breakdown` can show done/system
   before materialization because its gate reads the approved/applied batch; `dev-brief` (gate `ark-validated`
   L1) cannot complete yet, so it appears **actionable** with the L1 error hint and later phases stay locked
   until the materialized tree validates clean. Run `python3 ark/validate.py <project> --level L1`.
6. **Roster + plan** — `dev-roster`, `dev-plan` (attest). `dev-breakdown` gate (truthbook-approved
   `breakdown`) only passes for an **applied** batch.
7. **Batches as the project moves** — new scene/entity → new breakdown batch proposal → approval →
   expansion (add-only reconciliation, missing `needs` merged, nothing removed).

### 3.3 Assets

Per asset (character `chr-`, prop `prp-`, location `loc-`, effect `fx-`):

1. `asset:<id>:sheet` (attest) — description sheet; **the sheet lives in the ARK asset record**
   (`asset.json` description + `asset.md`), seeded from the approved batch/canon.
2. `asset:<id>:design` (gate `ark-approved`, asset design, any approved product) — pre-render
   visualization (stills today; §7) approved by a verdict in ARK.
3. `asset:<id>:voice` (gate `ark-approved`, asset voice; characters only) — voice takes (TTS/recording,
   not a compiled prompt).

Approved assets are kept by hash in ARK verdicts; rejected outputs are blocked by verdict and never fed
back into prompts or selection. Alternate looks are separate **products** (never versions of each other).

### 3.4 Shots

Per shot (`sequences/sqNNN/shots/shNNNN/shot.json`; identity `(sequence_id, shot_id)`):

1. `brief` — shot brief + beat sheet, gate **`shot-brief`** (reads `shot.json`: brief non-empty — prose or
   `{md: "<file.md>"}` reference read from the shot dir — and `beats` non-empty). Whole-project L1 does not
   prove a shot brief; this gate does.
2. `visual` — pre-render visualization (stills today), gate `ark-approved` (any approved shot visual
   product); needs the shot brief and the scene's asset `sheet` + `design` steps (union across scenes
   citing the shot).
3. `slate` — shot audio bed (`sound` product `slate`), needs brief: dialogue+foley or a padded silent
   room-tone bed. **In v1 every shot that renders motion needs an audio reference**: ARK's generated-motion
   publish requires `provenance.draft_pair` bound to a still sha + audio sha. An audio-less motion publish
   (e.g. the no-audio LTX animate route) is not ARK-publishable in v1 and is deferred (would be an ARK
   spec change, §13). Audio length MUST equal clip length (house rule).
4. `motion-draft` — cheap motion candidate (attest), needs `visual` + `slate`; the director's draft
   approval is recorded as an approved draft record in ARK `registries/drafts.json` keyed
   `<still_sha>:<audio_sha>` before final spend; same-family promotion allowed, a different model family
   needs the director's explicit `approved_model_switch` recorded there.
5. `motion-final` — final clip with baked sound, gate `ark-approved` **product `picture`**; needs
   `visual` + `slate` + `motion-draft`. Lip-sync on for dialogue shots; one speaker per clip; one physical
   prop beat per clip; no music/score/soundtrack/song anywhere in the prompt (house rule, media-scoped to
   clip outputs and lint `region: full`).
6. `qa` — **post-publish** QA of the approved motion clip (attest): picture, sync, beats; needs
   `motion-final`. Candidate review is the draft attestation; QA happens after the publish is approved.
   The QA attestation stores the reviewed picture version + sha; a superseding publish makes QA fail
   until re-attested.
7. `stems` — dialogue/foley/ambience stems extraction (`sound` publish `stems`), gate `ark-approved`,
   needs `motion-final` + `qa`.

Every generated still/motion prompt MUST go through `tb compile` (or an imported/legacy record explicitly
labelled with equivalent provenance; no silent hand-written prompts). Voice, slate, stems and score are
audio/verification paths, not `compile`-covered. The ARK run receipt is authoritative for the exact
prompt/model/params; compile yields the prompt + provenance (rules/profile/recipe/canon versions).

### 3.5 Finishing & close

- Per scene: `scene:<id>:score-sheet` (attest: cue intent, entries/exits) then `scene:<id>:score`
  (attest: director signs off the original score cue for that scene — generated separately, never baked
  into shots). Per-scene score **publishes** need a sequence-scoped ARK target, which is an ARK v2 scope
  change (ARK §13; parked). **v1 defers score cues from the handoff package** (cue attestation is not a
  source pin; the package inventory does not include score); score steps remain tracked/required in
  finishing, outside the package.
- `finish:handoff` — **editor-readiness gate**: `deliverable-verified` with `package: handoff` runs ARK
  `verify_delivery.py` **plus** the studio-side turnover check: `delivery.json` project_id match;
  commissioned inventory = ≥1 `master`, ≥1 `stem`, ≥1 `edit-list` (shot list), ≥1 `readme`; every pin in
  `source_refs` and each content's `source[]` must resolve to an ARK publish manifest whose payload role
  matches the pin sha and has an approved verdict; and every shot's `motion/picture` + `sound/stems` must
  be pinned in `source_refs`. No handoff needs edges: finishing phase waits on shots phase (all required
  shot steps incl. stems/QA), and score steps are same-phase/deferred from the package.
- `close:archive` — archive + scratch prune reviewed (attest), needs handoff (cleanup sign-off).
- `close:validate` — ARK validation level L2 clean (`ark-validated`), needs close:archive (L2 conformance
  is closure, distinct from editor readiness).

"Done" for the flow = handoff package passes the verified turnover gate and every required step is done;
a human editor can cut; then archive sign-off + L2 close.

---

## 4. QM — the plan layer

### 4.1 State and ownership

- State in `<project>/.qm/qm.json` (schema 1.0) + append-only `.qm/qm.events.jsonl`; lock file for writes.
  `qm apply` accepts one board draft op as JSON (used by clients).
- QM owns only plan choices: template projection, edits, cancels, attests, overrides, optional flags, added
  steps, expansion. *Done* is derived fresh on every status/render from ARK files and TRUTHBOOK state —
  no twins, no agent tick.

### 4.2 Tools (CLI verbs)

`init` · `status` · `next` · `doctor` · `attest` · `done` (override) · `edit` · `cancel` · `reopen` ·
`history` · `optional on|off` · `apply <json>` · `expand --batch` · `board` (optional HTML).
Exit codes `0 ok · 1 failure · 2 usage/setup · 3 lock busy`. JSON output via `--json` before the verb.

### 4.3 Template `starter@0.3` and expansion

Template projects steps from ARK entities on disk; full table in QM SPEC §5. `qm init` and `qm expand`
share the same step builders (`_asset_steps`, `_shot_steps`, `_score_steps`, `_close_steps`), so projection
and expansion cannot drift; both add scene-asset needs to shot `visual` steps (union across scenes citing
the shot). Summary: development
(`dev-kickoff` truthbook soul → `dev-brief` L1 + `dev-canon` truthbook canon → `dev-script` attest →
`dev-breakdown` truthbook breakdown applied → `dev-roster` → `dev-plan`), per asset (`sheet/design/voice`),
per shot (`brief/visual/slate/motion-draft/motion-final/qa/stems`), finishing (`score-sheet/score` per
scene, `finish:handoff`), close (`close:archive` attest, `close:validate` L2).

Dependency rules: earlier phases' required steps block later phases; explicit `needs` also block; optional
steps never block and are excluded from denominators; cancelling counts as resolved. `qm expand` is
add-only reconciliation from an approved, project+script-bound batch; it adds missing steps and merges
missing `needs`, validates ids/refs before any mutation, is idempotent, and never removes. Each template
version is recorded on the board.

### 4.4 Gates, completion, and evidence

Gates: `attest`, `file-exists`, `ark-validated` (L1/L2), `ark-published`, `ark-approved` (latest version
per product for the gate's step/product; package + approved verdict on the primary payload sha; QM reads
the manifest's recorded sha, ARK owns hash verification), `shot-brief` (`shot.json` brief non-empty —
prose or md ref — plus non-empty beats), `deliverable-verified` (optional `package` selector; for
`handoff` it runs ARK `verify_delivery` **plus** the studio-side inventory/source-pin/coverage check of
§3.5; delivery pin selector `payload_role` is matched against the ARK manifest payload field `role`),
`truthbook-approved` (`soul`; `canon` ≥ `min_version`; `breakdown` = an approved breakdown proposal
and batch whose canonical file is `truthbook/breakdowns/<id>.yml`, with matching project_id and **current**
script_revision, `qm_apply.status == applied` (not `not-needed`), and whose **full** projected asset/scene/
shot rows and dependency edges are present on the board — rechecked at gate time).

- **Completion condition** = gate true on disk or director attest/override mark. Evidence (payload path,
  sha256, verdict by/at/note when available) is attached for system gates. Director marks are persisted
  events (`by: director`, `at`, optional note); notes/reasons are optional.
- **Done** = completion condition met **and prerequisites resolved** (earlier-phase required steps +
  every `needs`). A condition met early leaves the step locked ("completion condition met — waiting on
  prerequisites") and it counts done only when prerequisites resolve (fixed point over the DAG). Gates
  can never count out of order.
- **Starting**: actionable = prerequisites resolved, completion not met (gate hint says what's missing);
  `qm next` lists actionable only.
- **Successors** unblock when a step is resolved (done/cancelled/optional). An optional step is
  **not** auto-done: it needs its own completion condition + resolved prerequisites to show `done`;
  optional only means it does not block others and is excluded from denominators.
- **Script invalidation**: both the `dev-script` attestation and its `done` (override) path record the
  live `script_revision`; if `project.json.script_revision` changes the condition stops passing until
  re-attested (same for breakdown gate revision match, above). **Post-publish QA binding**: a
  `shot:…:qa` attestation snapshots the approved `motion/picture` version + sha it reviewed; if a later
  version is published, QA stops passing ("motion picture changed since QA") and stems lock again until
  re-attested.
- **Undo**: `reopen` clears director marks only; system-done evidence is changed at its source and
  re-derived: ARK verdict/package for ARK gates; for `truthbook-approved` — `tb retract <pid>` retracts an
  approved breakdown batch (proposal+batch marked retracted; the gate then fails), or a new approved
  soul/canon proposal supersedes the old value. QM itself never edits TRUTHBOOK.
- QM steps are **not** Kanban tickets and MUST NOT be mirrored or echoed into Hermes Kanban (ADR 0004).

### 4.5 Optional UI (not core)

Inline HTML board (`qm board`), draft→Save bridge, "open in chat", studio.lucasai.fyi full board are
reference enhancements (QM SPEC §2, §0). Core users can ignore them.

---

## 5. TRUTHBOOK — the truth layer

### 5.1 Store (in the project)

`<project>/truthbook/`:

| Path | Content |
|---|---|
| `truthbook.json` | Meta: schema, project id, house pin `{id, version, sha256}`, soul status/version/sha/approved_by, canon version, rules_version |
| `soul.md` | Director prose; only approved text lands here (doctor checks sha vs approval) |
| `canon.yml` | Approved canon facts: `id`, `statement`, `scope`, `type`, optional `value/unit/compare/cue/forbid_terms/terms`, `approved_at`, `approved_by`, `proposal` |
| `rules.yml` | Project/override rules (same record shape as house rules) |
| `refs.yml` | References with metadata |
| `intake/` | `kickoff.md`, `questionnaire.md`, `answers.md` — markdown, project-owned |
| `proposals/p-NNNN.yml` | `{id, kind: soul\|fact\|rule\|breakdown, title, status: proposed\|approved\|rejected, payload, approved_at?, approved_by?, note?, apply_status?}` |
| `breakdowns/p-NNNN.yml` | Approved batches: `{id, approved_at, approved_by, proposal, project_id, script_revision, payload…, qm_apply: {status, at, result/error}}` |
| `_house/` | Immutable pinned copy of the house pack (`init` never replaces it; `tb pin --upgrade` re-pins and archives the old pack under `_house_archive/`) |
| `_house_archive/` | Previous pinned packs retained by upgrades (`<id>-<version>-<sha8>/`) |
| `truthbook.events.jsonl` | Append-only events (init, pin, intake, propose, approve, reject, apply, retract, compile) |

Every command that reads rules/recipes verifies the pin **at use**: meta pin `sha256` must equal the
computed hash of `_house`, and id/version must match `house.json`; a missing or tampered pin is an error
(no fallback to the studio pack, no silent recreate on `init`). Atomic writes; `tb doctor` checks
meta/schema, YAML parse, duplicate fact ids, soul sha vs approval, pin presence/version/sha256, proposal
readability.

### 5.2 Tools (CLI verbs)

`init` · `pin [--upgrade]` · `intake --kickoff|--questionnaire|--answers` · `propose <soul|fact|rule|breakdown>`
· `approve <id>` · `reject <id>` · `apply <pid>` (retry batch apply) · `retract <pid>` (retract an approved
breakdown batch) · `status` · `show <section>` · `compile` · `lint` · `log` · `doctor` (exit 0/1/2;
`--json` on status/log/doctor/compile/lint).

Approve is the only writer of soul/canon/rules/breakdowns; approval records `approved_by: director`.
Rejected proposals cannot be approved afterwards. `approve` on a breakdown writes the batch and attempts
`qm expand`; failure exits 1 with `apply_status: failed` (retry `tb apply <pid>`).

### 5.3 Canon facts, including scale

Fields as above. Types: `fact` (default), `scale`, `palette`, `style`, `ban`, `continuity` (extensible).
Scope: `production` (default) or `asset:<id>` / `shot:<sq>/<sh>`; `compile`/`lint` only include facts
whose scope matches the context. `type: scale` → compile `scale` slot (cue included once); `palette` →
`palette`; `style` → `style`; `fact`/`continuity` → `continuity`; `forbid_terms`/`ban.terms` → lint bans
and negatives.

Scale anchors exist because image/video models drift on relative size: people heights + relative heights,
props/vehicles/rooms real sizes or comparisons, scene-level frame relations. How verbose anchors are is
TBD — start minimal (characters, recurring props, vehicles/locations), grow from observed failures.

### 5.4 Agent & worker rules, model profiles, recipes, compile + lint

Rule record: `id`, `statement`, `rationale`, `scope` (`studio` or `step{steps}` or `model{models}`),
`enforcement` (`forbid_terms{terms, region}`, `require_negative{phrases}`, `cap{…}`, `must`, `guidance`),
`status`, `source`, `approved_at`, `approved_by`, `proposal`.

- **Precedence & applicability:** house rules then project rules; a project rule with the **same id
  replaces** the house rule. `scope`: `studio` (everywhere) · `step{steps}` · `model{models}` (only when
  that model profile is the selected one) · `media{outputs}` (only when the recipe's output media matches,
  e.g. any `clip` prompt). `compile` and `lint` filter rules by the selected profile + output; `lint`
  accepts `--output` and otherwise infers `clip` for `motion`/`still` otherwise.
- **Enforcement:** `forbid_terms` with `region: body` (default; before any `Avoid:`/`Negative:` clause) or
  `region: full` (whole prompt; house video audio ban is media-scoped `clip` + full; profile
  `forbid_terms` check full). `require_negative` phrases must exist anywhere. Caps/pose/staging/must
  guidance are crew/render checks, not lint. **Lint is lexical only** — clean lint ≠ semantic
  correctness/pose safety/lip-sync/audio padding; those are crew checks + render params + gate/verdict.
  Imported/legacy prompts: must be lint-clean under the selected profile/media (or carry a
  director-approved exception note on the step) and be labelled with equivalent provenance (model, params,
  rule/profile/recipe versions or `"legacy"`), never silent hand-written prompts.
- **Model specificity:** each model has a profile (`kind: image|video`, `models`, `version`,
  `prompt_style`, `caps`, `forbid_terms`, `pose_guidance`, `scale_guidance`, `pitfalls`, `recipes`);
  prompt optimization is keyed by model + step + output.
- **Recipes:** `{id, version, model, steps, output, description, template, slots, status}`; templates use
  `{slot}` placeholders; `output: still|clip`. Every recipe is validated at selection and MUST carry the
  canon slots `palette`, `style`, `scale`, `continuity`, `negatives`; recipes serving shot steps (`visual`,
  `motion`) MUST also consume `{setting}` (the resolved brief). Selection: step (accepts recipe keys or QM
  step ids — part
  after last `:`, `motion-draft`/`motion-final` → `motion`), then `--model`, `--output`, or `--recipe`;
  a conflicting `--recipe`/`--output` pair is refused; ambiguity errors with candidates. Default profile
  per step when none given: `sketch→flux-2-klein`, `design/visual→flux-3-klein`, `motion→minimax-h3`.
  Steps without recipes (sheet, voice, brief, slate, stems, score, qa, handoff, archive) fail with a clear
  message (voice is TTS; slate/stems/score audio).
- **Compile:** slots from brief (`key: value` lines or JSON), `--slot k=v`, ARK asset record
  (`display_name`→subject, `description`→preserve, sheet→continuity) or shot record (`title`→subject,
  `brief`→setting — prose string or `{md: file}` read from the shot dir), and canon. **Protected slots:**
  canon wins for palette/style/scale; negatives and continuity merge canon-first; brief/`--slot` cannot
  override them. Recipes include `continuity`; empty labelled clauses dropped; "no readable text" always
  added. Compile is dry-run (no render, no spend).
- **Provenance:** compile prints + logs `{step, context, house id@version, profile id@version, recipe
  id@version, canon version, project_rules version, applied rule ids, output, lint_ok, lint_errors}` (event
  log stores these, not prompt text); `tb --json compile` returns the same fields in `provenance` (plus the
  nested `lint {errors, warnings}` object). The ARK **run receipt** is authoritative for exact prompt text, model
  route, params, inputs/outputs; linking truthbook provenance onto the receipt is pending (§13). No prompt
  is sent after a lint failure.
- **Emergent rules:** failure → proposed rule with rationale/evidence → director approves → new version;
  rejected stays rejected. **Exceptions:** conflicting director request → proposal (canon/rule amendment)
  or a labelled exception recorded in the shot brief/step note, reviewed with the asset verdict.
- **Director interface:** director speaks intent/dailies notes; crew compiles model prompts from the book.
  Aesthetic rules (palette, lighting, lens/framing language, camera grammar, aspect, texture/grain,
  motifs, banned looks) are book rules so every scene inherits the same look.

### 5.5 Intake and breakdown batches

Intake is markdown in the project (self-hosted; form front-ends MAY write these files). Questionnaire
covers story/tone, world canon, characters, locations, props/vehicles/wardrobe, aesthetic rules, scale
anchors, production notes; unanswered items stay open. Breakdown batches: see §3.2; validation and
project/script binding happen at `tb propose`/`tb approve`; `qm expand` re-validates before mutating.

---

## 6. House pack (baked-in assumptions)

`house/` in the studio repo: `house.json` (id `house`, version `0.1.3`), `rules.yml` (10 studio rules;
video rules are media-scoped `{kind: media, outputs: [clip]}` so they cover any clip recipe on any step),
`profiles/` (5 model profiles: flux-3-klein, flux-2-klein, gpt-image-2, minimax-h3, ltx25; versioned),
`recipes/` (5: still-sketch, still-edit, still-final, motion-lipsync, motion-animate; each has `version`,
`output`, the required canon slots palette/style/scale/continuity/negatives), `flow.yml` (baseline
production flow: **descriptive only** — the operative flow is QM's versioned template in `qm.py`/QM SPEC §5).

Baked assumptions (normative in house rules): no music/score/soundtrack/song in video/motion prompts
(full-prompt lint), lip-sync for dialogue, one speaker per clip with single-face still, audio length =
clip length (padded bed), one physical prop beat per clip, no readable text, anatomy/pose guidance, repeat
scale anchors, output aspect = still aspect, clip verification before delivery. Profiles carry verified
quirks/pose/scale pitfalls; flow.yml records the intent-first/crew-compiles/model-specific/emergent-rules
assumptions.

**Pinning & evolution:** each project pins an immutable copy in `truthbook/_house/`; `tb init` never
replaces it and refuses to recreate a missing pin (no silent re-pin); `tb pin --upgrade` is a deliberate
re-pin that archives the prior pack under `truthbook/_house_archive/<id>-<version>-<sha8>/`; `tb doctor`
verifies hash/version and every command that reads rules/recipes verifies the pin at use — a missing or
tampered pin is an error (no fallback to the studio pack). Changing a rule/profile/recipe bumps the pack
version; projects re-pin deliberately so old prompts stay reproducible.
Add a model: new profile + recipe (data only, no code). Add a lesson: house rule (studio-wide) or
project rule (film-specific) via proposal. `flow.yml` changes are documentation; template changes are
code+spec+version.

---

## 7. Prerender visualizations (stills now, other types later)

`design` and `visual` are pre-render visualizations: stills (or frameset) today; later animatic, previz
clip, turntable, contact sheet, 3D blockout, camera-path diagram. What works now vs later:

- **Now:** recipes carry `output` and are selectable by `--recipe`/`--output`/`--model`; rules can be
  scoped by `media{outputs}` and `model{models}` and are filtered by the selected profile/media; compile/
  lint/provenance work for any new recipe (`motion-animatic` on a `visual` step) with no code change; every
  recipe must carry the canon slots palette/style/scale/continuity/negatives; ARK carries image/video/
  frameset payloads with hash verdicts; alternate types are separate products (`visual/storyboard` vs
  `visual/animatic`); QM `ark-approved` gates are media-agnostic and accept an optional named `product`
  (ARK product allowlists still gate which product names the publisher accepts).
- **Not yet configurable by batch:** `qm expand` creates the fixed asset/shot template steps; adding an
  extra visualization row (`shot:…:animatic`) needs a template version, or a future batch `extra_steps`
  field / `qm add` verb (§13). ARK media kinds cover existing types; a new media/scope contract (e.g.
  sequence-scoped score) is ARK v2 work.

---

## 8. Compile → render → publish loop (what the crew does for a step)

1. Read the QM ready step + desc/needs; read TRUTHBOOK canon/rules/profile and the ARK asset/shot record.
2. Translate director intent into a brief; `tb compile --step … [--model|--recipe|--output] [--asset|--shot]
   --brief …` → prompt + provenance. Fix lint errors; a lint exit 1 blocks sending (no bypass; imported or
   legacy prompts must be lint-clean under the selected profile/media or carry a director-approved
   exception note, and be labelled with equivalent provenance). Step-to-recipe mapping: asset design/shot
   visual → `visual`/`design` recipes; motion-draft/motion-final → `motion`; sketch → `sketch`; voice/
   slate/stems/score/brief/sheet have no recipe.
3. Render via the media tools/plugins (paid jobs need the director's arm/explicit approval; cost/model
   switch rules apply). Run receipts record exact prompt/model/params/inputs/outputs.
4. **Review → verdict → publish:** director reviews the candidate; the approved/rejected verdict is
   recorded in ARK `registries/verdicts.json` for the candidate payload sha; then the ARK publisher
   promotes the package (it requires the approved verdict on primary/consumed payloads). Rejection records
   a verdict that blocks new use; history is retained.
5. QM re-derives the gate → step done when prerequisites hold, with evidence. A rejected output is blocked
   by verdict and never reintroduced; the lesson may become a rule proposal.
6. `qm history <step>` shows resolution + evidence. Approval is always the director's: agents request,
   never record.

---

## 9. Consistency invariants (must always hold)

1. **One authority per record:** see §1 (ARK files/script/breakdown/verdicts; ARK asset sheets; TRUTHBOOK
   soul/canon/rules; QM plan/steps). Tools never write another's protected files (QM/TRUTHBOOK never
   write ARK publish/deliverables/registries; crew creates ARK asset/shot placeholders only per §3.2).
2. **Derivation, not duplication:** QM done-status derived from gates at read time; never hand-edited done.
   System-done steps carry evidence; director marks carry by/at/optional note.
3. **Approval gate:** only the director's approve/attest/override/verdict creates canon, plan marks,
   approved verdicts, breakdown batches; rejected proposals/verdicts stay rejected. Direct director plan
   actions are recorded as director events; agents only propose.
4. **Proposal → approval for truth & plan structure:** soul, canon, rules, breakdown batches; no silent
   plan growth (template projection + approved batches only).
5. **Prerequisites before done:** a step counts done only when completion condition + prerequisites hold;
   optional never blocks; cancelled resolves; expansion never removes.
6. **Stable ids/scopes:** assets `chr|prp|loc|fx-slug`; scenes `scNNN`; shots `(seq sqNNN, shot shNNNN)`;
   canon ids unique; replacing a fact with the same id bumps canon version; asset/shot scopes filter.
7. **Versioning everywhere:** `schema_version` on persisted JSON; house id@version+sha pin; template
   version on boards; recipe/profile versions in compile provenance; canon/rules versions; hashed ARK
   lineage.
8. **Compile discipline:** every still/motion prompt compiled (or labelled equivalent) with provenance;
   no prompt after lint failure; house rules enforced (no music in any part of motion prompts incl.
   negatives; no readable text; one speaker; padded audio = clip length; one prop beat; scale anchors;
   draft record before final; product-specific final gate).
9. **Director intent / crew prompts:** look and continuity from the book; conflicts → proposal or labelled
   exception; no per-shot re-specification.
10. **Product identity:** alternate looks/viz types are separate products; rejected outputs blocked by
    verdict, history retained.
11. **Core is UI-agnostic:** production-state changes map to CLI verbs; removing all UIs leaves a working
    pipeline. (Chat navigation like "open in chat"/compression is a UI helper, not a production-state
    change.)
12. **No accidental state:** tests/demos on scratch copies; no project folder without Jay's go; no secrets
    in repo/logs; CLI tools make no network calls.

---

## 10. Worked example (scratch demo — integration smoke test)

Earlier scratch run (2026-12-27, template `starter@0.1`): `ark/examples/example-project` copy; QM init
(19 steps) + TB init; kickoff/answers; proposals: soul, facts `era`/`palette`/`style-look`/`scale-ava`/
`scale-megan` (canon v5), breakdown batch `p-0007` (assets `chr-jill`, `chr-megan`, `loc-megans-house`;
scene `sc001`/`sq001/sh0001`) approved → QM 19 → 36 steps; motion + visual prompts compiled with
provenance; doctors healthy; ARK L1 clean. This was an **integration smoke test**, not a fresh production
taken through handoff: template `starter@0.3` now gates development on TRUTHBOOK soul/canon/breakdown and
the fixture's ARK-done steps are locked until prerequisites resolve. Artifacts under
`/opt/data/cache/scratch/tb-demo-project`.

---

## 11. Failure handling, stalls, human decisions

- Gate not satisfied → step actionable with a gate hint (e.g. "not published yet", "no approved verdict");
  prerequisites missing → locked with reason. A done condition met early stays locked until prerequisites
  resolve.
- "Needs you" (reference UI) lists actionable attest steps (director decisions). Stalls are informational:
  blocked/locked rows with reason + what unblocks them; QM does not track stale-in-progress timers.
- A failed render/verification never marks a step done; it produces a receipt/verdict record; repeated
  failure becomes a rule proposal or blocker note. A failed breakdown apply stays `apply_status: failed`
  until retried. Errors are explicit (exit code + message).

---

## 12. Evolution rules

- Template changes: versioned (`starter@0.3`); required/optional decided from TRUTHBOOK + first project
  (issue #6); boards record template version.
- Schema changes: additive = minor; breaking = new `schema_version` + migration + test.
- House pack: version bump on rule/profile/recipe change; projects re-pin deliberately; old outputs stay
  reproducible. flow.yml is descriptive; template behavior lives in QM code + SPEC.
- Specs are normative per tool; cross-cutting changes go through ADRs; this document is the map, component
  SPECs are the law; where they differ, fix the laggard. Review: greybeard passes on spec changes for
  **internal logical consistency** (not security), with a pause between rounds.

---

## 13. Open items / not built yet

- Studio web app (optional enhancement, issue #7): QM full board, TRUTHBOOK view/edit + proposal queue,
  ARK stats; "open in chat" creating a primed new chat; subdomain per ADR 0005.
- Blank starter generator for the minimum tree (§3.1) — today copy the fixture or hand-build.
- Audio-less motion publish (e.g. LTX animate route) — ARK v1 generated motion requires a draft_pair bound
  to an audio sha; silent shots use a silent/padded audio bed. Allowing audio-less motion is an ARK spec
  change, not a QM/TRUTHBOOK change.
- ARK placeholder/shot-record creation from an approved breakdown batch (crew does it per §3.2 today).
- Breakdown-batch `extra_steps` / `qm add` for additional visualization rows (named-product gates exist;
  adding rows currently needs a template version).
- Linking TRUTHBOOK provenance (rule/profile/recipe/canon versions) onto ARK run receipts (today compile
  log + receipt pair).
- Per-asset sheet canon facts (sheets live in ARK asset records; no duplicate truthbook copy).
- Per-scene score publish scope — **ARK v2** scope change (ARK §13; previously listed as v1.1); parked.
  v1 defers score cues from the handoff package. Other ARK v1.1 candidates remain in issue #3.
- Template v0.3 required/optional refinement (issue #6); recipe-store home; module wiring (issue #4).

---

## 14. Optional enhancements (reference only)

- Inline chat board from `qm board` (`::preview` inside session cwd; draft→Save via hidden prompts
  `QM: apply <root> <json>`; `open in chat` sends `/compress …` then `QM: work <id>`). Its "Needs you"
  list = actionable rows whose gate kind is `attest` (director decisions only); "Stalls" = locked rows with
  their reasons (not stale-work timers); there is no one-click approval in this reference UI — actions live
  on the phase rows. Chat navigation helpers are outside the production-state contract.
- studio.lucasai.fyi subdomain (ADR 0005): full QM board, TRUTHBOOK view/edit, ARK stats; POST API running
  qm/tb verbs; operator auth; deploy via `hermes-host-ops request-deploy` with Jay's approval.
- Forms (Google or other) as optional front-ends writing the same markdown in `truthbook/intake/`.
- Any other input/output layer following §1's contract.

---

## 15. Glossary

- **ARK** — the file/folder kernel and its rules; artifacts + verdicts.
- **QM** — Quartermaster; the plan/progress board and its CLI.
- **TRUTHBOOK / book** — the production book (soul, canon, rules, references, intake, batches).
- **house pack** — studio-wide defaults (rules, model profiles, recipes, flow) pinned into projects.
- **gate** — the check that makes a QM step done (attest/validated/approved/delivered/truthbook).
- **completion condition / prerequisites** — gate or director mark (eligibility) vs earlier-phase+needs
  (counts done only when both hold).
- **attest** — director's sign-off on a human-decision step.
- **verdict** — director's approved/rejected/revoked record for a payload sha in ARK (recorded before
  publish promotion).
- **breakdown batch** — proposed set of assets/scenes/shots derived from the script; approved (bound to
  project + script revision) then applied to QM; `applied / failed / not-needed`.
- **pre-render visualization** — design/visual output before motion (stills today; other types later).
- **compile** — assembling a generation prompt from recipe + canon + ARK record + model profile, with lint.
- **provenance** — recorded model/recipe/profile/rule/canon versions for a prompt (compile log) and the
  run receipt for exact prompt/params.
- **optional step** — a QM step not required for phase completion/blocking.
- **resolution record** — who/how/when/evidence a step got done.
