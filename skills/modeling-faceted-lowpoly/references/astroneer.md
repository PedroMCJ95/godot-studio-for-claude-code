# Astroneer (System Era Softworks, 2019-02-05, Steam 361420) — smooth low poly with saturated colour

Measured with `palette_from_captures.py` on the 3 official Steam screenshots (JPEG; they go into no repo).

## Numbers (3 screenshots together)

| Measure | Value | Reading |
|---|---|---|
| Mean luminance (p10 · p50 · p90) | 0.127 (0.008 · 0.063 · 0.372) | |
| Warm / cold / ratio | 16.9 % / 43.6 % / 0.39 | magentas and blues (cold) dominate |
| Mean saturation | 0.701 | |
| Effective colours | 16 | |
| Flatness / texture | 48.4 % / 21.2 % | smooth surfaces with gradients (smooth shading) |
| Colour run (px at 1920) | 182 | huge patches: sky and terrain in one colour |

Per screenshot: 1 magenta meadow (lum 0.151 · cold 35 %) · 2 blue forest (0.181 · cold 89 %) · 3 cave with mushroom
(0.050 · warm 34.5 %).

## k=8 palette (sRGB)
aubergine 0.18/0.07/0.14 (30 %) · magenta 0.57/0.10/0.41 (17 %) · violet 0.46/0.34/0.78 (11 %) · blue 0.06/0.23/0.65
(10 %) · light lilac 0.76/0.66/0.83 (8 %) · cyan 0.07/0.68/0.87 (8 %) · navy 0.02/0.14/0.41 (8 %) · ochre 0.49/0.42/0.29 (7 %).

## Seen (not measured)
- Deformable terrain with SMOOTH shading and gradients: it is low poly in shape, not in facets.
- White astronaut with a round silhouette, readable against any background by value (light on mid).
- Caves with coloured emissive mushrooms and crystals as guidance.

## What the Example Game takes / does not take
- Takes: coloured emissives as guidance in the dark (mushrooms, crystals ⇒ a cold emissive accent); a character
  that contrasts in value with the background.
- Does not take: smooth shading or gradients (the Example Game is faceted, one colour per face); the magenta palette.
