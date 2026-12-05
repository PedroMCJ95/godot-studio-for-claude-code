"""facet.py - FACETED low poly (Lonely Mountains: Downhill): one colour per face in COLOR_0 with a deterministic +-4 % value
shift per face (the “hand-painted” look without textures), flat shading, zero images, anchoring at y=0 and a glb export with
the vertex colour exported correctly. Materials with FIXED ROLES (those of the frame approved for the example game):
  lp_matte (rough 0.9, vertex colour)  lp_metal (metal 0, rough 0.5, vertex colour)  lp_gold (metal 0, rough 0.42, vertex
  colour)  lp_light_<token> (flat emission of the token). At most 4 per asset.

Self-contained: bpy/bmesh/mathutils only (Blender 5.2.2). Canonical copy in ~/.claude/skills/modeling-faceted-lowpoly/tools/;
in a game, an identical copy in tools/blender/style/facet.py (the game's own Blender pipeline must use the same tokens).

Use as a module, from a Blender script:
    import sys; sys.path.insert(0, "<folder of facet.py>"); import facet
    ob = ...                                   # mesh with one material per zone; the material NAME is the token
    facet.facet(ob, method="planar")           # optional: reduce to large facets (planar decimate / collapse / remesh)
    facet.paint(ob)                            # COLOR_0 per face (+-4 %) + materials by role
    facet.anchor([ob]); facet.export([ob], "/path/out.glb")
Self-test:  blender -b --factory-startup -P facet.py -- --self-test   =>  "SELF-TEST facet: OK"
Palette for the auditor:  blender -b --factory-startup -P facet.py -- --palette-json tokens.json   (or pass it a .py with PALETTE)

Pitfalls it solves (verified on Blender 5.2.2 + Godot 4.7, see references/known-pitfalls.md):
- export_vertex_color="MATERIAL" (the default) leaves COLOR_0 WHITE on anything without a Color Attribute node; here it is
  "ACTIVE" with a single attribute, so even emissive faces carry their colour.
- glTF stores LINEAR colour: the tokens are sRGB and are converted to linear before writing .color.
- Godot 4.7 imports COLOR_0 but leaves vertex_color_use_as_albedo = false: enable it in the game's material.
"""
import bpy, bmesh, math, os, sys, json, struct, tempfile, random

# EXAMPLE TOKENS (sRGB hex); replace them with your own palette.
# A new project passes its own to paint(ob, palette). Value shades are separate tokens (rock_light/mid/dark).
PALETTE = {
    "rock_light": "#A2A4AF", "rock_mid": "#B555BA", "rock_dark": "#31556C", "rock_shadow": "#00627D",
    "gravel": "#005A7A", "gravel_light": "#8B5B64", "cut_stone": "#A3955B", "cut_stone_dark": "#796C3C",
    "wood": "#9F6F4E", "wood_dark": "#426B00", "iron": "#00006C", "steel": "#9D696F",
    "steel_orange": "#FA9040", "steel_blue": "#0046AC", "brass": "#E9AB30",
    "gold_light": "#E7F364", "gold_mid": "#DFCD08", "gold_shadow": "#D79F08",
    "cloth_blue": "#3B83BF", "cloth_blue_dark": "#551731", "cloth_brown": "#92452F", "leather": "#615241", "leather_light": "#BE782C",
    "skin": "#D38B69", "hair": "#D96C45", "eye": "#3A0935", "cloth_red": "#A15145", "screen": "#409094",
}
GOLD = {"gold_light", "gold_mid", "gold_shadow"}
METAL = {"iron", "steel", "steel_orange", "steel_blue", "brass"}
EMISSIVES = {"rune_cyan": "#31CCEA", "lantern_amber": "#E89E43", "lava": "#E05036"}     # only with lp_light_<token>
ENERGY = {"rune_cyan": 3.0, "lantern_amber": 4.0, "lava": 5.0}
JITTER = 0.04            # +-4 % value per face (linear), deterministic per object name
ROLES = ("lp_matte", "lp_metal", "lp_gold")     # + lp_light_<token>; at most 4 materials per asset


def hex_to_srgb(h):
    if isinstance(h, (tuple, list)):
        return tuple(float(x) for x in h[:3])
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_linear(c):
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def role(token):
    if token in EMISSIVES:
        return "lp_light_" + token
    if token in GOLD:
        return "lp_gold"
    return "lp_metal" if token in METAL else "lp_matte"


def _token(name, palette):
    """Token from the material name: exact, or without the .001 suffix Blender adds."""
    n = name.split(".")[0]
    if n in palette or n in EMISSIVES:
        return n
    raise KeyError("material '%s' is not a token (%s)" % (name, ", ".join(sorted(list(palette) + list(EMISSIVES)))))


def _remove_smoothing(ob):
    """Removes whatever rounds things off: Bevel/Smooth/WeightedNormal/Subsurf modifiers and the 'Smooth by Angle' node."""
    removed = []
    for m in list(ob.modifiers):
        if m.type in ("BEVEL", "SUBSURF", "WEIGHTED_NORMAL", "SMOOTH", "CORRECTIVE_SMOOTH", "LAPLACIANSMOOTH") or (
                m.type == "NODES" and m.node_group and "smooth" in m.node_group.name.lower()):
            removed.append(m.name)
            ob.modifiers.remove(m)
    return removed


def flat(ob):
    """True flat shading: flat faces, no custom normals, no smoothing modifiers."""
    q = _remove_smoothing(ob)
    me = ob.data
    if me.has_custom_normals:
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me.shade_flat()
    for e in me.edges:
        e.use_edge_sharp = False
    return q


def facet(ob, method="planar", angle=6.0, ratio=0.5, voxel=0.08):
    """Reduces to large facets. planar: dissolves nearly coplanar faces (angle in degrees) without mixing materials.
    collapse: keeps `ratio` of the faces. remesh: re-voxelises (organic shapes, rocks) and then collapses to `ratio`."""
    flat(ob)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        if method == "remesh":
            r = ob.modifiers.new("lp_remesh", "REMESH")
            r.mode = "VOXEL"
            r.voxel_size = voxel
            bpy.ops.object.modifier_apply(modifier=r.name)
        d = ob.modifiers.new("lp_decimate", "DECIMATE")
        if method == "planar":
            d.decimate_type = "DISSOLVE"
            d.angle_limit = math.radians(angle)
            d.delimit = {"MATERIAL"}
        else:
            d.decimate_type = "COLLAPSE"
            d.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=d.name)
    ob.data.shade_flat()
    return ob


def material(name):
    """Material by role. matte/metal/gold: Base Color = attribute 'Col'. light_<token>: flat emission of the token."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    if name.startswith("lp_light_"):
        tok = name[len("lp_light_"):]
        c = srgb_to_linear(hex_to_srgb(EMISSIVES[tok]))
        b.inputs["Base Color"].default_value = c + (1.0,)
        b.inputs["Emission Color"].default_value = c + (1.0,)
        b.inputs["Emission Strength"].default_value = ENERGY.get(tok, 3.0)
        b.inputs["Roughness"].default_value = 0.8
        return m
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = {"lp_matte": 0.9, "lp_gold": 0.42}.get(name, 0.5)
    b.inputs["Metallic"].default_value = 0.0      # metal 0: metallic materials go dull in a dark interior
    return m


def paint(ob, palette=None, jitter=JITTER, shades=None):
    """Writes COLOR_0 ('Col', CORNER, FLOAT_COLOR, linear) with ONE colour per face from the token of that face's material,
    with a deterministic +-jitter in value (seed = object name), and rebuilds the slots to the fixed roles.
    shades='one' is the same as jitter=0 (kept for compatibility). Returns the number of tokens used."""
    palette = PALETTE if palette is None else palette
    if shades == "one":
        jitter = 0.0
    me = ob.data
    names = [s.material.name if s.material else "" for s in ob.material_slots]
    if not names:
        raise ValueError("%s has no materials: the material name is the token" % ob.name)
    toks = [_token(names[min(p.material_index, len(names) - 1)], palette) for p in me.polygons]
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = at
    me.color_attributes.render_color_index = 0
    roles = []
    for t in toks:
        if role(t) not in roles:
            roles.append(role(t))
    if len(roles) > 4:
        raise ValueError("%s uses %d materials (%s): at most 4" % (ob.name, len(roles), roles))
    rnd = random.Random(sum((i + 1) * ord(ch) for i, ch in enumerate(ob.name)) % 100003)
    for p, t in zip(me.polygons, toks):
        base = srgb_to_linear(hex_to_srgb(palette[t] if t in palette else EMISSIVES[t]))
        k = 1.0 + jitter * (rnd.random() * 2.0 - 1.0) if t not in EMISSIVES else 1.0
        c = tuple(min(1.0, x * k) for x in base)
        for li in p.loop_indices:
            at.data[li].color = (c[0], c[1], c[2], 1.0)
    me.materials.clear()
    for n in roles:
        me.materials.append(material(n))
    for p, t in zip(me.polygons, toks):
        p.material_index = roles.index(role(t))
    me.shade_flat()
    return len(set(toks))


def anchor(objs):
    """Origin at the centre of the FOOTPRINT (what touches the ground, not the box: a lamp-post arm does not shift it) and on
    the ground: min z = 0 (glTF: min y = 0). Moves the mesh, not the object. Not used for first-person assets."""
    bpy.context.view_layer.update()        # matrix_world is not recomputed after changing location until the layer updates
    vs = [o.matrix_world @ v.co for o in objs if o.type == "MESH" for v in o.data.vertices]
    z0, z1 = min(v.z for v in vs), max(v.z for v in vs)
    base = [v for v in vs if v.z <= z0 + max(0.05, 0.05 * (z1 - z0))]
    cx = (min(v.x for v in base) + max(v.x for v in base)) / 2
    cy = (min(v.y for v in base) + max(v.y for v in base)) / 2
    for o in objs:
        if o.type != "MESH":
            continue
        inv = o.matrix_world.inverted()
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            w.x -= cx
            w.y -= cy
            w.z -= z0
            v.co = inv @ w
    return (cx, cy, z0)


def tris(objs):
    n = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type == "MESH":
            me = o.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
            o.evaluated_get(dg).to_mesh_clear()
    return n


def export(objs, path, images=False):
    """Static GLB: +Y up, modifiers applied, ONLY the active colour attribute as COLOR_0, no images."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True,
                              export_texcoords=False, export_image_format="AUTO" if images else "NONE",
                              export_materials="EXPORT", export_animations=False, export_cameras=False, export_lights=False)
    return path


def read_glb(path):
    """JSON chunk of the glb (to check attributes, materials and images without importing)."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n])


def _self_test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("cube")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)   # 24 faces: there is variation to measure
    bm.to_mesh(me)
    ob = bpy.data.objects.new("cube", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (0.3, -0.2, 0.9)
    toks = ("rock_mid", "steel_orange", "wood")
    for t in toks:
        me.materials.append(bpy.data.materials.new(t))
    for p in me.polygons:
        p.use_smooth = True                                  # seeded: must come out flat anyway
        p.material_index = 0 if p.normal.z > 0.5 else (2 if p.normal.z < -0.5 else 1)
    ob.modifiers.new("bevel", "BEVEL")                       # seeded: flat() removes it
    flat(ob)
    ntok = paint(ob)
    anchor([ob])
    path = os.path.join(tempfile.mkdtemp(prefix="facet_"), "cube.glb")
    export([ob], path)
    js = read_glb(path)
    prims = js["meshes"][0]["primitives"]
    failures = []
    if ntok != 3:
        failures.append("tokens=%d (expected 3)" % ntok)
    if any(sorted(k for k in p["attributes"] if k.startswith("COLOR")) != ["COLOR_0"] for p in prims):
        failures.append("colour attributes %s" % [sorted(p["attributes"]) for p in prims])
    if js.get("images"):
        failures.append("there are images")
    if sorted(m["name"] for m in js.get("materials", [])) != ["lp_matte", "lp_metal"]:
        failures.append("materials %s (expected lp_matte + lp_metal)" % [m["name"] for m in js.get("materials", [])])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    m = [o for o in bpy.data.objects if o.type == "MESH"][0]
    cn, flats, ks = m.data.corner_normals, 0, []
    ca = m.data.color_attributes[0] if m.data.color_attributes else None
    refs = [srgb_to_linear(hex_to_srgb(PALETTE[t])) for t in toks]
    for p in m.data.polygons:
        flats += all((cn[li].vector - p.normal).length < 0.02 for li in p.loop_indices)
        if ca:
            c = ca.data[p.loop_indices[0]].color[:3]
            mc = max(max(c), 1e-6)
            r = min(refs, key=lambda q: sum(abs(a / mc - b / max(q)) for a, b in zip(c, q)))   # token by chroma
            ks.append(max(c) / max(r))
    zmin = min((m.matrix_world @ v.co).z for v in m.data.vertices)
    if flats != len(m.data.polygons):
        failures.append("flat %d/%d" % (flats, len(m.data.polygons)))
    if not ks or min(ks) < 0.955 or max(ks) > 1.045:
        failures.append("per-face variation outside +-4.5 %% (%s)" % [round(k, 3) for k in ks[:4]])
    if ks and max(ks) - min(ks) < 0.01:
        failures.append("no per-face variation (the jitter was not applied)")
    if abs(zmin) > 1e-4:
        failures.append("zmin %.4f" % zmin)
    print("SELF-TEST facet: " + ("OK" if not failures else "FAIL " + "; ".join(failures)))
    return not failures


if __name__ == "__main__" and "--self-test" in sys.argv:
    sys.exit(0 if _self_test() else 1)
if __name__ == "__main__" and "--palette-json" in sys.argv:      # for lowpoly_auditor.py --palette
    _r = sys.argv[sys.argv.index("--palette-json") + 1]
    json.dump({**PALETTE, **EMISSIVES}, open(_r, "w"), indent=1)
    print("PALETTE", _r, len(PALETTE) + len(EMISSIVES), "tokens")
