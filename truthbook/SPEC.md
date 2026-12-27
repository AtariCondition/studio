# TRUTHBOOK — specification

Status: **v0.1 built** (2026-12-27; core CLI/store/house pack/compile+lint, 16/16 tests); concept agreed at v0.2.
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
(proposed → canon → retired), `source` (run/asset/lesson), `evidence`, dates.

- **Scopes / layering:** studio-wide house rules (all projects) → model profiles (per model/provider: known
  quirks, prompt syntax, what confuses it) → department/step rules (props, lighting, character sheets,
  motion…) → project overrides (this film's canon). `compile prompt` applies the layers in order and the
  lint checks the result.
- **Enforcement kinds:**
  - `forbid_terms`: e.g. motion/video prompts never contain music/score/soundtrack/song; no text in image.
  - `needs`/`caps`: one physical prop beat per clip; max N characters per frame.
  - `recipe`: slot template (prompt skeleton) per step/model; model-specific prompt optimization lives here.
  - `pose` / `staging`: "for <model>, choose poses that won't confuse it" (e.g. crossed arms, hands near
    face, profile-only turns) — guidance the agent checks when writing the prompt or picking a keyframe.
  - `must` / `prefer` notes the agent must respect when drafting prompts.
- **Model specificity is first-class:** each model has a profile (prompt style, negative syntax, limits,
  pose/staging pitfalls, audio behaviour). Prompt recipes are keyed by model + step.
- **Emergent rules:** agents/workers propose rules from experience — e.g. after a failed clip, a proposal
  "for <model> avoid <X>: observed on <asset>, <evidence>". Proposals are reviewed; approval makes a new
  version. Rejected stays rejected. The director sees proposals in the book; routine rules are backstage.
- **Prompt provenance:** every prompt sent to a model records the truthbook rule versions + model profile
  version used, so changing a rule is deliberate and old outputs stay reproducible.

## 6. Breakdown → plan expansion (QM + ARK)

After the script is approved, a **breakdown pass** turns prose into structured production facts:
- "Jill is going to her sister Megan's house" → characters `jill`, `megan`; location `megans-house`; scene
  `s01`; props/wardrobe questions; TRUTHBOOK entries seeded (descriptions, relationships).
- ARK gets asset records/placeholders; QM gets steps with `needs` edges so the board shows the dependencies
  (asset:jill:sheet, asset:megan:sheet, location:megans-house:design → shot:s01/s01:visual).
- **Batch proposals:** the breakdown output lands as a reviewable batch (what was inferred, what is new,
  what changed) — approved together, then QM expands and ARK placeholders are created. No silent plan growth;
  further passes as the project moves (new scene → new batch).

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

- **Recipes and profiles are keyed by output type, not by step name.** A recipe declares the media it
  produces (`output: still | clip | frameset | sheet …`) and the model profile declares its `kind`
  (image/video/frameset). Supporting a new viz type = adding a profile + recipe for that step
  (e.g. a `motion-animatic` recipe used on a `visual` step); `compile`/`lint` and provenance work unchanged.
- **ARK already carries any media type.** `visual`/`design` publishes hold images, video, or framesets, and
  approval is registry/hash-based whatever the payload is. Alternate visualization types are separate
  **products** (e.g. `visual/storyboard` vs `visual/animatic`), never versions of each other.
- **QM gates stay media-agnostic.** `ark-approved` on an asset/shot step passes when any approved product
  for that step exists; a template/batch can add a distinct step (e.g. `shot:…:animatic`, optional or
  required) when the production adopts a new type. No schema change required.
- **Book language:** describe the step as "pre-render visualization" in prose/descriptions; the current
  template's `desc` says "storyboard / keyframes" as today's instance, not a limit.

## 7. Out of scope / boundaries

- No file naming/hygiene rules (ARK owns them).
- No steps/scheduling/progress tracking (QM owns it; the book only reports approval status that QM gates on).
- No asset bytes or deliverables (ARK owns them; the book links by productRef + sha256).

## 7b. Built in v0.1 (what exists now)

- **Store:** `<ark_root>/truthbook/` — `truthbook.json` (meta: schema 1.0, house pin, soul/canon/rules versions),
  `soul.md`, `canon.yml`, `rules.yml`, `refs.yml`, `intake/{kickoff,questionnaire,answers}.md`,
  `proposals/p-NNNN.yml`, `breakdowns/p-NNNN.yml` (approved batches), `truthbook.events.jsonl`, and
  `_house/` (pinned copy of the studio house pack at init — projects are self-contained/reproducible).
- **CLI (`truthbook/tb.py`):** `init`, `intake`, `propose <soul|fact|rule|breakdown>`, `approve`, `reject`,
  `status`, `show`, `compile`, `lint`, `log`, `doctor`; `--json` on status/log/doctor/compile/lint; exit 0/1/2.
  Agents propose; only `approve` writes canon/soul/rules/breakdowns; rejected proposals stay rejected.
- **House pack (`house/` at the studio repo root, copied to `_house`):** `rules.yml` (10 studio rules), `profiles/`
  (`flux-3-klein`, `flux-2-klein`, `gpt-image-2`, `minimax-h3`, `ltx25`), `recipes/` (`still-sketch`,
  `still-edit`, `still-final`, `motion-lipsync`, `motion-animate`), `flow.yml` (baseline production flow
  assumptions), `house.json` (id `house`, version `0.1.0`).
- **Compile + lint:** `tb compile --step S [--model P] [--asset ID | --shot SQ/SH] --brief ...` fills a recipe
  with brief + canon (palette/style/scale/ban terms) + ARK asset record/shot brief, lints forbidden terms
  (house + project + profile + canon bans) and required negatives, and prints provenance (profile, recipe,
  house, canon version, rule ids). Dry run only — it does not render or spend money.
- **QM integration:** `qm expand --batch truthbook/breakdowns/p-NNNN.yml` adds asset/scene/shot steps + `needs`
  edges (shot visual needs the scene assets' sheet+design); `tb approve` of a breakdown auto-expands an
  existing QM board; new gate kind `truthbook-approved` (`what`: soul | canon | breakdown).
- **Tests:** `truthbook/tests/test_tb.py` — 16/16; `quartermaster/tests/test_qm.py` — 18/18.
- **Optional enhancement, not built:** studio.lucasai.fyi views/forms/tabs (issue #7), intake rendered as a
  web form, inline chat widgets; per-asset sheet facts in truthbook; ARK placeholder creation from a batch
  (crew does it by hand now); prompt provenance stored on run receipts. None of these are required to use
  the core.

## 8. Maintenance (ADR 0003)

Versioned store with schema_version + migrations; atomic writes; `doctor`; append-only change log; proposals
distinct from accepted canon; tests on fixtures.
