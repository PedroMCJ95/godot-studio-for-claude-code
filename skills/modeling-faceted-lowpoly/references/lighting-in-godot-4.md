# Deep Rock style light in Godot 4 (Forward+) — tokens and an example ambience

This page lists the keys an ambience script usually exposes (read with an `_a()`-style helper = `amb.get(k, default)`,
with an `AMBIENCES` dictionary holding one entry per zone and a default zone that uses the defaults). Choose every value
for your own game. Colours in sRGB as Godot `Color()`; Godot converts them to linear when drawing (a reasonable
assumption, not verified here).
DRG screenshots: 71.8 % warm pixels and 2.4 % cold (`deep-rock-galactic.md`).

## Ambience keys (one value per zone, default when the zone does not set it)

| `_a()` key | What it controls |
|---|---|
| `fog` | `fog_light_color` |
| `fog_max` / `fog_start` / `fog_end` / `fog_curve` | depth fog (m) |
| `fog_vol_density` / `fog_vol` / `fog_vol_length` | volumetric fog |
| `torch` / `torch_e` | warm Omni lights near the player's path (range and attenuation per quality preset) |
| `lantern` / `lantern_e` | warm Omni beacons, no shadow |
| `fill` / `fill_e` | cold Directional fill without shadow |
| `beam_color` / `beam_energy` / `beam_fog` | an optional light shaft with shadow |
| `grazing` / `grazing_e` | a narrow Spot that grazes walls, no shadow |
| `ambient_e` / `exposure` | sky ambient, AgX |
| `sky_top` / `sky_horizon` / `sky_energy` | reflections and ambient only |
| `torch_shadows` | torch shadows only if the zone asks for them |

Usually fixed in the ambience script: AgX tonemap and its white point, glow and bloom, SSAO and SSIL. Light reach per
quality preset lives in one quality module (number of shadowed lights, a range multiplier per light family).

## Checking values against the rule
- A `fill` with saturation < 0.25 reads almost white: raise its saturation until it reads as a cold accent.
- Measure 3 PNG captures with the palette tool: if cold pixels are close to 0 %, the view lacks the accent cold that DRG
  (2.4 %) and LM (10.9 %) have; a cyan backlight is what changes the reading the most.
- New warm lights take the `lantern` token of the palette (more saturated = more DRG); the cold comes from `cold_fill`.

## Cost (what is known)
- Shadowless Omni lights are cheap in Forward+ up to dozens; an Omni shadow is expensive (6 faces): ≤ 2 per view.
- A quality module per preset shrinks light reach and restores brightness at mid range (a pattern with `range()` and
  `energy()`).
- Low poly material: `StandardMaterial3D` with `vertex_color_use_as_albedo = true`, white albedo, roughness 0.9, metal 0:
  a single material for all the set dressing = fewer state changes (derived; measure fps with the project's per-zone fps
  probe, e.g. `fps_zones`).
