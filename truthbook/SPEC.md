# TRUTHBOOK — specification

Status: **v0.1.4 built** (2026-12-28; core CLI/store/house pack/compile+lint, 31/31 tests); concept agreed at v0.2.
Core is headless; the studio web views are an optional enhancement (§0, §7b). Working name; earlier alias "HOUSE RULES" / "production bible".
Owns: how we do things on this project — project soul, world canon, department rules, references with
metadata, the instructions agents/workers execute to the generative models, and the intake → breakdown path.
Does NOT own: file structure/hygiene (ARK) or the production plan/progress (QM). Assets and deliverables live
in ARK; the book links/references them (e.g. by ARK productRef pins).

## 0. Core vs enhancements (optional)

**Core (headless, portable):** the truthbook store in the project tree (`truthbook/`: soul.md, canon.yml,
rules.yml, refs.yml, intake/*.md, proposals/, breakdowns/, `_house/` pin, event log) + `tb.py` CLI + the
house pack (rules, model profiles, recipes, flow) + `compile`/`lint`. Any agent with the Studio skill can
run the whole book from the CLI/JSON/YAML; no web page, chat widget, form service or lucasai.fyi account is
required.

**Enhancements (optional, replaceable):** studio.lucasai.fyi views/tabs (book view/edit, proposal queue,
intake rendered as a form, ARK stats), Google/other form front-ends that write the same markdown, inline
chat widgets, deploy plumbing (Cloudflare tunnel/host gate), dashboard/auth choices. They are specified
here (and in ADR 0005 / issue #7) as one reference input/output layer — teams can choose their own (CLI,
editor, notebook, another app) as long as the files in `truthbook/` stay the source of truth and only an
explicit approval writes canon/soul/rules/breakdowns.

## 1. Purpose

Keep the story world and everyone on set (props, lighting, costume design, actors, continuity) grounded in
who/what/when/why/how, and give agents and workers the rules they must follow when turning the director's
unstructured pitches into prompts for generative models. "It's in the book."

## 2. Two registers: what the director sees vs what the crew runs on

TRUTHBOOK is both the **director-facing book** (the thing Jay reads, fills in and signs off: soul, canon,
intake, breakdown batches, the board) and the **crew rulebook** (the back-end rules agents/workers obey when
they build prompts, choose poses, enforce bans). Same book, two faces: the director approves; the crew executes.

## 3. Components

1. **Project soul** (prose) — what the project is, tone, references, what it must feel like / never feel
   like. Written in Jay's voice (kickoff interview may draft it).
2. **Story-world canon** (facts, machine-readable, checkable) — era (e.g. 1997 Southern California), vehicle
   condition (sun-faded, dusty, minor rust, no modern models), technology level, signage, palette, period/
   class markers, banned imagery. Anchored on established production-bible models; the AI-instruction level
   is new. Includes **relative size & scale** (see §3a).
3. **Department rules / "hats"** — props, lighting, costume, casting/actors, continuity, motion, audio,
   editing; the per-department knowledge an agent wears while working that step.
4. **Agent & worker rules** (see §5) — back-end operating rules and prompt discipline: model profiles,
   per-step forbidden terms, pose/staging guidance, caps, recipes.
5. **References with metadata** — project-level references: links/pins to ARK products (productRef), external
   style refs, what each governs, provenance/authority. Actual files stay in ARK.
6. **Intake → canon loop** — kickoff interview drafts the book; hard facts get small forms; free-prose
   pitches become proposal cards; only Jay's approval makes canon; agents write proposals, never canon;
   rejected proposals stay rejected.
7. **Breakdown → QM expansion** (see §6).
8. **Enforcement by construction** — `compile prompt` assembles a generation prompt from a truthbook rule
   slice + referenced ARK asset record + shot brief + recipe, and lints it (contradictions like "Tesla" vs
   era 1997; forbidden terms like "music" in a shot prompt).

## 3a. Relative size & scale (video models lose it)

Video/image models drift on scale between shots — a doorway bigger than a person, a car the size of a toy,
a prop changing size across frames. The book therefore carries **scale anchors** for anything that repeats:
- *People:* height (or height range), build, and relative heights (e.g. "Jill 5'7" — a head taller than
  Megan").
- *Objects & props:* real-world size in units and/or a comparison ("folding chair seat at knee height",
  "sedan 4.6 m long", "fridge chest-high to Jill").
- *Vehicles & places:* class + typical dimensions; door/ceiling/street proportions; landmark scale cues.
- *Scene-level:* who/what shares a frame and how they compare in that shot.
Stored as structured canon facts with IDs (values, units, comparison, optional reference), so prompt
compilation can insert the anchors the shot needs and lint can flag contradictions. **How verbose this needs
to be is TBD:** start minimal (people, recurring props, vehicles/locations) and let observed failures grow
the anchor list. Model profiles separately record known scale pitfalls.

## 4. Intake (first step of every new project)

1. **Kickoff / pitch meeting** — concept, major beats/acts; who, what, when, where, why, how. Stored as raw
   notes plus drafted soul + first canon proposals.
2. **Intake questionnaire** — generated from the kickoff: hard-fact questions (characters, scenes, locations,
   props, wardrobe, era, palette, banned imagery, tone callbacks). **Stored as markdown/YAML in the project
   tree (ARK-owned, git-diffable, agent-parseable), self-hosted — not Google Forms.** Filled in chat/CLI
   now; studio.lucasai.fyi renders the same file as a form later.
3. Answers feed canon proposals; director approval makes canon (versioned, dated, note).

## 5. Agent & worker rules (back-end)

Rules are versioned records with: `id`, `statement`, `rationale`, `scope`, `enforcement`, `status`
(proposed → canon → retired), `source` (run/asset/lesson), `evidence`, `approved_at`, `approved_by`,
`proposal`.

- **Layering & precedence:** house rules (studio-wide) → project rules (`truthbook/rules.yml`). A project
  rule with the **same id REPLACES the house rule** (override); other project rules are added. Applicability
  to a compile/lint call: `scope.kind: studio` applies everywhere; `step{steps}` when the step matches;
  `model{models}` only when that model profile is the selected one; `media{outputs}` only when the recipe's
  output media matches (house video rules are media-scoped `clip`, covering any clip recipe on any step).
  `lint --output` selects media (defaults: `motion`→clip, else still). Model profiles are separate data
  (per-model prompt style, caps, forbidden terms, pose/scale guidance, pitfalls) and are NOT rule overrides.
- **Canon scope:** every canon fact has `scope` — `production` (default, applies everywhere),
  `asset:<asset_id>` (only when compiling/linting that asset context), `shot:<sq>/<sh>` (only that shot),
  or a trailing wildcard `<prefix>/*` (`shot:sq010/*` = every shot in sequence sq010; `asset:*` = any
  asset context). `compile`/`lint` filter canon facts by the context (`--asset`/`--shot`); asset-scoped
  facts never leak into another asset or a context-free prompt.
  **Tone & shooting language is sequence-scoped; character descriptions are kept separate from it.**
  Per-act palette, style, place and time-of-day facts are scoped to their act's sequence
  (`shot:<sq>/*`), so they reach that act's shots and never appear on character/prop/location sheets
  (asset contexts). A character sheet describes the character only — no palette, tone, lighting or
  camera language.
  **Shot context includes its assets:** compiling/linting for a shot applies asset-scoped facts of
  every asset the shot calls — the shot record's own `assets{cast,props,locations}` when present,
  otherwise every asset its scenes require (`shot.json` `scene_refs` → `breakdown.json` scene
  `requirements.cast|props|locations`) — alongside the shot's own `shot:<sq>/<sh>` and `shot:<sq>/*`
  facts — so an asset's properties (scale, sheet) are referenced whenever a scene calls for that asset.
  Per-shot asset calls are the authority for which characters, props and locations appear in that
  storyboard frame.
- **Protected slots:** canon-derived slots (`palette`, `style`, `scale`, `continuity`, canon banned terms)
  cannot be overridden by the brief or `--slot`: canon wins for palette/style/scale; negatives and
  continuity are merged canon-first. Brief/`--slot` can set free slots (subject, action, camera, dialogue,
  framing, lighting, preset, etc.).
- **Enforcement kinds:**
  - `forbid_terms{terms, region}`: lexical check. `region: body` (default) checks the text before any
    `Avoid:`/`Negative:` clause; `region: full` checks the whole prompt (e.g. motion audio bans must not
    appear even in negatives — a model can latch onto named concepts). Model-profile `forbid_terms` are
    checked over the full prompt.
  - `require_negative{phrases}`: phrase must appear anywhere in the prompt (e.g. "no readable text").
  - `caps` (`one physical prop beat per clip`, `one speaker per clip`, audio length = clip length): these
    are crew/render checks, not lint; the crew verifies against the profile caps and the gate/receipt.
  - `pose` / `staging`, `must` / `prefer`: guidance the agent respects when drafting prompts or picking
    keyframes/references; checked by the crew/director review, not by lint.
- **Lint is lexical only:** a clean lint means no forbidden terms/canon bans/required negatives violated;
  it does not prove semantic correctness, pose safety, lip-sync or audio padding. Those are crew checks
  against the profile + render parameters + the QM gate/verdict.
- **Aesthetic direction & exceptions:** the director speaks intent; conflicting requests become a proposal
  (canon/rule amendment) or a **labelled exception** recorded in the shot brief/step note and reviewed with
  the asset verdict — the rule itself stays canon.
- **Recipes & selection:** a recipe is `{id, version, model, steps, output, description, template, slots,
  `status}` (`output`: `still | clip | …`). Every recipe is validated at selection: it MUST carry the canon slots
  `palette`, `style`, `scale`, `continuity`, `negatives`; recipes serving shot steps (`visual`, `motion`)
  MUST also consume `{setting}` (the resolved brief). `compile` selects by step key (accepting QM step ids — the part
  after the last `:` is normalized, `motion-draft`/`motion-final` → `motion`), then narrows by `--model`
  profile, `--output` media and `--recipe <id>` (a conflicting `--recipe`/`--output` pair is refused);
  ambiguity errors with the candidate list. Default profile per step when none is given:
  `sketch→flux-2-klein`, `design/visual→flux-3-klein`, `motion→minimax-h3`. Steps without a prompt recipe
  (`sheet`, `voice`, `brief`, `slate`, `stems`, `score`, `qa`, `handoff`, `archive`) are refused with a
  clear message (voice is TTS, slate/stems/score are audio, brief/sheet are not model prompts).
- **Briefs:** shot `brief` may be a prose string or `{md: "<file>.md"}` — compile reads the referenced
  markdown from the shot directory. Imported/legacy prompts must be lint-clean under the selected
  profile/media (or carry a director-approved exception note) and be labelled with equivalent provenance.
- **Model specificity is first-class:** each model has a profile (`kind`, `models`, `prompt_style`, `caps`,
  `forbid_terms`, `pose_guidance`, `scale_guidance`, `pitfalls`, `recipes`). Prompt optimization is keyed
  by model + step + output.
- **Emergent rules:** agents/workers propose rules from experience — e.g. after a failed clip, a proposal
  "for <model> avoid <X>: observed on <asset>, <evidence>". Proposals are reviewed; approval makes a new
  version. Rejected stays rejected. The director sees proposals in the book; routine rules are backstage.
- **Prompt provenance — what compile records vs what the run receipt records:** `compile` prints and logs
  provenance: house id@version, profile id@version, recipe id@version, canon version, project-rules
  version, applied rule ids, context, lint result (the compile event log stores these fields, not the
  prompt text). The **ARK run receipt** is authoritative for the exact prompt text, model route, params,
  inputs and outputs. Linking the truthbook provenance onto the ARK run receipt is pending (§7b) — until
  then the compile log + receipt pair is the record. Every generated still/motion prompt goes through
  `tb compile` (or an imported/legacy record explicitly labelled with equivalent write-up; no silent
  hand-written prompts); voice/score paths are not compile-covered.

## 6. Breakdown → plan expansion (QM + ARK)

After the script is approved, a **breakdown pass** turns prose into structured production facts:
- "Jill is going to her sister Megan's house" → characters `jill`, `megan`; location `megans-house`; scene
  `s01`; props/wardrobe questions; ARK asset descriptions seeded (the asset sheet lives in ARK
  `assets/<id>/asset.json` `description` + `asset.md`; truthbook canon may carry related project facts but
  is not a second copy of the sheet).
- **Batch proposal:** `tb propose breakdown` validates asset ids (`chr|prp|loc|fx-slug`), scene ids
  (`scNNN`), shot refs (`sqNNN/shNNNN`), scene asset references (must be in batch assets), uniqueness, and
  binds the batch to `project_id` + the project's current `script_revision`. Approval records
  `approved_at`/`approved_by: director`, writes `truthbook/breakdowns/p-NNNN.yml`, then tries to apply it to
  QM (`qm expand`). A failed apply is explicit and retryable: `apply_status: failed` on the proposal,
  `qm_apply: {status: failed, error}` in the batch, exit 1; `tb apply <pid>` retries. `applied` / `failed`
  / `not-needed` (no QM board) are the only statuses; `truthbook-approved/breakdown` only passes for an
  applied batch (a `not-needed`/deferred batch is not applied — run `tb apply <pid>` after `qm init`).
  `tb propose breakdown` and `tb approve` both enforce that the batch's `script_revision` equals the
  project's current revision at that moment (a stale batch cannot be proposed or approved).
- **ARK materialization & validation:** the crew creates `assets/<id>/asset.json` + `asset.md` placeholders
  and the shot records (`sequences/sqNNN/shots/shNNNN/shot.json`) for the batch, reconciles
  `breakdown.json` scene/beat/shot membership both ways, and runs `python3 ark/validate.py <project> --level L1` before
  relying on the board for asset/shot work. QM expansion is add-only reconciliation: it adds missing steps
  and merges missing `needs`; it never deletes, and a batch targeting an older script revision is refused.

## 6b. Aesthetic rules & the director's interface (intent, not prompts)

The book is where the **production meeting happens once**: the look and continuity rules every scene inherits
— palette, lighting style, lens/framing language, camera grammar, aspect/format, texture/grain, era
aesthetics, composition do/don'ts, recurring motifs, banned looks. The cinematographer's, wardrobe's and
colourist's decisions are recorded as rules, so nobody has to repeat them per shot.

The director **never writes a generative prompt**. The director speaks in story and intent: scene
descriptions, "warmer, wider, more handheld", "hold on her face", dailies notes. The crew (Hermes) turns
intent into prompts: picks model, recipe, lens/framing, pose and negatives from the book and the model
profile. A request that conflicts with the look is answered with a proposed amendment (canon/rule proposal)
or a labelled exception on that shot — not a silent drift. Scene-to-scene consistency is therefore by
construction: same book, same rules, every shot.

## 6c. Prerender visualizations — today stills, future types supported

Today the pre-render visualization for `design` (asset looks) and `visual` (shot keyframes) is a **still**
(one PNG or a frameset). In the future a pre-render may be another type: an **animatic** (beats cut to
scratch audio), a **previz clip** (low-cost video blocking), a **turntable** of a character/prop, a
**contact sheet**, a 3D blockout render, or a camera-path diagram. The stack is shaped so those slot in
without breaking the book or the plan:

- **Recipes and profiles are selected by output media + step + model.** A recipe declares
  `output: still | clip | frameset | …` and the model profile declares `kind`; `tb compile` narrows by
  `--output`, `--model` and `--recipe <id>` (ambiguity errors with candidates). Supporting a new viz type =
  adding a profile + recipe (e.g. `motion-animatic` on a `visual` step) and selecting it by `--recipe` or
  `--output`; compile/lint/provenance unchanged.
- **ARK already carries any media type.** `visual`/`design` publishes hold images, video, or framesets, and
  approval is registry/hash-based whatever the payload is. Alternate visualization types are separate
  **products** (e.g. `visual/storyboard` vs `visual/animatic`), never versions of each other.
- **QM gates are media-agnostic and product-selectable.** `ark-approved` on an asset/shot step passes when
  any approved product for that step exists, or for a named product when the gate sets `product`. What is
  **representable today**: gate `product`, recipe `output`/`--recipe`, ARK media kinds. What is **not yet
  CLI-configurable**: breakdown-batch expansion only creates the fixed asset/shot template steps — adding an
  extra visualization row (e.g. `shot:…:animatic`) currently needs a template version (or a future
  batch `extra_steps` field / `qm add` verb; see §7b open items). No ARK schema change is needed for
  existing media kinds; a genuinely new media/scope contract would be an ARK spec change (v2 scope).
- **Book language:** describe the step as "pre-render visualization" in prose/descriptions; the current
  template's `desc` says "prerender visual (keyframes)" as today's instance, not a limit.

## 7. Out of scope / boundaries

- No file naming/hygiene rules (ARK owns them).
- No steps/scheduling/progress tracking (QM owns it; the book only reports approval status that QM gates on).
- No asset bytes or deliverables (ARK owns them; the book links by productRef + sha256).

## 7b. Built in v0.1.1 (what exists now)

- **Store:** `<ark_root>/truthbook/` — `truthbook.json` (meta: schema 1.0, house pin {id, version, sha256},
  soul/canon/rules versions), `soul.md`, `canon.yml`, `rules.yml`, `refs.yml`,
  `intake/{kickoff,questionnaire,answers}.md`, `proposals/p-NNNN.yml`, `breakdowns/p-NNNN.yml` (approved
  batches + `qm_apply`), `truthbook.events.jsonl`, and `_house/` (immutable pinned copy of the studio house
  pack). `init` never replaces an existing pin; `tb pin --upgrade` is the explicit upgrade path; `doctor`
  verifies pin version + sha256 (and soul sha vs approval, duplicate canon ids, proposal readability).
  Approval records carry `approved_at` + `approved_by: director` (the operating convention — this is a
  local single-operator tool, not an authentication system).
- **CLI (`truthbook/tb.py`):** `init`, `pin [--upgrade]`, `intake`, `propose <soul|fact|rule|breakdown>`,
  `approve`, `reject`, `apply <pid>` (retry a failed batch apply), `status`, `show`, `compile`, `lint`, `log`,
  `doctor`; `--json` on status/log/doctor/compile/lint; exit 0/1/2. Agents propose; only `approve` writes
  canon/soul/rules/breakdowns; rejected proposals stay rejected.
- **House pack (`house/` at the studio repo root, copied to `_house`):** `rules.yml` (10 studio rules;
  `house.video.no-music` checks the full prompt), `profiles/` (`flux-3-klein`, `flux-2-klein`,
  `gpt-image-2`, `minimax-h3`, `ltx25`), `recipes/` (`still-sketch`, `still-edit`, `still-final`,
  `motion-lipsync`, `motion-animate`; each has `version`, `output`, `continuity` slot), `flow.yml`
  (baseline production flow — descriptive only; QM's template is versioned in `qm.py`/QM SPEC §5),
  `house.json` (id `house`, version `0.1.3`).
- **Compile + lint:** `tb compile --step S [--model P] [--recipe R | --output still|clip] [--asset ID |
  --shot SQ/SH] --brief ... [--slot k=v]` accepts recipe step keys or QM step ids; canon wins over
  brief/`--slot` for palette/style/scale; negatives + continuity merge canon-first; scope-filtered canon;
  recipes consume `continuity`; lint checks forbidden terms (house + project override + profile + canon
  bans; rule `region` body|full) and required negatives; provenance includes house, profile@version,
  recipe@version, canon version, project-rules version, rule ids, context, output, lint (human output
  prints output + lint status; `--json` returns output, lint_ok, lint_errors plus nested lint); compile event logs the
  same fields. Dry run only — no render, no spend.
- **QM integration:** `qm expand --batch truthbook/breakdowns/p-NNNN.yml` (approved batch required; project +
  script-revision bound; validated; add-only reconciliation merging missing `needs`, union of scene assets
  per shot; marks `qm_apply: applied`); `tb approve` attempts it automatically (failure → exit 1,
  `apply_status: failed`, retry `tb apply`); gate `truthbook-approved` (`soul` | `canon` | `breakdown`;
  breakdown requires an applied batch — not `not-needed`; full projected rows + edges rechecked).
- **Tests:** `truthbook/tests/test_tb.py` — 31/31; `quartermaster/tests/test_qm.py` — 26/26.
- **Open items (not built, optional/next):** studio.lucasai.fyi views/forms/tabs (issue #7); ARK
  placeholder creation from a batch (crew does it by hand; now specified in §6); per-asset sheet entries as
  truthbook facts (sheets live in ARK asset records); linking truthbook provenance onto ARK run receipts;
  breakdown-batch `extra_steps` / `qm add` for extra visualization rows (currently template-version work).

## 8. Maintenance (ADR 0003)

Versioned store with schema_version + migrations; atomic writes; `doctor`; append-only change log; proposals
distinct from accepted canon; tests on fixtures.
