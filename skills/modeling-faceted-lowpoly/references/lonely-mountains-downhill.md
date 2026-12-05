# Lonely Mountains: Downhill (Megagon Industries, 2019-10-23, Steam 711540) — the FORM model

Measured with `palette_from_captures.py` on the 3 official screenshots of the Steam page (1920×1080 JPEG; they are not
stored in any repo). Anything that is not a number is marked "seen" (looked at on the contact sheet).

## Numbers (3 screenshots together)

| Measure | Value | Reading |
|---|---|---|
| Mean luminance (p10 · p50 · p90) | 0.286 (0.062 · 0.292 · 0.493) | bright daytime scene; 2.6× DRG |
| Warm / cold / ratio | 36.8 % / 10.9 % / 3.38 | warm dominates 3:1 (the split the example game's light token inherits) |
| Mean saturation | 0.369 | the LOWEST of the 4: greys and earth tones, vivid colour is an accent |
| Effective colours (k=16, ≥ 2 %) | 16 | many shades, but from few families (rock grey, earth, green) |
| Flatness / texture | 58.6 % / 17.9 % | the smoothest and least grainy: facets without texture |
| Colour run (px at 1920) | 150 | large flat patches (DRG 66) |

Per screenshot: 1 canyon (lum 0.29 · warm 99 % · flatness 69 % · run 145) · 2 grey rock with grass (0.355 · 5.7 % ·
62 % · 88) · 3 waterfall and green (0.213 · cold 25 % · 45 % · 84).

## k=8 palette (sRGB)
rock grey 0.62/0.63/0.63 (19 %) · warm earth 0.86/0.54/0.27 (18 %) · greenish grey 0.48/0.51/0.47 (14 %) · light grey
0.74/0.74/0.73 (14 %) · shadow green 0.14/0.23/0.18 (11 %) · green 0.31/0.42/0.27 (10 %) · rust 0.54/0.28/0.16 (9 %) ·
sand 0.88/0.71/0.56 (5 %). No token below 0.07 or above 0.92 in all of its channels.

## Seen (not measured)
- Rocks = polyhedra with 8-20 large faces; a face takes 40-150 px at mid distance; no bevel or rounding.
- Every face one flat colour; the "shading" comes from the light (sun + sky), not from texture. Small tone change between
  neighbouring faces (same token, different orientation).
- Rider and bike: few saturated colours (blue, yellow) against the earth background: complementary to read at 30+ m.
- Distance haze that lightens and desaturates (atmospheric perspective); red flowers as a point accent.
- Silhouette before detail: trunks, rocks and ledges read by their outline.

## What the Example Game takes / does not take
- Takes: large facets with one colour per face; ≤ 6 tokens per asset; low saturation on large things and a saturated
  accent on what matters (the resource, the runes, the danger); medium silhouette fill (neither stick nor box).
- Does not take: daylight and the light haze (if your game is set indoors, take the light from DRG);
  the tiny scale of the character.
