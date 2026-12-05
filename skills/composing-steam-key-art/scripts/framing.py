# framing.py — framing checks for a key art assembled in Blender (skill composing-steam-key-art).
# Usage:
#   blender -b scene.blend --factory-startup -P framing.py -- --leads lead_a,lead_b [--creature skeleton_creature]
#           [--axis head=0,0,1] [--threshold-face 0.5] [--coc-max 6] [--limb-min 0.75] [--calibrate lead_a]
# Reads the camera and resolution stored in the .blend (the one of the SAME render: --save-blend in the same command).
# Only the LEADS fail (armature object names from --leads); the rest is listed as INFO.
# Output: one FRAMING line per armature, LIMBS if there is --creature, and FRAMING_END failures=N (N=0 is green).
import sys, math
import bpy
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d

LEADS = [s for s in (opt("--leads", "") or "").split(",") if s]
CREATURE = opt("--creature")
THRESHOLD_FACE = float(opt("--threshold-face", "0.5"))
ASIM_MAX = float(opt("--asym-max", "15"))
COC_MAX = float(opt("--coc-max", "6"))
LIMB_MIN = float(opt("--limb-min", "0.75"))   # minimum ratio between the on-screen area of the two limbs; below it a render reads as "a single limb"
CALIBRATE = opt("--calibrate")
# Local face axis per bone. head=0,0,1 calibrated on a humanoid helper (Rig_Medium):
# seen from behind it is negative, from the front >= 0.55. Another rig: run --calibrate with a known front-facing pose.
AXES = {"head": (0, 0, 1)}
for par in (opt("--axis", "") or "").split(";"):
    if "=" in par:
        h, v = par.split("="); AXES[h] = tuple(float(x) for x in v.split(","))

sc = bpy.context.scene; cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get()
W = sc.render.resolution_x * sc.render.resolution_percentage // 100
H = sc.render.resolution_y * sc.render.resolution_percentage // 100
def px(p):
    q = w2c(sc, cam, p); return q.x * W, (1 - q.y) * H, q.z
camp = cam.matrix_world.translation

if not LEADS and not CALIBRATE:
    print("FRAMING_ERROR --leads missing (armature object names of the brief's leads)")
    print("ARMATURES " + ",".join(o.name for o in bpy.data.objects if o.type == "ARMATURE"))
    sys.exit(0)

def face_dot(o, hb, axis):
    p = o.matrix_world @ hb.head
    e = ((o.matrix_world @ hb.matrix).to_3x3() @ Vector(axis)).normalized()
    return e.dot((camp - p).normalized())

if CALIBRATE:
    o = bpy.data.objects[CALIBRATE]
    for hb in o.pose.bones:
        if hb.name.lower() in ("head", "cabeza"):
            for axis in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                print("CALIBRATE %s bone=%s axis=%s face=%.2f" % (o.name, hb.name, axis, face_dot(o, hb, axis)))
    print("CALIBRATE_END the axis with the highest face value in a FRONT-facing pose is the one for that rig: pass it with --axis bone=x,y,z")
    sys.exit(0)

failures = 0
for n in LEADS:
    if n not in bpy.data.objects:
        failures += 1; print("FRAMING %s LEAD FAILS:does_not_exist (name the armature in the scene script)" % n)
for o in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
    lead = o.name in LEADS
    xs, ys = [], []; dentro = tot = 0
    for c in o.children_recursive:
        if c.type != "MESH": continue
        e = c.evaluated_get(dg); me = e.to_mesh()
        for v in me.vertices:
            x, y, z = px(e.matrix_world @ v.co); tot += 1
            if z > 0: xs.append(x); ys.append(y)
            dentro += (0 <= x <= W and 0 <= y <= H and z > 0)
        e.to_mesh_clear()
    pct = 100.0 * dentro / max(tot, 1)
    hb = next((b for b in o.pose.bones if b.name in AXES), None)
    txt = "in_frame=%.1f%%" % pct
    reasons = []
    if lead and pct < 100.0: reasons.append("cropped")
    if hb:
        cv = face_dot(o, hb, AXES[hb.name]); txt += " face=%.2f" % cv
        if lead and cv < THRESHOLD_FACE: reasons.append("face_not_visible")
        # face crop: square centered on the head bone, side = 60 % of the character height (min 400), clamped to the image
        a = px(o.matrix_world @ hb.head); b = px(o.matrix_world @ hb.tail)
        height = (max(ys) - min(ys)) if ys else 0
        side = int(min(max(400, 0.6 * height), W, H))
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        x0 = int(min(max(cx - side / 2, 0), W - side)); y0 = int(min(max(cy - side / 2, 0), H - side))
        txt += " face_crop=%dx%d+%d+%d" % (side, side, x0, y0)
        # face blur from depth of field (circle of confusion in render pixels)
        dof = cam.data.dof
        if dof.use_dof:
            pcab = o.matrix_world @ hb.head
            s_m = (dof.focus_object.matrix_world.translation - camp).length if dof.focus_object else dof.focus_distance
            f = cam.data.lens; N = dof.aperture_fstop; s_mm = s_m * 1000; d_mm = (pcab - camp).length * 1000
            coc = (f * f / (N * max(s_mm - f, 1e-3))) * abs(d_mm - s_mm) / d_mm
            coc_px = coc / cam.data.sensor_width * max(W, H)
            txt += " coc_px=%.1f" % coc_px
            if lead and coc_px > COC_MAX: reasons.append("face_blurred")
        # face trail from motion blur: how far the head moves during the shutter opening
        # Cycles only blurs meshes with their object checkbox enabled (ob.cycles.use_motion_blur)
        meshes_mb = [c for c in o.children_recursive if c.type == "MESH" and c.cycles.use_motion_blur]
        if sc.render.use_motion_blur and meshes_mb:
            f0 = sc.frame_current
            p0 = px(o.matrix_world @ o.pose.bones[hb.name].head)
            sc.frame_set(f0 + 1); bpy.context.view_layer.update()
            p1 = px(o.matrix_world @ o.pose.bones[hb.name].head)
            sc.frame_set(f0); bpy.context.view_layer.update()
            mov = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * sc.render.motion_blur_shutter
            txt += " trail_px=%.1f" % mov
            if lead and mov > COC_MAX: reasons.append("face_moved(motion_blur)")
    elif lead:
        reasons.append("no_face_bone(--axis)")
    if xs:
        txt += " box=%dx%d+%d+%d" % (max(xs) - min(xs), max(ys) - min(ys), max(min(xs), 0), max(min(ys), 0))
    failures += bool(reasons)
    status = ("FAILS:" + ",".join(reasons)) if reasons else ("OK" if lead else "INFO")
    print("FRAMING %s %s %s" % (o.name, "LEAD" if lead else "background", txt + " " + status))

if CREATURE:
    o = bpy.data.objects[CREATURE]; ok = True
    def chain(side, rest):
        b1, b3 = o.pose.bones["limb_%s1" % side], o.pose.bones["limb_%s3" % side]
        if rest:
            return b3.bone.tail_local - b1.bone.head_local
        return b3.tail - b1.head
    try:
        # lateral axis of the rig: the one that separates the roots of limb_r1 and limb_l1 the most at rest
        def refl(v, i): w = v.copy(); w[i] = -w[i]; return w
        hr, hl = o.pose.bones["limb_r1"].bone.head_local, o.pose.bones["limb_l1"].bone.head_local
        axis = max(range(3), key=lambda i: abs(hr[i] - hl[i]))
        rr, rl = chain("r", True), chain("l", True)
        pr, pl = chain("r", False), chain("l", False)
        asym = math.degrees(pr.angle(refl(pl, axis)))
        ap_r = math.degrees(pr.angle(rr)); ap_l = math.degrees(pl.angle(rl))
        # angle of limb_l1 versus mirrored limb_r1 (root bone)
        v1r = o.pose.bones["limb_r1"].tail - o.pose.bones["limb_r1"].head
        v1l = o.pose.bones["limb_l1"].tail - o.pose.bones["limb_l1"].head
        a1 = math.degrees(v1r.angle(refl(v1l, axis)))
        asym_rep = math.degrees(rr.angle(refl(rl, axis)))   # >15 = the rig already ships different limbs at rest
        # on-screen area of each limb (convex hull of the vertices whose dominant group is limb_r* / limb_l*)
        def hull(pts):
            pts = sorted(set(pts))
            if len(pts) < 3: return 0.0
            def cr(o_, a_, b_): return (a_[0]-o_[0])*(b_[1]-o_[1]) - (a_[1]-o_[1])*(b_[0]-o_[0])
            lo, hi = [], []
            for p in pts:
                while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
                lo.append(p)
            for p in reversed(pts):
                while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
                hi.append(p)
            h = lo[:-1] + hi[:-1]
            return abs(sum(h[i][0]*h[(i+1)%len(h)][1] - h[(i+1)%len(h)][0]*h[i][1] for i in range(len(h)))) / 2
        sides = {"r": [], "l": []}
        for c in o.children_recursive:
            if c.type != "MESH" or not any(g.name.startswith("limb_") for g in c.vertex_groups): continue
            nom = {g.index: g.name for g in c.vertex_groups}
            e = c.evaluated_get(dg); me = e.to_mesh()
            for v, v0 in zip(me.vertices, c.data.vertices):
                if not v0.groups: continue
                g = nom.get(max(v0.groups, key=lambda x: x.weight).group, "")
                if g.startswith("limb_") and len(g) >= 6:
                    x, y, _ = px(e.matrix_world @ v.co); sides.get(g[5], []).append((round(x), round(y)))
            e.to_mesh_clear()
        area = {k: 100.0 * hull(v) / (W * H) for k, v in sides.items()}
        rel = min(area.values()) / max(max(area.values()), 1e-6)
        ok = rel >= LIMB_MIN
        print("LIMBS %s screen_r=%.2f%% screen_l=%.2f%% ratio=%.2f | asym_chain=%.1f asym_limb1=%.1f asym_pose=%.1f turn r=%.1f l=%.1f %s" % (
              o.name, area["r"], area["l"], rel, asym, a1, asym_rep, ap_r, ap_l,
              "OK(check the crop)" if ok else "FAILS:one_limb_barely_visible (check the crop)"))
    except KeyError as k:
        ok = False; print("LIMBS %s FAILS:no_bone %s" % (o.name, k))
    failures += not ok

print("FRAMING_END failures=%d res=%dx%d camera=%s" % (failures, W, H, cam.name))
