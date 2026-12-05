# Designing low poly games: what makes LM, DRG, Hydroneer and Astroneer work

Sources: measurement of 12 official screenshots, what can be seen in them and general knowledge of the games (marked "I
think" where unverified). It helps decide WHAT to model and how it must read, not just how to facet it.

## 1. The style is a READABILITY decision, not a savings one
- Faceted low poly = few large shapes ⇒ the eye separates objects by silhouette and colour in < 1 s. Measured: LM has the
  highest flatness (58.6 %) and the lowest texture (17.9 %) of the four; its colour patches measure 150 px at 1920
  (DRG 66).
- Rule: what the player has to **find** (the resource, destinations, beacons, danger)
  stands out from the set dressing through THREE channels at once: saturated colour (set dressing at saturation ≤ 0.45),
  value (lighter than its background) and emission or a light of its own. Set dressing does not use the colours of
  interactive things (otherwise players mistake decoration for the
  resource).

## 2. Readability at distance (measurable)
- Visible edge ≥ 1.5 % of the typical viewing distance (vertical FOV 75 at 1080p: 1 m at 8 m takes ~88 px; a 12 cm edge
  ≈ 10-12 px). Detail below that is noise: it is not modelled.
- Silhouette recognisable at 128 px (`lowpoly_preview.py`, view 3): if you cannot tell what it is in black on white, it
  is wrong. It fills 35-70 % of its box (provisional): a stick (< 30 %) disappears; a box (> 85 %) says nothing.
- Family contrast: character against a complementary background (LM: blue cyclist on an orange canyon; Astroneer: white
  suit on magenta). Example: characters in cold-coloured clothes on warm rock.
- Distance is told by the fog: far things lose contrast and drift to the fog colour (DRG dark and cold, LM light).

## 3. Light as guidance (DRG, Hydroneer, Astroneer)
- In a dark interior, light IS the level design: the player goes towards what is lit. Measured DRG: 71.8 % warm pixels and
  luminance p50 0.029 (half of it almost black) ⇒ every light source marks a place.
- Warm = safe/value (lanterns, gold, shop); cold = accent, mystery or water (runes, crystals); intense red = danger
  (lava). Warm:cold energy ratio 3:1 per view.
- Coloured emissives as breadcrumbs (Astroneer's mushrooms and crystals; any cold emissive accent).

## 4. Loop and rhythm
- LM: a 2-4 min descent (I think), repeated to improve the time; the faceted scenery is learnt by heart because every rock
  is a unique, simple shape. ⇒ distinctive shapes, not repeats with textures.
- DRG: dig → collect → return/extract under pressure; the destructible cave is faceted because it regenerates. ⇒ in any
  collect-and-return loop, the destinations and the paths to them must be visible from anywhere (beacons, their own
  light).
- Hydroneer: dig → wash → sell → automate; the pleasure is watching the machine grow. ⇒ every upgrade bought changes the
  visible SHAPE of something in the world (not just a number).
- Astroneer: explore → gather → build; colour guides exploration.

## 5. Feedback (juice) that fits low poly
- Collecting: a burst of 6-12 faceted particles in the token colour (not photo sparks), with a scale pop 1.0→1.15→1.0 in
  120-180 ms (assumption to measure in the game; motion detail belongs to `first-person-3d-game-feel`).
- Delivering: what was delivered becomes visible in steps (detail in the project's bible).
- Danger: a change of light (lava red, flicker) before an icon.
- Tool hit: a faceted face that pops + dust in the rock colour.

## 6. What NOT to do (what gives away "cheap low poly")
- Mixing faceting with photo textures, baked PBR or smooth shading in the same view.
- High-frequency detail (screws, thin cracks) that turns into noise at a distance.
- White light and grey fog: they flatten the faceting (faces stop differing in tone).
- Everything at the same value: without value contrast the silhouette does not read even if the colours differ.
- Repeating the same prop 20 times: vary scale ±15 %, rotation and 1 of 2 variants.
