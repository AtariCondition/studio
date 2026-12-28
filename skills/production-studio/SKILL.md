---
name: production-studio
description: "Use when running a Production Studio production."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [production-studio, ark, quartermaster, truthbook, studio, film, tooling]
    related_skills: [software-licensing, github, personal-operations]
---

# Production Studio (ARK · QUARTERMASTER · TRUTHBOOK)

## When to Use

- Building or changing the Production Studio tools (ARK kernel, QM board, TRUTHBOOK) or their specs.
- Adding features/fixes/feedback for the studio repo, or checking what the open issues/ADRs say.
- A film project uses the ARK structure and you need its rules, commands, or enforcement plugin.
- Preparing a studio release or publication decision (licence, private/public, skills).

This is the operative Production Studio protocol skill. Use it to start, run and review a production
(ARK files/verdicts, QM checklist, TRUTHBOOK truth+prompts, house pack) and to build or change the
tools/spec. The film itself is the beta test of this system; the repo is `/opt/data/projects/studio`
(local git `main`, private remote `AtariCondition/studio`).

## The three tools (names are internal agent↔user vocabulary)

| Tool | Role | Rule of ownership |
|---|---|---|
| **ARK** (`ark/`, ex-SPMS) | the kernel — file/folder structure, naming grammar, work/publish contract, locks, validation, versions, verdicts, receipts, deliveries | **all operational / file-hygiene rules live here and only here** |
| **QUARTERMASTER / QM** (`quartermaster/`) | the front-of-house checklist/progress board — phases, steps, unlocks, stalls, handoff readiness | holds only plan choices (steps, edits, cancels, attestations, notes); derives everything else from ARK/TRUTHBOOK; gates read ARK rules, never restate them |
| **TRUTHBOOK** (`truthbook/`, ex-HOUSE RULES/production bible) | the book — project soul (prose), story-world canon (facts: era, condition, palette, banned), department rules + prompt discipline (recipes, forbidden terms, negatives), references-with-metadata, intake→canon loop, compile+lint | owns truth + the instructions the AI executes to generative models; **no assets** (assets live in ARK and are linked by productRef pins) |

Package name **Production Studio**; if commercialised keep "Hermes" out of the product brand (use "for Hermes Agent" descriptively).

## Running a production (protocol in brief)

1. Read `docs/PRODUCTION-SPEC.md` (v0.8, cloneable flow) and `ark/STANDARD.md` (normative file rules; bundled
   copies here: `references/STANDARD.md`, `references/ADOPTION.md`; scripts in `scripts/` = canonical
   `ark/validate.py`, `spms_publish.py`, `verify_delivery.py`, `schemas_bundle.py`).
2. Bootstrap a project (never without Jay's go): `qm.py --root <project> init` → `tb.py --root <project> init`
   → intake/propose soul+canon → `tb approve <returned id>` → `qm attest dev-script` → propose/approve breakdown
   (auto-expands QM) → materialize ARK records → `python3 ark/validate.py <project> --level L1`.
3. Authoring: `tb compile --step … --asset|--shot … --brief …` → lint → render in `work/` → director verdict in
   `registries/verdicts.json` → stage outside `publish/` → `spms_publish.py <root> <staging> …`.
4. Handoff: `deliverables/handoff/vNNN` with delivery.json (inventory ≥1 master/stem/edit-list/readme, valid
   source pins, every shot's motion/picture + sound/stems pinned) → `verify_delivery.py` → close archive/L2.
5. The CLI tools are the product; chat boards / web app are optional I/O. Record approvals via the CLI/registry;
   agents never tick QM steps or write protected ARK trees directly.

## Repo layout & state (as of scaffold)

```
/opt/data/projects/studio/
  README.md LICENSE (BSL 1.1) CHANGELOG.md
  docs/DEV-GUIDE.md            normative coding rule book — read before writing code
  docs/adr/0000-template.md + 0001 three-tools-one-package, 0002 ARK-is-the-kernel, 0003 tools-own-their-maintenance, 0004 QM-steps-are-not-kanban-tickets, 0005 studio-subdomain (Studio web app)
  ark/                         canonical shipped package (STANDARD.md, schemas/, validate.py, spms_publish.py,
                               verify_delivery.py, examples/example-project, 84 validator + 10 publisher tests)
  docs/PRODUCTION-SPEC.md       full cloneable production spec (v0.8); docs/reviews/ holds greybeard round memos + fix notes
  quartermaster/               v0.1.14 built: qm.py CLI, schemas/qm-state.schema.json, tests/test_qm.py (26 tests)
  truthbook/                   v0.1.4 built: tb.py CLI, tests/test_tb.py (31 tests), SPEC.md v0.1.4, CHANGELOG.md
  house/                       repo-root studio pack v0.1.3: house.json, rules.yml, profiles/, recipes/, flow.yml
                               (tb.py HOUSE_SRC = studio/house; tb init pins an immutable copy into <project>/truthbook/_house)
  skills/production-studio/     vendored Hermes protocol skill (SKILL.md + references/ + scripts/) + skills/README.md
  run_tests.py                 root runner: scaffold + ARK + QM + TRUTHBOOK (--fast skips QM)
  tests/test_scaffold.py       smoke test (7 tests)
```

The repo was clean-rewritten into this final package layout; 158 tests green via `python3 run_tests.py`
(scaffold 7 · ARK 84+10 · QM 26 · TRUTHBOOK 31). Old per-commit history is in git log; README/CHANGELOG/DEV-GUIDE
are current. Template is `starter@0.3`; house pack `0.1.3`.

Open dev items live in **GitHub Issues** on `AtariCondition/studio` (private), labels `type:feature|change|feedback|bug`, `area:ark|quartermaster|truthbook|studio package`, `status:parked`: TRUTHBOOK v0.1 (start with the preproduction fill-in), ARK v1.1 candidates (sequence-scope score, recipe store, truthbook refs, QM boundary), Integration wiring ARK↔QM↔TRUTHBOOK, parked SaaS board idea. Issue templates (feature/change/feedback/bug) + `config.yml` licensing link live in `.github/ISSUE_TEMPLATE/`; create labels before issues so templates apply cleanly. Close an issue with the commit that implements it (`closes #N`) and verify with `gh issue view`. **Do not mirror QM production steps (or studio issues) into Hermes Kanban** — ADR 0004: QM has no kanban integration (a test asserts `qm.py` never mentions kanban); Kanban is work tickets/chat coordination only.

## Working rules (from DEV-GUIDE — full text in docs/DEV-GUIDE.md)

- Python 3 stdlib + `jsonschema` only; argparse CLIs with `--json`; exit codes `0 ok / 1 validation / 2 usage / 3 lock busy`; deterministic outputs; no network in tools; atomic temp+rename writes; flock guard files; a tool writes only its own files and never ARK's protected `publish/`, `deliverables/`, `registries/` except through ARK's publish protocol; refuse unknown/newer `schema_version`.
- Spec-first + tests-first: rule in SPEC.md (or ADR for architecture) → failing schema/test → implement → update example + CHANGELOG → DoD checklist → commit `type: summary` (feat|fix|spec|docs|test|chore). One logical change per commit on `main`; tags `vX.Y.Z`; repo private until Jay says publish.
- Each tool owns its own maintenance: versioned state + migrations, atomic writes under locks, `doctor`, append-only event log, versioned templates recorded on records, CHANGELOG + tests.
- Independent review (greybeard delegate pass) for SPEC/standard changes before calling them done — this is how ARK got signed off.
- **Ask before creating film project folders** (any new production's directories/files): the idea stage is talk only. Build and test only on fixtures in scratch until Jay says go. Same spirit for architecture talks: when Jay is thinking out loud/aligning design, stay in design (name the options, ask before drafting specs or building); he corrects over-eager building — don't jump ahead of his 'go'.
- **Relax requirements, don't delete features.** When Jay says a field or step shouldn't be *required* ("reasons shouldn't be required for the user"), make it **optional** and keep it usable — deleting the capability outright is an overcorrection he sends back. Same for labels: name actions in the user's terms (done / remove / undo), keep internal gate/op names (attest, override, ark-approved) out of the UI, and don't make him type a justification for a click. Board controls sit where he expects them: id badge left with the title, one-line description under it, actions grouped on the right.
- Published repo default licence = BSL 1.1 with Jay's parameters (see `software-licensing` skill; `scripts/scaffold_bsl.py`).
- Guard plugin `standards-guard` (`$HERMES_HOME/plugins/standards-guard`, enabled) blocks direct writes into an ARK root's `publish/`, `deliverables/`, `registries/` and rolls back any write that introduces new L1 errors; `spms_apply` tool appears in new sessions for validate-before-commit truth-file writes.

## Portability & structure rules

- **Core vs optional enhancements:** the CLI + stores + specs + house pack are the product; everything visual
  (inline chat board + Hermes bridge, draft→Save, open in chat, studio.lucasai.fyi tabs/forms, deploy
  plumbing) is an OPTIONAL enhancement. Each tool's SPEC opens with "Core vs enhancements (optional)" (§0) —
  keep that separation when adding features: a UI choice must never become a backend requirement, and
  enhancements are specified as one reference I/O layer (not the contract) so others can run the headless
  tools and choose their own input/output. Never phrase an enhancement as required in the README or SPEC.
- **Prerender visualizations are pluggable:** `design`/`visual` steps are prerender visuals — stills today,
  later animatic/previz clip/turntable/contact sheet/3D blockout. Recipes/profiles are keyed by output
  media (`output`/`kind`), not by step name; ARK already carries image/video/frameset payloads; alternate
  viz types are separate ARK products (never versions); QM `ark-approved` gates are media-agnostic and a
  new type arrives as a recipe/profile (+ optional step from template or breakdown batch), no schema change.
- **Greybeard spec reviews: one round at a time.** Send the document for round 1, then STOP and bring his
  findings back to Jay before any second round — Jay explicitly asked to pause between rounds so we don't
  do too much at once. The goal of these spec checks is **internal logical consistency** (contradictions,
  gaps, undefined terms), NOT a security review. Record each round's memo under `docs/reviews/` and mirror
  the verdict on the spec issue. A long multi-round review loop is exhausting and expensive — for
  anticipated thought-heavy reviews, confirm scope intent up front and check in if non-media token spend
  is already past ~20% of the daily average.
- **Spec consistency fixes must land in code too, not only prose.** Round-1 blockers were mostly
  code-level contract gaps: gates counting out of order, expansion trusting unapproved batches, handoff
  accepting any delivery package, house pin falling back silently, project rules concatenated instead of
  overriding. When a spec claim and the implementation disagree, fix whichever is wrong and add a
  regression test.
- **Write review fix-notes for the next reviewer.** After a greybeard round comes back DO NOT SIGN OFF,
  fix the blockers AND commit `docs/reviews/<date>-roundN-fix-notes.md` mapping each blocker to: decision/
  rule adopted, code changes (functions/files), tests added, spec wording, and exact probes the reviewer can
  rerun; list explicit deferrals so absence of implementation is a decision he can challenge, not an
  omission. Tell him the notes are the audit brief — he audits methodology, not just the result.
- **Set the sign-off criterion before verification rounds.** For the cloneable spec the goal is error-free
  replication of intended results: a fresh operator, following only the README/SPEC, runs the intended
  production flow end to end without workarounds. Unlikely/adversarial edge cases are backlog notes, not
  blockers. State this in the round brief (blockers only where the intended path fails or gives wrong
  results, a stated guarantee is false, or the docs mislead); otherwise each round keeps surfacing exotic
  edge cases and never converges. Also ask the reviewer to confirm previously applied inline annotation
  comments are accurate.
- **Acceptance = fresh-operator E2E from the written docs.** Run or commission a scratch copy following
  the README quickstart + PRODUCTION-SPEC commands literally (explicit `--root`, approve the proposal id
  each propose returns, `qm attest dev-script` before breakdown, stage outside `publish/`). Any step needing
  undocumented knowledge is a docs/tool bug; fix the tool/docs and add a test for the fresh path.
- **Big doc/code edits: use patch chunks, not giant heredocs.** Terminal heredoc scripts over ~8–10k chars
  can hit approval/timeout walls; terminal `python3 - <<EOF` is also denied in background-result turns
  (delegation notifications) — edit via `read_file`/`patch` directly for specs/code and use `write_file`
  for new files. `write_file` refuses overwriting a file not read in this task — read_file it (or use patch) first.
- **Clarify scope before thought-heavy work; watch spend.** Jay's standing preference: ask clarifying
  questions about scope intent before big review/spec tasks, and double-check with him if non-media token
  spend is already over ~20% of daily average (delegate/tool costs count).
- **Formats (DEV-GUIDE rewritten):** JSON for machine state and schemas; YAML for human/agent-edited book
  files (`house/*.yml`, truthbook canon/rules/proposals/breakdowns); Markdown for prose. The earlier
  "no YAML" rule is gone — PyYAML is an allowed dependency alongside stdlib + jsonschema.

## Agreed design facts (don't re-litigate)

- This is a **sync-sound shoot**, not animation-with-post-sound: audio is generated with the shot (audio slate → motion render with baked sound); stems are extracted per shot via AI; **score is a separate branch, never baked into shots**. ARK v1 generated motion requires `provenance.draft_pair` bound to still+audio shas, so **every motion shot needs an audio bed** — silent shots supply padded silence/room tone; audio-less motion publish (LTX animate route) is deferred as an ARK spec change. QM's "done" = **handoff package** for a human editor: v1 inventory = finals by scene + stems + shot list (`edit-list`) + readme, **score cues deferred from the package** (cue attestation is not a source pin; per-scene score publish scope is ARK v2).
- QM is a **front-of-house sheet**: one board, sections **Needs you** (informational list only), per-phase **Checklist**, **Stalls**; actionable steps on top, locked steps greyed (fully-locked phases lose their colour accent, titles greyed) with a reason; pre-production (incl. TRUTHBOOK manifests/worldbuilding) gates everything downstream; **no encouragement/gamification banner** — the board focuses attention on what is next. Row layout: step **id badge on the left** (metadata next to the title), title + a one-line **description subtitle** (template `desc`, e.g. "tells reference models what the character looks like"), gate hint, optional `note (optional)` field, then buttons **done** / **remove**. Clicking either freezes the row showing "done (unsaved)"/"marked remove (unsaved)" with **undo** until Save/Discard. **Notes/reasons are never required** (CLI `--note`/`--reason` optional too); edit-note is intentionally absent (undo covers it). Attest vs override is internal and never shown as a button label. Agents never tick steps — system gates derive done from ARK; only director marks (attest/override) are manual.
- QM UI **decided: serverless inline only** — must work anywhere the Hermes webapp is reachable (e.g. lucasai.fyi chat on a work machine). `qm board` writes one self-contained HTML file (no server, no 127.0.0.1); Hermes renders it in chat with `::preview{file="…"}`. Draft → Save (v0.1.2+): row buttons (done / remove / undo) only stage a client-side JavaScript draft; each action row has an optional `note (optional)` input (re-added v0.1.5 as optional — never required; the note rides along as `note`/`reason` and freezes with the row) — nothing hits the backend per click; a sticky bar shows "N unsaved changes" with **Save changes** / **Discard**. On Save the page sends one hidden chat prompt per change via `window.hermes.send`: `QM: apply <root> <json>` (op = attest|done|cancel|reopen; optional `note` for done/attest, optional `reason` for cancel), ≥1.15 s apart (bridge throttles 1/s), each ≤490 chars (bridge cap 500). The receiver parses root + JSON and runs `qm --root <root> apply '<json>'`, then re-renders the board to the same path. If the bridge is unavailable the page says so and sends nothing. A `qm serve` http.server is NOT the product. **Resolved UI split (ADR 0005):** the chat board stays the *shortened* interactive checklist — only phases with actionable steps are expanded (plus "Needs you" when non-empty); fully locked/completed phases, done/removed groups and Stalls start collapsed. The *full* app goes on a separate **studio.lucasai.fyi subdomain** (not a module of the main site) with three views: **QM** full board (actions POST to a small authenticated API that runs `qm --root <root> apply '<json>'`), **TRUTHBOOK** view/edit home (proposal → director approval → canon), and **ARK** stats tab (project list, disk usage, publish counts/versions, validator status). Served through the existing Cloudflare tunnel + host-gate auth; DNS/tunnel/gate changes go through `hermes-host-ops request-deploy` with Jay's approval (tracked as a feature issue on the repo). `qm board` is still the only QM renderer — the app is another client, not a second truth. Resolved rows are read-only: the optional note input hides as soon as a row is staged (frozen label shows the typed note) and done/removed rows have no input at all — the note (if any) is embedded as a plain `note: …` line (resolution line shows who/how/when only; no note → no line). **Board look/focus:** lucasai palette; no encouragement banner; fully-locked phase cards lose their colour accent and locked titles/gates are greyed; actionable rows sit on top — the board focuses on what is next, not cheerleading.
- QM v0.1.14 built: `quartermaster/qm.py` verbs `init/status/next/doctor/attest/done/edit/cancel/reopen/history/board/apply/optional/expand` (`--root`, `--json`, exit 0/1/2/3); state `<ark_root>/.qm/qm.json` (schema_version 1.0) + `.qm/.lock` flock + atomic writes + append-only `.qm/qm.events.jsonl`; board default `<ark_root>/.qm/board.html`. `apply '<json>'` maps a board op {attest,done,edit,cancel,reopen} onto the matching verb; `optional <step> on|off` marks a step optional. Gates: `ark-validated` (runs `ark/validate.py --json`), `ark-approved` (latest version per product for the gate's step/product; primary payload + approved verdict in `registries/verdicts.json`; any product unless named), `ark-published`, `file-exists`, `shot-brief` (shot.json brief non-empty — prose or `{md:file}` — AND beats non-empty), `deliverable-verified` (runs `ark/verify_delivery.py`; optional `package` selector; **`handoff` also runs studio-side turnover checks: project_id, inventory ≥1 master/stem/edit-list/readme, every source pin resolves to an ARK manifest payload with matching role sha + approved verdict, every shot's motion/picture + sound/stems pinned**), `truthbook-approved` (`what`: soul | canon | breakdown — canon checks `min_version`; **breakdown passes ONLY for canonical `truthbook/breakdowns/<id>.yml` + approved proposal + matching project_id + CURRENT script_revision + `qm_apply.status == applied` + FULL projected rows and dependency edges (incl. close edges derived from shared `_close_steps()`) present on the board; `not-needed` never passes; rechecked at gate time; `tb propose`/`tb approve` refuse a stale script_revision**), `attest`. **Done requires completion condition AND prerequisites resolved** (fixed point over phase/needs DAG): a passing gate or director mark with open prerequisites stays locked ("completion condition met — waiting on prerequisites"); optional never blocks, cancelled resolves, **optional is NOT auto-done** (needs its own condition + prerequisites to show done). Both `dev-script` attest and `done` record `script_revision` (schema fields allowed; `doctor` clean); a later project revision change fails it ("script revision changed since sign-off — re-attest"). `shot:…:qa` attestation snapshots the reviewed motion/picture version+sha; a newer publish fails QA ("motion picture changed since QA") and re-locks stems. Delivery pin selector `payload_role` matches the ARK manifest payload field `role`. System-done evidence lives in ARK/TRUTHBOOK; `reopen` clears director marks only; truthbook-gated undo is `tb retract <pid>` (breakdown) or a superseding approved proposal. `.qm/` must not break ARK validation — tests assert L1/L2 stay clean after init/board/actions; QM never writes ARK protected dirs.
- **Expansion (`qm expand --batch`):** requires the canonical approved batch `truthbook/breakdowns/<id>.yml` (id + approved_at) with its linked proposal approved/kind breakdown, matching `project_id` + current `script_revision`, and board template == current template version (old-template boards refused; `qm doctor` flags mismatch); validates asset/scene/shot ids and scene-asset refs (an ARK asset with no board rows is an error, not silently dropped) before any mutation; add-only reconciliation — adds missing steps, **merges missing `needs` on existing steps**, never removes; init and expand share the same step builders; shot `visual` needs brief + scene assets' sheet+design (union across scenes citing the shot); marks `qm_apply: {status, at, result}` in in-project batch files. A failed apply during `tb approve` leaves the proposal approved with `apply_status: failed` and exits 1 — retry with `tb apply <pid>`; nothing silently claimed. `tb retract <pid>` marks an approved breakdown retracted (gate fails, rows stay — add-only).
- **Optional steps (v0.1.3):** `optional: true` on a step (via `qm optional <step> on|off`) excludes it from phase progress denominators and from blocking later phases/needs; it keeps an "optional" badge and can still be done/cancelled. Progress counts required steps only; cancelling any step counts as resolved. The production template is expected to evolve with TRUTHBOOK + the first real project — flag steps to add/move/remove and ask Jay required-vs-optional instead of assuming (tracked as a change issue on the repo).
- **QM audit/undo (v0.1.1):** every done step resolves with a record — `how` = `attest` | `override` | `system` | `cancelled`, plus `by`/`at`/`note`; system-done steps list evidence (linked ARK payload path, package, sha256, verdict by/at/note or verified delivery package). `qm history <step>` (text/`--json`) prints record + live gate check + events. `qm reopen` clears director marks only (`attest`/`override`/`cancelled`); a system-done step refuses reopen with its evidence and instruction to undo in ARK (revoke verdict / publish replacement) — QM re-derives. Board Done rows show the resolution line; Undo button only on director marks; cancelled rows reopen.
- **Click a step → new chat primed for that step** (Jay: important): this belongs to the studio.lucasai.fyi app, whose server can create a new Hermes session/chat seeded with the step brief (project root, step id, title/desc, gate/needs, relevant ARK publish state and TRUTHBOOK rules, suggested first move) and open it. The inline chat widget cannot do it: the `::preview` srcdoc iframe only exposes `window.hermes.send()` (prompt to the *current* chat) and `window.hermes.maxLength` — no new-chat/tab API (`host.newChat` is plugin-SDK-only, not available in the iframe). Do not fake it with `/new` (resets the current chat and loses the board). **Inline stopgap (built v0.1.8–0.1.9):** actionable rows carry a small explicit **open in chat** button (class `chatbtn act`, titles stay plain text — Jay rejected clickable titles); clicking it sends `/compress QM step <id> at <root>` (asks to refocus this chat's context on the step) then `QM: work <id> (root=…)` (Hermes replies with the primed brief), spaced ~1.3 s via `window.hermes.send`; locked rows have no button. It is a prepared brief in the current chat, not a real new chat.
- **Board look:** lucasai palette tokens copied from the site gate stylesheet (`/opt/data/projects/hermes-site/prestage/gate_v3.py` CSS: light `#f6f6f4` / dark `#14161a`, gold `#b87300`/`#ffac02`, emerald/amber/red/cyan/violet tokens, card-bg/card-line) — use that source for any lucasai-consistent HTML, not a custom palette.
- ARK v1.0 productRef scope is asset|shot only — per-scene score publish scope is an ARK **v2** scope change (parked; QM per-scene score is a director attestation for now); other v1.1 candidates (recipe store, truthbook refs, QM boundary) are open — do not force-fit file rules in QM.

## Verification commands

```bash
cd /opt/data/projects/studio && python3 run_tests.py                       # ALL suites: scaffold 7 + ARK 84+10 + QM 26 + TRUTHBOOK 31 (~3.5 min; --fast skips QM)
cd /opt/data/projects/studio && python3 -m unittest discover -s tests        # scaffold smoke (7)
cd ark && python3 examples/run_tests.py | tail -1                           # 84/84
cd ark && python3 examples/test_publish.py | tail -1                        # 10/10
cd ark && python3 validate.py examples/example-project --level L2          # 0 errors
cd quartermaster && python3 -m unittest discover -s tests                   # QM 26/26 (~2.5 min: spawns ARK validator)
cd truthbook && python3 -m unittest discover -s tests                       # TRUTHBOOK 31/31 (~1 min)
# try QM on a SCRATCH copy (never init inside the repo's example-project — it writes .qm/):
T=$(mktemp -d); cp -r ark/examples/example-project $T/p
python3 quartermaster/qm.py --root $T/p init && python3 quartermaster/qm.py --root $T/p status
python3 quartermaster/qm.py --root $T/p board && chmod 644 $T/p/.qm/board.html   # then render inline
```

## QM operational notes

- **ARK first publish + staging:** stage outside `publish/` and `deliverables/` (scratch or `work/`); `spms_publish.py` checks the entity record (`asset.json`/`shot.json`) exists and creates `publish/<step>/` itself. Republish finalisation: the publisher stamps the manifest version and rewrites **every** payload filename whose `_vNNN` token is followed by `.` or `_` (so role-suffixed names like `_vNNN_preview.png` / `_vNNN_frames.json` move too) and updates `payloads[].path`; it validates the exact committed shape in a hardlinked shadow project before the real tree ever exposes `vNNN`, then commits with one no-replace rename (rejection burns the number and removes staging only). Legacy-template board recovery: back up `.qm/`, remove `.qm/qm.json`, re-run `qm init` (refuses an existing board), `tb apply <pid>`, re-enter director attestations. **Frameset republish:** finalising a frameset also re-versions every numbered frame file and each embedded `frames[].path` in the frames manifest, recomputes the frames-manifest sha256/bytes and updates the historical `approval.primary_sha256`, but never copies a verdict — the new primary hash needs its own approved verdict and matching provenance (imported provenance pins the exact bytes, so the caller re-pins it for the new hash); untouched-copy republish is rejected for the unapproved new hash (not for stale frame names) and succeeds once the new hash is approved.
- **Inline-button bridge works ONLY inside the session working directory.** Hermes renders `::preview{file="…"}` as a live sandboxed iframe with the `data-hermes-send` bridge only when the HTML file is inside the session's cwd; a file elsewhere (e.g. under `/opt/data/cache/scratch` when cwd is `/opt/data/projects/ai-media`) silently falls back to a NON-interactive classic preview card — the page looks fine and buttons do nothing. Render the board into the cwd tree (copy `<root>/.qm/board.html` to `<cwd>/…/board.html` or pass `--out` there), `chmod 644`, then `::preview{file="/abs/path.html"}` alone on a line. Save prompts are `QM: apply <root> <json>` (one per drafted change, sent ≥1.15 s apart, ≤490 chars each) — parse root + op JSON and run `qm --root <that root> apply '<json>'`, then re-render. Prompts are capped at 500 chars and throttled 1/sec per frame; they arrive as hidden user turns (persisted as `hidden`). Details in the `hermes-agent` skill’s inline-preview-widgets reference.
- Attest steps are creative sign-offs: `qm attest <id>` (`--note` optional, stored as the resolution note). File-gated steps flip done by themselves when ARK proves it; `qm done <id>` is an override (recorded, undoable).
- `qm doctor` reports state schema, template, ARK L1/L2, derived counts; exits 1 on unknown schema version or orphaned needs.
- **Template `starter@0.3`** (projected from ARK entities on init; init/expand share step builders): development `dev-kickoff` (truthbook-approved soul) → `dev-brief` (ark-validated L1, needs dev-kickoff) + `dev-canon` (truthbook-approved canon ≥1, needs dev-kickoff) → `dev-script` (attest, needs dev-canon, records script_revision) → `dev-breakdown` (truthbook-approved breakdown = APPLIED current batch, needs dev-script) → `dev-roster` → `dev-plan`; per asset sheet → design/voice; per shot **`brief` (gate `shot-brief`: shot.json brief prose or `{md}` + non-empty beats)** → `visual` (needs brief + scene asset sheet/design) + `slate` (audio bed: dialogue/foley or silence/room tone, padded; every motion shot needs one per ARK draft_pair) → `motion-draft` (attest, needs visual+slate) → `motion-final` (gate `ark-approved` product **`picture`**, needs visual+slate+motion-draft) → `qa` (**post-publish** QA attest) → `stems` (needs motion-final+qa); per scene `score-sheet` → `score` (both attest; per-scene publish scope is ARK **v2**; score cues deferred from v1 handoff package); `finish:handoff` (deliverable-verified **`package: handoff`** with studio-side inventory/pin/coverage checks, needs none — finishing waits on shots phase); `close:archive` (attest, needs handoff) → `close:validate` (ark-validated L2). ARK requires a draft record in `registries/drafts.json` bound to the exact still/audio pair before a generated motion final.
- Assets exist on disk with no matching publish → the step stays actionable with a gate hint ("not published yet"); that is expected, not a bug.
- **TRUTHBOOK v0.1.4 is built** (`truthbook/tb.py` + repo-root `house/` pack v0.1.3 pinned to `truthbook/_house`, 31 tests) — see `references/truthbook.md`. Round-2 fixes: house pin verified at USE (`house_dir` raises on tampered/missing pin; compile/lint fail), init refuses silent re-pin, `tb pin --upgrade` archives old pack to `_house_archive/<id>-<version>-<sha8>/`; rules scope `studio|step{steps}|model{models}|media{outputs}` filtered by selected profile + recipe output (`lint --output`, default motion→clip else still); house video rules media-scoped `clip`; every recipe carries required canon slots palette/style/scale/continuity/negatives; shot brief `{md}` refs read; compile event logs `output`/`lint_ok`/`lint_errors`; `--recipe`/`--output` conflict refused; `tb retract <pid>` un-applies breakdown gate. Rounds 3–4: recipes validated at selection (`validate_recipe`: required canon slots in slots+template; `{setting}` required for `visual`/`motion` recipes; shipped motion-lipsync and still-final include `Setting: {setting}.`); `tb propose`/`tb approve` breakdown refuse a stale script_revision; `tb --json compile` provenance returns `output`, `lint_ok`, `lint_errors` (plus nested `lint`); compile human output prints output + lint. Remaining: studio.lucasai.fyi view/edit home (issue #7), ARK placeholder creation from a batch (crew does it), linking provenance onto run receipts, batch extra_steps/qm add for extra viz rows, blank starter generator.
- **Full production spec exists:** `docs/PRODUCTION-SPEC.md` v0.8 (layers, record authority, roles, clone flow, QM/TRUTHBOOK contracts, house pack, invariants, open items). Rounds 1–7 came back DO NOT SIGN OFF and were fixed with per-round fix-notes under `docs/reviews/`; round 3 produced an annotation map now applied as inline comments; rounds 4–7 ran the fresh-operator intended path and exposed publisher finalisation/visibility bugs (first-publish path, README quickstart, close-edge coverage, ordering wording, compile JSON fields, validate-before-expose, role-suffixed payload names, frameset inventory + index-hash approval on republish). Each round narrows — don't auto-dispatch another round after a DO NOT SIGN OFF verdict unless Jay has framed the loop as run-to-final-approval and set the pass criterion; otherwise present the findings and pause.
- Deep QM v0.1 implementation reference (CLI, state files, gates table, template step ids, board HTML contract, tests): `references/quartermaster.md`.
- TRUTHBOOK v0.1 implementation + concept reference: `references/truthbook.md`.
- Git: commit `type: summary` on `main`; mention `closes #N` so pushing closes the GitHub issue (verify with `gh issue view`); push from `/opt/data/projects/studio`.
- If a Kanban card is ever created for chat coordination, it auto-subscribes this chat as **notify+wake** — a completion then injects a hidden turn that can race the rendered reply (it vanishes at turn end; store intact). Immediately downgrade it: `hermes kanban --board ai-media notify-subscribe <task> --platform local --chat-id <chat> --delivery-mode notify` (or `notify-unsubscribe`; `--board` must come BEFORE the subcommand or you get `(no such subscription)`). QM production steps themselves never go on Kanban (ADR 0004).
