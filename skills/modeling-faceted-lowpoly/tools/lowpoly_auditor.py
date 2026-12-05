"""lowpoly_auditor.py - audits faceted low poly glb files (Lonely Mountains style) in batch, without a window.

  blender -b --factory-startup -P lowpoly_auditor.py -- [--class C] [--palette tokens.json|palette.py] f1.glb folder/ ...
  blender -b --factory-startup -P lowpoly_auditor.py -- --self-test        (=> "SELF-TEST auditor: OK", < 15 s)

One line per finding:    FINDING <glb> <CODE> <detail>     (counted in TOTAL; exit != 0 if TOTAL > 0)
Warnings (not counted):  WARNING <glb> <CODE> <detail>     (provisional rules: FILL, EDGE)
Per file:                OK|BAD <glb> class=.. tris=.. container=.. content=.. tokens=.. ...
At the end:              AUDIT_END files=N TOTAL=K WARNINGS=A

Default rules (example values; calibrate them with your first approved frame):
- Materials with fixed roles: lp_matte, lp_metal, lp_gold (all three with vertex colour) and lp_light_<token> (emissive, its
  colour lives in the material); at most 4; any other name = MATERIALS.
- Colour: COLOR_0 on every non-emissive primitive (NO_COLOR); one colour per face (GRADIENT); colours are grouped into TOKENS
  with a tolerance that covers the deliberate +-4-5 % per-face variation; with --palette every face is assigned to its token,
  a variation > 6 % is VARIATION and a face without a token is PALETTE. Cap on MAIN tokens of the container (>= 2 % of its
  faces; smaller ones are accents: eyes, rivets): 6, character/npc_small/first_person 8; the content (main resource) apart.
  EXTREME (almost black or almost white) only on lp_matte faces.
- Tris: CONTAINER (everything that is not lp_gold) against the class cap; CONTENT (lp_gold) per coin (island <= 15 cm:
  <= 80 tris each) and per level (each object is a level: data, not a cap).
- Anchoring: does not apply to first_person; with a skeleton it is measured in rest pose with the armature transform applied,
  and the footprint centre may sit up to 10 % of the height away from the rig root (feet slightly back).
- Readable edge per class (warning): first_person 8 mm, coin 30, prop_small 60, prop_large/character/npc_small 120,
  section 180.
Class: --class for the whole batch, name prefix (first_person_*, coin_*, ...) or a word in the name (coin, npc_small,
helper/skeleton, arm/tool, wall/floor/section/interior; whole words, plural “s” allowed). Default prop_large.
Blender's importer creates an “Icosphere” object as the bone shape in glb files with a skeleton: it is imported with
disable_bone_shape=True so it does not count.
"""
import ast, bpy, json, math, os, re, struct, sys, tempfile, time

# tris cap (container), tokens cap, readable edge (m), measures anchoring
CLASSES = {
    "first_person": (4000, 8, 0.008, False), "coin": (80, 3, 0.03, True), "prop_small": (300, 6, 0.06, True),
    "prop_large": (1500, 6, 0.12, True), "character": (2500, 8, 0.12, True), "npc_small": (1500, 8, 0.12, True),
    "section": (4000, 6, 0.18, True),
}
ALIAS = {"arms": "first_person"}
WORDS = (("coin", "coin"), ("npc_small", "npc_small"), ("helper", "character"), ("skeleton", "character"), ("elite", "character"),
         ("character", "character"), ("first", "first_person"), ("arm", "first_person"),
         ("tool", "first_person"), ("wall", "section"), ("floor", "section"), ("section", "section"), ("interior", "section"))
COLOR_ROLES = ("lp_matte", "lp_metal", "lp_gold")
COIN_TRIS, COIN_SIZE = 80, 0.15
FLAT_MIN = 0.99          # >= 99 % of faces with corner normals = face normal
BEVEL_FRAC = 0.08          # > 8 % of edges shorter than the bevel threshold = there is a bevel
GRADIENT_FRAC = 0.01      # > 1 % of faces with corners of different colours
VAR_MAX = 0.06             # per-face value variation against its token (with --palette)
CHROMA_TOL = 0.06           # same chroma (colour / its largest channel, linear)
GROUP_NO_PALETTE = 0.09    # without a palette: two faces of the same token differ up to 1.04/0.96 = 8.3 %
ANCHOR_Y = (-0.08, 0.005)   # 5 mm of slack above: the frame helper rests at +1 mm
TOKEN_MIN = 0.02           # a token counts if it covers >= 2 % of the container colour faces (eyes and rivets = accent)
FILL = (0.35, 0.70)        # box fill of the front/side silhouette (warning)
EDGE_FRAC = 0.25         # warning if > 25 % of edges are below the readable edge


def hex_to_srgb(h):
    if isinstance(h, (tuple, list)):
        return tuple(float(x) for x in h[:3])
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def linear(c):
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def load_palette(path):
    """JSON {token: "#hex" | [r, g, b] sRGB} or a .py with a literal dict PALETTE = {...} (read with ast, never executed)."""
    if path.endswith(".py"):
        tree = ast.parse(open(path).read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "PALETTE" for t in n.targets):
                return {k: hex_to_srgb(v) for k, v in ast.literal_eval(n.value).items()}
        raise ValueError("%s has no PALETTE = {...}" % path)
    return {k: hex_to_srgb(v) for k, v in json.load(open(path)).items()}


def read_json(path):
    b = open(path, "rb").read()
    if b[:4] != b"glTF":
        raise ValueError("not a glb")
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n])


def class_of(name, forced):
    if forced:
        return ALIAS.get(forced, forced)
    base = os.path.basename(name).lower()
    if base.endswith(".glb"):
        base = base[:-4]
    for c in sorted(list(CLASSES) + list(ALIAS), key=len, reverse=True):
        if base == c or (base.startswith(c) and base[len(c)] in "_-. "):
            return ALIAS.get(c, c)
    tokens = [t for t in re.split(r"[_\-.\s]+", base) if t]     # whole words only: “stool” is not “tool”, “warm” is not “arm”
    for key, c in WORDS:
        if any(t == key or t == key + "s" for t in tokens):
            return c
    return "prop_large"


def fill(tris2d, n=128):
    """Fraction of the box covered by the silhouette (simple n x n rasterisation)."""
    if not tris2d:
        return 0.0
    xs = [p[0] for t in tris2d for p in t]
    ys = [p[1] for t in tris2d for p in t]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = max(x1 - x0, 1e-6), max(y1 - y0, 1e-6)
    s = n / max(w, h)
    W, H = max(1, int(w * s)), max(1, int(h * s))
    filled = bytearray(W * H)
    for (a, b, c) in tris2d:
        P = [((p[0] - x0) * s, (p[1] - y0) * s) for p in (a, b, c)]
        d = (P[1][1] - P[2][1]) * (P[0][0] - P[2][0]) + (P[2][0] - P[1][0]) * (P[0][1] - P[2][1])
        if abs(d) < 1e-12:
            continue
        for j in range(max(0, int(min(p[1] for p in P))), min(H, int(max(p[1] for p in P)) + 1)):
            for i in range(max(0, int(min(p[0] for p in P))), min(W, int(max(p[0] for p in P)) + 1)):
                if filled[j * W + i]:
                    continue
                x, y = i + 0.5, j + 0.5
                l1 = ((P[1][1] - P[2][1]) * (x - P[2][0]) + (P[2][0] - P[1][0]) * (y - P[2][1])) / d
                l2 = ((P[2][1] - P[0][1]) * (x - P[2][0]) + (P[0][0] - P[2][0]) * (y - P[2][1])) / d
                if l1 >= -1e-6 and l2 >= -1e-6 and 1 - l1 - l2 >= -1e-6:
                    filled[j * W + i] = 1
    return sum(filled) / float(W * H)


def islands(tris_pos):
    """tris_pos: list of triangles (3 points). Returns [(n_tris, longest_side)] per connected island (vertices by position)."""
    par = {}

    def root(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    keys = []
    for t in tris_pos:
        k = [tuple(round(c, 4) for c in p) for p in t]
        keys.append(k)
        r0 = root(k[0])
        for q in k[1:]:
            r = root(q)
            if r != r0:
                par[r] = r0
    groups = {}
    for k in keys:
        g = groups.setdefault(root(k[0]), [0, [1e9] * 3, [-1e9] * 3])
        g[0] += 1
        for p in k:
            for i in range(3):
                g[1][i] = min(g[1][i], p[i])
                g[2][i] = max(g[2][i], p[i])
    return [(g[0], max(g[2][i] - g[1][i] for i in range(3))) for g in groups.values()]


def tokens_of(faces, palette):
    """faces: linear colours per face. Returns ({token: n faces}, n_variation, worst_k, n_outside)."""
    def chroma(c):
        m = max(c)
        return m, tuple(x / m for x in c) if m > 1e-5 else (0.0, 0.0, 0.0)
    if palette:
        refs = [(n,) + chroma(linear(c)) for n, c in palette.items()]
        used, var, worst, outside = {}, 0, 1.0, 0
        for c in faces:
            m, q = chroma(c)
            cand = [(abs(math.log(max(m, 1e-6) / max(mt, 1e-6))), n, m / max(mt, 1e-6)) for n, mt, qt in refs
                    if max(abs(a - b) for a, b in zip(q, qt)) <= CHROMA_TOL]
            if not cand:
                outside += 1
                continue
            _, n, k = min(cand)
            used[n] = used.get(n, 0) + 1
            if abs(k - 1) > VAR_MAX:
                var += 1
                worst = k if abs(k - 1) > abs(worst - 1) else worst
        return used, var, worst, outside
    centres, count = [], {}
    for c in sorted(faces, key=lambda c: -max(c)):
        m, q = chroma(c)
        for i, (cm, cq) in enumerate(centres):
            if max(abs(a - b) for a, b in zip(q, cq)) <= CHROMA_TOL and abs(math.log(max(m, 1e-6) / max(cm, 1e-6))) <= math.log(1 + GROUP_NO_PALETTE):
                count[i] += 1
                break
        else:
            count[len(centres)] = 1
            centres.append((m, q))
    return {"c%d" % i: n for i, n in count.items()}, 0, 1.0, 0


def audit(path, forced_class=None, palette=None):
    name = os.path.basename(path)
    cls = class_of(name, forced_class)
    tris_cap, tok_cap, edge_min, measures_anchor = CLASSES[cls]
    found, warnings = [], []
    js = read_json(path)
    imgs = len(js.get("images", [])) + len(js.get("textures", []))
    if imgs:
        found.append(("IMAGES", "%d embedded images/textures (low poly = 0)" % imgs))
    mats = [m.get("name", "") for m in js.get("materials", [])]
    odd = [m for m in mats if not (m.split(".")[0] in COLOR_ROLES or m.startswith("lp_light_"))]
    if len(mats) > 4 or odd:
        found.append(("MATERIALS", "%d materials%s (roles: lp_matte, lp_metal, lp_gold, lp_light_<token>; max 4)" % (
            len(mats), (" outside a role: " + ", ".join(odd[:4])) if odd else "")))
    prims = [p for m in js.get("meshes", []) for p in m.get("primitives", [])]
    no0 = [p for p in prims if "COLOR_0" not in p.get("attributes", {})
           and not (mats and "material" in p and mats[p["material"]].startswith("lp_light_"))]
    if no0:
        found.append(("NO_COLOR", "%d/%d non-emissive primitives without COLOR_0 (export_vertex_color=ACTIVE)" % (len(no0), len(prims))))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path, disable_bone_shape=True)
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    has_rig = any(o.type == "ARMATURE" for o in bpy.data.objects)
    for o in obs:                                   # rest pose: not deformed by the skeleton
        for md in o.modifiers:
            if md.type == "ARMATURE":
                md.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    n_faces = flats = grads = 0
    t_cont = 0
    color_faces, content_faces, matte_faces, edges, front, side, vs_all = [], [], [], [], [], [], []
    levels, bad_coins, gold_fill = [], [], 0
    for o in obs:
        me = o.evaluated_get(dg).to_mesh()
        M = o.matrix_world
        cn = me.corner_normals
        ca = me.color_attributes.active_color if me.color_attributes else None
        if ca is None and me.color_attributes:
            ca = me.color_attributes[0]
        W = [M @ v.co for v in me.vertices]
        vs_all += W
        roles = [((o.material_slots[p.material_index].material.name if o.material_slots and o.material_slots[p.material_index].material else "").split(".")[0]) for p in me.polygons]
        for p, r in zip(me.polygons, roles):
            n_faces += 1
            flats += all((cn[li].vector - p.normal).length < 0.02 for li in p.loop_indices)
            if ca is not None and r in COLOR_ROLES:
                cs = [tuple(ca.data[li].color[:3]) if ca.domain == "CORNER" else tuple(ca.data[me.loops[li].vertex_index].color[:3]) for li in p.loop_indices]
                if max(max(abs(a - b) for a, b in zip(c, cs[0])) for c in cs) > 0.004:
                    grads += 1
                (content_faces if r == "lp_gold" else color_faces).append(cs[0])
                if r == "lp_matte":
                    matte_faces.append(tuple(ca.data[p.loop_indices[0]].color_srgb[:3]))
            if r != "lp_gold":
                for ek in p.edge_keys:
                    edges.append((W[ek[0]] - W[ek[1]]).length)
        me.calc_loop_triangles()
        gold_tris = []
        for t in me.loop_triangles:
            P = [W[i] for i in t.vertices]
            front.append(tuple((q.x, q.z) for q in P))
            side.append(tuple((q.y, q.z) for q in P))
            if roles[t.polygon_index] == "lp_gold":
                gold_tris.append([tuple(q) for q in P])
            else:
                t_cont += 1
        if gold_tris:
            isl = islands(gold_tris)
            coins = [n for n, side_m in isl if side_m <= COIN_SIZE]
            gold_fill += sum(n for n, side_m in isl if side_m > COIN_SIZE)
            bad_coins += [n for n in coins if n > COIN_TRIS]
            levels.append((o.name, len(gold_tris), len(coins), max(coins) if coins else 0))
        o.evaluated_get(dg).to_mesh_clear()
    if not vs_all:
        found.append(("TRIS", "no geometry"))
        return cls, found, warnings, {}
    x0, x1 = min(v.x for v in vs_all), max(v.x for v in vs_all)
    y0, y1 = min(v.y for v in vs_all), max(v.y for v in vs_all)
    z0, z1 = min(v.z for v in vs_all), max(v.z for v in vs_all)
    diag = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
    fr_flat = flats / max(1, n_faces)
    if fr_flat < FLAT_MIN:
        found.append(("SMOOTH", "%.1f %% flat faces (>= %d %%): smooth shading or custom normals" % (100 * fr_flat, 100 * FLAT_MIN)))
    u_bevel = min(0.012, 0.06 * diag, 0.5 * edge_min)
    short = sum(1 for a in edges if a < u_bevel) / max(1, len(edges))
    if short > BEVEL_FRAC:
        found.append(("BEVEL", "%.0f %% edges < %.1f mm: bevel or tiny detail (forbidden)" % (100 * short, 1000 * u_bevel)))
    if grads / max(1, len(color_faces) + len(content_faces)) > GRADIENT_FRAC:
        found.append(("GRADIENT", "%d faces with different colours on their corners (one colour per face)" % grads))
    if cls == "coin":                             # everything is content
        color_faces, content_faces = content_faces, []
    used, var, worst, outside = tokens_of(color_faces, palette)
    u2, v2, w2, o2 = tokens_of(content_faces, palette)
    var, outside = var + v2, outside + o2
    worst = w2 if abs(w2 - 1) > abs(worst - 1) else worst
    ncol = max(1, sum(used.values()))
    main = sorted(t for t, n in used.items() if n >= TOKEN_MIN * ncol)
    accents = sorted(t for t, n in used.items() if n < TOKEN_MIN * ncol)
    if len(main) > tok_cap:
        found.append(("COLORS", "%d main tokens in the container (cap %s = %d)%s" % (
            len(main), cls, tok_cap, (": " + ", ".join(main)) if palette else "")))
    if var:
        found.append(("VARIATION", "%d faces more than %d %% away from their token (worst x%.2f)" % (var, 100 * VAR_MAX, worst)))
    if outside:
        found.append(("PALETTE", "%d faces without a palette token" % outside))
    ext = sorted({tuple(round(x, 2) for x in c) for c in matte_faces if max(c) < 0.07 or min(c) > 0.92})
    if ext:
        found.append(("EXTREME", "%d lp_matte colours outside [0.07-0.92] (e.g. %.2f/%.2f/%.2f)" % ((len(ext),) + ext[0])))
    if cls == "coin":
        t_cont = 0                                   # everything is content: measured per coin
    if t_cont > tris_cap:
        found.append(("TRIS", "container %d tris (cap %s = %d)" % (t_cont, cls, tris_cap)))
    if bad_coins:
        found.append(("TRIS", "%d coins with more than %d tris (max %d)" % (len(bad_coins), COIN_TRIS, max(bad_coins))))
    if measures_anchor:
        base = [v for v in vs_all if v.z <= z0 + max(0.05, 0.05 * (z1 - z0))]   # footprint = what touches the ground
        cx = (min(v.x for v in base) + max(v.x for v in base)) / 2
        cy = (min(v.y for v in base) + max(v.y for v in base)) / 2
        footprint = max(max(v.x for v in base) - min(v.x for v in base), max(v.y for v in base) - min(v.y for v in base))
        slack = max(0.08, 0.10 * (z1 - z0)) if has_rig else max(0.05, 0.10 * footprint)   # with a rig, the origin is the root
        if not (ANCHOR_Y[0] <= z0 <= ANCHOR_Y[1]) or max(abs(cx), abs(cy)) > slack:
            found.append(("ANCHOR", "min.y=%.3f (in [%.2f, %.3f]) footprint centre=(%.3f, %.3f), slack %.2f" % (
                z0, ANCHOR_Y[0], ANCHOR_Y[1], cx, cy, slack)))
    rf = max(fill(front), fill(side))
    if not (FILL[0] <= rf <= FILL[1]) and cls not in ("section", "coin", "first_person"):
        warnings.append(("FILL", "silhouette fills %.0f %% of its box (provisional %d-%d %%)" % (100 * rf, 100 * FILL[0], 100 * FILL[1])))
    thin = sum(1 for a in edges if a < edge_min) / max(1, len(edges))
    if thin > EDGE_FRAC:
        warnings.append(("EDGE", "%.0f %% edges < %.0f mm (readable edge of %s)" % (100 * thin, 1000 * edge_min, cls)))
    data = {"tris": t_cont + sum(n[1] for n in levels) if cls != "coin" else sum(n[1] for n in levels),
            "container": t_cont, "content": "|".join("%s:%d(%dcoins,max%d)" % n for n in levels) or "-",
            "tokens": "%d+%daccent+%dcontent" % (len(main), len(accents), len(u2)), "flat": round(100 * fr_flat, 1), "materials": len(mats), "images": imgs,
            "fill": round(100 * rf), "min_y": round(z0, 3), "height": round(z1 - z0, 2)}
    return cls, found, warnings, data


def batch(paths, cls=None, palette=None):
    total = nwarn = nf = 0
    for r in paths:
        nf += 1
        n = os.path.basename(r)
        try:
            c, h, a, d = audit(r, cls, palette)
        except Exception as e:
            print("FINDING %s READ %s" % (n, e))
            total += 1
            continue
        for code, det in h:
            print("FINDING %s %s %s" % (n, code, det))
        for code, det in a:
            print("WARNING %s %s %s" % (n, code, det))
        total += len(h)
        nwarn += len(a)
        print("%s %s class=%s %s" % ("BAD" if h else "OK", n, c, " ".join("%s=%s" % kv for kv in d.items())))
    print("AUDIT_END files=%d TOTAL=%d WARNINGS=%d" % (nf, total, nwarn))
    return total


def _mushroom(case, tokens=("wood", "steel_orange")):
    import bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(case)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.12, radius2=0.10, depth=0.6)       # stem
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, 0.3))
    n_stem = len(bm.faces)
    cap = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.45, radius2=0.04, depth=0.35)  # cap
    bmesh.ops.translate(bm, verts=cap["verts"], vec=(0, 0, 0.75))
    for i, f in enumerate(bm.faces):
        f.material_index = 0 if i < n_stem else 1
    bm.to_mesh(me)
    ob = bpy.data.objects.new(case, me)
    bpy.context.scene.collection.objects.link(ob)
    for t in tokens:
        me.materials.append(bpy.data.materials.new(t))
    return ob, me


def _fixtures(folder):
    """Core: 1 good + 3 bad (each breaks ONE rule). Extra: rules calibrated with the frame. Uses facet.py."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bmesh, facet
    paths = {}
    for case in ("good", "bad_smooth", "bad_texture", "bad_floating", "x_name", "x_variation"):
        ob, me = _mushroom(case)
        facet.flat(ob)
        facet.paint(ob, jitter=0.15 if case == "x_variation" else facet.JITTER)
        facet.anchor([ob])
        if case == "bad_smooth":
            me.shade_smooth()
        if case == "bad_floating":
            for v in me.vertices:
                v.co.z += 0.3
        if case == "x_name":
            me.materials[0].name = "lowpoly"
        img = False
        if case == "bad_texture":
            im = bpy.data.images.new("noise", 8, 8)
            im.pixels = [0.5] * (8 * 8 * 4)
            im.pack()
            nt = me.materials[0].node_tree
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = im
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(tx.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
            img = True
        paths[case] = facet.export([ob], os.path.join(folder, "prop_small_%s.glb" % case), images=img)
    for case, seg in (("x_coins_good", 12), ("x_coins_bad", 40)):     # 12 sides = 44 tris; 40 sides = 156 tris
        bpy.ops.wm.read_factory_settings(use_empty=True)
        me = bpy.data.meshes.new(case)
        bm = bmesh.new()
        for i in range(5):
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=0.045, radius2=0.045, depth=0.012)
            bmesh.ops.translate(bm, verts=r["verts"], vec=(0.1 * i, 0, 0.006))
        bm.to_mesh(me)
        ob = bpy.data.objects.new(case, me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(bpy.data.materials.new("gold_mid"))
        facet.flat(ob)
        facet.paint(ob)
        facet.anchor([ob])
        paths[case] = facet.export([ob], os.path.join(folder, "coin_%s.glb" % case))
    return paths


def _self_test():
    t0 = time.time()
    d = tempfile.mkdtemp(prefix="auditor_lp_")
    paths = _fixtures(d)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import facet
    pal = {k: facet.hex_to_srgb(v) for k, v in {**facet.PALETTE, **facet.EMISSIVES}.items()}
    core = {"good": set(), "bad_smooth": {"SMOOTH"}, "bad_texture": {"IMAGES"}, "bad_floating": {"ANCHOR"}}
    extra = {"x_name": {"MATERIALS"}, "x_variation": {"VARIATION"}, "x_coins_good": set(), "x_coins_bad": {"TRIS"}}
    failures, total, extra_ok = [], 0, 0
    for case, expected in list(core.items()) + list(extra.items()):
        c, h, a, dd = audit(paths[case], palette=pal)
        codes = [x[0] for x in h]
        if case in core:
            total += len(h)
        if set(codes) != expected or len(codes) != len(expected):
            failures.append("%s: %s (expected %s)" % (case, sorted(codes) or "0", sorted(expected) or "0"))
        elif case in extra:
            extra_ok += 1
    names = {"warm_lantern.glb": "prop_large", "stool_a.glb": "prop_large", "armor_stand.glb": "prop_large",
             "tool_pick.glb": "first_person", "coins_pile.glb": "coin", "first_person_hands.glb": "first_person",
             "level-wall.glb": "section", "helper_skeleton.glb": "character"}
    for n, want in names.items():
        if class_of(n, None) != want:
            failures.append("class_of(%s) = %s (expected %s)" % (n, class_of(n, None), want))
    sec = time.time() - t0
    if total != 3:
        failures.append("TOTAL=%d (expected 3)" % total)
    if sec > 15:
        failures.append("%.1f s (> 15 s)" % sec)
    print("SELF-TEST auditor: %s (good=0, TOTAL=%d, extra %d/%d, %.1f s)" % (
        "OK" if not failures else "FAIL " + "; ".join(failures), total, extra_ok, len(extra), sec))
    return not failures


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--self-test" in args:
        sys.exit(0 if _self_test() else 1)
    cls = palette = None
    paths = []
    i = 0
    while i < len(args):
        if args[i] == "--class":
            cls = args[i + 1]
            i += 2
            continue
        if args[i] == "--palette":
            palette = load_palette(args[i + 1])
            i += 2
            continue
        p = args[i]
        if os.path.isdir(p):
            paths += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith(".glb"))
        else:
            paths.append(p)
        i += 1
    if cls and ALIAS.get(cls, cls) not in CLASSES:
        print("unknown class: %s (%s)" % (cls, ", ".join(CLASSES)))
        sys.exit(2)
    sys.exit(1 if batch(paths, cls, palette) else 0)
