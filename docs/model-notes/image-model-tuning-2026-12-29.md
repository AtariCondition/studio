# Image model tuning notes — character reference work (2026-12-29)

What gets the best results from the image generators, learned building character reference sheets (chr-mother, chr-son, chr-admom, chr-officer, chr-gov, chr-jock, chr-adson).

## Tiers and reference handling
- **sketch (DeepInfra FLUX-2 klein-9b) is text-to-image only — no image reference slots.**
  Passing a `reference` just wraps a vision description into the prompt and generates fresh; consistency is
  impossible at this tier. Use it only for first-pass casting headshots.
- **render (Sogni flux-3-klein) takes real image references (10 slots) — this is the character-consistency
  engine.** Name refs "picture 1", "picture 2" in the prompt. Cost ~1.8 Spark ($0.009) vs sketch $0.015:
  reference work is cheaper at render tier anyway.
- Render returns a 1024×1536 portrait image even when `aspect_ratio: landscape` was requested (chr-mother
  body pair) — plan the composite around portrait panels.

## What the models do (and don't do)
- **One intent per render.** Prompting a 3-panel layout (3/4 back + 3/4 front + headshot) in one image
  fails repeatedly: the model returns 3 full-body fronts or 3 heads, or adds heads where it was told not to.
  What works: (1) casting headshot → (2) ONE render "two full-body figures side by side, left 3/4 front,
  right 3/4 back" from the headshot ref → post.
- "Headless / head omitted from the neck up" prompts are unreliable (heads come back, or mannequin stumps,
  or male-looking bodies). Jay's rule: let the render keep the head for consistency, then wipe heads in post
  with an **elliptical mask**, leaving a faint jaw/nape line; the headshot is the only face canon.
- "Clearly a woman's body: wide hips, a bust, soft arms" must be spelled out or the model gives male bodies
  for a female character. Specify height/BMI in the same sentence.
- Face distortion (asymmetry/droop) can appear; guard with "the same healthy, symmetrical, attractive face
  as picture 1 — no distortion, no swelling, no asymmetry".
- Word choice that worked for the son: "comically fat", "ill-fitting" clothes, "bad acne", "upturned
  pig-like nose", "squinty eyes", "olive skin".
- Costume continuity between two figures needs explicit locks: "BLUE denim cut-off jorts in BOTH views (not
  black)", "print on the FRONT only — the back of the tee is plain blank fabric". Otherwise colours/
  prints change between the two views.
- Shoes: say "simple plain hospital work shoes" or the model defaults to athletic sneakers; if it renders
  barefoot, repeat the shoes in the next pass.
- Backdrop: "plain light-grey studio backdrop, flat seamless, minimal gradient or shadow" keeps it subtle.
- Small revisions: re-render with the previous candidate as reference + a delta instruction ("use the boy
  in picture 1, with these changes: ... Keep: ..."). Blending two candidates: pass both as refs and ask for
  "a midpoint blend between picture 1 and picture 2". This is the fastest way to iterate a casting look.
- References come back as "picture 1"/"picture 2" text; max 10 slots before overflow becomes vision text.

## Process
- Every candidate gets an ID (`chr-x-NN`) and is shown inline next to the image; a ledger lives in
  `<project>-wip/<asset>/candidates.json`. Rejected/dumped stay in the ledger with status.
- Revisions at the sketch tier for approval; never auto-escalate a revision to render (Jay).
- Cap: 2 render attempts per step, then report; Sogni can fail transiently ("workflow status failed") — retry.
- ARK work/ only allows `<step>/<run_id>/` — candidate ledgers and rejected stills live outside the ARK root
  in `/opt/data/projects/ab435-booster-wip/`.
- Post (PIL, no cost, no degradation): head wipe, 3-panel composite 1920×1080, equal thirds, 8px gutters,
  2px panel borders.

## Content filter (Sogni) — "filter block"
- Sogni rejects prompt-level sometimes with workflow event "Sorry, we couldn't create this one.
  Please reword your prompt and try again. Nothing was charged." (fast fail ~3s, status failed).
  Not an outage; not billed. Reword: drop "N-year-old" → "teenage boy / young man", avoid
  "falling off his hip", "stretched tight over his belly", "pig-like"; use "heavy-set",
  "baggy blue denim cut-off shorts", "small upturned nose". Retry immediately after rewording works.
- Failed workflow detail is only visible via Sogni API GET /v1/creative-agent/workflows/<id>
  (events[].message). The plugin just prints "ended failed".

## PIL post geometry lesson
- Never assume x=512 splits the two figures: scan for the real gap (luminance band where the row is
  background). Mother pair gap ≈ x=528; son pair ≈ x=540. A bad split puts a straight vertical edge on
  a wrist/boot in the children panel.
- Check the render borders first: if silhouette pixels touch x=0/W-1 the render itself clipped —
  re-render with margin request ("wide shot, generous margin on all sides"); post can't restore pixels.
- Front and back panels must share one scale factor and the same baseline: measure each figure's
  hair-top and boot-bottom, crop to them, scale both by the same s, align feet to one ground line.
- PIL edits are non-destructive and free: keep the unedited render, redo the compositing from it
  rather than re-rendering.
- **Don't chain render→render revisions** (each pass degrades the look — makeup/contrast drift, details
  creep). Always go back to the chosen sketch cast (e.g. chr-admom-05) as the single base and apply the
  accumulated change list in ONE render pass.

## DeepInfra Nano Banana 2 (google/nano-banana-2) — notes (2026-12-31)
- Route: `POST https://api.deepinfra.com/v1/inference/google/nano-banana-2`, JSON `{prompt, image (data URL — ONE ref), aspect_ratio, seed}`. The OpenAI-compatible `/v1/openai/images/generations` route accepts `size` but ignores it (same 768×1376 out).
- Output is 768×1376 for 9:16 (~1MP, its "1K" tier). No resolution control — 2K is not reachable on DeepInfra (the 14-ref / 2K capability exists only on Google's paid API).
- ONE reference slot only (single `image` string). To pass two references, composite them into one image first.
- Cost measured: $0.068 per call (1120 output + 1310 input tokens), ~9 s.
- With the 3-panel character sheet as the single ref + a long scene prompt, identity drifts (chr-mother came back as a generic messy blonde instead of the brown-blonde-high-ponytail woman). Likely causes: ref downscaled to ~1MP (headshot ≈ 250 px wide) and the prompt not stating her defining features.
- Fix: keep the full sheet (it carries the wardrobe half) and spell the defining features in the prompt (hair colour/style, scrubs, hoodie); don't crop to the head.
- Scene quality/naturalness was good for the price — worth a slot if we accept 1K and 1 ref.
- Slots (2026-12-31): sketch = DeepInfra FLUX-2 klein; render = Sogni seedream-5-5 (workhorse); final = Sogni gpt-image-2.6-sunburst (flagship, use only when Jay explicitly agrees).
