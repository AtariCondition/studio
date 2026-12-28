# Studio Production Method — Standard v1.0

Status: **Draft v1.0** — normative reference for the studio; lock (per §14) after the pilot
checklist passes on a real production.
Owner: Jay (director). Maintainer: Hermes agents. Licence: internal studio standard.
Machine companion: `schemas/*.schema.json` (JSON Schema 2020-12), `seeds/` (empty valid
registries), `validate.py` (reference validator), `verify_delivery.py` (studio-side recipient check),
`examples/` (worked example + regression tests).

---

## 1. Purpose, status, conformance

This standard defines how a production is organised on disk for a studio whose crew is AI agents
directed by one human. It is derived from established production practice (script breakdown,
sequence/shot production units, work vs publish, versioned immutable assets; §15). **Metadata
documents are human-readable and machine-parsable; media payloads are binaries named by rule.**

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are interpreted as in RFC 2119.

**Conformance levels** — the level is always stated explicitly and required by the CLI
(`validate.py <root> --level L1|L2`; there is no default):

| Level | Requires |
|---|---|
| **L1 Core** | `project.json`, non-empty `project.md`, the current script revision file, `breakdown.json`, `assets/`, `sequences/…/shots/`, all three canonical registries (valid), conformance of every publish package and run receipt present. |
| **L2 Full** | L1 + a declared, resolvable editorial timeline in `project.json` that contains at least one pinned clip + at least one complete, valid delivery package. Deliveries present are always validated regardless of level. |

A project conforms when `validate.py <root> --level L1|L2` reports **0 errors**. Warnings are
advisory. `schemas/` is normative for every JSON document; `schema_version` is `"1.0"`. Additive
*optional* fields keep `"1.0"` (consumers MUST ignore unknown fields); renamed/removed fields or
semantic changes require `"2.0"` with a migration note.

---

## 2. Scope and design principles

Covers identifiers, directory anatomy, naming grammar, steps/products/versions, work and publish
areas, manifests, registries, production documents, the agent operating procedure, delivery
packages. Does not cover creative writing, model choice, pricing or provider APIs.

1. **`breakdown.json` is the showrunner's master guide** — every scene, cue, department
   requirement and asset requirement in one place, linked to its shots.
2. **Shots are the units of media production** (`sequence → shot → step → product → version`).
   Scenes and beats are story units, never media units. Editorial order is the timeline's;
   `shot.editorial_order` is a planning hint only.
3. Assets are typed, immutable, versioned and **referenced, never copied** into shots.
4. **Work is mutable and disposable; publish is immutable and durable.**
5. **Revision, approval, selection are separate facts**: revision = version number; approval =
   verdict registry by content hash; selection = pinned reference (version + payload role + sha256).
6. Creative intent (brief/prose) is separate from the executable recipe (versioned recipe id) and
   from the receipt (exact prompt, params, inputs, outputs, hashes).
7. **Portable**: provider/model names appear only as provenance metadata, never in identifiers,
   file names or paths.
8. A delivery is a **frozen commissioned package**, never a directory dump.

---

## 3. Entity model

| Entity | Meaning | Location |
|---|---|---|
| Project | A production (`project_id` = root folder name by convention) | root; `project.json`, `project.md` |
| Script revision (`vNNN`) | Immutable script; owns dialogue text | `writing/script/vNNN/script.md` |
| Scene (`scNNN`) | Story unit + requirements | `breakdown.json` |
| Cue (`cuNNN`) | Dialogue cue; speaker is a `chr-…` asset id or null | `breakdown.json` |
| Beat (`btNNN`) | Optional scene-scoped story-beat annotation, not a media unit | `breakdown.json` |
| Sequence (`sqNNN`) | Production grouping | `sequences/sqNNN/` |
| Shot (`shNNNN`) | Planned editorial media unit; **sequence-scoped** identity `(sequence_id, shot_id)` | `sequences/sqNNN/shots/shNNNN/shot.json` |
| Asset (`chr-|prp-|loc-|fx-slug`) | Reusable object (type = id prefix) | `assets/<asset_id>/asset.json` |
| Step | `design`, `voice`, `visual`, `motion`, `sound`, `edit` | enum |
| Product | Named output of a step; one continuous lineage per label | `publish/<step>/<product>/vNNN/` |
| Version (`v001`…`v999`) | Monotonic revision of (scope, step, product) | path segment |
| Run (`r-xxxxxxxx`) | One generation attempt + receipt | `work/<step>/<run_id>/` |
| Publish package | Immutable approved version: payload(s) + `manifest.json` | `publish/<step>/<product>/vNNN/` |
| Registry | Approval / cast / draft-model truth | `registries/{verdicts,cast,drafts}.json` |
| Delivery package | Frozen, contract-scoped hand-off | `deliverables/<package_id>/vNNN/` |

---

## 4. Identifiers and pinned references

| ID | Pattern | Uniqueness scope |
|---|---|---|
| `project_id` | `^[a-z][a-z0-9-]{2,31}$` | global |
| `sequence_id` | `^sq[0-9]{3}$` | project |
| `scene_id` | `^sc[0-9]{3}$` | project |
| `shot_id` | `^sh[0-9]{4}$` | **within its sequence** — same id may exist in another sequence; references carry `(sequence_id, shot_id)` |
| `beat_id` | `^bt[0-9]{3}$` | within its scene — references carry `(scene_id, beat_id)` |
| `cue_id` | `^cu[0-9]{3}$` | within its scene |
| `asset_id` | `^(chr\|prp\|loc\|fx)-[a-z0-9-]+$` | project; prefix MUST equal `type` in `asset.json` |
| `step` | enum (§3) | — |
| `product` | `^[a-z][a-z0-9-]{0,31}$` | per (scope, step); optional allowlist `project.json.products` |
| `version` | `^v(00[1-9]\|0[1-9][0-9]\|[1-9][0-9]{2})$` (`v001`–`v999`, never `v000`) | per (scope, step, product) |
| `run_id` | `^r-[0-9a-f]{8}$` | **project-wide**, unique across all runs |
| `package_id` | `^[a-z0-9][a-z0-9-]{1,47}$` | project |
| payload role | `primary` \| `preview` \| `thumb` \| `aux` | exactly one `primary` per package; every role used at most once per package (unambiguous selection) |

Rules:
- IDs are stable; records are **added, not renumbered**; an ID is never reused. Retiring a scene,
  shot or asset = set `"retired": true` on its record (the record and id remain).
- Identifiers MUST NOT encode status, model, quality, provider, prompt, date or verdict.
- Cross-project identity = `project_id` + local id. Display names are metadata.
- **Product references** (`productRef`) are scope-conditioned:
  `{"scope":"asset","asset_id","step","product","version"}` or
  `{"scope":"shot","sequence_id","shot_id","step","product","version"}`; the wrong scope's ids are
  forbidden by schema.
- **Pinned reference (pin)** = `{ref (productRef), payload_role? (default "primary"), sha256}`,
  where `sha256` is the hash of **the payload actually consumed**. Every resolved input must both
  match the pin and hold an `approved` verdict **for that selected payload's hash** — gating the
  package primary alone is never sufficient (a preview or aux payload can be revoked on its own).

---

## 5. Directory anatomy

```
<project_root>/
  project.json
  project.md                                   # REQUIRED (L1), non-empty creative bible
  writing/script/vNNN/script.md
  breakdown.json
  assets/<asset_id>/
      asset.json
      asset.md                                 # optional sheet (asset.json "sheet")
      work/<step>/<run_id>/{run.json, outputs…}
      publish/<step>/<product>/vNNN/{manifest.json, payloads…}
  sequences/<sequence_id>/shots/<shot_id>/
      shot.json
      brief.md                                 # optional (shot.json brief.md)
      work/<step>/<run_id>/{run.json, outputs…}
      publish/<step>/<product>/vNNN/{manifest.json, payloads…}
  editorial/                                   # timeline of record (e.g. timeline.otio); required for L2
  registries/verdicts.json · cast.json · drafts.json      # canonical, fixed paths
  deliverables/<package_id>/vNNN/{delivery.json, README.md, listed contents…}
```

- Registry paths are canonical and fixed (`registries/verdicts.json`, `cast.json`,
  `drafts.json`) and are read at those paths whether or not `entries.registries` is written;
  `entries.registries`, if present, MUST equal the defaults — a **partial canonical map is
  allowed** (any subset of the three keys; each listed key MUST equal its canonical default).
  Extra registries:
  `project.json.entries.extra_registries` (`slug → registries/<slug>.json`).
- `work/` is disposable scratch; everything else durable. The validator walks every work-tree
  level and the publish trees directly: unexpected files/folders, nested directories inside a
  run directory are errors. Dot-entry policy differs by tree: **publish/ trees allow only
  `.staging-*`, `.lock` and `.burned`** (§9) — any other dot entry is an error; **work trees
  allow no dot entries at all** (at the work/ level, the step level or inside a run directory).
  Publish packages and run directories must have a complete inventory (undeclared files,
  sub-directories and stray dot entries are errors) and the frames manifest is schema-checked
  (`frames.schema.json`, plain lowercase frame filenames).
- **Publish package inventory is complete**: every file inside a package directory is either
  `manifest.json`, a declared payload, or a frame file declared in that package's frameset
  manifest. Undeclared files are errors.
- Assets are project-local. Shared-library artefacts enter only as immutable publishes with
  **imported provenance** (§9): origin, origin version, rights, and the sha256 of the exact
  imported bytes (bit-identical in v1). Later library edits MUST NOT change a package.
- No file may be named after a provider, model, prompt, verdict or "latest".

---

## 6. File naming grammar

**Publish payloads** (`publish/<step>/<product>/vNNN/`):

```
shot scope : <sequence_id>_<shot_id>_<step>_<product>_v<NNN>.<ext>              (primary)
asset scope: <asset_id>_<step>_<product>_v<NNN>.<ext>                         (primary)
aux        : <stem>_v<NNN>_<tag>.<ext>   tag ∈ {preview, thumb, aux}          (role = tag)
frameset   : <stem>_v<NNN>_frames.json                                         (role = primary,
             frames  : <stem>_v<NNN>.<frame:06d>.<ext>   listed in the frames manifest, same dir)
```

- Primary = the file named exactly as above (or the frames manifest when `media.kind="frameset"`).
  Aux = `<stem>_v<NNN>_<role>.<ext>` with `role ∈ {preview,thumb,aux}`; aux tags never combine
  and framesets never carry aux tags. Roles are unique per package (one primary, at most one of
  each aux role).
- **Frameset**: payload `path`/`sha256`/`bytes` are those of the frames manifest JSON
  `{"frames":[{"path":"<frame file>","sha256":"…","bytes":N},…]}` — schema-checked by
  `frames.schema.json` (integer bytes, 64-hex sha256, plain filename). `media.kind="frameset"`
  and a required `media.frames` integer ≥ 1 equal to the count listed; every frame is a plain
  filename in the package dir matching `<stem>_v<NNN>.<6 digits>.<ext>`; the numbered frame
  files present in the directory MUST equal the listed set. Pinning a frameset = pin the frames
  manifest hash (role `primary`), which transitively fixes every frame. **Republish:** promoting a
  frameset to a new version re-versions every frame file and the paths embedded in the frames manifest, so
  the frames manifest bytes (the primary hash) change; the new hash needs its own approved verdict and
  matching provenance — an old approval/verdict is never carried to a new primary hash.
- Lowercase ASCII; `_` between fields; `-` inside tokens; `.` only before extension/frame digits;
  extension lowercase (`[a-z0-9]+`). No spaces, `..`, URLs or absolute paths; path < 255 chars;
  payloads live directly in the package/run directory. Duplicate payload paths are errors.
- **Work outputs** (`work/<step>/<run_id>/`) are scratch, not versions, and the validator
  enforces their grammar: `<scope-stem>_<run_id>[_<label>].<ext>` where scope-stem is
  `<sequence_id>_<shot_id>_<step>_<product>` or `<asset_id>_<step>_<product>` (product included
  when the receipt declares one); `label` lowercase `[a-z0-9]+`; no `vNNN` token. Outputs are
  plain files (no sub-directories). `outputs[].path` in the receipt must name them accordingly.
- Names MUST NOT encode approval, rejection, model, quality tier or "hero".

---

## 7. Steps, products, versions, selection, approval

- **Steps**: `design` (looks, sheets, refs), `voice` (voice identity/takes), `visual` (stills,
  first frames, keyframe stills, framesets), `motion` (animated clips), `sound` (foley, mixes,
  padded dialogue beds), `edit` (cuts, masters). Only these six exist.
- **Products**: open label set; one continuous lineage per label. Alternative designs are
  separate products (`look-classic` vs `look-90s-skater`), never versions of each other. If
  `project.json.products` exists (step → labels), publishers MUST use a listed label **and MUST
  NOT use a step absent from the map** (omitted step = denied).
- **Versions**: monotonic per (scope, step, product), `v001…`; never reused, never edited, never
  wrapped. Retries are new runs, not new versions.
- **Selection** is pinned everywhere: shot inputs, manifest dependencies, provenance inputs,
  receipt inputs, cast bindings, drafts refs, delivery source pins — each with version, payload
  role and sha256; nothing resolves to "latest".
- **Approval gate (binding)**: the verdict entry for **the hash of the payload actually
  selected** must be `approved`. For a package itself that is its primary payload; for any
  consumer it is the selected role's payload. A manifest `approval` block is historical evidence
  only: if present, its `primary_sha256` MUST equal the computed primary payload hash, and it
  never substitutes for the registry. Rejected or revoked hashes MUST NOT be used for new
  consumption, regardless of path.
- **New use vs historical integrity**: new consumption requires approved verdicts. A package
  whose verdict later becomes rejected/revoked stays **restorable as history** — its checksums
  must still verify. `validate.py --historical` downgrades verdict-gating findings (empty
  registry, rejected, revoked, missing keeper verdicts) to **warnings**, and only those;
  integrity, schema, identity and reference errors stay errors.
- **Status** lives only in the registry (approved | rejected | revoked); never in names,
  folders, or file existence. Supersession is just "a later version exists".

---

## 8. Work area, run receipts, provenance

`…/work/<step>/<run_id>/run.json` (`run-receipt.schema.json`) is the receipt of one attempt.
Required: `schema_version`, `run_id`, `created`, `scope`, scope ids (`asset_id` or
`sequence_id`+`shot_id`; MUST match the folder path; both scopes never mixed), `step` (MUST match
folder), optional `product`, `status` (`completed|failed|partial`), `provider`, `model`, `mode`,
`recipe{id,version}`, `prompt` (exact submitted text), `params`, `inputs[]`, `outputs[]`.
Optional: `seed`, `timing`, `workflow_id`, `job_id`, `cost_reported`, `notes`.

- `inputs[]`: `{role, sha256, slot_index}` are REQUIRED for every input (schema-enforced in both
  the receipt and the manifest provenance). Optional: `ref` (a productRef), `payload_role`
  (default `primary`), `path`. **Two forms**: an input backed by a published product MUST carry
  `ref` and resolve with matching payload role + sha256 (a *published pin*); an input with no
  publish behind it is *hash-only* and carries `sha256` (+ `slot_index`) without `ref`.
  `slot_index` is a negative integer, per modality: image slots −1, −2 … in the order sent to
  the model; audio slots separately indexed −1, −2 …. `0` or positive is rejected.
- `outputs[]`: `{path, sha256, bytes, kind}` — plain file name in the run dir per §6 grammar.
  The run directory inventory must be complete: its files are `run.json` plus exactly the
  declared outputs (undeclared files, dot entries and sub-directories are errors).
- `timing` (MUST be present whenever outputs include `video`, `audio` or `frameset`; SHOULD
  otherwise): `frame_rate` (rational), `frames`, `duration_sec`, `audio_offset_sec`,
  `sample_rate`, `rounding` — the conversion rule applied. The validator requires appropriate
  fields: for `video`/`frameset` outputs a positive rational `frame_rate` and integer
  `frames > 0`; for `audio` outputs `sample_rate > 0` or `duration_sec > 0` (an empty `{}`
  timing block is rejected).
- **Parameters are copied verbatim**: the manifest's `provenance.params` MUST equal the run
  receipt's `params` (same keys and values — no re-typing, no dropped colour/rate/filter
  fields). While the run receipt still exists under `work/`, the validator indexes receipts by
  project-wide `run_id` and compares: the receipt must be the run of the same scope/step
  location and declare the same scope ids and (when declared) product; `recipe`, `prompt`,
  `params`, `provider`, `model`, `mode`, `inputs` and (when the receipt has a timing block)
  `timing` must be **type-strict identical** (24 ≠ 24.0, True ≠ 1 — no coercion), and the
  published primary payload's sha256 must be among the receipt's declared outputs. After
  scratch deletion the manifest must still stand alone — its `provenance.timing` is validated
  against the payload media kind (video/frameset: rational `frame_rate` + integer
  `frames > 0`; audio: `sample_rate`/`duration_sec`) without reference to any receipt. When a
  receipt has no timing block (untimed outputs such as stills), the manifest's required
  `provenance.timing` is supplied by the publisher (e.g. `{"rounding":"n/a (still)"}`) and is
  checked only against the media-kind rules above. Generated-only checks (receipt comparison,
  draft gate, timing) apply solely to generated provenance: an `imported` provenance MUST NOT
  carry `run_id` or `draft_pair`.
- **Draft evidence is mandatory for generated motion publishes**: every generated publish with
  `step: "motion"` MUST carry `provenance.draft_pair` — omitting the block is an error, so the
  draft→final model gate cannot be skipped by leaving the evidence out.
- **Retention / what survives scratch deletion**: `work/` is deletable at any time; `run.json`
  lives as long as its outputs exist. Anything needed later MUST be carried into the publish
  manifest's `provenance` at promotion: for a generated publish, required are `script_revision`,
  `run_id`, `recipe{id,version}`, `prompt`, `params`, `provider`, `model`, `mode`, `timing`, and
  `inputs[]` (exact consumed inputs incl. role, payload_role, sha256, slot_index, ref). Optional
  `brief_sha256`, `breakdown_sha256`, `shot_brief_snapshot`, and `draft_pair` (below). After
  scratch cleanup the publish is self-describing; do not rely on re-running a cloud job.
- **Draft gate evidence**: a publish MAY carry `provenance.draft_pair{still_sha256, audio_sha256,
  model, family}`. The pair MUST bind to the actual consumed inputs — both hashes MUST appear
  among the manifest's `provenance.inputs[].sha256`. When present the validator also requires:
  the matching entry in `registries/drafts.json` (same pair, model, family); a **non-empty**
  `project.json.model_families` map; the drafts entry's `family` defined in that map with the
  draft `model` listed under it; the publish `model` mapped to exactly one family; and
  same-family equality — otherwise an `approved_model_switch` record on that drafts entry with
  `to_model` = the publish model and `family_change: true`. Publishers MUST consult the drafts
  registry and the model-family map before a final render and fail closed when the record or the
  mapping is missing or ambiguous.

---

## 9. Publish packages and the single atomic promotion

`…/publish/<step>/<product>/vNNN/` holds `manifest.json` (`publish-manifest.schema.json`) and
payloads (§6). Manifest required: `schema_version`, `project_id` (= `project.json`), `scope`,
scope ids matching the folder and unmixed, `step`/`product`/`version` matching the folder,
`created`, `payloads[]` (`path`, `role`, `sha256`, `bytes`, `mime`, `media{kind,…}`; kinds
`image|video|audio|text|data|frameset`), `dependencies[]`, `provenance`. Optional `created_by`,
`approval`.

**`dependencies[]`** — each `{ref, payload_role? (default "primary"), sha256}`; `sha256` is the
hash of the consumed payload of the referenced package. The ref MUST resolve and the selected
payload MUST match the pin and hold an approved verdict. Dependencies MUST NOT reference `work/`,
aliases, "latest", absolute paths or URLs; self-dependency and cycles are forbidden.
**Published pins in `provenance.inputs` are part of the dependency graph**: every provenance
input that carries a `ref` MUST also appear in `dependencies` with the same
`(ref, payload_role, sha256)` triple (a provenance pin without a matching dependency is an
error), and the validator adds each such pin as a graph edge, so a cycle through provenance
inputs is rejected exactly like one through `dependencies`.

**`provenance`** — `oneOf` two shapes:
1. *Generated* (required: `script_revision`, `run_id`, `recipe`, `prompt`, `params`, `provider`,
   `model`, `mode`, `timing`, `inputs[]`; optional `draft_pair`, `brief_sha256`,
   `breakdown_sha256`, `shot_brief_snapshot`).
2. *Imported / manual*: `script_revision` + `imported{origin, origin_version, sha256, rights,
   notes?}`; the imported `sha256` MUST equal the primary payload sha256 (bit-identical import;
   transformations are new publishes, not imports).

`script_revision` (both shapes) MUST name an existing `writing/script/<rev>/script.md`.
`approval` (optional, historical): `{status:"approved", primary_sha256, registry:
"registries/verdicts.json", by?, at?}` — `primary_sha256` MUST equal the actual primary payload
sha256.

**Publishing protocol (normative for publishers; a static scan cannot certify it):**

Locking model — two lock classes, both built on one primitive:
- **lineage lock** per `(scope, step, product)` — guard file `publish/<step>/<product>/.lock`;
- **shared registry lock** — guard file `registries/.lock`, taken by EVERY writer of
  `registries/verdicts.json` (approvals, rejections, revocations, keeper changes) and by every
  publisher for its final check.
**Primitive (normative)**: each lock is an OS advisory whole-file lock (POSIX `flock`/`fcntl`
`LOCK_EX`, non-blocking for try-acquire) held on an open file descriptor to a persistent guard
file that is created once and never deleted (stable inode). The kernel releases it when the
holding process exits, so a dead owner never leaves a stale lock and staleness plays no part in
ownership. While holding it the owner writes an informational record (pid, host, process start
time, UTC time, random token) into the guard file — for humans only, never the source of
ownership truth. Release = close/unlock the descriptor; every side-effecting step (validation,
commit rename, registry write) runs while the descriptor is held open, and a crashed process
cannot act. **Fallback** (filesystems where advisory locks do not work): directory lock
`…/.lock/` guarded by a separate **meta-guard** `.meta-lock/` acquired by atomic `mkdir` for the
whole of every acquire / takeover / release; the owner record (written atomically, temp+rename)
is read and written only under the meta-guard; takeover is permitted only when the recorded
owner is proved not running (same-host PID liveness + recorded process start time, or
supervisor-confirmed stop) and happens under the meta-guard, so a second recoverer re-reads
the newly installed live owner and aborts; release deletes `.lock/` only when its owner token
matches. Takeover is never authorised by age alone.
Acquire order is fixed: lineage lock first, then registry lock (never reverse; prevents
deadlock). Locks are never held across provider/API calls. Lock artefacts (`.lock`,
`.lock.guard`, `.meta-lock`) are dot entries permitted by §5.

1. **Stage** (no lock needed): build the complete package outside `publish/` (and outside
   `deliverables/`), e.g. in a scratch folder or `work/`. The publisher copies it into
   `publish/<step>/<product>/.staging-publish-<id>` under the locks before validating/committing.
   Scanners ignore `.staging-*`, `.lock` and `.burned` entries; a staging dir is never a version and
   never validates.
2. **Acquire** the lineage lock, then the shared registry lock.
3. **Allocate and finalise names BEFORE validating the committed shape**: `next = 1 + max(all
   existing vNNN dirs in the product, all numbers in its `.burned` ledger)`; rename every payload
   inside staging to its final `v<next>` name and write `manifest.json` for `next`; confirm
   `publish/<step>/<product>/v<next>` does not exist.
4. **Validate the exact committed shape** inside both locks: schemas, names/checksums, one
   primary, unique roles, complete inventory, dependency pins, cycles, provenance,
   provenance.inputs, draft gate — and **re-check the verdict for every selected payload the
   commit depends on** (the package's own primary plus every dependency/source payload it
   consumes) **under the registry lock**, so a concurrent revocation cannot slip between check
   and commit.
5. **Commit with ONE no-replace rename**: `rename(staging, v<next>)` — after re-confirming the
   publisher still owns the lock (owner token). If the destination exists the rename MUST fail.
   Crash before → only an abandoned `.staging-*` (no version exists); crash after → a complete
   `vNNN`. Never a half-built `vNNN`.
6. **Registry updates** are atomic (temp file + rename) while the registry lock is still held; a
   crashed write leaves the previous valid JSON in place. Release registry lock, then lineage lock.
7. **Recovery** (operator, under the lineage lock): an abandoned `.staging-*` is deleted; a
   non-dot `vNNN` without `manifest.json` is an **interrupted promotion** (flagged by the
   validator). Repair MUST NOT reuse that number and MUST **burn the number first**: atomically
   append `vNNN` to the product's `.burned` ledger (temp file + rename under the lock) **before**
   deleting or moving aside the unmanifested directory — so a crash at any point leaves the
   number recorded. Re-publish as `max(existing, burned)+1`.
   **Locks, fencing, staleness**: ownership is the held kernel lock (or the meta-guard-serialised
   directory lock in the fallback), so there is no token-fencing window to race: a live owner
   cannot be taken over, and a dead owner's lock is released by the OS. Lock age is at most an
   investigation trigger. The concurrent-recovery pilot (§14) must cover both the lineage lock
   and the shared registry lock, including two simultaneous recoverers for the same lock.
8. After promotion the package is read-only. Changes are a new version. Backups/restore live
   outside the project tree.

---

## 10. Registries (canonical, fixed paths)

Schemas: `verdicts.schema.json`, `cast.schema.json`, `drafts.schema.json`; empty valid seeds in
`seeds/`. Every JSON-null/parse-failure is a schema error, never a silent pass; every registry
key and timestamp is validated.

- **`registries/verdicts.json`** — `{"schema_version":"1.0","entries":{"<sha256>":{…}}}`; entry
  `verdict ∈ {approved, rejected, revoked}` (required), optional `path`, `name`, `note`, `by`,
  `at`, `keeper`. Keys are sha256 of the payload judged. Approved entries SHOULD carry `keeper`
  (durable copy). If `keeper` is project-relative and present, its sha256 MUST equal the entry
  key; missing keeper = warning. **Fail-closed**: absent entry blocks new use like a rejected one.
- **`registries/cast.json`** — `characters` keyed by `chr-…`: `display_name`, `stills[]`,
  `audio[]` are **bindings** `{ref, payload_role?, sha256}` that MUST resolve to approved publish
  packages with matching payload hashes (gated per §4); optional `description`,
  `voice{provider, voice_id, note}`.
- **`registries/drafts.json`** — `entries` keyed `"<still_sha256>:<audio_sha256>"`; the key MUST
  equal the two hashes in the entry. Required `still_sha256`, `audio_sha256`, `model`,
  `recorded_at`; optional `family`, `quality`, `ref` (a bound productRef `{ref, payload_role?,
  sha256}` that MUST resolve and verify), and `approved_model_switch{to_model, family_change
  (bool), by, at, note?}` — the director's record permitting a different model family for the
  final render **of that exact pair**. `project.json.model_families` maps family → [model ids]
  and is the authority for deciding whether a change is a family change.
- Extra registries: `entries.extra_registries` in `project.json`; each declared file MUST be a
  JSON object (JSON `null`, arrays and scalars are rejected).
- Tools fail closed when a registry, the model-family record, or the spend authorisation is
  unavailable; status/selection MUST NOT be inferred from folder listings.

---

## 11. Production documents

- **`project.json`** (`project.schema.json`): required `schema_version`, `project_id`, `title`,
  `format{frame_rate (positive rational string), master_width, master_height,
  audio_sample_rate}`, `script_revision`, `entries{breakdown}`; optional `format.aspect`,
  `format.color_space`, `products` (step → labels; keys MUST be valid steps), `model_families`
  (family → [models]), `entries.editorial`, `entries.registries` (any subset of the three
  canonical keys — a partial map is allowed; every listed key MUST equal its canonical
  default), `entries.extra_registries`, `created`, `updated`.
- **`project.md`** — creative bible (logline, look, format). REQUIRED non-empty for L1.
- **`writing/script/vNNN/script.md`** — immutable script revision; owns authored dialogue.
- **`breakdown.json`** (`breakdown.schema.json`): `script_revision` (MUST equal
  `project.script_revision`); `scenes[]`: `scene_id` (unique), `title`, `order`, optional
  `synopsis`, `retired`, `cues[]` (`cue_id` unique in scene; `speaker` `chr-…` or null; optional
  `text`, `beat_id` ∈ that scene's beats, `script_ref`), `requirements{cast[], props[],
  locations[], fx[]?, departments[]?}` (referenced assets MUST exist), optional `beats[]` (unique
  `beat_id`), `shots[]` — unique scoped `{sequence_id, shot_id}` objects. Membership is compared
  as triples `(scene_id, sequence_id, shot_id)` **both ways**: every listed shot exists and cites
  the scene; every shot's `scene_refs` is listed by those scenes.
- **`assets/<asset_id>/asset.json`** (`asset.schema.json`): `asset_id` (= folder), `type` (= id
  prefix), `display_name`; optional `description`, `sheet`, `labels[]`, `rights`, `created`,
  `retired` (boolean).
- **`sequences/<sq>/shots/<sh>/shot.json`** (`shot.schema.json`): `shot_id`, `sequence_id` (=
  folders), optional `title`, `retired`; `scene_refs[]` (≥1, unique); optional `beats[]` as
  `{scene_id, beat_id}` where the scene MUST be in the shot's `scene_refs` and the beat declared
  in that scene; `editorial_order` (planning hint only); optional `brief` (prose or
  `{"md":"brief.md"}`); `planned_length_frames`; optional `handles_frames`; `inputs[]` —
  **pinned** refs `{role, ref, sha256, payload_role?}` that MUST resolve with matching role/hash
  and an approved verdict; `tasks[]` (`step`, optional `status`, `note`); `acceptance_checks[]`;
  optional `created`.
- **`editorial/`** — the cut of record (OpenTimelineIO JSON, declared in `entries.editorial`;
  required for L2). The file MUST be a `Timeline.1` object (`OTIO_SCHEMA` exactly `"Timeline.1"`;
  other formats such as plain text are rejected) whose **composition is valid**: `tracks` MUST
  be a `Stack.1` with a `children` array; a Stack's children MUST be `Track.1`/`Stack.1` (a
  Clip directly under a Stack is invalid); a Track's children are `Clip.1`/`Clip.2`/`Gap.1`/
  `Stack.1`. Both `Clip.1` (legacy) and `Clip.2` (OpenTimelineIO 0.18 default output) are
  accepted; a malformed sibling track or unknown child is an error, and a `Track.1` directly
  under a `Track.1` is invalid (Track children are limited to `Clip.1`/`Clip.2`/`Gap.1`/
  `Stack.1`). **Clip.2 resolves its ACTIVE media reference**: the clip MUST carry a non-empty
  `media_references` object and a string `active_media_reference_key` naming a key that exists
  in that object; the target-URL rule below is applied to that active reference (a missing or
  unresolvable active key is an error). The timeline MUST contain
  **at least one actual clip in the track composition** (clips parked only inside metadata are
  not counted). Every clip MUST carry a metadata block `metadata.spms = {ref (productRef),
  sha256 (MANDATORY — hash of the selected payload), payload_role? (default primary)}` whose
  `ref` obeys the scope-conditioned productRef contract (mixed-scope refs rejected) and
  resolves, matches and is verdict-gated like any pin; malformed metadata (non-object
  `metadata`/`spms`) is a validation error, not a crash. If a clip supplies
  `media_reference.target_url` it MUST be a project-relative path — **resolved from the project
  root, not from the editorial/ directory** — that resolves to the file of the pinned
  package's selected payload (relinking to any other publish is an error). Timeline order is
  the only editing order.

---

## 12. Agent operating procedure (normative)

1. **Read path**: `project.json` → `project.md` → `breakdown.json` → `shot.json` / `asset.json`
   → resolve each input **pin** through its publish package (`manifest.json`) → confirm the
   selected payload role's payload sha256 matches the pin and holds an `approved` verdict in
   `registries/verdicts.json` → check `cast.json` and `drafts.json` (pair record + model-family
   map) → write a run receipt → publish (§9).
2. **Prompts** are compiled from the shot brief and approved descriptive material — never from
   file names, ids, versions or hashes. Reference inputs are passed by ordered semantic role;
   per-modality slot index (−1 = first of that modality) is recorded in the receipt and carried
   into provenance.
3. **Timing**: integer frames, shot-relative; rational project frame rate; audio at
   `project.format.audio_sample_rate`; conversions and rounding recorded in `timing`.
4. **Gates**: fail closed — missing/unreadable verdict registry, missing draft pair record or
   model-family switch, or unarmed spend → refuse. Rejected/revoked hashes refused under new paths.
5. **Receipts**: every generative call writes `run.json` (required fields per §8); every publish
   copies provenance forward (including inputs and slot order).
6. **After structural changes** run `validate.py <root> --level L1|L2`; zero errors required.

---

## 13. Delivery packages

`deliverables/<package_id>/vNNN/` = `delivery.json` (`delivery.schema.json`) + `README.md` +
delivered files.

- Required: `schema_version`, `package_id` (= folder), `version` (= folder), `project_id`,
  `frozen_at`, `contents[]` (`path`, `role ∈ {master, stem, captions, readme, edit-list, conform,
  source, aux}`, `sha256`, `bytes`, `mime`; optional `description`, `derived_from`), and
  `source_refs[]` — typed pins `{ref, payload_role?, sha256}` (≥1) that MUST resolve to approved
  publish packages with matching hashes. Optional `contract_ref`, `excludes[]`.
- **Every content item except `README.md` MUST carry `source[]`**: pinned `{ref, payload_role?,
  sha256, operation?, params?}` entries; each pin resolves and is verdict-gated like any other
  input. **Any `source[]` supplied on `README.md` is validated the same way.** The exemption is
  tied to the literal file `README.md`, which MUST be listed with `role: "readme"`; no other
  path may carry role `readme`. A content hash equal to one of its source payload hashes is a
  **copy**; if any source entry is labelled `operation: "copy"` the bytes MUST match that pin's
  sha256 (a mismatched "copy" is an error). Otherwise it is a **transform** and at least one
  source entry MUST record a non-empty `operation` (e.g. "trim 0.5 s head; scale 720x1280→1080x1920").
- **Edit anchors contribute their pins**: when an item's source is an `edit`-scope package
  (multi-shot master / anchor per the rule below), the delivery `source_refs` MUST include the
  **anchor pin itself AND every contributing pin declared in that package's `dependencies`**,
  compared as the full triple `(ref, selected payload_role, sha256)` — a missing anchor, a
  missing dependency, or a role-substituted pin (e.g. a byte-identical preview offered in place
  of the primary dependency) is an error. A supplied `README.md` `source[]` obeys the same
  copy/transform rules as any other item.
- Inventory is **complete**: every file in the delivery directory (except `delivery.json`) is
  listed in `contents` with matching size and sha256; `README.md` MUST exist and be listed with
  `role: "readme"`.
- **Multi-shot masters**: v1 has no project-level publish scope — a master covering several
  shots is published as `edit/master` on a designated anchor shot of its sequence (record the
  anchor in the delivery `source_refs` together with each contributing shot's `motion` publish),
  and the transform operation describes the assembly. Adding a sequence/project publish scope
  is a v2 change.
- Only approved, pinned material is delivered; internal prompts, rejected media and operator
  paths MUST NOT be delivered unless the contract requires them (list in `excludes`).
- **Verification split**: `validate.py` = studio-side source/conform integrity (pins, checksums,
  inventory, gate). **Recipient side needs only the delivered folder**: the README carries the
  folder-only checksum procedure (hash each `contents` entry and compare size/sha256) and the
  studio's `verify_delivery.py` (a studio tool, NOT shipped inside packages) performs the same
  check plus inventory validation when available. The studio keeps, outside the delivery, the
  editable timeline/conform and the selected source media (actual media, not a promise to
  re-render).

---

## 14. Conformance, pilot checklist, change control

`validate.py` enforces everything a static scan can: schemas; timestamps only at schema-declared
fields; identity incl. scoped triples and both-way membership; pin resolution + selected-role
verdict gating; payload grammar; unique roles/one primary; package/frameset inventory (frames
manifest schema-checked); run identity, slot indices, timing on timed receipts, work output
names and run inventory; drafts key/ref/family gate incl. draft_pair bound to consumed inputs
and an unambiguous family map; OTIO `Timeline.1` structure with ≥1 actual `Clip.1` pin (sha
mandatory) and relinkable `target_url`; delivery source pins, copy/transform rules, README
role rules and inventory. Publisher obligations a scan cannot certify (lineage + shared
registry lock protocol, allocate-validate-commit ordering, atomic registry writes) are normative
in §9.

Before the standard is **locked**, run the pilot on a real project:

1. **Identity & continuity** — migrate the scene without losing either approved look or its
   bindings; insert/reorder a shot without renaming media; switch a selected look without
   changing an older published shot's pins; L2 validation clean.
2. **Gates & timing** — approved assets resolve; a rejected hash is blocked under a new path;
   a revoked preview consumed downstream is blocked; an unapproved model switch and unarmed
   spend are refused; slot order, keyframe timing, frame count, padded-dialogue length and audio
   offset match the rendered media; a dry-run alternate recipe leaves shot identity untouched.
3. **Publish & restore** — a simulated interrupted promotion yields no partial publish, no
   reused version, no inconsistent registry; concurrent-recovery drills cover both the lineage
   lock and the shared registry lock (fencing, stale-lock takeover only on proved-dead owner,
   burn-before-remove); scratch removed → project validates and the delivery plays with matching
   checksums from a different root offline (recipient procedure too).
4. Record actual disk and credit usage.

Change control: additive optional fields keep `1.0`; structural changes → `2.0` + migration;
this document is normative for prose, `schemas/` for machines, `reference/greybeard-memo.md`
informative.

---

## 15. Relation to industry references (informative)

ShotGrid Toolkit path templates (`templates.yml`, version `format_spec 03`), AYON Project Anatomy
(work vs publish; published = versioned, immutable, no dependency on unpublished files), ftrack
structure plugins, MovieLabs Ontology for Media Creation (asset/shot/version entities), VFX
ETC/MovieLabs Image Sequence Naming v1.0 (sequence/shot/revision naming), OpenUSD asset/shot
reference-not-copy layering, VES Transfer Specification (delivery packaging). No ISO standard
defines naming or production layout; this document is the studio's codification.

---

## 16. Worked example and tests

- `examples/example-project/` — a complete conforming **L2** project. It is an honest **structural
  fixture**: every stage is synthetic ffmpeg output that genuinely consumes its pinned input —
  look still (1080×1920) → first-frame (720×1280, scaled+hue-shifted from the look) → motion
  (720×1280 9:16 DAR, 24 fps, 168 f, 7.000 s H.264+AAC: first-frame looped + 2.0 s 440 Hz voice
  tone padded to 7.0 s with `apad`) → edit/master (REAL conform run `r-e5f6a7b8`: trim 0.5 s head
  + scale to 1080×1920 → 144 f, 6.000 s, its own run receipt and generated provenance with
  params copied verbatim); provenance says `provider: local-ffmpeg`, `mode: fixture`, `model`
  in the fixture family, and the builder requires libx264 (H.264 only — no codec fallback).
  The OTIO timeline's `Clip.1` is the delivered edit/master (source range 0–144 f,
  `media_reference.target_url` project-relative from the project root, metadata pin + sha256),
  so the cut relinks to the delivery. Delivery master is a byte-identical copy bound with
  `source[] operation: "copy"` and `source_refs` listing the edit anchor plus its contributing
  motion pin; README carries the folder-only checksum procedure. Built by
  `examples/build_example.py [--out DIR] [--force]` (needs ffmpeg/ffprobe with libx264; refuses
  to replace a non-generated directory without `--force`).
- `schemas_bundle.py` — AUTO-GENERATED Python dict of the 11 schemas (regenerate with
  `examples/build_schema_bundle.py`): single-file fallback used when `validate.py` is installed
  without a `schemas/` directory (hub skills fetch only .md/.py). Sync is a regression test.
- `examples/run_tests.py` — 84 regression cases covering valid L1/L2, required `--level`,
  recipient verify, tampered payloads, null manifests, filename grammar, undeclared/extra files,
  zero/two primaries, aux tags, approval-hash swaps, empty/rejected registries, `--historical`,
  selected-role gating (revoked preview in a dependency and in a timeline clip), wrong/self/
  cyclic dependencies, scoped id reuse, both-way membership, beat-scene rule, run identity,
  slot indices, timing on timed receipts, work-output grammar and run inventory, drafts key/ref/
  family gate + draft_pair binding, timeline structure (text file, root-only pin, missing or
  wrong sha), interrupted promotion, staging ignore, scratch-removed restore, delivery tamper/
  unlisted/no-source/copy-mismatch/readme-role/transform-without-operation, frameset
  verification (missing `media.frames`, boolean bytes, tampered frame), partial registries map,
  OTIO composition (Clip under Stack, malformed sibling track, Clip.2 acceptance), delivery
  anchor/role-triple rules, README source pins, provenance↔receipt parity, manifest timing
  after scratch removal, mandatory draft_pair, extra-registry null, recipient-verifier
  structural/parity cases, provenance pins as dependencies, receipt scope/output binding,
  null/array receipts, type-strict equality, and Clip.2 active-reference cases.
  Run: `python3 examples/run_tests.py`.
- `spms_publish.py <root> <staging_dir> --scope shot|asset (--sequence/--shot|--asset)
  --step <step> --product <product> [--level L1|L2] [--json]` — reference publisher implementing
  the §9 protocol: OS advisory locks on persistent guard files (`publish/<step>/<product>/.lock`
  then `registries/.lock`), version allocation from existing `vNNN` dirs + `.burned`, staging
  copy finalised to the allocated version (manifest + every payload filename, primary or role-suffixed),
  validation of the exact committed shape on a shadow project before the real tree exposes `vNNN`,
  then one no-replace rename commit; on new errors burn the number + remove staging, exit 1.
  Exit 0 published, 1 rolled back, 2 usage, 3 lock busy.
- `examples/test_publish.py` — 10 publisher tests (valid publish → v002, lock guard files stay
  permitted and project validates L2, invalid candidate rolled back + number burned, burned
  number never reused → v004, held lineage lock → exit 3).
- `verify_delivery.py <delivery_dir>` — studio recipient checker (validates `delivery.json`
  structurally first, then files + inventory); not shipped inside delivery packages.

---

## 17. Document index

`STANDARD.md` (this) · `ADOPTION.md` · `verify_delivery.py` · `schemas/` (project, breakdown,
asset, shot, publish-manifest, run-receipt, delivery, verdicts, cast, drafts) · `seeds/` ·
`validate.py` · `examples/` · `reference/greybeard-memo.md`.
