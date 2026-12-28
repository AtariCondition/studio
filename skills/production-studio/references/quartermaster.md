# QUARTERMASTER (QM) v0.1.14 — implementation reference

Code: `/opt/data/projects/studio/quartermaster/qm.py` (stdlib; PyYAML needed for `expand`).
Schema: `quartermaster/schemas/qm-state.schema.json`. Tests: `quartermaster/tests/test_qm.py` (26, ~2.5 min
— each ARK call is slow). Spec: `quartermaster/SPEC.md` (v0.1.14, template `starter@0.3`).

## CLI

`qm [--root ARK_ROOT] [--json] <verb>` — root defaults to nearest `project.json` upward from cwd; outside any
root → exit 2. Verbs: `init [--name]`, `status`, `next`, `doctor`, `attest`, `done`, `edit`, `cancel`,
`reopen`, `history`, `board [--out]`, `apply '<json>'`, `optional <step> on|off`, `expand --batch <file>`.
Exit 0 ok / 1 validation or business / 2 usage / 3 lock busy. **`--json` is global: put it BEFORE the verb**
(qm --json next) — unlike tb where it follows the subcommand. Notes/reasons optional everywhere.

`reopen` clears director marks only; a system-done step refuses with its evidence and names the source to
change — ARK (revoke verdict / publish replacement) or TRUTHBOOK (`tb retract <pid>` for a breakdown batch,
or a superseding approved soul/canon proposal). `history <id>` prints resolution + live gate check + events.
State: `.qm/qm.json` (schema 1.0), `.qm/qm.events.jsonl`, `.qm/.lock` flock, `.qm/board.html`. Atomic
temp+rename writes; unknown schema refused.

## Completion vs starting (fixed point over phase/needs DAG)

- **Completion condition** = gate true on disk or director attest/override mark.
- **Done** only when completion condition AND prerequisites are resolved (all earlier-phase required steps +
every `needs` id resolved). A satisfied condition whose prerequisites are open stays `locked` with gate_hint
"completion condition met — waiting on prerequisites", and flips to done when prerequisites resolve.
- **Actionable** = prerequisites resolved and completion condition not met (gate hint says what is missing);
`qm next` lists actionable only.
- **Resolved** (unblocks successors) = done, cancelled, or optional (optional excluded from denominators).
  **Optional is NOT auto-done**: an optional step needs its own completion condition + prerequisites to show
  `done`; optional only means "never blocks".
- **Script invalidation**: both `dev-script` attest and `done` store `script_revision` from project.json
  (schema allows it; `doctor` clean); if the project's `script_revision` later changes, its completion
  condition fails with "script revision changed since sign-off — re-attest". The breakdown gate likewise
  requires the batch's script_revision to be current.
- **Post-publish QA binding**: `shot:…:qa` attest snapshots the reviewed motion/picture version+sha
  (`reviewed_motion`); if a newer motion/picture version publishes, QA fails ("motion picture changed since
  QA") and stems lock again until re-attested.
- System-done records evidence; director marks persist `by: director`, `at`, optional note. Resolution
`how`: attest | override | system | cancelled. `qm history` shows it; board Done rows show resolution lines,
Undo only for director marks.

## Template `starter@0.3`

- Development: `dev-kickoff` (truthbook-approved soul) → `dev-brief` (ark-validated L1, needs dev-kickoff) +
  `dev-canon` (truthbook-approved canon min_version 1, needs dev-kickoff) → `dev-script` (attest, needs
  dev-canon, records script_revision) → `dev-breakdown` (truthbook-approved breakdown = applied current batch,
  needs dev-script) → `dev-roster` → `dev-plan`.
- Assets: `asset:<id>:sheet` (attest) → `asset:<id>:design` (ark-approved asset design, any product) +
  `:voice` for `chr` (ark-approved asset voice).
- Shots: `brief` (gate **`shot-brief`**: shot.json brief non-empty — prose or `{md:file}` readable from shot
  dir — AND non-empty `beats`) → `visual` (ark-approved shot visual, any product, needs brief + scene assets'
  sheet/design, union across scenes citing the shot) + `slate` (ark-approved sound product `slate`, needs
  brief; **every motion shot needs an audio bed** — silent shots supply padded silence/room tone because ARK
  v1 generated motion requires `draft_pair` bound to still+audio shas; audio-less motion is deferred) →
  `motion-draft` (attest, needs visual + slate) → `motion-final` (gate ark-approved motion product
  **`picture`**, needs visual + slate + motion-draft) → `qa` (**post-publish** QA attest, needs motion-final)
  → `stems` (ark-approved sound product `stems`, needs motion-final + qa).
- Finishing: per scene `score-sheet` (attest) → `score` (attest, needs score-sheet; per-scene publish scope is
  ARK v2; **v1 defers score cues from the handoff package**); `finish:handoff` (gate `deliverable-verified`
  `package: handoff`, **needs []** — finishing phase waits on shots phase; handoff is the editor-readiness
  gate, not L2 closure).
- Close: `close:archive` (attest, needs handoff; archive + prune sign-off) → `close:validate` (ark-validated L2,
  needs close:archive; closure).
- Every step carries `desc` (row subtitle). ARK requires a draft record in `registries/drafts.json` bound to
  the exact still/audio pair before a generated motion final (same-family promotion OK; cross-family needs
  `approved_model_switch`).

## Gates (read-only against ARK/TRUTHBOOK)

| kind | evaluates |
|---|---|
| `attest` | step has director `attest`/`done` marker (dev-script checks revision; shot qa checks reviewed motion/picture version+sha) |
| `ark-validated` | `ark/validate.py --level L1|L2 --json` errors == 0 |
| `ark-published` | latest vNNN per product under scope/step(/product) has manifest + primary payload |
| `ark-approved` | same + primary payload sha has verdict approved; gate `product` narrows to that product |
| `file-exists` | path inside root exists |
| `shot-brief` | shot.json exists, brief non-empty (prose or `{md:file}` readable), beats non-empty |
| `deliverable-verified` | runs `ark/verify_delivery.py`; optional `package`. For **`handoff`**: ARK verifier PLUS studio-side turnover check — delivery project_id match, commissioned inventory ≥1 each of `master`, `stem`, `edit-list`, `readme`, every `source_refs`/content `source[]` pin resolves to an ARK manifest payload with matching role sha (pin selector `payload_role` maps to manifest payload field `role`) + approved verdict, and every shot's `motion/picture` + `sound/stems` pinned in `source_refs` |
| `truthbook-approved` | soul → soul.status approved; canon → canon.version ≥ min_version; **breakdown → canonical `truthbook/breakdowns/<id>.yml` + linked proposal approved/kind breakdown + project_id and CURRENT script_revision match + `qm_apply.status == applied` + FULL projected rows and dependency edges (incl. close edges derived from `_close_steps()`) present on the board**; rechecked at gate time; `not-needed` does not pass; `tb propose`/`tb approve` refuse a stale script_revision |

## Breakdown expansion (`qm expand --batch`)

Requires the **canonical approved batch** `truthbook/breakdowns/<id>.yml` (`id` + `approved_at`), linked
proposal `truthbook/proposals/<id>.yml` with status approved / kind breakdown, non-empty matching
`project_id` and current `script_revision`, and board template == current `TEMPLATE` version (older-template
boards are refused; `qm doctor` flags the mismatch). `tb propose` and `tb approve` also refuse a batch whose
script_revision is not the project's current revision at that moment. Validation before mutation: asset ids
(`chr|prp|loc|fx-slug`), scene ids `scNNN`, shot refs `sqNNN/shNNNN`, scene-asset refs must be in batch assets
or existing ARK assets **with board rows** (no silent drop). Init and expand share the same step builders
(`_asset_steps/_shot_steps/_score_steps/_close_steps`). Expansion is **add-only reconciliation**: adds missing
steps, merges missing `needs` on existing steps (shot visual needs brief + union of scene assets across all
scenes citing it), never removes. Writes `qm_apply: {status: applied, at, result}` into in-project batch
files. Idempotent. `tb approve` calls it automatically (approval recorded first so the proposal is
approved when expand reads it); failure exits 1, sets `apply_status: failed` — retry via `tb apply <pid>`.
ARK asset/shot placeholder records are created by the crew from the batch, not by QM.

## Board / UX (optional enhancement, SPEC §2)

Self-contained HTML with inline vanilla JS; lucasai palette (`QM_CSS`; light `#f6f6f4`, dark `#14161a`, gold
`#b87300`/`#ffac02`). Condensed default: only phases with actionable steps expand; Done/removed, Stalls,
fully locked phases start collapsed. Row: id badge left, title + desc, hint, explicit **open in chat** button
(class `chatbtn`, titles plain text), optional `note (optional)` input, `done`/`remove` buttons; staged rows
freeze with undo and hide the note input (typed note shown in the frozen label). Sticky opaque draft bar
(Save changes / Discard) sends one hidden prompt per change via `window.hermes.send`: `QM: apply <root>
<json>` ≥1.15 s apart, ≤490 chars. `::preview` only interactive inside the session cwd; copy board there,
chmod 644. Resolved rows read-only; director note embedded as `note: …` line. No encouragement banner;
locked phases lose accent and grey out — focus on what is next. Reference-UI wording: `Needs you` = actionable
`attest` gates only; `Stalls` = locked rows with reasons; there is no one-click approval in this UI.

## Tests / pitfalls

`cd quartermaster && python3 -m unittest discover -s tests` (26). Test helper `clear_dev()` cancels
development steps to unlock later phases; `--json` goes before the verb; gates need prerequisites resolved —
tests that expect ARK-done steps must first clear dev and attest sheet (or use the helper); `clear_dev`
cancels dev-script too, so `qm reopen dev-script` before attesting it again after an earlier `clear_dev()`.
For gate tests that need a step unlocked, append a step to `qm.json` with the gate and inspect state/hint
(actionable → hint; done → state done). When patching board f-strings avoid nested escaped quotes; run
`ast.parse` + count rendered controls (`done`, `remove`, `open in chat`, one locked block per phase).
