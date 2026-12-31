# Design stills — prompt compile, image ladder, character-sheet recipe

How `asset:*:design` reference stills and `shot:*:visual` keyframes get made. Steps run against the
project with `tb.py` from `/opt/data/projects/studio` (`--root <project>`).

## Tier capabilities (know before choosing a tier)

| tier | model / provider | image reference slots | approx cost | what it is for |
|---|---|---|---|---|
| `sketch` | DeepInfra FLUX-2 klein-9b | **none** — text-to-image only | ~$0.015/img | first ideas, casting headshots |
| `render` | Sogni seedream-5-5 (2K) | up to 10 visual slots | ~$0.042 actual/roll | **the default workhorse / consistency tier** (replaced flux-3-klein, ~$0.027) |
| `final` | Sogni gpt-image-2.6-sunburst | up to 16 slots | per-token, unmeasured at 2K | flagship — ask Jay before calling; never a default |

`render` honours `aspect_ratio` once `media_image.render.resolution` is set (width/height sent for the
Sogni edit tier) — portrait 9:16 = 1152×2048 at 2K, landscape 16:9 = 2048×1152. A plugin CODE change only
loads after the gateway process restarts; read the returned pixel size with PIL to confirm which code is
live.

Passing a `reference` to `tier='sketch'` does not create a visual slot: the plugin vision-describes the
image into the prompt text and generates a fresh picture ("has no reference slot — described in text").
So any reference-carrying work — same character, same outfit, revise a previous still — goes through
`tier='render'` (it refuses without a `reference`). Character consistency is a render-tier job.

## Step 1 — compile the prompt (never hand-write it)

`python3 truthbook/tb.py --root <project> compile --step design --model flux-3-klein --asset <id> \
 --slot subject="…" --slot action="…" --slot setting="…" --slot framing="…" --slot lighting="…" --slot lens="…"`

- `--asset <id>` requires `assets/<id>/asset.json` to exist (else "asset not found in ARK").
- An asset context only picks up `production` and `asset:<id>` canon plus the sheet text: no act palette/style
  (those are `shot:<sq>/*`), so the sheet prompt stays neutral. Shot keyframes compile with `--shot sq/sh`.
- Lint must be clean (`lint: clean`); the compiled prompt is the generation prompt.
- The compile injects the raw sheet text into Continuity (first ~400 chars) — keep `asset.md` prose clean and
  short near the top because it lands verbatim in the prompt.

## Step 2 — characters: cast from a chest-up headshot (sketch)

Open a character with a casting headshot, not a full sheet: 3/4 angle, framed from the head down to the
lower chest so the face AND the costume are visible (scrubs + hoodie, pens in pocket). Portrait aspect
(1024×1536), `tier='sketch'`, `variants=2`. Show both by ID; the one Jay picks becomes the **anchor**
image (saved under `<project>-wip/<asset>/refs/`, ledger status approved — not inside the ARK root, whose
`work/` only accepts `<step>/<run_id>/`).

Casting revisions that are relative to existing candidates — "somewhere right between these two", "I liked
the shirt on chr-x-02" — are a `tier='render'` call with the named candidate paths as references (one per
line: first the base face/body, second the piece to borrow), described as a delta on the first; log the
result as the next candidate ID and show it for approval like any other draft.

**Character built from a supplied real-person photo (parody).** `sketch` has no image slots, so skip the
sketch cast: call `tier='render'` with the photo(s) as `reference` (one path per line, both photos fit the
slots) and write the prompt around borrowing identity, not the photo's scene: "use the first image and the
second image ONLY for the man's FACE and HAIR — ignore their suits, ties, backgrounds, flags, podium and
pose", then describe the canonical outfit/framing in full and end with negatives (no tie, no suit, no
flags, no text). Log the result as candidate `<asset>-01` and continue the normal flow (body pair from
that still). A near-straight-on result is acceptable when a 3/4 was asked if face and hair match — show
it with the note rather than silently re-rolling.

**Base-anchored, one accumulated pass — never chain renders.** Every revision is a `tier='render'` delta
referenced to the SAME chosen base candidate (the picked sketch cast) with the FULL accumulated change
list restated — "use picture 1 exactly as it is — only change: …" — not a fresh sketch roll and not the
previous render. Feeding a render output back as the next revision's reference degrades the look (makeup
contrast drifts, details creep) after 2–3 passes; go back to the base and re-apply everything asked for
so far, then log the result as the next candidate. After every delta, re-check every detail you already
had right: the model trades one token for another (a purple sports bra flips back to black the moment
the waistband or bust is changed, a half-zip reverts to full-zip). If a chain already drifted, the reset
is the base candidate + the whole wish list in one prompt, not another corrective delta.

**Clothing-geometry edits fight the reference anchor.** Reference-guided edits preserve the biggest
shapes of the reference image, so "low-rise" / "lower the waistband" is often ignored while other tokens
change (the high waistband is simply re-drawn). Describe the geometry, not the label, and add the
negatives: "the pants' top edge sits at the hip bones, well BELOW the navel; a long bare band of stomach
from the bra to the hip bones; not high-waisted; no fabric above the navel". **Name the cut with a garment
the model actually knows** — "low-rise cut like low-rise jeans, waistband at the top of the hips" moved the
waistband where "low-rise yoga pants/leggings" never did (that word carries a high-waisted prior). If it
still holds the old shape after two tries, make a fresh `tier='sketch'` text-only draft with the complete
description (no anchor) to get the silhouette, then render from what you like. Same for any shape the
reference keeps re-asserting (a garment cut, neckline, hair length).

**A colour that won't stick: tie it to something visible in the picture.** "Pink sports bra" alone lost to
the reference's purple bra; "the sports bra is the exact same dusty pink fabric as the pants — matching
set" broke the loop and pinned the colour. Same trick for a matched set, a trim colour, or a shoe colour:
describe it relative to another in-frame item rather than as a standalone adjective.

## Step 3 — body views from the anchor (render tier)

Full-body single-subject stills, `tier='render'`, `reference=<anchor>`:

- First try ONE render for both bodies: "two full-body views side by side: a 3/4 view from the front and a
  3/4 view from behind of the same woman as picture 1, identical outfit, standing relaxed, whole body head
  to toe". Two panels is much easier than the 3-panel layout that keeps collapsing.
- If that collapses (one view, outfit drift, third full-body front), fall back to two passes: front body
  (reference = anchor) → back body (references = anchor + the front still, so outfit/body/shoes lock).
- Always spell out the body and the shoes: "clearly a woman's body — wide hips, bust, soft arms" (headless
  bodies default male) and "simple plain hospital work shoes" (models drop shoes that were in a reference
  and default to bare feet).
- Lock costume details that drift between the two figures in words the model cannot miss: name the colour
  per view ("BLUE denim cut-off shorts in BOTH views, not black") and state what is blank ("print on the
  FRONT only — the back of the tee is plain blank fabric, no print"). The reference image alone does not
  hold them.
- Reference slots: several paths, one per line (flux-3-klein takes up to 10), named in the reply note as
  picture 1 / picture 2.

## Step 4 — heads off and sheet composite (PIL, deterministic)

Do NOT ask the model for headless bodies once consistency matters, and never send a still through a model to
remove a head (sketch regenerates a fresh picture from a text description and loses the body). Do the heads
off locally with PIL, zero render cost and no degradation.

**Head cover — flat filled ellipse in backdrop grey, whole head, to the collar (current standard).** Jay drew it himself on a stacked contact sheet to calibrate it: a flat filled ellipse in a light grey sampled from the backdrop (he used ≈(222,214,208)) over the complete head — face, hair and any hat/cap — ending at the collar ("no head is the goal; cut off above the collar"). The ellipse may extend past the top edge of the frame (top clipping is fine). Fit it to the head per character: head and hair shapes vary, so measure the head's extent first and keep shoulders and arms out of the ellipse. Two edge treatments, picked per case: a **soft fade (~16 px) centred on the collar line** is the tolerant default (Jay: a hard edge only works if you are precise; the soft edge absorbs a few pixels of error where head meets collar); a **hard edge** is cleanest when the collar line is certain (on the jock pair, with a clear collar line, Jay chose the hard-edged cut over the soft fade). A chin-only cut fails — the chin shows. Never go back to the old wide feathered circle (ghost caps, half-faded necks). Also keep the body render's own backdrop subtle (flat seamless grey, minimal gradient or shadow).

**Reading the head/collar line from pixels (Jay's rules of thumb):**
- **Colour break:** skin/hair is warm (R > B), a shirt collar is cool (B ≥ R) — scan down the neck centre for the first warm→cool transition and centre the fade there (chr-gov left figure ≈ y331).
- **Chin vs neck:** the silhouette edge runs more HORIZONTAL across the chin/jaw, then snaps to VERTICAL where the neck starts (edge-gradient orientation run check).
- The colour break fails when the garment is warm too (red letterman jacket, pink sports bra) — then measure the head box from row scans and use the clothing-aware mask below.
- **Shoulder line is the stop for low necklines.** Find where the silhouette widens into shoulders (a row-width jump) and end the head mask a little above it — Jay's rule of thumb: "find the shoulders and then go up a little". The block removes the HEAD only: never let it run past the neck onto the chest / upper chest / neckline (on a character with an exposed upper chest the ellipse swallowed the chest and Jay rejected it: "we shouldn't have the mask extend past the neck", "don't block out the chest").
- **Do NOT model a neck column.** Tried an extra narrow ellipse from the chin down to a low neckline to save the chest; Jay: "oof that's way worse, whatever rule that was can be disregarded." One flat head shape ending above the shoulders is the standard.
- **Tight ellipse = incomplete mask on a hair/sunglasses character.** A fitted ellipse left the ponytail strands and the sunglasses frame showing ("the affected area is relevant but the mask is not complete"). Fit the mask to the figure silhouette inside the head zone instead: per-row backdrop estimate from a clean image margin, figure = `sum|px − bg| > 45`, keep rows above the shoulder line, dilate ~8 px (`ImageFilter.MaxFilter(17)`), feather ~6 px, fill with the flat backdrop grey (keep the clothing-aware protection on top). Re-check zoomed crops for leftover hair at the silhouette edge.
- **A re-render moves the figures** even from the same anchor and prompt: re-measure gap, head box and collar on every new image. Reusing the previous candidate's coordinates put the ellipses off and left the chin visible.
- A vision grid reading is only a first guess (the same image read 190 vs 360) — confirm with a pixel scan.

**Verify with a zoomed crop per panel.** A full-sheet vision check reads a ghost cap as "shoulders
intact" and misses it; ask a separate question per body panel. With the flat ellipse there is nothing to
chase — a leftover cap/neck ghost means the ellipse is too small, so enlarge it rather than feathering it.
PIL passes are free but not silent: each mask attempt is the next candidate ID, shown with one line of
what changed — don't iterate five times quietly while Jay waits; say what you changed and let him steer.

**Long hair.** The flat ellipse covers the whole head; a ponytail or hair hanging BELOW the head
silhouette down the back may stay visible. Never enlarge the mask down the length of a ponytail — it eats
the mid-back and hides the lower-back curve the back view exists to show.

**Calibrating the head cover.** When the shape/position standard is in doubt, ask Jay for a worked
example: stack the un-wiped body renders into ONE labelled, downscaled, tall contact file (e.g. 640 px
wide, dark label strip above each), let him draw his covers on it in one pass, and read his shapes back
off the returned file (flat colour, hard edge, whole head to the collar, ellipse size relative to the
head). Then match that on the character in hand.

**Finding the cut line:** never trust one vision estimate of a pixel y — the same question returns wildly
different answers (190 vs 360 vs 300 on the same image). Draw a labelled grid over the image first
(horizontal lines every 25–50 px with the y value drawn at the left edge, `ImageDraw.line`/`text`), then ask
`vision_analyze` "which labelled line is the lowest point of the chin / top of the collar?". Use the
reported collar line as the wipe's lower bound (the mask must cover past the collar), then re-check the
composite and adjust by one grid step if neck skin or shoulder is cut. Where the headwear is dark, get the
head's true extent programmatically instead of trusting the grid read: scan rows for dark-pixel runs
(`lum < 150`) to get the cap's x-range, top row and head bottom — a vision grid reading was off by ~100 px
(it put the cap top at y=175 when content started at y=82). The generated body-pair order may be front-left/back-right; the sheet order is **left = headshot
(face framed large), centre = front 3/4 headless, right = back 3/4 headless** — reorder in the composite.

Then composite the three panels (headshot from the anchor | 3/4 front headless | 3/4 back headless)
into the landscape 1920×1080 sheet with PIL in a **tight comic-panel layout**: three equal-width panels
filling the whole frame (~634 px each), ~8 px light gutters between them, a 2 px dark border on each panel,
each figure scaled to fill its panel — no wide margins (Jay called the wide-gap layout choppy). Zoom the
headshot crop so the face fills its panel WITHOUT clipping the character's headwear — start the crop at
the frame top (y=0) and trim only the side margins so the whole cap/hat/helmet stays inside (a face-tight
crop cut the officer's peaked cap; the headshot is the character's main reference and must show the entire
headpiece). **Front
and back bodies must be the same size on the same baseline** — measure each figure's hair-top and
boot-bottom, crop to those, scale BOTH by one shared factor and align their feet on the same ground line;
measure those on the UN-WIPED render (once the head is wiped the bbox top is the shoulders and gives no
height);
independent fit-to-panel scaling leaves one body slightly bigger/lower and Jay catches it. Backdrop
colour sampled from the body image corner (e.g. `(192, 189, 188)`); the headshot may be cover-cropped to
fill its panel. Same PIL path does crops, freeze-frame grabs, background fill and end-card layout. Save
candidates and the final sheet outside the ARK root (`<project>-wip/<asset>/`) — ARK's `work/` only accepts
`<step>/<run_id>/` and any stray file there is an L1 error (`unexpected entry under work/`).

**Splitting a two-figure pair into panels (the common clip bug).** Never split at a fixed x (W/2, 512) and
never assume the render's pixel size — `tier='render'` ignores `aspect_ratio` and its output varies between
runs (1024×1536, 1376×1504 seen): read `im.size` first, then find the gap as an empty-column run (count
`lum < 170` pixels per column over the body rows; columns with near-zero count are background). Never
trust a tight bbox built from one corner colour — the backdrop gradient reads as content and the
crop slices a figure. Find the real vertical gap between the figures first (crop the seam strip and look at
it, or scan rows for the background run around the seam), split inside the gap, then check both panel edges:
**object pixels must never end in a straight vertical line at a panel border** — a straight edge there is a
crop clip, not a model clip. A sliver of the neighbouring figure's arm/shoe at a panel edge means the split
was wrong: move it into the gap and redo the composite from the *unedited* render. PIL is
non-destructive and the original stays on disk — never re-render to fix a crop mistake. Likewise don't
diagnose "the render clipped it" from a corner-colour pixel diff (the studio gradient fails that test):
crop the edge strip and vision-check it, or look for a flat straight boundary on the figure.

**When the figures overlap in x (no vertical gap exists at all).** A back-view figure's hand (bracelet) or
a foot often reaches across the middle, so every vertical line cuts something — check with a line drawn at
candidate x values and one `vision_analyze` question before committing to a split. Pixel-mask separation
(connected components) is not worth it: light clothing on a light backdrop defeats colour thresholds. The
fix is a re-render with spacing asked for explicitly in the prompt — "the two figures stand well APART —
a wide clear empty band of bare backdrop all the way down between them, arms and hands and feet stay on
their own side, nothing crosses the middle" — referenced to the same anchor cast; then the split is clean.
A spacing re-render is still a fresh render, so restate every approved detail — the layout wording pulls
the model's attention and unrelated wardrobe drifts (a spaced re-render turned approved slim jeans into a
bulky "diaper" look until the prompt said "white low-rise skinny jeans that fit neatly and smoothly —
natural flat crotch, no bulk", with the low-rise wording and back-view pose restated in full). Re-check
the approved garment/shape details and the pose on the spacing re-render before showing it.

**Recompose when the standard changes after a sheet was approved.** Rebuild the sheet from the saved
unedited renders + the approved headshot with the same PIL wipe/composite steps — no fresh render —
log it as the next candidate ID, show it, and on approval publish it as the next version (`v002`) of the
same `ref-sheet` product (new payload sha → new verdict entry → new run receipt → staging manifest →
`spms_publish`). Earlier approved versions stay in `publish/`; ARK versions are append-only.

**Refactor the roster one character at a time.** When the head-cut recipe improves (e.g. the clothing-aware
mask), offer to rebuild every previously approved character sheet with the new recipe from the same saved
renders — re-measuring gap, head box and collar on each source pair — and present them ONE character at
a time: log as the next candidate ID, show the sheet, wait for Jay's approval, publish as the next
version, then move on. He approves the refactored plates individually, not as a batch.

**The mask must never eat the collar — use a clothing-aware mask.** On a high or banded collar (letterman, sports bra, tee neckline) a single ellipse cross the neck bites into the collar and Jay rejects it. Instead of shrinking the ellipse, subtract the clothing from the mask: build the ellipse generous, then zero the mask on pixels that are clothing — saturated jacket red (`r > 110 & g < 75 & b < 75`; a loose "reddish" test like `r > g + 35` also matches warm skin in shadow and punches holes in the face) and white tee/collar (`mx - mn < 25 & mx > 175`) applied only BELOW the collar row (y > ~300), otherwise bright skin and teeth get excluded too. Feather the result ~8 px. The collar then survives whole while face, hair and neck are covered. **Sample the garment colour per character first** (print pixel values across the collar row and pick strict thresholds — the letterman jacket red was ≈(151,13,16), far from skin): the predicate is per-character, not one universal rule. **Y-gate every low-saturation/bright predicate.** A low-sat-bright rule for a grey hoodie also matches BLOND hair and bright skin — applying it ungated wiped holes through the mother's updo and face and left phantom head shapes; gating it to `y > collar_row - a little` fixed it. If protection is cutting hair/skin, the predicate is too broad or not y-gated; if a collar is being eaten, widen the ellipse rather than dropping protection. Jay's note: a mask does not have to be one shape — several shapes are allowed when one ellipse fits badly — but do not use that freedom to model a NECK column down to a low neckline: the chin→neckline column was tried on the admom plate and Jay rejected it outright. Keep the block to the head area, ending above the shoulder line.

## Head-block toolbox — pick per figure (decision table)

| case | mask | example |
|---|---|---|
| plain shirt, bare neck, readable collar line | ellipse + ~16 px soft fade centred on the warm→cool collar break | chr-gov (first pass) |
| cool garment vs warm skin, collar must survive exactly | generous ellipse MINUS cool pixels `b >= r & b > 120` | chr-gov refactor |
| saturated garment (letterman jacket, pink bra) | ellipse MINUS saturated garment colour, white clothing y-gated below the collar row | chr-jock, chr-admom front |
| hair / ponytail / sunglasses stick out of any ellipse | silhouette mask: per-row bg from a clean margin, `fg = sum|px-bg| > 45`, keep rows above the shoulder line, `MaxFilter(17)` dilate, blur ~6 | chr-admom |
| capped / dark headwear | ellipse over head+cap; scan dark rows (`lum < 150`) for the cap's x-range/top | chr-officer |
| high band collar, flat/gradient grey backdrop | silhouette mask above the shoulder line + interpolated bg-gradient fill (ghost-free without any colour protection) | chr-adson |

Colour predicates that worked (ALWAYS sample the character's actual pixels first — thresholds are per character):
- letterman jacket red: `r > 110 & g < 75 & b < 75` (a loose `r > g + 35` also matches warm skin in shadow — eats lips/chin)
- pink sports bra: `r > 180 & abs(g-b) < 25 & r-b > 30`
- white tee/collar: `mx - mn < 25 & mx > 175` — y-gate below the collar row (also matches bright skin and teeth)
- grey hoodie: `mx - mn < 22 & mx > 150` — y-gate below ~300 (also matches blond hair and bright skin)
- light-blue shirt: `b >= r & b > 120` (cool)

**Fill grey must come from THIS image.** `col = np.median(a[:20].reshape(-1,3), axis=0)` (or a clean margin). Hard-coding (222,214,208) on a pair whose backdrop was (215,211,211) left a visible ghost silhouette of the masked head — the mask looked "incomplete" though coverage was right.

**Gradient backdrops defeat the silhouette bg model.** Taking per-row bg from one margin only works on a flat backdrop; a vignette/gradient makes the diff flag whole rows as figure (fg stretching to the frame edge). Try interpolating bg between left and right margins per row first (`bgL*(1-t) + bgR*t`, t = x/(W-1)); check it by the residual on the border strips (mean |px − model| ≲ 1 level means it fits). If it fits, use the same model as the mask FILL — one median grey still leaves a faint ghost on a gradient backdrop, the per-pixel model does not. If the interpolated model still flags whole rows, fall back to ellipse + clothing-colour protection (chr-gov case).

**Chroma-green backdrop — tried and rejected, don't reach for it.** Keying a green-screen body pair does work in PIL — `green = G - max(R,B)`, backdrop `green > 35` (figure ≈ 0 or negative, backdrop ≈ 55–70), blur the mask ~1.5 px, despill the figure with `G = min(G, max(R,B))`, then paste on neutral grey using the green shot's own luminance as a shade map (`shade = clip(lum / median(lum_bg), 0.55, 1.25) * (192,189,188)`) so vignette and floor shadow survive. It also makes the head box, collar and gap exact numbers. But the render still comes back with a gradient and edge spill, the despilled edge reads as an outline around the figure, the collar still gets eaten on the back view, and Jay judged the result not worth the squeeze. Stay on the plain grey pair + clothing-aware mask; keep this recipe only as a last resort. Untested
alternative worth a try later (Jay is curious): a black-and-white transparency checkerboard backdrop —
the checker frequency segments trivially and, being achromatic, has no colour spill to despill; it also
reads as a technical plate rather than a scene. Pitch it before using it on a real character.

## Vision check before showing Jay

Run `vision_analyze` on each candidate against the standard. A hard failure is NOT re-rolled silently —
show it with its ID, the one-line reason and your recommendation, and wait for Jay's go/stop before the
next render (he wants to be in the loop while tokens burn, not after). Hard fails:
- **Character sheet (current standard — 3 panels, one landscape image, order fixed):** left = headshot
  framed large (3/4 or head-on, upper chest up); centre = 3/4 view from the front, head omitted; right =
  3/4 view from behind, head omitted. Real body (not a mannequin), identical outfit + shoes in both body
  panels, plain seamless backdrop, no text, no clipped feet, arms intact (not clipped by the wipe).
- **Prop:** isolated hero three-quarter + orthographic angles on neutral seamless, true colours/materials.
- **Location:** empty (no cast, no cars, no text), spatial-bible sheet — true top-down bird's-eye + four
  ground-level POV wides N/E/S/W, objects consistent across views, same time of day in every panel (see
  the Location sheets section below).
Hard fails to re-roll: heads present in body panels, mannequin neck stubs, straight-on instead of 3/4, outfit
or body drift between panels, face that doesn't belong to the body, bare feet when shoes exist, a distorted
or asymmetric face, a "three views" sheet, three full-body fronts instead of the headshot, a headshot that
clips the character's hat/cap/helmet, a head-wipe ghost of the cap or leftover neck, a figure whose
arm/shoe ends in a straight line at a panel border (crop clip — fix the split, not the render).

## Multi-panel prompts are flaky — do not fight them

Text-to-image ignores polite layout requests: "front / three-quarter / profile / full-body" returns three
panels (repeats front), swaps outfits; "headless mannequin" returns stubs; "head omitted from the neck up"
keeps the heads. Even a wording that once produced a clean 3-panel ("real … body from the neck down only …
head is completely absent … neck ends cleanly at the collar, NOT a mannequin … turned 45 degrees … no head in
the body panels") only works intermittently — flux-3-klein with a face reference restores the heads or
collapses the headshot into a third full-body. Treat any multi-panel one-shot as a draft attempt only; the
reliable route is separate views (Step 3) + PIL composite (Step 4) + heads wiped in post.

## Consistency — one anchor, never splice candidates

Fresh text-to-image rerolls a new person every time; text alone cannot carry identity. Keep one anchor
(the approved chest-up headshot) and reference it in every later still (back view: anchor + front still).
Do NOT assemble a character out of pieces of different candidates (swap a face from B onto A's body): Jay
rejects piece-swapping outright. If a round is off, start from the anchor again with a cleaner prompt.

## Prop sheets — hero 3/4 first, orthographic views after

A prop plate is the object isolated on a seamless neutral backdrop at its true colours/materials, no text
or logos. Sequence that worked:

1. **Draft at `sketch` with 2–3 slightly DIFFERENT prompts, not identical rerolls.** Same brief, each
   reading a different vibe (e.g. straight from the brief / gaming-throne lean / serious racing-bucket lean),
   `aspect_ratio='landscape'`, one call each (~$0.015). Log them as candidate IDs and show all of them;
   Jay picks the one that matches the vibe by ID. He may also just take the winning prompt straight to a
   stronger model instead of working the sketch.
   **Replica props collapse in sketch tier.** When the prop imitates a known object (a lightsaber hilt,
   etc.) brief text gives a generic tube — the detail has to be spelled out as the replica's parts:
   ribbed grip, emitter with concentric rings, control box with red power button, grid-textured grip
   area, orange switch box, ridged pommel with visible screws — and the prompt should say it is a
   "very good / theme-park replica of a Star Wars lightsaber hilt" (Jay may hand you reference photos
   and ask for **pastiche** prompts from them: describe the parts, don't pass the photos — sketch has no
   ref slots, and he may want the text option first). When a round comes back with extra fittings, the
   fix is "no side protrusions, no control box/buttons sticking out — handle only" (clean hilt
   silhouette like the official prop replicas). A primary sketch that reads a bit plain is a fine base —
   the render delta adds the detail.
2. **Fix missing features with ONE `render` delta on the picked sketch.** "Use picture 1 as the base — the
   same <object>, same accents/backdrop. Changes: (1) add …, (2) make … more prominent. Keep everything
   else identical: <angle, light, no text>". The delta edit is the normal place to add a part the sketch
   dropped or to push a detail (a cup holder, a speaker grille) into visibility — the picked sketch stays
   the anchor, the render candidate becomes the hero.
3. **Then the orthographic views from the hero** (front / side / back), same render tier, referenced to
   the hero so materials and colours hold. Wording that worked: "Use picture 1 as the base — the exact
   same <object> (<list the parts that must survive: colours, accents, graphics, fittings>). Render a
   straight-on ORTHOGRAPHIC FRONT view of it: camera level with the centre, no perspective tilt, full
   object centred in frame against the same seamless neutral light-grey backdrop, soft studio light.
   Photorealistic product photography, no text, no logos." — same for SIDE PROFILE ("in pure profile
   facing left") and BACK. One call each, restating the parts every time.
   **Vision-check the view DIRECTION of every ortho before compositing — a "side profile" roll often
   comes back as another head-on FRONT** (the model defaults to the hero's angle from the reference).
   Re-roll just that view with the geometry spelled out: "pure ORTHOGRAPHIC SIDE PROFILE: the car's full
   left side seen from exactly 90 degrees, front bumper at the LEFT of frame, rear bumper at the RIGHT,
   both wheels in line, no grille or taillights facing the camera" — that wording produced a true profile
   first try where "SIDE PROFILE, facing left" had not. Never compose a sheet with a duplicated view.
   **If the side roll drifts to a DIFFERENT vehicle** (e.g. the boxy white SUV came back as a compact
   concept pickup with a bed), re-roll the side with BOTH references — the hero AND the back view — and
   forbid the wrong body shape in words: "a big boxy four-door SUV with an enclosed cabin, a flat vertical
   rear pillar and a normal upright SUV tailgate with the spare wheel on it — NOT a pickup, no open bed, no
   concept-car geometry". The back view pins the rear; the hero alone does not. Also add "no readable
   badges, no badge lettering" — the model writes the real marque onto the tailgate otherwise (Jay may
   accept it; flag it on the sheet rather than not mentioning it).
   **Vehicles go through the same recipe from text — no photo reference needed.** A battered late-90s
   Japanese compact sedan in faded gold and a 2026 Hummer EV both read correctly from a single sketch
   prompt (3/4 front). Render the hero on a seamless studio floor, not the street ("the whole car in
   frame on a seamless neutral light-grey studio floor and background — no street, no buildings, no
   people; worn dusty gold paint, small dents and scuffs, ordinary hubcaps"), then the usual
   front/side/back orthos from the hero.
4. **Composite (1920×1080):** hero 3/4 large on the LEFT (~42% width); a 2×2 on the RIGHT = front,
   side, back, plus a DETAIL tile (a crop of the hero on the part that sells the prop — e.g. headrest
   speakers / armrest cup-holders). Cover-crop the small tiles, but the hero panel must NOT clip the
   object: measure the object's extent first with ONE `vision_analyze` question ("at what % of image
   width does the seat's left edge / right edge sit, and top / bottom % of height"), then slide the crop
   window to centre on that bbox rather than the image centre — centring a 16:9 hero into the tall left
   panel shaved ~100 px off the object's left edge. Jay judged contain-fit letterboxing WORSE than the
   full-bleed cover crop with a shifted window; only fall back to contain (padded with the sampled
   backdrop grey) if the window is narrower than the object at any offset. **The detail tile must be
   cropped at the panel's own aspect, never resized across aspects** — a taller crop squeezed into the
   panel turned a round red button into a football (rejected sheet; re-crop the detail at `w = h × rw/rh`
   from the hero) — and keep the detail tile readable as a whole feature, not a macro: a tile cropped to
   just the "$1,000" block was called "too zoomed in"; widen it to the whole form/feature (header +
   amount + body, or the whole emitter/control area). Round features (buttons, speaker grilles, knobs)
   are the tell to check on the sheet.
   For a tall slim product the object may occupy only ~15% of the 16:9 frame width — measure its x%, y%
   band (luminance threshold or one vision question) before choosing either the hero window or the
   ortho/square panel crops; take the detail crop from the hero's upper half (emitter + controls).
   **Wide vehicles / any plate already in 16:9:** if all four plates (hero, front, side, back) are 16:9,
   skip the hero-left layout and composite a clean 2×2 grid across 1920×1080 — cells are 956×536 ≈ 16:9,
   so nothing is cropped or stretched (hero top-left, front top-right, side bottom-left, back
   bottom-right); no detail tile needed. A bitmap luminance threshold on a studio-floor gradient flags the
   whole frame as content — use one vision question for the object's % bbox instead of guessing.
5. Vision-check the hero and the orthos against the prop standard before showing: isolated, true
   colours, no text, and the requested parts visible AND in the right place — a cup-holder moulded into
   the front of the base is not an armrest cup-holder; check placement, not just presence (a fix then
   needs one more delta from the hero, and the orthos are re-wheeled only if their hero changes).
6. **Text-bearing props (citation, ticket, sign, label): put the exact string in double quotes in the
   prompt** ("$1,000" big and bold on the form) and describe everything else as "lines of small illegible
   print". The model renders the quoted string cleanly and invents gibberish for the small print — fine at
   prop distance, so do not push the detail crop hard into the fine print. Vision-check the quoted string
   does read correctly ("does the form clearly read $1,000?") and that there is no real logo/seal — the
   seal is a generic shield. Format the size/scale in the same prompt when Jay flags it ("a SMALL metal
   clipboard, about 6 by 9 inches — hand-sized, small clip, the form nearly the same size as the board").
7. **Flat objects do not take front/side/back orthos.** For a clipboard/ticket the multi-angle set is the
   flat lay (hero), a three-quarter tilted view on the surface, a straight-on EDGE/side view and the BACK
   — plus the detail crop of the string that must be legible.

Quote the cost with each proposal: 3 sketch drafts ≈ $0.045, each render ≈ $0.042.

## Shot storyboard keyframes

Same ladder on `--shot sq/sh` compile; `aspect_ratio='portrait'` for a vertical project. The approved still
is the shot's storyboard frame and the input to the motion step; asset appearance comes from the approved
reference stills referenced in the compile, not from restated description.

## Publish the approved design still to ARK (`asset:*:design`)

Only once Jay approves the sheet candidate in chat. Steps that actually pass L1:

1. **Products allowlist.** `project.json` needs `products` listing the label you publish under, e.g.
   `{"design": ["ref-sheet"], "voice": ["voice-take"], "visual": ["first-frame"], "motion": ["picture"],
   "sound": ["dialogue-padded"], "edit": ["master"]}` — the publisher refuses a label that is not listed.
2. **Run receipt.** Create `assets/<id>/work/design/r-<8hex>/` with `run.json` + the payload file named in
   `outputs[].path` (every file in the run dir must be listed in `outputs`). Minimal valid receipt for a
   PIL composite: `scope:"asset"`, `asset_id`, `step:"design"`, `product:<label>`, `status:"completed"`,
   `provider:"local-pil"`, `model:"pil-composite"`, `mode:"post"`, `recipe:{id,version}`, `prompt` (what the
   sheet is: three panels, head wipe, layout), `params` (size, layout numbers, source files), `timing:
   {frame_rate, frames:1, rounding:"n/a (still)"}`, `inputs:[{role, sha256, slot_index:-1}, …]` (hash-only
   refs to the headshot/anchor and body-pair renders that went into the composite), `outputs:[{path,
   sha256, bytes, kind:"image"}]`, `cost_reported:0.0`.
3. **Verdict (director approved).** Write the approved verdict into `registries/verdicts.json` via the
   `spms_apply` tool (direct write_file/patch on `registries/` is blocked) — one entry keyed by the payload
   sha256: `{"verdict":"approved","path":"assets/<id>/publish/design/<label>/v001/<file>","name":…,
   "note":…,"by":"director","at":…,"keeper": <same path>}`. The publisher re-checks this live verdict.
4. **Staging manifest.** In a scratch dir outside `publish/`/`deliverables/`: `manifest.json` with `scope:
   "asset"`, `asset_id`, `step:"design"`, `product`, `version:"v001"`, `payloads:[{path:"<id>_design_<label>
   _v001.png", role:"primary", sha256, bytes, mime:"image/png", media:{kind:"image",width:1920,height:1080}}]`,
   `dependencies:[]`, `provenance` (script_revision, run_id, recipe, prompt, params, provider, model, mode,
   timing, inputs), `approval:{status:"approved", registry:"registries/verdicts.json", primary_sha256: sha,
   by:"director", at:…}`. Copy the payload into the staging dir under its final name.
5. **Publish.** `python3 ark/spms_publish.py <root> <staging> --scope asset --asset <id> --step design
   --product <label> --level L1` → prints `published assets/<id>/publish/design/<label>/v001`. Then
   `validate.py --level L1` is clean and QM's `asset:<id>:design` flips done by itself (`ark-approved`
   gate).
6. **Provenance `inputs` need `slot_index` in BOTH places.** Every input entry in the run receipt AND in
   the staging manifest's `provenance.inputs` must carry `"slot_index": -1` (PIL-composited inputs use
   -1, same as hash-only refs). Omitting it fails L1 with `schema violation at inputs/N: 'slot_index' is
   a required property`; a failed publish can still burn the version number and leave the verdict entry
   pointing at a `v001` keeper that does not exist (`WARN: keeper copy missing for approved …`). Fix:
   add the field, re-run the publisher, then rewrite that verdict entry's `path`/`keeper`/`name` to the
   version the publisher actually allocated (e.g. `v002`) and re-validate until L1 is 0/0.

## Sogni content filter blocks (prompt rejected — not an outage)

`media_image tier='render'` can fail in ~3 s with `Sogni workflow … ended failed: status failed`. The
plugin's message does not say why; the workflow event does — fetch
`GET https://api.sogni.ai/v1/creative-agent/workflows/<workflow_id>` (`Authorization: Bearer
$SOGNI_API_KEY`) and read `data.workflow.plan.events[].message`: **"Sorry, we couldn't create this one.
Please reword your prompt and try again. Nothing was charged."** That is Sogni's prompt filter, the call
is not billed, and retrying the same prompt will fail the same way — reword instead. A run that takes
20+ s and then fails is a real workflow failure (retry once); a ~3 s failure twice on the same prompt is
the filter.

A reword that got the same body-pair through (filter is about body/minor phrasing, not costume details):
- "teenage boy … about 14" instead of "14-year-old boy"
- "heavy-set" instead of "comically fat"; "small upturned nose" instead of "pig-like nose"; "narrow eyes"
  instead of "squinty eyes"
- "baggy blue denim cut-off shorts to the knee" instead of "jorts falling off his hip"; keep the tee loose,
  not "stretched tight over his belly"
- keep every wardrobe detail (front print only, blank back, boots, bracelets) — those are not the problem

## Cost watch

Rerolling one character across 6 sketch rounds + 10 renders burned ~$0.27 (half the whole film's design
budget). After ~2 drafts of one asset miss, stop and report what you have plus the credits burned
(sketch ≈ $0.015/img, render ≈ $0.02 actual — ~4 sparks, not the 1.8-Spark sheet figure) instead of re-rolling blind. Count actual spend from disk rather than memory: every generated image lands in `/opt/data/cache/generated/images/` named `sketch_<ts>_<hash>.png`
or `render_<ts>_<hash>.png` — count the files for the run window and multiply by the per-tier price. Sogni's
own ledger is `/opt/data/cache/media-watch/sogni_spend.json` (`days[].paid_spark` for the UTC date ×
`usd_per_spark` = $0.005) — quote that for renders and add sketches at ~$0.015/img; the model-token spend is
not in it (the usage report script may be stale). A
cancelled/abandoned `media_image` call can still land a file (and bill) a few seconds later; check the
folder before assuming it did not. Filter-blocked workflows ("Nothing was charged") cost $0. PIL edits
(head wipe, panel composite, crops) are local and cost nothing — only generated images show up in the
folder count.

Keep the generalizable lessons in the studio repo's durable notes
(`/opt/data/projects/studio/docs/model-notes/image-model-tuning-<date>.md` — moved out of the project
notes folder so they are structure, not examples; sync/push the `studio` repo after edits) — what wording
works per model, the filter blocks, tier capability — so the next production starts from them instead of
re-learning.

## Location sheets — spatial bible (agreed standard)

A location reference is a **spatial bible, not shot coverage** (Jay): its job is to articulate the space
(where everything is relative to everything else), not to preview frames and never a scene's camera setup. The recipe below is the EXTERIOR standard; interiors use option A (two anchor plates, no plan, no E/W — see the Interiors bullets). Do not propose the character 3-panel layout, and ignore the rule text's "plain seamless background" — it is wrong for a room.

- **Sheet:** one landscape 1920×1080. **Bird's-eye = true TOP-DOWN** (straight overhead, roof/ground seen
  from above, no horizon — a 3/4 perspective is a POV, not a plan) big on the LEFT (~42% width); four
  **ground-level eye-level POV wides** from one standing point facing **N / E / S / W** in a 2×2 on the
  right: N top-left, E top-right, S bottom-left, W bottom-right; ~8 px gutters.
- **Build sequentially so objects overlap and drift shows at once** (each new angle references the plan
  plus the previous view):
  1. **Bird's-eye** (sketch, 2 candidates, pick). Prompt the actual building and context — e.g. a
     low-rent LA **Spanish-style quadplex**: at least four attached units under one continuous red clay
     tile roof (count the doors back with vision; the model drifts to a triplex), pale weathered stucco,
     cracked asphalt driveway/parking strip, worn steps, community mailboxes, overflowing bins,
     bougainvillea / agave / small palm / dry weeds (unkempt, not squalid). Frame the bird's-eye on the
     front-door entry, not a generic roofline. **Doors are plain commercial slab/metal doors** — the
     stucco arch belongs to the building edifice, not the door shape (no mission-style arched wood
     door). A first pass read "too glum"; grey northern light is wrong — the California sun, tile and
     plants are the point.
  2. **POV north** (render tier, reference = chosen bird's-eye): "ground-level eye-level POV wide,
     standing on the cracked asphalt looking toward the building — facing NORTH", same building, all
     details restated.
  3. **POV east** (reference = bird's-eye + north): "turned 90° right from the north view — facing
     EAST"; say **"it is the SAME building — only the east corner/end is in frame at the LEFT edge"**,
     rest is lot / sidewalk / low wall / palms — without that the model invents a different building.
  4. **POV south** (reference = bird's-eye + north): 180° away from the building — foreground asphalt,
     curb, empty street, low wall, palms, distant low houses, a streetlamp.
  5. **POV west**: 90° left of north — mirror of east (west corner at the RIGHT edge of frame).
- **Lighting = the scene's time of day, identical in every panel.** For the AB 435 act-1 exterior that
  is early-morning **pre-dawn**: cool blue-grey ambient, no sun, dull porch light on. A warm golden
  "morning" pass was rejected ("it should be early morning pre-dawn"); state the light in every POV
  prompt.
- No people, no cars, no readable text in any panel. Render-tier POVs came back 1536×1024 landscape —
  cover-crop each into its panel.
- **One-shot mode (after the recipe is calibrated).** When Jay asks to "one shot" a location, make ONE pick per angle with no mid-course check-ins: bird's-eye sketch with `variants=1`, then the four POVs at render tier, compose the sheet, and present all five candidate images + the composed sheet at the end so he can rate how close it came. Both exteriors done this way (parking lot, high-school campus) were accepted without re-rolls; interiors stay the harder case.
- **Same complex, same building words.** When a second exterior belongs to the same complex (the parking lot behind the apartment front), carry the same building description into the bird's-eye prompt (same low-rent Spanish-style quadplex, red clay tile roof, pale weathered stucco, palms) and mention it is the parking lot behind that building — otherwise the model draws a different complex and the two location sheets do not sit together.
- **Affluent high-school campus (Act 3) reads like a small college, not a school gate.** A palm-lined gate + "campus entrance" pass was rejected as too small. What Jay asked for: large grounds, a big open green field (running-track edge), a tall Spanish-style **clock tower** rising over low stucco campus buildings with red clay tile roofs, big manicured lawns — and the area actually used is the **student drop-off roundabout** (circular drive + landscaped centre island). The bird's-eye, the south view and the roundabout POVs must all show an **exit road leaving the roundabout out to the street**.
- **If the top-down plan drifts from the POVs (buildings move), stop text-sketching it: derive the bird's-eye FROM the four POVs.** `tier='render'`, `reference` = the four POV images (4 slots), prompt: "these four pictures are ground-level views of ONE campus … render the TRUE TOP-DOWN 90-degree bird's-eye plan of exactly this campus, matching them: same roundabout, same exit road, same field, same buildings, same clock tower where it stands in the views". That gave a plan the POVs agreed with, where two fresh sketch attempts had moved the buildings each time.
- **East/West: try "rotate the camera" from the north view.** When plan+north re-rolls kept inventing a different building for E/W, the wording that came closest was to pass ONLY the north POV as the reference: "rotate the camera 90° LEFT (RIGHT) from that exact same spot — what sits on the LEFT (RIGHT) edge of this picture becomes the centre of the new frame … keep the identical time of day, light, colour, architecture and distance — same campus, just turned". It is still approximate (buildings still move a little) — Jay accepted it as "close enough, the video gen model will understand the space": after ~2 attempts on a direction, stop re-rolling and move on.
- **Duplicate asset ids for one physical space** (e.g. a separate drop-off location that is really the campus entrance roundabout): cancel the duplicate's design step in QM (`qm cancel asset:<id>:design --reason 'same space as <other>'`), add a "same physical space as `<other id>` — use that reference sheet" note to its `asset.md`, re-validate L1. Don't generate a second sheet for the same place.
- **Interiors: pin the layout in words, then the entry POV wide.** Start with the view over the front door ("standing just inside the front door looking in") at eye level; have the user state what is where — e.g. flat-screen TV on the LEFT wall, couch on the RIGHT with its back to the kitchen (the living/kitchen divider, kitchen just out of frame), coffee table between, short hall off to one side to the bathroom and two bedroom doors. 2 sketch candidates; the fixes are furniture position and room scale, so restate those exact relations ("flatscreen on the left wall", "couch on the right creating the division with the kitchen just out of frame", "a little bit bigger apartment") in every prompt.
- **Interior prompt pitfalls (first interior, learned the hard way):**
  - **Say what is BEHIND the camera.** Any object the prompt mentions gets drawn somewhere in frame — naming the hall in a view from the front door put the hall where the front door should be. Write it explicitly: "the front door and the short hallway to the bathroom and two bedrooms are BEHIND the camera — not visible in this shot"; then leave the hall out of the in-frame list.
  - **Name the circulation space when scale matters.** "A bit bigger room" alone left the sofa blocking the kitchen; the working wording is "the room is wide enough that there is a clear walkway/passage BEHIND the sofa leading through to the kitchen (kitchen mostly out of frame right, edge of a bar counter possible)".
  - **Knocking a wall down = render delta on the base sketch, and say the absence twice.** "Knock down the wall behind the couch" alone made an archway to the SIDE of the sofa instead of clearing it. Use: "there is NOTHING behind the sofa — knock down that wall completely, no wall, no archway, no obstruction; the space opens straight back" AND name the replacement feature: "a kitchen BAR COUNTER marks where the kitchen starts, with cabinets and a sink beyond it". One delta from the base candidate, not a chain.
  - **Top-down from an interior wide comes back as a cutaway/dollhouse model, not a flat floor plan.** A render referenced to the approved interior wide gave a nice 3D dollhouse plan (sofa, TV wall, kitchen bar + cabinets, hall with bathroom and two bedroom doors) — usable as the spatial plan, but show it and say what it is before spending another roll on a flatter plan.
  - **An interior top-down will not reliably agree with the entry view — stop after ~2 tries and drop the plan panel.** Text-sketch plans (two scales), a dollhouse cutaway and a plan rendered FROM the accepted north view all moved the hall / kitchen bar / TV wall relative to the entry view; Jay judged it a generative-model limit and kept the entry view as the reference ("this view is very workable for the scene"). So the ADOPTED interior policy is **option A — two anchor plates only**: the entry view looking in (north) and the reverse view of the door wall/hall (south), composed 2-up at 1920×1080 with no bird's-eye and no E/W panes (loc-apartment-int v001: anchors north -14 / south -25, recipe `location-sheet-composite` 0.3.0, layout `2up`). Any other direction is written in text in the shot prompt against the anchors' look ("use picture 2 only for the room's look — not framing"). The rotate-the-camera E/W and south re-rolls were abandoned: they mirrored or reshuffled the room and never obeyed the reference's geography. A sketch-quality anchor is fine as a reference — no render-quality polish pass (declined).
- **Partial keep when one direction is off.** If most panels are consistent and only one or two views drift, keep the good panels (e.g. bird's-eye, north, south) and re-roll ONLY the drifted directions referenced to the new plan + the good north view (say which side per the plan, e.g. "clock tower only where the plan puts it"); recompose the sheet from the kept panels + the new ones — don't regenerate the whole set.
- **One-shot mode note (caveat):** the one-pick-per-angle mode above is for a calibrated, simple exterior; for a new or complex location (e.g. a campus) expect a feedback round and treat the first sheet as a draft to be critiqued (the campus took a re-roll of the concept, then a derived plan, then two direction re-rolls).
- Compose with PIL: bird's-eye panel = left column full height, the four POVs cover-cropped into the
  2×2; log as the next candidate ID; approve → publish as `ref-sheet` (same run-receipt → verdict →
  staging → `spms_publish.py` flow, asset scope).
- Hard fails: bird's-eye not truly overhead; triplex for quadplex; arched wooden doors; a POV that is a
  different building, a different season/light, or contains people/cars/text.
