# Reference-driven stills: what the models can and can't do

Read before choosing a plate strategy or a model for a storyboard still.

## Model behaviour
- **flux-3-klein (render tier)** is an identity/edit model: strong on who/what (character sheet -> face/wardrobe),
  weak on spatial control. "Turn 90 from picture 1" reproduces the source framing or mirrors it; it does not
  rotate a camera. ~4-5.4 sparks/job (~$0.02-0.03) actual, not the 1.8 sparks from the pricing sheet.
- **gpt-image-2** follows text camera language better ("POV from the couch" was understood) and keeps 9:16,
  but is not anchored to a reference's geography either — it still needs left/right spelled out in the text.
  Measured cost at 2K medium 9:16: **~$0.13-0.15 a roll** (approx 25.4 sparks actual, 30.6 estimate).
- **Tier config (Jay, end of the bake-off)** — `sketch`: DeepInfra FLUX-2 klein (~$0.015, ideation only).
  `render`: **seedream-5-5** (2K, ~$0.042/roll, 9:16 honoured) — default for every still; flux-3-klein was
  dropped from this slot (same price band, less coherent). `final`: **gpt-image-2.6-sunburst** (flagship) —
  never called without Jay's explicit yes (gpt-image-2.6 is not the gpt-image-2 we baked off; per-token priced,
  2K cost unmeasured — check the workflow quote first).
- Read the real cost of any job: `GET https://api.sogni.ai/v1/creative-agent/workflows/<id>` ->
  `cost.costActual.costInUSD` (or top-level `usd`).
- **Video models don't carry the space either.** They anchor to the still as first frame and continue it — the
  room only has to be right inside that one shot. Give a video model a new angle and it's the same guesswork
  as an image model.
- Image references do **not** teach the model a space; conditioning is per generation, nothing persists.
  A multi-angle location plate cannot "train" the generator for new camera angles (that needs a LoRA or
  depth/pose conditioning — not in this stack).
- Interior rooms drift more than exteriors (fewer landmarks). Exteriors with strong architecture held
  (loc-apartment-ext, loc-parking-lot, loc-campus).
- Passing a photo-like plate + a different layout request => the model mirrors the plate or invents a wall
  (e.g. mom entering the hall door instead of the front door).

## Chosen policy: Option A — one anchor per direction actually shot, text for the rest
- Lock **one accepted anchor plate per location direction you really shoot from** (usually 2: looking in,
  looking back at the door). Reference it as *look/material/palette only* ("not framing") and write the
  other direction in full text (what's on left/right, door, furniture, light).
- Expect "same room plausibly" — not a geometrically exact 360°. Do NOT chase 360 plates.
- Per location, note the camera/geography in the asset notes (door wall, TV wall, sofa side) so shot prompts
  stay consistent.
- Same-angle shots *might* use plate-edit (edit the approved plate, add the actor) rather than scene-gen —
  one attempt was made, never confirmed; treat as untested.
- Across cuts, avoid cutting back and forth between two anchors in one beat (objects can appear to jump).
- A sketch-grade plate is good enough as a reference — do NOT spend a pass polishing it to render quality to match the other plate; a reference does not need it. Spend the rolls on shots.
- **A plate describes the SPACE, never the shot's camera.** It is a portrait of the room from one direction (what's on the south wall), not a camera setup for a scene — every shot gets its own camera from the scene description and uses the plate only to say what the space looks like.
- The interior sheet is 2-up (anchor | anchor-reverse), 1920x1080, no bird's-eye, no E/W panes — e.g. loc-apartment-int north (looking in) + south (door wall).
- **Storyboard-still recipe that held:** pass ONLY the character sheet — "picture 1 = character reference for
  X, identity and wardrobe only. DO NOT copy the layout of picture 1; compose a brand-new scene." — and put
  the WHOLE scene in the text: space, furniture, camera, light. The 3-panel sheet layout does not leak.
  Do NOT pass a location plate into a new-angle still prompt: flux-3-klein re-rendered the plate as the shot
  (treated the ref as the composition, ignored the scene direction); a location plate is a reference for the
  SPACE, not a camera. Text + sheet alone gave the kitchen wide and the couch POV.
- **Coverage beats geometry:** tight frames (close-up, insert on an object, OTS) have no geometry to
  contradict and stay consistent for free; the wide is used once per location (the anchored plate). Films
  cheat this way — recurring objects/materials carry the continuity, not a 360 (a reference-driven workflow
  that shows this: the location plate is an ultra-wide of the room, but its actual shots are close-ups / cut-ins /
  the character walking through, so nothing can contradict).
- A reference plate is for the SPACE, not the framing: if the reverse direction is needed, describe it in words and
  flip left/right from the space notes (facing the door wall swaps which side the TV is on); never let the model
  infer it from a plate.
- `tier='render'` output size: flux-3-klein ignored `aspect_ratio`; seedream-5-5 returns 9:16 only when the plugin passes explicit width/height. The plugin now attaches dims for any Sogni edit tier whose config carries a `resolution` (`if tier == "final" or cfg.get("resolution")`) with `media_image.render.resolution: 2K` set — verified: `render` + `aspect_ratio: portrait` returns **1152x2048**. A plugin CODE edit loads only after the gateway process restarts: the gateway is the container's main process (not an s6 service; `/run/service/main-hermes` is a no-op sleep wrapper, signalling it does nothing). Verified restart route: Coolify terminal targeting the hermes container (`localhost - hermes-<service-id>`) -> `hermes gateway restart`; confirm with `ps -eo pid,lstart,cmd | grep "gateway run"` (new pid, start time after the edit), then one test roll and read its size with PIL. Until the restart `render` returns its old size (1360x768 seen for a portrait request) — read every returned size before compositing.
- **Empty inserts (no actor in frame, e.g. a bills pile / plate / TV glow) cannot use `tier='render'`** — it refuses without a visual `reference` ("needs a visual reference"). Roll them at `tier='sketch'` (text-to-image, 1024x1536 portrait, ~$0.015); pass no location plate so the space stays in the text. Don't hand them the character sheet either unless a hand/sleeve must be in frame.
- If a location truly needs a consistent alternate angle, the fallback is a 3D blockout from a layout JSON
  (auto-extruded boxes -> any camera view -> screenshot as composition ref); untested, use sparingly. A 2D
  labelled floorplan alone is NOT a camera ref (models won't turn a plan into a perspective view) — lift it
  to boxes first so the views have real perspective, occlusion and left/right. An equirect panoramic cannot be
  produced by these flat-image models either (dedicated 360 models/LoRAs only); a real pano would need the 3D route.

## Process guard-rails (this is where the wheels spun before)
- **Ask before rolling.** Jay's standing rule: don't fire a new generation on your own read — after a draft
  exists, ask before each paid roll. Config edits (model swaps) are not gated; propose them as an explicit
  yes/no with the price before/after.
- change ONE variable per roll; after 2 failures stop and switch approach or model.
- keep the accepted anchors as the only refs going forward; rejected candidates stay in the ledger.
- measure your refs: a crop pointing at the right door works better than a full plate with several doors.
- if two models give the same wrong answer (mirror / invented wall), the method is wrong, not the model — say so
  to Jay early rather than burning rolls.
- when Jay says the geometry is wrong, ask which candidate ID is which direction before rolling again — he
  refers to plates by ID and a contact sheet (ID-labelled PIL montage) is the fastest way to re-align.

## Model catalogue — what else is callable and what it costs
- Live list: `GET https://api.sogni.ai/v1/model-catalog?mediaType=image` (auth Bearer SOGNI_API_KEY; ~440 image
  entries with id/name/tags, no prices). `https://api.sogni.ai/v1/models` is LLMs only — not the image list.
- Tiers are config, not code: `media_image.sketch|render|final` -> `provider` + `model` in `/opt/data/config.yaml`
  (change with `hermes config set`), so trying another model is a config edit (config is re-read per call). The
  plugin's edit path takes refs for any Sogni edit model; explicit width/height apply to whatever tier has a
  `resolution` set (code patch — needs a gateway restart to load).
- Close in price/capability to gpt-image-2 (multi-ref editors, ~$0.03-0.15):
  - GPT Image 2.5 Flare/Sunburst, GPT Image 2.6 Flare/Sunburst (same family, 16 refs, Flare cheap/fast,
    Sunburst best quality)
  - Seedream 5.5 Standard (`seedream-5-5`, up to 10 refs; ~$0.042 measured at 2K 9:16) — now the `render` tier
    (default workhorse)
  - GPT Image 2.6 Sunburst/Flare (`gpt-image-2.6-sunburst`/`-flare`): from $0.061 at 1024² medium on Sogni; 2.6
    emits ~3x the output tokens of 2.5 at that size so 2K is higher (unmeasured) — Sunburst is now the `final`
    flagship (ask Jay before calling it)
  - Nano Banana 2 / Pro: DeepInfra only (not in the Sogni image catalog) — Nano Banana 2 $0.045–0.151
    (0.5K–4K), Pro $0.134–0.24. Not wired into media_image (its DeepInfra path is text-to-image only), but usable
    by a direct call: `POST https://api.deepinfra.com/v1/inference/google/nano-banana-2` with `prompt` + ONE `image`
    (base64 data URL) + `aspect_ratio` + `seed` — output is always 768×1376 (~1K; no resolution field, the
    openai-compatible `size` is ignored), cost in `inference_status.cost` (~$0.068). One ref only: pass the whole
    character sheet (do not crop to the head) AND restate the character's defining features in the prompt, or
    the 1K downscale drifts the face/hair to generic.
  - Seedream 5.0 Pro (`seedream-5-0-pro`)
  - Qwen Image 2512 / Qwen Image Edit 2511 (`qwen`, `qwen_image_edit_2511_fp8`; ~$0.02 at 1K) — measured
    at 2K 9:16: **~$0.090 a roll (18 sparks), ~2x Seedream 5.5**; the 1K price table does not rank like 2K
- **Measured 2K costs (one ref, 9:16, Sogni `cost.costActual`):** gpt-image-2 medium $0.127; seedream-5-5
  $0.042; qwen selector $0.090; flux-3-klein ~$0.027; sketch ~$0.015. Always price a candidate at the 2K
  resolution you actually render before believing a per-Spark table.
  - Krea 2 Identity Edit V2 / General Edit V2 (1-2 context images, 8 steps — purpose-built identity edit)
  - FLUX 3 Image Klein (former render tier, 10 refs, ~$0.027 actual — dropped in favour of seedream-5-5)
- When a still won't obey, run ONE same-prompt/same-refs comparison across two of these instead of re-rolling
  the same model — different vendor, different spatial obedience. That bake-off is how seedream-5-5 became the
  `render` workhorse (comparable shot, ~1/3 the price of gpt-image-2) and how flux-3-klein left the stack. Switch
  the slot with `hermes config set media_image.<tier>.model <model>`, run ONE roll, read its `cost.costActual`,
  then set the slot back to the real tier model — never leave a bake-off model live. A bake-off win is for the
  model you tested: gpt-image-2 plain says nothing about gpt-image-2.6 Sunburst.
