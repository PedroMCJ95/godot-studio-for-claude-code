# Hydroneer (Foulball Hangover, 2020-05-08, Steam 1106840) — mining, a valuable resource and machine building

Measured with `palette_from_captures.py` on the 3 official Steam screenshots (JPEG; they go into no repo).

## Numbers (3 screenshots together)

| Measure | Value | Reading |
|---|---|---|
| Mean luminance (p10 · p50 · p90) | 0.047 (0.003 · 0.013 · 0.132) | the DARKEST: interiors and night |
| Warm / cold / ratio | 49.7 % / 21.2 % / 2.34 | warm lanterns against a blue night |
| Mean saturation | 0.694 | |
| Effective colours | 12 | |
| Flatness / texture | 40.6 % / 21.9 % | painted textures over low poly (not pure faceted) |
| Colour run (px at 1920) | 99 | |

Per screenshot: 1 hall with lava (lum 0.078 · warm 71.5 % · cold 10 %) · 2 night base (0.036 · 5.7 % · cold 50 %) ·
3 red cave (0.028 · 72 % · 2.8 %).

## k=8 palette (sRGB)
bluish black 0.04/0.05/0.07 (27 %) · dark maroon 0.19/0.03/0.04 (25 %) · maroon 0.36/0.12/0.13 (16 %) · night blue
0.12/0.15/0.22 (13 %) · brick 0.66/0.28/0.23 (7 %) · slate 0.25/0.28/0.39 (6 %) · lantern amber 0.93/0.60/0.27 (3 %) ·
sky blue 0.39/0.53/0.70 (3 %).

## Seen (not measured)
- Machines and pipes from large pieces (boxes, 8-12 sided cylinders); lanterns with emissive amber glass.
- The resource and the gems stand out by saturation and emission against dark rock: value reads through colour, not
  shape.
- Characters with exaggerated proportions (big head and hands), low mesh resolution.

## What the Example Game takes / does not take
- Takes: lantern amber 0.93/0.60/0.27 as the heat source; machinery from chunky pieces; the resource as the most
  saturated colour on screen.
- Does not take: painted textures (the example game has no images) or the extreme darkness (p50 0.013).
