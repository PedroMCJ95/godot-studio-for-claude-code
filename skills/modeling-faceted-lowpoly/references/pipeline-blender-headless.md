# Windowless Blender pipeline (batches, cache, where everything goes)

## One asset = one script
- One `.py` per asset (or per family: `env_lamppost.py` with variants) that **builds from scratch** in an empty scene
  (`bpy.ops.wm.read_factory_settings(use_empty=True)`), paints with `facet.paint`, anchors, exports and audits. A
  `.blend` is never edited by hand: the script is the source.
- Always launch with a temporary HOME (it does not touch the owner's Blender config) and `--factory-startup`:
  `HOME=$(mktemp -d) /opt/homebrew/bin/blender -b --factory-startup -P env_x.py -- <args>`.
- Shapes: bmesh (`create_cone` with 5-8 segments, `create_cube`, extrusions) or primitives + Decimate. 6-8 sided
  cylinders, spheres from 1-2 icosphere subdivisions, rocks = level-1 icosphere + seeded random displacement + planar.
- One material per zone named after the token (`rock_mid`, `brass`, `lantern_amber`…); `paint` turns it into `COLOR_0`
  and materials by role.

## Batches
- `tools/blender/generate.sh [name ...]` (Example Game) regenerates the models: one Blender per script, filtering
  `EXPORTED|Traceback|Error`. For large batches, `xargs -P 4` (headless Blender uses several threads: 4 at once on an
  M-series Mac is the reasonable ceiling, assumption).
- After every batch: `lowpoly_auditor.py -- folder/` (one pass for all the glb files; exits ≠ 0 if there are findings)
  and `lowpoly_preview.py` for whatever changed.

## Cache
- Faceting does not bake: no texture cache is needed. If a step is expensive (remeshing a large rock), store the result
  by parameter fingerprint (sha1 of the arguments + the script text) in a folder ignored by git and with a `.gdignore`
  (Example Game: `tools/blender/_cache/`).

## Where everything goes (Example Game)
| What | Where |
|---|---|
| shared modules | `tools/blender/style/` (`facet.py`, `preview_light.py` identical to the skill's) |
| low poly asset scripts | `tools/blender/lowpoly/` |
| glb | `assets/models/lowpoly/` (imported by `tools/check.sh` with a temporary HOME) |
| previews and sheets | scratchpad, never the repo |
| bible | `docs/LOWPOLY-STYLE.md` |

## In a new project
Copy `facet.py` and `preview_light.py` into the project's Blender scripts folder, pass the project's palette to
`paint(ob, palette)` and run the three self-tests (`facet`, `auditor`, `preview`) before the first asset.
