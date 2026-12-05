"""lowpoly_preview.py - 4 views of a low poly glb with the fixed Deep Rock light (preview_light.py), without a window:
  1 three_quarter (EEVEE, AgX)  2 front (orthographic)  3 silhouette 128 px (black on white, measures the fill)
  4 first_person: camera at 1.6 m height, vertical FOV 75 (Godot's), at the typical distance of the class, 1920x1080/2

  blender -b --factory-startup -P lowpoly_preview.py -- model.glb out_folder [--class prop_large] [--samples-n 16]
  blender -b --factory-startup -P lowpoly_preview.py -- --self-test          (=> "SELF-TEST preview: OK")
Prints PREVIEW <view> <png> and PREVIEW_END fill=..% height_px_1p=.. px_per_m_1p=..; with ImageMagick it makes preview_sheet.png.
"""
import bpy, math, os, subprocess, sys, tempfile, shutil
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview_light

DIST = {"first_person": 0.5, "arms": 0.5, "coin": 2.0, "prop_small": 4.0, "prop_large": 8.0, "character": 8.0, "npc_small": 8.0, "section": 12.0}


def _cam(name, loc, tgt, fov_v=None, ortho=None):
    d = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        d.type = "ORTHO"
        d.ortho_scale = ortho
    else:
        d.sensor_fit = "VERTICAL"
        d.angle_y = math.radians(fov_v or 40)
    d.clip_end = 500
    return o


def _render(cam, path, res, engine="EEVEE", samples=16):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    if engine == "EEVEE":
        sc.render.engine = "BLENDER_EEVEE"
        sc.view_settings.view_transform = "AgX"
        try:
            sc.eevee.taa_render_samples = samples
        except Exception:
            pass
    else:
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.view_settings.view_transform = "Standard"
        sh = sc.display.shading
        sh.light = "FLAT"
        sh.color_type = "SINGLE"
        sh.single_color = (0, 0, 0)
        sh.background_type = "VIEWPORT"
        sh.background_color = (1, 1, 1)
        sc.render.film_transparent = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def _fill_png(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    px = im.pixels[:]
    bpy.data.images.remove(im)
    dark = [(i % w, i // w) for i in range(w * h) if px[4 * i] < 0.5]
    if not dark:
        return 0.0
    xs, ys = [p[0] for p in dark], [p[1] for p in dark]
    box = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
    return len(dark) / float(box)


def preview(glb, out_dir, cls="prop_large", samples=16):
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb, disable_bone_shape=True)   # without the bone-shape “Icosphere”
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in obs:                                   # honest view: what Godot will do if the material uses the vertex colour
        for s in o.material_slots:
            m = s.material
            if m and m.use_nodes and o.data.color_attributes:
                nt = m.node_tree
                b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b and not b.inputs["Base Color"].is_linked:
                    ca = nt.nodes.new("ShaderNodeVertexColor")
                    ca.layer_name = o.data.color_attributes[0].name
                    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    vs = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    c, size = (lo + hi) / 2, hi - lo
    height, r = max(size.z, 1e-3), max(size.length / 2, 1e-3)
    preview_light.setup(center=c, scale=r)
    out = {}
    d = r / math.tan(math.radians(14)) * 1.1
    out["three_quarter"] = _render(_cam("c34", c + Vector((-0.62, -0.78, 0.45)).normalized() * d, c, fov_v=28),
                                   os.path.join(out_dir, "1_three_quarter.png"), (800, 800), samples=samples)
    out["front"] = _render(_cam("cfr", c + Vector((0, -d, 0)), c, ortho=max(size.x, size.z) * 1.15),
                           os.path.join(out_dir, "2_front.png"), (800, 800), samples=samples)
    out["silhouette"] = _render(_cam("csi", c + Vector((0, -d, 0)), c, ortho=max(size.x, size.z) * 1.15),
                                os.path.join(out_dir, "3_silhouette_128.png"), (128, 128), engine="WB")
    dist = DIST.get(cls, 8.0)
    eye = Vector((c.x, c.y - dist, 1.6))
    out["first_person"] = _render(_cam("c1p", eye, Vector((c.x, c.y, min(1.6, c.z))), fov_v=75),
                                  os.path.join(out_dir, "4_first_person.png"), (960, 540), samples=samples)
    fill = _fill_png(out["silhouette"])
    px_per_m = 1080 / (2 * dist * math.tan(math.radians(37.5)))   # at real 1080p
    for k, v in out.items():
        print("PREVIEW %s %s" % (k, v))
    print("PREVIEW_END fill=%.0f%% height_px_1p=%.0f px_per_m_1p=%.0f class=%s dist=%.1f" % (100 * fill, height * px_per_m, px_per_m, cls, dist))
    if shutil.which("montage") or os.path.exists("/opt/homebrew/bin/montage"):
        mt = shutil.which("montage") or "/opt/homebrew/bin/montage"
        sheet = os.path.join(out_dir, "preview_sheet.png")
        subprocess.run([mt, out["three_quarter"], out["front"], out["silhouette"], out["first_person"], "-tile", "4x1",
                        "-geometry", "400x400+6+6", "-background", "#262b3a", sheet], check=False)
        if os.path.exists(sheet):
            print("PREVIEW sheet %s" % sheet)
    return out, fill


def _self_test():
    import facet, bmesh
    d = tempfile.mkdtemp(prefix="preview_lp_")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("mushroom")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.12, radius2=0.10, depth=0.6)
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, 0.3))
    n = len(bm.faces)
    cap = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.45, radius2=0.04, depth=0.35)
    bmesh.ops.translate(bm, verts=cap["verts"], vec=(0, 0, 0.75))
    for i, f in enumerate(bm.faces):
        f.material_index = 0 if i < n else 1
    bm.to_mesh(me)
    ob = bpy.data.objects.new("mushroom", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.new("wood"))
    me.materials.append(bpy.data.materials.new("steel_orange"))
    facet.flat(ob)
    facet.paint(ob)
    facet.anchor([ob])
    glb = facet.export([ob], os.path.join(d, "mushroom.glb"))
    out, fill = preview(glb, os.path.join(d, "preview"), cls="prop_small", samples=4)
    failures = [k for k, v in out.items() if not os.path.exists(v) or os.path.getsize(v) < 500]
    if not 0.25 <= fill <= 0.9:
        failures.append("fill %.2f" % fill)
    im = bpy.data.images.load(out["three_quarter"], check_existing=False)
    px = im.pixels[:]
    w, h = im.size
    bg = px[0:3]
    idx = [i for i in range(0, w * h, 7) if abs(px[4 * i] - bg[0]) + abs(px[4 * i + 2] - bg[2]) > 0.06]
    obj = len(idx) / (w * h / 7)
    R = sum(px[4 * i] for i in idx) / max(1, len(idx))          # hue of the lit OBJECT, not of the background
    B = sum(px[4 * i + 2] for i in idx) / max(1, len(idx))
    if R <= B:
        failures.append("the preview is not warm (R %.3f <= B %.3f)" % (R, B))
    if obj < 0.03:
        failures.append("object not visible (%.1f %%)" % (100 * obj))
    if preview_light.check():
        failures.append("white light: %s" % preview_light.check())
    print("SELF-TEST preview: %s (fill %.0f %%, R %.2f > B %.2f, object %.0f %%)" % (
        "OK" if not failures else "FAIL " + "; ".join(failures), 100 * fill, R, B, 100 * obj))
    return not failures


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--self-test" in a:
        sys.exit(0 if _self_test() else 1)
    cls = a[a.index("--class") + 1] if "--class" in a else "prop_large"
    mu = int(a[a.index("--samples-n") + 1]) if "--samples-n" in a else 16
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--class", "--samples-n"))]
    if len(pos) < 2:
        print("usage: lowpoly_preview.py -- model.glb out_folder [--class C] [--samples-n N]")
        sys.exit(2)
    preview(pos[0], pos[1], cls, mu)
