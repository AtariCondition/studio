# Decision memo — Studio Production Method v1

**Lock the production breakdown and publish contract after an Ava pilot. Do not lock a folder tree around today’s Sogni workflow.** Keep the draft’s typed assets, immutable keepers and plugin gates. Replace beat-based media filing, hand-maintained Markdown/JSON twins and `stills/review/` with a script breakdown, shot-based production and consistent `work`/`publish` boundaries.

## 1. Make the breakdown the master guide

The **script breakdown** is the showrunner’s master index: each script scene lists its cast, props, locations, dialogue cues and department requirements, with links to the shots that realize it. The **stripboard** is a scheduling view of that breakdown, not the file system or source of truth. The **shot list** is the production view: `sequence → shot → task/step → product → version`. Department views are queries over tasks and requirements, not copies of the assets. Start with a filtered list of required work and its approved inputs; add scheduling only when it helps.

Scenes and beats describe the story; shots describe the planned editorial units. A scene may span sequences; a shot may cover several beats or draw from more than one scene. A render clip is not automatically a shot: alternate generations or component clips can feed the same shot until editorial splits it. Keep editorial order explicit, never inferred from IDs. This is a studio convention, not an industry standard. It follows the supplied ShotGrid Toolkit and AYON examples for shot/task and publish organization, MovieLabs for entity separation, and VFX ETC/MovieLabs and VES for naming and handoff principles.

## 2. Lock this layout and grammar

```text
<project>/
  project.json                    # schema version, project ID, format, entry points
  project.md                      # logline, look bible, creative non-negotiables
  writing/script/v001/script.md   # immutable script revision cited by the breakdown
  breakdown.json                  # scene/cue requirements and shot links
  assets/<asset>/asset.json       # identity, labels, use/rights and product index
  assets/<asset>/{work,publish}/…
  sequences/<seq>/shots/<shot>/shot.json
  sequences/<seq>/shots/<shot>/{work,publish}/…
  editorial/                      # timeline, selects, conform and show masters
  registries/                     # existing verdicts.json, cast.json, drafts.json
  deliverables/<package>/v001/    # frozen recipient-specific delivery + manifest
```

Use `work/<step>/<run-id>/` for candidates and job receipts; protect completed receipts from overwrite, but let scratch media expire. Publish into `publish/<step>/<product>/vNNN/` with the payload(s) and a `manifest.json`. One manifest declares payload roles, checksums and exact published dependencies. Only approved, immutable packages enter `publish`; stage and validate before promotion. No published dependency on `work/`, a floating alias or an API download URL.

- **IDs:** `sqDDD`, `scDDD`, and `shDDDD` (`D` = ASCII digit), e.g. `sq010`, `sc010`, `sh0020`; sequences and scenes are project-scoped, shots sequence-scoped. Optional beats like `bt010` are scene-scoped annotations. IDs survive reordering; add records instead of renumbering. Assets use typed slugs: `chr-ava`, `prp-saturn97`, `loc-coast-road`. Keep the human display name separately. Paths in manifests are project-relative; cross-project identity includes the project ID.
- **Payload stems:** `<seq>_<shot>_<step>_<product>_vNNN` for shots; `<asset>_<step>_<product>_vNNN` for reusable assets. Examples: `sq010_sh0020_motion_picture_v001.mov`, `sq010_sh0020_sound_dialogue-padded_v001.wav`, `chr-ava_design_look-90s-skater_v001.png`. Use lowercase ASCII; underscores separate fields, hyphens separate words inside a token. Reserve `.<frame:06d>` before the extension for numbered image sequences. Begin with steps `design`, `voice`, `visual`, `motion`, `sound`, `edit`; product labels must be registered for their step.
- **Versions:** `v001`–`v999`, monotonically allocated per scope/step/product, never reused; fail rather than wrap (widen only by schema revision). A retry gets a run ID, not a publish version. Classic and 90s-skater are separate look products, not successive versions. Model, quality, approval and `hero`/current selection are metadata. Retain superseded versions for pinned dependencies; distinguish supersession from rejection or revocation, which blocks new use. Resolve aliases once at submission and pin versions and hashes; never pick the newest filename.

## 3. Give agents one authoritative read path

1. Read `project.json` for the schema, show format (frame rate, raster, color space, audio rate) and registry locations; read `project.md` for creative intent. Follow `breakdown.json` to the exact script revision, scenes/cues, required assets and target shots. The script owns authored dialogue; if structured cue text is needed, derive it from that cited revision rather than edit a second copy.
2. Read the target `shot.json`: creative brief or prose link, scene/beat references, planned length, handles, task/step and acceptance checks, semantic input roles, and explicit continuity choices (e.g. Ava’s 90s-skater look for this shot). Structure IDs, statuses, versions, roles, ordering, dependency links and timing; let performance and visual intent remain prose. Use rational frame rate, integer shot-relative frames (including keyframes), and a declared audio sample rate. Convert to API seconds or samples in the adapter with a documented rounding rule.
3. Resolve assets and current selects through existing plugin registries, validate the role and exact version, then check verdicts by hash. A hash establishes byte identity and the block verdict, not whether those bytes suit this shot. Fail closed on missing, conflicting or rejected inputs; agents must not discover approvals by walking folders. Treat **approval** and **selected for this use** as different decisions.
4. Compile the prompt from the brief and approved descriptive material, not filenames or IDs. Put reusable, versioned recipes in a small studio template library, not a `prompts/` department or `scene.json`. Store the exact submitted prompt and job receipt beside the run: workflow/recipe version, provider/model/mode, parameters and seed if exposed, ordered reference slots, frame positions, exact padded WAV and audio offsets, job ID and reported cost if available. Carry the needed provenance into the publish manifest; pin the script revision and keep a snapshot of the shot brief and breakdown inputs used. Retain the actual media. A cloud receipt is not a promise of deterministic rerendering, and a recipe cannot override approval, model-change or spend gates.

## 4. Keep v1 small; preserve what a bigger show needs

One filesystem, JSON schemas, a resolver/validator and atomic registry writes are enough. No asset-management server, folder per department, or manually synced Markdown dashboard. Keep assets project-local by default; import a rights-cleared, immutable shared-library release when it’s useful, recording its source/version and retaining a project-controlled snapshot. Never let a later shared-library edit alter an old shot. Budget for disk headroom; prune expired scratch and back up selected source media, script, manifests, registries, timeline and packages off-VPS. The plugin’s keeper path must resolve to the published payload or a verified durable equivalent, not a second independently curated truth.

A delivery is a **commissioned package**, not a dump of a sequence directory. Freeze the approved edit and exact source versions; package contracted masters, audio stems/captions and any source or rights materials required by the agreement. Include a readable README and a machine file list with format metadata and checksums. Keep internal prompts, rejected media and operator paths out unless specifically agreed. Archive an editable timeline/conform and selected source plates/audio internally so a higher-model refactor or feature expansion does not depend on reproducing an API job.

## 5. Lock only after these pilot checks pass

- **Identity and continuity:** Migrate the Ava scene without losing either look or its bindings. Insert/reorder a shot without renaming media; switch the selected look without changing an older published shot’s pinned inputs. Validate schema, path grammar and dangling refs from a clean checkout/copy.
- **Plugins and timing:** Resolve the approved assets, block a rejected hash even under a new path, and reject an unapproved model switch or unarmed spend. Verify prompt-to-slot order, keyframe timing, frame count, and padded dialogue length/offset against the rendered media. Dry-run a different video recipe on the same shot without schema or shot-ID changes.
- **Publish and restore:** Simulate interrupted or concurrent promotion; get no partial publish, reused version or inconsistent registry pointer. Remove scratch, restore on a different root without cloud access, and verify the frozen timeline/package, checksums, playback, channel layout and contract-specific specs. Record actual disk and credit usage. Until this passes, v1 is a recommendation, not a migration or a validated integration.
