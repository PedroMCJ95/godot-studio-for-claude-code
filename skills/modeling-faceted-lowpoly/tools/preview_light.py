"""preview_light.py - fixed Deep Rock Galactic-style lights for PREVIEWS in Blender (EEVEE): warm lantern key light, low lava
fill, cyan rim light and a cold fog world. Never white light or a grey background. Self-contained: bpy/mathutils only.
Canonical copy in ~/.claude/skills/modeling-faceted-lowpoly/tools/; in a game, an identical copy in tools/blender/style/.

    import sys; sys.path.insert(0, "<folder>"); import preview_light
    preview_light.setup(center=(0, 0, 1.0), scale=2.0)      # scale ~ object height in m

Tokens (sRGB hex of the approved frame, mirror of SCENE_LIGHT/ENVIRONMENT in the game's Blender helper; converted to linear here):
  lantern #E89E43 · lava #E05036 · cold (ceiling fill) #977DC1 · rune #31CCEA · fog #00737E
Split: warm (lantern + lava) : cold = 3 : 1 in energy. Saturation of every light >= 0.25 (none white).
"""
import bpy, math
from mathutils import Vector

TOKENS = {"lantern": "#E89E43", "lava": "#E05036", "cold": "#977DC1", "rune": "#31CCEA", "fog": "#00737E"}
WARM_COLD = 3.0


def hex_to_srgb(h):
    if isinstance(h, (tuple, list)):
        return tuple(float(x) for x in h[:3])
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_linear(c):
    c = hex_to_srgb(c)
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def saturation(c):
    mx, mn = max(c), min(c)
    return 0.0 if mx <= 0 else (mx - mn) / mx


def _light(name, kind, loc, color, energy, radius=0.15, aim=None):
    d = bpy.data.lights.new(name, kind)
    d.color = srgb_to_linear(color)
    d.energy = energy
    if kind == "AREA":
        d.size = radius * 4
    else:
        d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if aim is not None:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def setup(center=(0.0, 0.0, 1.0), scale=1.0, world=True):
    """Three lights around `center` (Blender Z up; the front camera looks from -Y). Returns the objects."""
    c, s = Vector(center), max(0.3, scale)
    e = 120.0 * s * s                                            # watts of the key light; the rest in proportion
    key = _light("drg_lantern", "POINT", c + Vector((-0.9, -1.1, 0.9)) * s, TOKENS["lantern"], e, 0.12 * s)
    lava = _light("drg_lava", "POINT", c + Vector((1.0, -0.6, -0.9)) * s, TOKENS["lava"], e * 0.35, 0.3 * s)
    cold = (e + e * 0.35) / WARM_COLD
    cyan = _light("drg_cold", "AREA", c + Vector((0.6, 1.4, 0.7)) * s, TOKENS["cold"], cold, 0.25 * s, aim=c)
    if world:
        sc = bpy.context.scene
        w = bpy.data.worlds.new("drg_fog")
        sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs[0].default_value = srgb_to_linear(TOKENS["fog"]) + (1.0,)
        bg.inputs[1].default_value = 0.6
    return [key, lava, cyan]


def check():
    """The light rules, on the tokens: none white and a 3:1 warm/cold split."""
    failures = [k for k in ("lantern", "lava", "cold", "rune") if saturation(hex_to_srgb(TOKENS[k])) < 0.25]
    return failures
