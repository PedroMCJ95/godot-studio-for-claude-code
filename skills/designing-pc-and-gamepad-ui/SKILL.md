---
name: designing-pc-and-gamepad-ui
description: >-
  Use when designing, fixing or reviewing the UI of a Godot 4 PC/Steam game played with mouse, keyboard AND gamepad
  (PS5/Xbox) on monitor, TV or Steam Deck - HUD, menus, upgrade tree, options, tooltips, logo on the title screen - or
  when "with the gamepad I don't know where I am", "focus gets lost", "text too small on the TV/Deck", "text is cut off",
  "I have to scroll", "it gets cropped at 16:10 or ultrawide", glyphs that don't change, "the HUD flickers", or when sizes,
  focus, navigation and scale have to be fixed. For touch mobile, designing-mobile-game-ui (not included in this kit).
---

# PC UI with mouse, keyboard and gamepad

## Principle
The same screen is read from 60 cm (monitor), 3 m (TV) and 7" in the hand (Deck), and is operated entirely with any of the three devices. It is designed for the worst of the three and tested on a matrix of resolutions, not the author's. Every decision comes out with a measurement: real px of the letter, contrast, cut-off items, overlaps, scroll and reachable focus.

**Precedence:** what the owner asks for → the project's decision log and theme → this skill. If the log vetoes something here (e.g. the fixed info card), the log rules. Project commands and paths: your game's card (create it with the measurements and paths of your project).

## 1. Sizes
Default values for a project without its own theme, at 1080 high. With its own theme, its tokens rule. If a token drops below the floor, the theme is raised unless the owner has a recorded decision.

| Element | Default | Floor |
|---|---|---|
| Body and buttons | 28-32 px | 24 px |
| Help text, footers, tooltips | 24-26 px | **24 px for any text** |
| Focus or click target | 64 px high, with breathing room | the theme's |

- Measure in **physical pixels** of the target screen: `real px = design size × text scale × min(width/1920, height/1080)` (with `canvas_items` + `expand` over 1920×1080). On the Deck (1280×800) the factor is 0.667 and the canvas grows to **1920×1200** (800 / 0.667); at 1280×720 it is 0.667 with a 1920×1080 canvas; at 3440×1440 it is 1.333 with a 2580×1080 canvas. A design 24 comes out at 16 real px on the Deck, which is why the Deck ships with the highest text scale by default.
- **Red on letters**: any letter below `floor × row scale × factor`. With floor 24: < 24 px at 1920×1080 ×1.0, < 20 px at 1280×800 ×1.3 (20.8), < 16 px at 1280×720 ×1.0. A design case (floor in the code) does not see the render: measure both.
- **Text scale** setting with a range that the theme applies to every `font_size` (a single helper, never `content_scale_factor`). At the maximum of the range no screen breaks. With a gamepad or on the Deck, the default value is the maximum or nearly.
- ES and EN: the longer one rules (Spanish usually takes 20-30 % more). Abbreviate big numbers (1.2M) before shrinking the letter below the floor.
- "TV at 3 m" test: scale the capture from 1080 down to ~450 px high and see whether it reads. It is an estimate and is called one.

## 2. Cut-off text: diagnosis before fix
For each cut-off text, note key, screen, resolution, scale and language, and then the cause, in this order:
1. **Fixed-width container** (`custom_minimum_size.x`, fixed anchor) ⇒ make it grow with the canvas or go to two lines.
2. **No autowrap** on a Label that could take more than one line ⇒ `autowrap_mode = AUTOWRAP_WORD_SMART` with a theme maximum width.
3. **`clip_text` or `text_overrun_behavior`** hiding the excess ⇒ the cut is not fixed by covering it. Ellipsis only in lists, with the whole text in the tooltip.
4. **The longer EN or ES** ⇒ shorter text in the generator (short sentences: long text tires) before a smaller letter.
5. **Scale ×1.3 at 1280×800** ⇒ the design thought for 1920 does not fit: split into columns or tabs.
If the count of cut-offs comes from someone else (judge, audit, old capture), **recount it yourself** on the current data with a case or a script before fixing: inherited counts are off by a lot.

## 3. Focus and gamepad navigation
- When a screen opens, focus is already on a useful control (or on the one the decision log fixes); when going back, on the last one it had. Back is always the same button; on a screen inside another, Back closes only the inner one.
- No traps: from any control you reach all the others and return by the same path. In irregular grids, explicit focus neighbors. A hidden control leaves no gap or dead focus: recompute the neighbors on show or hide.
- **Focus is visible without depending on color**: ring >= 2× the normal border, with a dark and a light halo, >= 3:1 against what surrounds it. If the focus color coincides with a content color, change the focus, not the content.
- Dense screens (tree, grids): either a fixed card that says where you are, or a floating tooltip attached to the focus that never covers the focused node nor leaves the safe zone. Choose what the decision log says.
- The mouse does not steal focus from the gamepad: with the gamepad active, hover does not move focus. The glyphs of the last device used go in all help texts, with markers (`{action}`) that are never seen unresolved.
- Destructive or expensive actions with a gamepad: hold to confirm, or a modal with focus on "No".

## 4. Fitting on screen
- No scroll in options panels and menus: two columns, smaller tabs or sections. Scroll is only valid in lists that are truly long, and it is stated.
- Scale by **height** and distribute the width: 16:9, 16:10 (Deck), 21:9 and 4:3 neither shrink the content nor leave it out.
- **Safe zone** of 5 % at the edges (TV overscan): HUD, notices and tooltips inside.
- Buttons with breathing room: nothing touching or cut. The project's auditor fixes the "touching" threshold (e.g. < 6 canvas px between aligned buttons is a FAIL); design spacing comes from the theme.
- Godot: `stretch` `canvas_items` + aspect `expand`, anchors, font from the theme (never loose numbers), and background/text pairs as paired tokens. Contrast >= 4.5:1 for body and >= 3:1 for large text, icons and focus rings, measured over the real rendered background (over 3D, with a scrim).

## 5. Motion, flashes and cost
- Short UI animations, with the theme's durations (e.g. `T_ENTRY` 0.22 s and `T_FAST` 0.15 s) and no long bounces.
- **Flashes (WCAG 2.3.1):** at most 3 flashes per second over an area > 25 % of the screen, no saturated red and no full-screen flicker. "Ready" or "buyable" pulses, slow and of small amplitude: each light pulse counts as a flash. Measured on real video with a tool, not by eye; if there is no tool for that screen, "not measured".
- Cost: the HUD does not rebuild text or nodes every frame. It updates on value change, or with a frequency cap for numbers that climb non-stop, measured with and without the cap. A UI that draws a lot (tree with hundreds of nodes) is measured with and without it before optimizing (skill `optimizing-godot-3d`).

## 6. Logo on title and menus
Only with a logo **chosen by the owner and recorded** (D-nnn) that comes from the brand kit (`game-brand-designer`, phase B). A concept from a `discarded` folder, a loose PNG or a provisional name is not integrated: stop and ask.
1. **Locate the real title screen** (the one that creates the name Label, its opening and its decoration), not a helper with "title" in its name. Where it lives in your project: the "Title screen" block of your game's card.
2. **Before:** capture of the title in the minimum matrix (§7), ES and EN, plus the "reduce motion" one and the half-way opening one if there is an opening.
3. PNGs already rasterized at two sizes (title and small menu) from the kit's SVG, without relying on Godot's SVG importer. Their place in `assets/` is given by the owner of that path (request).
4. `TextureRect` with `expand_mode = EXPAND_IGNORE_SIZE` and `stretch_mode = STRETCH_KEEP_ASPECT_CENTERED`, height from a theme token (as % of the canvas); clear space and minimum size from the brand manual; inside the safe zone.
5. **Keep what the title already did**: the animated opening ends at the logo's position and size (not those of the old Label); with "reduce motion" there is no opening or sweep; the decoration that falls or passes behind (particles, objects) excludes the logo's box; the name Label stays as an accessible fallback (hidden if there is a texture, visible if it is missing) and for screen readers.
6. **Contrast measured, not estimated** (acceptance criterion): on the "after" capture, >= 3 samples of the darkest area of the letters and >= 3 of the lightest area of the immediate background (the reverse if the logo is dark on light), also over the objects or live background passing nearby, with `magick <png> -format '%[hex:p{x,y}]\n' info:`; WCAG ratio of the worst pair. It passes with >= 4.5:1 on the wordmark letters, at any size, and >= 3:1 on graphic elements (shield, border, ornaments). Red ⇒ scrim or theme outline behind the logo, never change the kit's colors; if that is not enough, REQUEST to brand. The figures go in the report.
7. **After:** the same matrix, looked at, and the pass with the real save if the menu depends on it.

## 7. Verification
**Minimum matrix per change** (in series, one output folder per resolution; literal rows in your game's card):
| Resolution | Text scale | Language | Input |
|---|---|---|---|
| 1920×1080 | 1.0 | ES and EN | keyboard |
| 1280×800 (Deck) | the Deck's default (e.g. 1.3) | ES and EN | gamepad |
| 1280×720 | 1.0 | ES and EN | keyboard (desktop worst case: factor 0.667 with no extra scale) |
| + screens that read the save (main menu, summary, records) | | | pass with a COPY of the real save |

**Full matrix** at milestones, before a build or if the card asks for it: add 2560×1440, 3440×1440 (21:9), 3840×2160 and the minimum scale. Look at every capture with `Read` before citing it.

Also:
1. Automatic screen auditor (cut-offs, overlaps, touching items, scroll, contrast under 3:1, unresolved markers) with 0 new findings. If the auditor does not cover the screen (e.g. a logo texture), a case, a hand measurement (§6.6) or a request to the owner of the tests.
2. A case that fails if any text drops below the design floor, and the real-px measurement of §1 on the render.
3. Walkthrough with gamepad events only: every control reachable and with a way back, and correct initial focus.
4. Text parity across languages in the generator.
5. What cannot be tested without a real screen (couch distance, physical Deck, Windows 125/150 % scaling) is stated, and the owner is asked for a photo, not to play.

## 8. Mistakes already paid for
| Mistake | Antidote |
|---|---|
| Black or flat capture accepted as good | Read the viewport with a reader that measures brightness and deviation and gives FAIL; use the repo's capture tools before one of your own |
| A new capture tool per row | Add the missing flag to the general tool of that screen |
| Deck captured at scale 1.0 | 1280×800 always with the Deck's default scale |
| Someone else's figure accepted without recounting | Own count with a case before touching |
| Text edited in the generated JSON | Edit the generator and regenerate; parity is checked by the generator |
| "One line" in a file of another owner | Request with file, function, value and measurement |
| New pulse or flicker without measuring | Flash measurement or "not measured" in the report |
| Capture matrix launched in parallel | In series; at most 2 Godot processes per agent |
| Capture accepted by the file name | `Read` of every image, also the second of a pair |
| Two resolutions in the same output folder | One folder per resolution: the PNG name does not carry the resolution |
| Polishing text or style without a figure | Every change comes out with the measurement it moves |
| "Max scale" or by-eye arguments in a capture tool | The literal values from the script's `# Usage:` header (do not launch `--help`: some take it as a folder and start Godot) |
| Logo from a discards folder | Only the one a D-nnn of the brand kit fixes |
