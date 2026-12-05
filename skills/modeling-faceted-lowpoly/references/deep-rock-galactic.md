# Deep Rock Galactic (Ghost Ship Games, 2020-05-13, Steam 548430) — the LIGHT model

Measured with `palette_from_captures.py` on the 3 official Steam screenshots (1920×1080 JPEG; they are not stored in any
repo). It is Unreal 4: rea does not read it and there is no Mac version; screenshots + measurement only.

## Numbers (3 screenshots together)

| Measure | Value | Reading |
|---|---|---|
| Mean luminance (p10 · p50 · p90) | 0.110 (0.002 · 0.029 · 0.300) | cave: half the image almost black, very strong point lights |
| Warm / cold / ratio | 71.8 % / 2.4 % / 29.9 | orange lava and lanterns; cold is an accent (crystals, beams) |
| Mean saturation | 0.831 | the HIGHEST: light is coloured, never white |
| Effective colours | 12 | |
| Flatness / texture | 36.3 % / 28.3 % | faceted rock + particles and grain; noisier than LM |
| Colour run (px at 1920) | 66 | smaller on-screen wall facets and lots of effects |

Per screenshot: 1 lava (lum 0.132 · warm 70 % · cold 0.6 % · sat 0.93) · 2 cave with crystal (0.104 · 73.5 % · 4.6 %) ·
3 combat with fire (0.092 · 71.5 % · 2.0 %).

## k=8 palette (sRGB)
warm black 0.09/0.04/0.02 (36 %) · ember brown 0.30/0.11/0.03 (23 %) · rust 0.60/0.20/0.03 (14 %) · lava orange
0.91/0.33/0.01 (10 %) · lit sand 0.80/0.48/0.30 (6 %) · cold rock 0.38/0.31/0.29 (5 %) · spotlight yellow 0.99/0.86/0.29
(4 %) · near white 0.82/0.80/0.81 (2 %).

## Seen (not measured)
- Cave walls = large triangles, each one a single tone: faceted like LM, but tinted by the light.
- Light: strong, close warm sources (lava, flares, lanterns) + deep black; cold (cyan/purple crystal, beam) shows up as
  point contrast. Strong glow on emissives.
- Fog/darkness hides what is far: distance reads by silhouette against a lit background.
- Characters more detailed than the cave: the cave is faceted set dressing, the actors carry the detail.

## What the Example Game takes / does not take
- Takes: coloured light (lantern amber, lava, rune cyan), warm dominant and cold as accent; black with some hue (never 0);
  emissives with glow; cold fog that eats the background.
- Does not take: the grain, particles everywhere and the 50 % dark camera (the example game needs the resource and the
  beacons to read from afar: luminance p50 ≥ 0.03 in the playable area, an example value: tune yours with the frame).
- Careful: the 29.9 ratio is in PIXELS; the example game's LIGHT rule is 3:1 in warm:cold energy
  (`lighting-in-godot-4.md`).
