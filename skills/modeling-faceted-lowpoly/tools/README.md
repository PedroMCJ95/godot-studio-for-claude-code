# Faceted low poly tools

They all work outside any repo (paths by argument) and ship with a self-test. Blender: `/opt/homebrew/bin/blender`
5.2.2 (adjust the path to your install), always `HOME=$(mktemp -d) blender -b --factory-startup -P <script> -- <args>`.
`palette_from_captures.py` needs PIL and numpy: `uv run --with numpy --with pillow python palette_from_captures.py ...`
(or any Python that has both).

| Piece | Path | What it does | When |
|---|---|---|---|
| Facet | `facet.py` (module) | `flat` (removes bevel/smoothing/custom normals), `facet` (planar decimate / collapse / remesh), `paint` (COLOR_0 per face from the material NAME = token, ±4 % value per face, materials by role `lp_matte/lp_metal/lp_gold/lp_light_*`), `anchor` (footprint at the origin, min y = 0), `export` (glb with `export_vertex_color=ACTIVE`, no images, +Y, `export_apply`), `tris`, `read_glb` | in every asset script, at the end |
| Deep Rock light | `preview_light.py` (module) | 3 fixed lights with the frame tokens (lantern, lava, cold ceiling fill) in a 3:1 split and a fog world; `check()` verifies none of them is white | used by the preview; in a Blender frame |
| Auditor | `lowpoly_auditor.py` | batch of glb files (`--palette` JSON or a `.py` with `PALETTE = {...}`, read without executing it): IMAGES, MATERIALS, NO_COLOR, SMOOTH, BEVEL, GRADIENT, COLORS, VARIATION, PALETTE, EXTREME, TRIS (container and per coin), ANCHOR (+ FILL and EDGE warnings); `AUDIT_END … TOTAL=` and exit ≠ 0 if there are findings | after exporting, before saying "done" |
| Preview | `lowpoly_preview.py` | 4 PNGs (3/4, front, 128 silhouette, first person at the class distance) + `PREVIEW_END fill= height_px_1p=` + sheet | after a green audit; look at the sheet |
| Palette from captures | `palette_from_captures.py` | k-means to sRGB tokens, luminance, % warm/cold, saturation, flatness, texture, run length | to measure references or your own game |
| Comparison sheet | `comparison_sheet.sh` | one "reference \| preview \| game" row with labels, same height (ImageMagick) | to show and compare |
| Web demo study | `study_web_demo.md` + `.sh` | step-by-step rea flow; the `.sh` only prepares the folder and `findings.json` and rejects non-open licences | a three.js/Babylon demo with an open licence |

## Self-tests (all must print OK; sample output)
```
B="HOME=\$(mktemp -d) /opt/homebrew/bin/blender -b --factory-startup -P"
$B facet.py -- --self-test             # SELF-TEST facet: OK          (cube with 3 tokens, ±4 %, seeded bevel and smoothing)
$B lowpoly_auditor.py -- --self-test   # SELF-TEST auditor: OK (good=0, TOTAL=3, extra 4/4, 0.6 s)
$B lowpoly_preview.py -- --self-test   # SELF-TEST preview: OK (fill 36 %, R 0.59 > B 0.09, …)
uv run --with numpy --with pillow python palette_from_captures.py --self-test   # SELF-TEST palette: OK
./comparison_sheet.sh --self-test      # SELF-TEST sheet: OK (960x242)
./study_web_demo.sh --self-test        # SELF-TEST web_demo: OK
```
Each self-test was also checked with a mutation (exporting with `MATERIAL`, `shade_smooth`, jitter 0, removing the
licence filter, ignoring `--height`): all of them turned to FAIL. The auditor self-test uses `facet.py` to build its glb
files: a core of 1 good + smooth + texture + floating (TOTAL=3) and 4 extra cases from the frame rules (material without a
role, 15 % variation, coins of 44 tris good and of 156 bad): copy both files together.

## Known limits
- With a skeleton the auditor measures the REST pose (it disables the Armature modifier) and imports with
  `disable_bone_shape=True`: without it the importer adds a radius-1 "Icosphere" (bone shape) and the model "drops" to
  y = -1 (it happened with a character of the frame and with RobotExpressive).
- FILL and EDGE are warnings until the first frame fixes the thresholds. The auditor's FILL = the larger of front and
  side (own rasteriser); the preview's = front only (128 px render): they can differ by 10 points.
- EDGE counts edges, not silhouettes: a 6-8 sided 20 cm post has 8-10 cm sides and always triggers it at 8 m (39 % on an
  example lamp post). Reason about it in the report; do not fatten the post to silence it.
- `--palette tokens.json` (from `facet.py -- --palette-json tokens.json`) compares against the CURRENT tokens: a glb made
  with an earlier palette comes out as PALETTE (it happens if you change the `rock_*` tokens of the art bible after
  generating the glb).
- The preview is indicative (EEVEE + AgX); the truth is the in-game capture.
