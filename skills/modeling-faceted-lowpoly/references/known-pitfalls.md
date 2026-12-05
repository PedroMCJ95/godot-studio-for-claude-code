# Faceted low poly pitfalls (Blender 5.2.2 → glb → Godot 4.7)

"Verified" = run with probes on Blender 5.2.2 LTS (`blender -b --factory-startup`) and Godot 4.7.stable (temporary
project, `--headless --import` + a script that reads the mesh). "Assumption" = not tested here.

## Vertex colour (the costliest one)
- **Verified — `export_vertex_color` is `MATERIAL` by default** (enum `MATERIAL | ACTIVE | NAME | NONE`). With
  `MATERIAL` and a material WITHOUT a Color Attribute node, the glb carries `COLOR_0 = (1, 1, 1, 1)` (white) and the real
  colour in `COLOR_1`. Godot reads `COLOR_0`: everything comes out white. In the mutation of the `facet.py` self-test
  (`MATERIAL` + `export_all_vertex_colors=True`) it came out white **even with** the node in the material. Always
  `export_vertex_color="ACTIVE"` + `export_all_vertex_colors=False` ⇒ only `COLOR_0`, with the real colour.
- **Verified — glTF stores colour as LINEAR.** Writing 0.5 to `.color` (linear) arrives as 0.5029 (byte); writing 0.5 to
  `.color_srgb` arrives as 0.2159. Tokens are sRGB ⇒ write them with `.color_srgb` (or convert to linear and write
  `.color`). Writing an sRGB token to `.color` lightens it (0.5 shows as 0.74).
- **Verified — Godot 4.7 imports `COLOR_0` into the mesh array but leaves `vertex_color_use_as_albedo = false`** on the
  imported material, also when the Blender material uses the Color Attribute node; `vertex_color_is_srgb = false`
  (correct: the data is linear). Without enabling the flag, the model shows the material albedo (0.906 grey = Blender's
  0.8 linear, or white if Base Color was linked). Fix: the game's own material with `vertex_color_use_as_albedo = true`
  and white albedo, assigned in code or as an override (how it is assigned is the project's call; assumption: an import
  script also works).
- Verified — the attribute re-imported into Blender is called `Color` (not the original name): the auditor reads the
  first one.

## Flat shading
- **Verified — `Mesh.use_auto_smooth` no longer exists** (`hasattr` = False on 5.2.2); `Mesh.shade_flat()` and
  `Mesh.corner_normals` exist. The modern "Smooth by Angle" is a node modifier: `facet.flat()` removes it.
- **Verified — measure flatness with normals, not with `use_smooth`.** A flat cube exported and re-imported: 24 vertices
  (split per face) and 12/12 triangles with corner normal = face normal. The same cube smooth: 8 vertices and 0/12.
  `use_smooth` after importing depends on how the importer reads normals: it is not the test.
- Verified — a different colour per face already forces split vertices in the glb (the exporter does it).

## Axes, modifiers, selection
- **Verified — +Y:** vertices with Blender z ∈ [1.5, 2.5] come out in glTF with y ∈ [1.5, 2.5] (`export_yup=True`,
  the default).
- **Verified — `export_apply` is False by default:** with a 2-segment Bevel, 24 vertices unapplied and 216 applied.
  Without `export_apply=True` the glb does NOT carry what you see in Blender (and the other way round: a forgotten Bevel
  does travel with it).
- **Verified — `use_selection=False` exports the whole scene** (2 meshes with 1 selected). Empty scene per glb
  (`read_factory_settings(use_empty=True)`) or explicit selection; the skill's tools do both.
- Verified — planar Decimate with `delimit={"MATERIAL"}` respects material borders (8×8 grid with 2 materials ⇒ 2 faces,
  one per material): faceting does not mix tokens.

## Importing to measure
- **Verified — Blender 5.2.2's glTF importer adds an "Icosphere" object** (80 tris, radius 1, no material) as the bone
  shape in every glb with a skeleton; it is not in the glb (its JSON only carries its own meshes). It measured a
  character and a tool of the frame and RobotExpressive at y = -1. Import with `disable_bone_shape=True`.
- **Verified — `matrix_world` is not recomputed after changing `location`** until `bpy.context.view_layer.update()` (or
  an operation that updates the depsgraph): an anchor computed before that left the self-test cube floating 0.9 m.
- Verified — on a rig, the rest pose is measured by disabling the Armature modifier; a character of the frame rests at
  +1 mm in rest pose and at -6 cm in the imported pose.
- Verified on the frame — `export_vertex_color="MATERIAL"` with materials that DO have the node leaves a good `COLOR_0` on
  `lp_matte/lp_metal/lp_gold` and a WHITE one on `lp_light_*` (no node): not a bug if the emissive carries its colour in
  the material.
- Verified — a glb made before a palette change does not find out: a character and a tool of the frame carry the old
  `steel` and `iron`; with `--palette lp.py` they come out as PALETTE/VARIATION until regenerated.

## Anchoring
- Verified in the auditor: the footprint is what touches the ground (vertices within 5 % of the height from the
  minimum), not the box; with the box, the arm of a lamp post shifted the origin by 0.18 m.

## Previews
- Verified — EEVEE (`BLENDER_EEVEE`) renders in `-b` on this Mac; with 4 samples there are noise dots in soft shadows: 16
  for looking, 4 for self-tests. Workbench with `light=FLAT` and a single colour gives the exact silhouette.
- Verified — an emissive at strength 2.5 with AgX comes out almost white in the preview: an emissive's colour is judged
  in the game, not in the preview.
- Assumption — the AgX preview resembles Godot with AgX and `tonemap_white` 4: it is indicative; the truth is the
  in-game capture.

## Rig (assumption, from an earlier plan; not re-tested here)
- Characters on the KayKit skeleton: low poly mesh first, then weights; export with skins/NLA and never through a static
  exporter (`facet.export` sets `export_animations=False`).
- A metallic material (metal 1) in a dark interior without a reflection probe comes out black: the low poly material uses metal 0 and the
  shine comes from light and emission.

## Art pipeline of a whole game (Godot 4.7)
Items marked "another agent" were verified by an agent other than the one writing this note; the rest, by the author.
- **Verified (another agent) — changing the post-import script does NOT reimport:** Godot does not reimport a glb because
  the script its `.import` cites changed. After editing `post_lowpoly.gd`: delete `.godot/imported/<glb>-*` for the
  affected glb files and reimport (`--import`); otherwise the old material is still shown.
- **Verified (another agent) — `lp_light_*` with per-vertex albedo comes out whitish:** its `COLOR_0` arrives WHITE (see
  "Importing to measure"); if the post-import also enables `vertex_color_use_as_albedo` on emissives, it tints runes and
  crystals white. The emissive stays without per-vertex albedo, with the token's colour and emission in the material.
- **Verified (another agent; clips and loops pinned in a test case) — Godot strips the `-loop` suffix** from clips on
  import and leaves them looping: the game code asks for `walk`, not `walk-loop`; a new clip that must repeat is exported
  with `-loop`.
- **Verified (another agent, comment in the post-import script) — in Godot 4.7 meshes reach the post-import as
  `MeshInstance3D` with `ArrayMesh`**, not as `ImporterMeshInstance3D`; the script handles both in case that changes.
- The Blender importer's "Icosphere" in glb files with a skeleton: see "Importing to measure" (`disable_bone_shape=True`).
- **Verified (another agent) — `lp_gold` (metal 0) comes out olive under the cold fill light**; fixed with a small warm
  light of its own next to the gold or a low emission. **Verified — and the other way round:** a strong light of its own
  or a flat emission washes it to cream; the gold of the container uses the SAME material as the pile it comes from.
- **Verified — loft with non-planar rings ⇒ SMOOTH ~79 %:** the quads of a deformed tube are not planar and the auditor
  counts them as smooth shading. Triangulate AFTER painting (every triangle inherits its face's token) and before
  exporting: SMOOTH 0.
- **Verified — the auditor infers the class from the glb NAME:** a creature's glb came out as `prop_large` (TRIS > 1,500)
  until its word (e.g. `("skeleton", "character")`) was added to `WORDS`; a new creature = a new word or an explicit
  `--class`.
- **Verified — anchoring a rigged model:** moving the origin to the footprint requires shifting vertices, bone heads/tails
  and anchor empties (nostrils, mouth) by the SAME vector; otherwise the rig and the anchors end up offset from the mesh.
- **Verified (captures) — emission on large faces reads as a window:** a creature's glow on whole faces looked like light
  behind glass; in thin bands (a few cm wide) between rings it reads as a crack.
- **Verified — measuring light on captures with the player collecting adds noise (±5 luminance points from flashes and
  particles):** to compare before/after, a fixed view without collecting.
