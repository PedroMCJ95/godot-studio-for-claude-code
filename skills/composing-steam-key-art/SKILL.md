---
name: composing-steam-key-art
description: >-
  Use when a Godot PC/Steam game (e.g. the example game) needs key art, a cover, store capsules (header, small, main,
  vertical), library art (600×900 capsule, hero, transparent logo) or a page background; when someone says "make the
  cover", "key art", "Steam capsules", "library hero", "put the logo on top", "cover render in Blender", "the cover
  does not look like the game", "the characters face away", "the main resource material comes out blown out", "the landmark creature
  shows only one limb"; or before proposing AI images (FLUX, Kontext, Replicate, Recraft) for store art or a logo.
---

# Composing key art and Steam capsules

Key art faithful to the game: a Blender scene with the real glb files, checked with numbers and by eye, a vector logo on top and every Steam format recomposed, not cropped or stretched.

- **Who uses it:** `lowpoly-modeler` (Opus) owns the scene, the render and the checks.
- **The main thread:** commissions the row, looks at the images and presents the options to the project owner.
- **`godot-3d-animator`:** only if a new pose or rig is needed.
- **`game-brand-designer`:** owner of the logo (SVG, manual, transparent logo). Here it is only placed with `keyart.sh put`, and the brand designer checks the delivery against its manual (clear space, minimum sizes).
- **`game-concept-artist`:** concept of a missing piece or redesign of the protagonist (its section B); it does not compose the scene.
- **`creative-director`:** reviews the 3 variants read-only against pillars and decisions before they reach the project owner.
- **`steam-release-engineer`:** uploads the pieces and runs the store page.
- **Store screenshots** (real game): `publishing-godot-games-on-steam`.

Tools, in `~/.claude/skills/composing-steam-key-art/scripts/`:
- `framing.py` reads the `.blend` and checks faces, cropping, blur and limbs (of a landmark creature; the option is called `--creature` by the script's convention).
- `keyart.sh` measures the brightness of the main resource material (subcommand `resource`), the flat image and the logo contrast, composes the formats, checks the sizes and builds the contact sheet.

First step, always: `ls ~/.claude/skills/composing-steam-key-art/scripts/{framing.py,keyart.sh}`. If one is missing, stop and say so: without them there are no checks.

They are called with their interpreter, and `K` is defined in every block because the shell does not keep variables between calls.

Paths of the example game:
- repo: `<project-path>`;
- glb: `assets/models/lowpoly/`;
- evidence: `<project-path>-evidence/<ROW>/`.

In another game, the equivalent ones from its `CLAUDE.md`.

## 0. Work order (the agent's sheet carries these ten points)

1. **Row and decision:** row ID, ROADMAP item it hangs from, reference of the decision that opens it and whether it clashes with frozen content (section 1).
2. **Route:** Blender with real glb files. AI only as a sketch, marked and kept out of the delivery (section 2).
3. **Leads** by armature object name: closed list in the brief. Only they make `framing.py` fail (section 4).
4. **Background landmark creature** (script option `--creature`): decided by the rig measurement (`asym_pose`). If the rig is fine, limbs open. If it is asymmetric, a silhouette in half-light with backlight, announced in the presentation (section 5).
5. **A/B of the main resource material** at 960×540 with ≥ 64 samples, same denoiser and seed, one variable at a time (section 6).
6. **Cost:** previews ≈ 1-2 min each; finals only of the chosen camera, ≈ 25 min in series through the queue (section 7).
7. **Checks** with the tools plus a looked-at crop of each face, of the landmark creature and of the main resource material, in a loop until 0 failures (section 8).
8. **Formats:** recomposed with `background`/`put`, with logo contrast measured and without covering faces. `formats` at `FORMATS_END failures=0` (section 9).
9. **The project owner chooses:** 3 camera variants of the key art, reviewed first by `creative-director`. The studio recommends one but does not discard any (section 11). Without a logo: REQUEST to `game-brand-designer` (section 10).
10. **Report ≤ 10 lines** in terse style, with the AI used (none, or what and where).

## 1. Before starting: row, roadmap and freeze

The sheet is created by `game-producer` and cites three things.

**ROADMAP item.** The row "Logo, capsules, store page and Steam screenshots" (if it was done and a new decision reopens it, say so). It is tied to the "coming soon" page row of the backlog, which is on the critical path of the release.

**Frozen content.** If the game is frozen for its version 1.0 (except fixes, polish, Steam and whatever removes a release blocker):
- Key art and capsules are store material, so they are in.
- A new asset inside the game, such as a redesigned creature, only enters with a decision from the project owner asking for it (for example, a slim redesign with the same rig and the same bones).
- That asset goes in its own modeling row, with the game's gate, never hidden inside the cover's row.

**The project owner's literal request** and the reference of their decision. Example request:
- a character doing the game's main action, face visible;
- one signature mechanic of the game shown in use;
- a landmark (a large creature or structure) in the background.

## 2. Choose the route

| Piece | Route | Why |
|---|---|---|
| Key art, capsules, hero, page background | **Blender by script with the real glb files** | Faithful to the game's models, same faceted style and no AI to declare in the art |
| Store screenshots | Real game in Godot | Valve requires the real game in screenshots |
| Composition sketch (internal) | Image AI | Useful for framing and palette, never for the characters |
| Logo | Hand-drawn SVG (section 10) | logos made with image AI are rejected |

AI sketch:
1. `~/.claude/bin/img-gen.sh "prompt" output-AI-SKETCH.png` (FLUX schnell, free and commercial).
   - Timeout or 503 = saturated endpoint: retry later or continue without a sketch.
   - If schnell is saturated, the sketch (inspiration only, never in the delivery) may be produced with the free `--fallback-dev` (suffix `-DEV-NONCOMMERCIAL`). Never dev for capsules, logo or anything that is published.
2. Replicate (FLUX Pro, Kontext, Recraft) costs money: it is not used (the less money spent, the better), except with explicit OK from the project owner with the cost. Do not switch to it silently when schnell fails.
3. AI does not reproduce the game's characters, not even with a reference image (Kontext with several images ignores it). The sketch only fixes framing and light.
4. No `*AI-SKETCH*` file enters the delivery. If the project owner decides to use something generated, it goes on the AI list (section 12).

## 3. Steam formats

Source: `docs/STEAM-PAGE.md`, a copy of `partner.steamgames.com/doc/store/assets`. Re-read Valve's doc before uploading, or if it changes, and correct the sheet.

| File in `delivery/` | Size | Logo | How it is made |
|---|---|---|---|
| `header-920x430.png` | 920×430 | Yes, legible | `background` from the 16:9 render |
| `small-462x174.png` | 462×174 | Yes, almost filling the capsule | **Recomposed**: a legible piece of the scene + the logo at almost the full height. Steam derives 120×45 and 184×69 from it |
| `main-1232x706.png` | 1232×706 | Yes | `background` from the 16:9 render |
| `vertical-748x896.png` | 748×896 | Yes | **Own vertical render** |
| `library-600-600x900.png` | 600×900 | Logo and subtitle, nothing else | **Own vertical render** |
| `hero-3840x1240.png` | 3840×1240 | **No text at all** | Own panoramic render, with what matters in the central safe zone of 860×380 |
| `library-logo.png` | 1280 wide or 720 high | Only the logotype | PNG with alpha |
| `page-background-1438x810.png` | 1438×810 | No | Optional: ambient and dark |
| `keyart-3840x2160.png` | 3840×2160 | No | Master render, no logo |

- Valve, for all capsules: only game art, name and official subtitle. No notes, awards, discounts or "available now".
- The old sizes (460×215, 231×87, 616×353) are no longer valid.
- Recompose, do not crop:
  - a small capsule made by shrinking the header cuts the logo and leaves the scene illegible;
  - a vertical cropped from a 16:9 loses the background creature or the characters.

## 4. Brief (`<evidence>/<ROW>/brief.md`, before opening Blender)

```
Row / ROADMAP / decision: …                     Project owner's literal request: "…"
LEADS (armature object name): lead_a, lead_b      Landmark: landmark_rig
Shots: 1st <leads with faces, what they do> · 2nd <action> · 3rd <background: landmark creature>
glb (path relative to assets/models/lowpoly/): characters/<lead>.glb, …
Pose per character: <clip and frame, or rotation by script>
Logo zone in 16:9: <e.g. top right, no leads underneath> · in vertical: <top>
Hero 3840×1240: what falls in the central safe zone 860×380
Cameras to try (≥3): name, position, target, lens
What does NOT appear: invented props, sticker sparkles, hats or accessories that are not in the glb
```

Fidelity:
- Every character and every prop comes from a game glb, with its vertex color.
- If an asset is missing, it is requested as a separate row (section 1). The cover does not replace it with a model made for it.

## 5. Scene in Blender

Start from the versioned script, never build by hand. Keep it with the row's evidence (e.g. `<evidence>/KEYART/keyart_vN.py`).
- `ROOT` points to `assets/models/lowpoly/`.
- It imports the game's glb files (main resource, `characters/…`, `environment/…`): only those the scene uses.
- Cameras: `--cam A|V|K|B|H|C`, from the `cams` dictionary.
- It is copied to `<evidence>/<ROW>/keyart_v3.py` and corrected before the first render.

Mandatory corrections, because a first draft usually fails the checks of section 8:
1. **Name the leads.** Today the armatures come out as `Rig_Medium.00N` according to import order. In the function that imports the character, after importing, add `arm.name = "lead_" + name` with the name from the brief.
2. **Remove the sticker sparkles.** `grep -c "^ *star(" keyart_v3.py` must give 0. Shine comes from the shiny resource's material (specular or low emission).
3. **Motion blur only on the resource that falls or rolls.** On every child mesh of a character's armature: `for c in arm.children_recursive: c.cycles.use_motion_blur = False` (if it is a mesh).
   - Check it with a region render: a moving character must come out sharp.
   - `framing.py` reports `trail_px` above the limit before the change and OK after.
4. **No lead cropped.** If a lead comes out with `in_frame` below 100 %, move the camera or the character; do not accept it.

Recipes:
- Import with `bpy.ops.import_scene.gltf(filepath=…, disable_bone_shape=True)`.
- **Poses:** a clip from the glb at a specific frame (a work loop, a walk, a celebration…) or bone rotation by script.
  - Choose the one that leaves the **face looking at the camera**.
  - Seen from behind, only background figures.
- **Save the `.blend` in the same command as the render** (`--save-blend`): the checks read it, and a `.blend` from another command gives crops that do not correspond.

### Landmark creature

Decided by the rig measurement, not by the file name. `framing.py --creature <armature>` (the option is called that by convention; it works for any creature with bones `limb_r1..3` and `limb_l1..3`) prints on the `LIMBS` line:
- `asym_pose`: difference between the two limbs at rest;
- `asym_limb1`: angle of `limb_l1` against mirrored `limb_r1`;
- the on-screen area of each limb.

Example of a bad rig: `asym_pose` around 50, with limbs of clearly different size (one bone chain about 0.6 times the other). Mirroring one limb's rotation onto the other was tried and does not fix it: the `r` limb stays just as small. **With a rig like that no pose gives two limbs.**

| Rig | What is done |
|---|---|
| `asym_pose` ≤ 15 (a remade, more defined creature with the same rig contract: names, hierarchy, lengths and rest pose, because the glb carries no actions and the game's view poses it by code). Note: with that contract an asymmetric limb rest pose is preserved and `asym_pose` stays > 15; equalizing them is the project owner's decision (it may clash with a design pose, such as a raised limb) and goes as a question from the main thread, not as an assumption | Reparent its armature to `creature_pivot`, open the limbs by pose and look at the creature's crop |
| `asym_pose` > 15 | Creature in the background **in half-light**, silhouette only: cold backlight behind, no fill light, darker than the main resource material, and a size and angle that do not let the boxes or the short limb be read. In the presentation say: "provisional creature as a silhouette; the defined one arrives with its modeling row" |

## 6. Light, camera and color

Light (Deep Rock style, see `modeling-faceted-lowpoly`):
- Warm key from the shiny resource and the characters' lamps.
- Cold rim (blue or violet) that separates the characters and the landmark creature from the background.
- Backlight behind the landmark creature.
- Light volume fog, no white veil over the main resource material.
- Static image without sparkles that imitate flicker (the game's flash rule also applies to the trailer).

Camera:
- Low, slightly looking up, 22-28 mm lens.
- Lead at a third, with the face to camera.
- Landmark creature at the top, in the background.
- A dark gap reserved for the logo, no leads underneath.
- Soft depth of field (f/8-11) with focus on the leads.

A/B of the main resource material's burn-out, before the finals:
- **Always at 960×540, ≥ 64 samples**, with the same denoiser, the same seed, the same camera and the same scene. Only one variable changes.
- With 16 samples, the noise and the denoiser move the measurements more than the change being tested.
- Variables, in this order:
  1. view transform (`Khronos PBR Neutral` against `AgX`);
  2. exposure in steps of 0.3;
  3. energy of the lights that touch the main resource, in steps of −20 %;
  4. post-processing: `post.sh` does bloom in screen mode, which can wash out the gold, so it is measured with and without it.
- Measure with `zsh $K/keyart.sh resource previous.png new.png GEOM`, where GEOM is the box of the main resource in the image at 960 width.
- The new one passes if `light` does not rise, `saturation` does not fall and the 100 % crop keeps the orange-gold (or the material's color).
- How to read it: the version with higher saturation and a lower share of near-white pixels in the resource's box wins; a pale, whitish center is the rejection case.
- There is no calibrated absolute threshold: the A/B and the crop rule.

## 7. Render through the queue: cost and when

Every Cycles render goes through the machine queue with weight 8, so it runs alone. In parallel it invalidates other agents' fps measurements.

```bash
cd <project-path> && tools/lib_queue.sh status
tools/lib_queue.sh run keyart-K 8 -- blender -b --factory-startup -P <ev>/<ROW>/keyart_v3.py -- \
  --out <ev>/<ROW>/K --cam K --res 960x540 --samples 64 --save-blend <ev>/<ROW>/K/keyart.blend
```

Cost. An example estimate derived from the timestamps of the files of a real render (`.blend` and PNG), with unconfirmed samples and under load, not an isolated measurement; adjust with your machine:
- 3840×2160 at 96 samples, with motion blur: ≈ 9 min.
- Previews at 960×540 and 64 samples: ≈ 1-2 min each, counting the scene load (a heavy scene with many instances takes longer).
- Variants for the project owner at 1920×1080 and 64 samples: ≈ 3 min each.
- Finals **only of the chosen camera**, in series: 16:9 at 3840×2160, hero at 3840×1240, verticals at 1800×2700 (for 600×900) and at 1496×1792 (for 748×896). They add up to ≈ 25 min.
- Making the finals of all three cameras would cost more than an hour: it is not done.
- The report carries the real time of the first final (`/usr/bin/time -p` inside `run`), and the rest is recalculated with it.

When:
- Only if `lib_queue.sh status` shows no medium or closing gate and no exclusive measurement, running or waiting.
- One render at a time.
- The render counts as one of the heavy agents allowed (an example rule to avoid collapsing the machine: max 2, one run per agent, in series).
- If the queue is busy, prepare the composition or the brief and launch when it frees up, with no waiting loops.

Blender does not use `user://`: it does not need a temporary HOME.

## 8. Checks (each render and its `.blend`)

```bash
K=~/.claude/skills/composing-steam-key-art/scripts
blender -b <render>.blend --factory-startup -P $K/framing.py -- --leads lead_a,lead_b --creature creature_skeleton
zsh $K/keyart.sh flat <render>.png          # stddev > 0.05; black = 0
```

Reading `framing.py`. Only the names in `--leads` fail; the landmark creature and background figures come out as `INFO`.

| Output | Means | Fix |
|---|---|---|
| `FAILS:does_not_exist` | The armature is not named as the brief says | Correction 1 of section 5 |
| `FAILS:cropped` | Some vertex of the lead falls outside the frame | Camera or position |
| `FAILS:face_not_visible` | `face` < 0.5 | Turn the character or change the pose |
| `FAILS:face_blurred` | Circle of confusion > 6 px. Indicative threshold, not calibrated | Focus or aperture |
| `FAILS:face_moved(motion_blur)` | The head moves > 6 px during the exposure, on meshes with motion blur active. A blurry case gives well over 6 | Correction 3 |
| `LIMBS … FAILS:one_limb_barely_visible` | The on-screen area of one limb is < 0.75 of the other. Indicative: the threshold is not calibrated on good samples, and a side camera also shrinks the far limb on a good rig | Section 5, landmark creature. The crop decides |
| `FRAMING_END failures=0` | Tool green | The crops still need to be looked at |

About `face`:
- Axis `head=0,0,1`, calibrated on an example character: seen from behind it gives −0.25 and from the front ≥ 0.55.
- With another rig, before trusting it: `-- --calibrate <armature>` with a known front-facing pose, and pass the axis with `--axis bone=x,y,z`.

`LIMBS … OK` is necessary, not sufficient: two equal folded limbs also pass.

100 % crops, opening **each file** with `Read`:
1. The whole image, reduced to 960 width.
2. Each lead's face:
   - `zsh $K/keyart.sh crop render.png <face_crop> face-<name>.png`;
   - the box already comes clamped to the image edge;
   - if the crop does not show that character, the `.blend` is not the render's: repeat with `--save-blend` in the same command.
3. The landmark creature (`box=` of its line).
4. The center of the main resource.
5. The contact sheet of the formats (section 9).

What is looked at, with one line in the report per point (OK or what fails):
- each lead with the face visible and sharp, whole, with no prop in front of the face;
- characters identical to the game's: the glb's accessories, color and clothing;
- landmark creature per section 5: with a good rig, two limbs and defined; with an asymmetric rig, a silhouette in half-light;
- the signature mechanic readable at thumbnail size;
- main resource material saturated, with no whitish center;
- no sticker sparkles or denoiser blotches;
- logo zone dark and clean;
- in the small capsule and in `test-120x45.png`, looked at at 100 %: logo legible and scene recognizable.

If a failure appears: fix it and repeat the whole of section 8 on all renders and formats. Stop with one complete pass at 0.

## 9. Compose the formats

```bash
K=~/.claude/skills/composing-steam-key-art/scripts; S="zsh $K/keyart.sh"; R=keyart-3840x2160.png; L=logo-main-2048.png
FACES="$($=S map $R 920x430 <face_crop lead_a>) $($=S map $R 920x430 <face_crop lead_b>)"
$=S background $R 920x430 f-hdr.png
AVOID="$FACES" $=S put f-hdr.png $L 380x <X> <Y> delivery/header-920x430.png 3
$=S background $R 462x174 f-small.png <legible piece of the render, WxH+X+Y>
$=S put f-small.png $L x150 c c delivery/small-462x174.png 4.5 [SCRIM 0-85]
magick delivery/small-462x174.png -resize 120x45 test-120x45.png
$=S formats delivery                     # FORMATS_END failures=0: what is missing counts as a failure, except the page background
$=S sheet sheet.png delivery/*.png
```

- The main capsule is composed like the header, with `1232x706` and the logo at `520x`.
- The verticals come from their vertical render, with the logo at the top centered (`X=c`).
- The hero carries no logo.
- Library logo, with cairosvg (there is no `rsvg` on this machine):
  `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run -q --with cairosvg python -c "import cairosvg; cairosvg.svg2png(url='logo-main.svg', write_to='delivery/library-logo.png', output_width=1280)"`

Logo contrast. `put` measures, on the opaque surface of the logo and before pasting it, how much of the background is lighter than the threshold:
- The threshold comes from the **darkest color-stop of the logo**, not from the main color, because it is a gradient (the gradient rule).
- Example of a logo with a gradient: take the relative luminance of each of its color-stops and pass the lowest one as `LMIN` (the script default, 0.378, is only a placeholder).
- **Level 3** (large text, the logo in header, main and verticals): background ≤ 0.093.
- **Level 4.5** (letters under 24 px: small and 120×45): background ≤ 0.045.
- It passes with `light` ≤ 10 % of the logo's surface. That tolerance is **not calibrated**: the logo's `#470000` outline helps, but the final decision is to look at the piece.
- Typical result: the small format without a veil fails; a `SCRIM` fixes it; and a header logo can pass contrast but still fail with `FAILS:logo_covers_face` if it covers a lead's head.
- If it fails:
  1. move the logo;
  2. darken that zone in the scene;
  3. as a last resort, `SCRIM` (a dark blurred veil only behind the logo).

## 10. Vector logo

**If a brand manual exists** (example game: `example-game-evidence/LOGO-VECTOR/brand-manual.md`):
- use its SVG and PNG as they are;
- color version on dark, and the mono ones per the manual;
- the manual's clear space and minimum sizes, with no added shadows or glows.

**If there is no logo**: it is not made here. `REQUEST to game-brand-designer: phase A (3 directions, sheet)` with the `designing-game-brands` skill (agency process, hand-made SVG, `brand_check.py`, no image AI). While the project owner chooses, the scene moves forward and the logo's safe gap stays reserved in the brief.

## 11. Delivery and presentation

In `<evidence>/<ROW>/delivery/`:
- the formats of section 3, with `formats` green;
- in the row's folder: the `.blend`, `keyart_v3.py`, `brief.md`, `sheet.png` and the crops of faces and of the landmark creature.

Before the project owner: the main thread passes the sheet to `creative-director` (read-only, against pillars and recorded decisions); its notes go on the sheet.

To the project owner:
- a sheet with the **3 camera variants**, the studio's recommendation and why;
- the notice of the provisional creature, if it applies.

They choose. Their choice and objections, verbatim, go into the project's decision log.

Agent report (≤ 10 lines, terse), with:
- route and glb files used;
- `FRAMING_END` and `LIMBS`;
- gold A/B (numbers);
- `PUT` of each format;
- `FORMATS_END`;
- the section 8 list as OK or what fails;
- real time of the first final;
- paths of the sheet and the delivery;
- AI used.

Temporaries:
- They live in the row's folder and are deleted file by file with `rm`: `rm -rf` is denied by the classifier.
- Installing third-party skills or tools into `~/.claude` is also denied: give the command to the project owner and continue without them.

## 12. AI declaration on Steam

It is decided by the project owner (if there are texts made with AI, they are declared too).
- The studio provides the exact list of pieces with AI (art, texts, logo) and their use.
- The form is handled with `publishing-godot-games-on-steam`.
- Via the route of section 2, the capsules carry no AI. If any AI sketch reached the end, it appears on that list.
