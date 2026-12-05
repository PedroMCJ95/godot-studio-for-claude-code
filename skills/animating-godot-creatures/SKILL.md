---
name: animating-godot-creatures
description: >-
  Use when NPCs or creatures in a Godot 4 3D game (helpers, enemies, elites, pets) look rigid or fake - zigzag, abrupt
  stops, foot sliding, feet sinking or floating, sharp turns, everyone moving at once, pops or freezes of the drawing,
  "make them look alive" - or when a creature must react to a game event with a gesture, when a rigged creature model is
  swapped or resized in the view, or when setting up AnimationTree, BlendSpace, foot IK, animation LOD, crowds or Blender
  actions for creatures.
---

# Living creatures in Godot 4

A creature looks alive when **body, feet, heading and gesture tell the same truth as the game**, each one is told apart
from the others and the player sees it from where they are. Almost every "it doesn't look alive" is a measurable
failure: you measure which one before touching anything, and the same measurement closes the work.

Tools with their final line, current thresholds and traps already paid for: your game's card (create it with the measurements and paths of your project).

## Recipe for any assignment
1. **Premise**: where what has to change lives (`git grep` on the base branch), its owner, whether the asset exists.
2. **Clash**: if the assignment contradicts a standing decision, it is escalated to its owner and both goals are measured.
3. **Discriminator**: two or three hypotheses (one in another layer: logic, view, LOD, fixture, the measurement itself), the
   run that separates them and the numeric threshold of each. It is launched first.
4. **Baseline** with the same command that will close, to a file; fps included.
5. **One change per hypothesis**, measured after each with its probe and the project's gate.
6. **Evidence looked at**: strip or movie from the player's point of view, opened.
7. **Cost**: ms per frame (see "Measuring without fooling yourself"); if it cannot be isolated from noise, "not measured".

## Walking creatures: six failures and the pops
| Failure | Measurement (per creature, on what is DRAWN) | Ideal goal |
|---|---|---|
| Foot sliding | drawn speed ÷ speed of the support foot | 0.8-1.2 |
| Abrupt stop / start | p99 acceleration and dry stops (> 3 m/s to < 0.3 m/s) | <= 15-20 m/s², 0 |
| Zigzag | sign changes of angular velocity every 3 m | <= 1 |
| Feet inside / floating | per foot **bone**, distance to the drawn surface | \|d\| <= 3 cm |
| Sharp turn | maximum angular velocity while walking | <= 360-540 °/s |
| Military march | cycle phase between neighbors (< 3 m) | spread-out phases |
| Pops (jump or freeze of the drawing) | drawn distance per frame vs logic; still time with the logic running | 0 |

The probe separates "logic" from "view" (it says whose fix it is) and classifies the stops: climbing, falling or
jumping, brief (< 0.15 s) and **real**. The ideal goal orients; the project's gate decides. A probe's threshold is
not changed to make it pass.

## Movement rules
- **Speed the body can sell**: clip scaled ×0.7-1.4; above that, another clip (walk → trot → run).
  If the logical speed is not believable, propose to the owner of the economy a speed per load with the same
  throughput (resource/s), with the arithmetic written down.
- **Acceleration in the logic**: start ramp and braking by distance (`v <= sqrt(2·a·d)`). Smoothing only the
  view desynchronizes deliveries and events.
- **Smooth path in the logic**: next visible point or curve; smoothed separation, never a per-frame shove.
- **The view converges, it does not jump**: bring the drawn position closer with a per-frame cap (`max(STEP_MAX, VMAX·delta)`),
  never `view_pos = target`. The drawing's descent uses what the drawing really moves (`min(sp, sp_drawn)`).
- **Heading**: while walking, along the drawn displacement (filtered, with a turn cap); standing, toward its target.
- **Foot IK also while walking**, against the drawn surface, with the planted foot locked.
- **Each one different**: initial phase and ±5-10 % of animation speed with its own seeded `RandomNumberGenerator`
  (global randomness makes probes non-repeatable and shuffles the fixtures).
- **Animation LOD**: far away, manual `AnimationTree` every N frames and no IK. On a level change, 0 pops; fades
  end at exactly 0/1 (`is_equal_approx` leaves 1e-8 and the hidden one keeps being drawn).
- **Ownership**: paths, speed and separation belong to whoever runs the simulation; a change there is also measured with
  the balance bot and the curve.

## Gestures and reactions to events (elites, big creatures, pets)
- **Visibility before animation**: % of screen and head in frame from each place where the player is
  when the event happens. If it is not seen, support is requested (3D sound, light, vignette) with a signal (`signal gesture(phase)`),
  stated on line 1 of the report.
- **Shape**: anticipation 0.3-0.6 s → sustained action → recovery; 2-4 s in total. Event and gesture start in
  the same frame (measured, ±6 frames).
- **No pop**: each gesture is a 0-1 weight with a ramp (`move_toward`); weight jump per frame <= ~0.056 at 60 fps
  (0.3 s blend); head on a spring. It is measured, not assumed.
- **Priorities**: the bigger event skips or postpones the smaller one (counters `gestures`, `gestures_skipped`); what was
  running does not start abruptly when the other ends. Trigger on the rising edge; an event already open when the
  view is built does not fire.
- **Accessibility**: with "Reduce motion", body in a fixed pose (head travel ≈ breathing); eye, ember,
  light and sound go on. If the gesture raises emission or light: <= 3 flashes/s over > 25 % of the screen, no saturated red
  (WCAG 2.3.1), measured with the flash probe on the gesture's movie.
- **Life at rest**: silhouette XOR over 1 s windows on a geometry-only mask; few still windows.
- **Variants per state** (age, level): scale of the body node, not of the constant that scenery and
  effects read; shifted pivot so the support does not move; tint through a duplicated material (the glb's is shared);
  level 0 = old code ×1 with the same random sequence.

## Changing or resizing a rigged model the view already moves
1. **Contract before integrating**: bones the view moves (`grep -o '_h\["[a-z_0-9]*"\]' <view> | sort -u`)
   against the contract test and the `CONTRACT_END failures=0` line of the modeler's report. Materials of the glb
   (`strings <glb> | grep -o '"name":"lp_[A-Za-z0-9_]*"' | sort -u`) against the prefixes the view filters. A bone or
   material that does not match goes back to the modeler; it is not patched in the view. Unlooked-at, it is "[assumed]".
2. **Consumers**: `git grep -l <glb>` across the whole repo (view, tests, scenery, key art).
3. **Scale and placement** live where the scenery reads them; if they are not yours, they are swept with test flags and the
   measured value is requested. If the request clashes with a size or framing goal already decided, it is escalated (recipe, step 2).
4. **Discriminator for "it reads well"** with the threshold of the project's standing decision and the
   capture opened; never "it looks better".
5. **One change at a time**: glb path → offsets and scales that depend on the model → size (owner) → gestures
   (re-measure each one). No logic touched. If the placement changes where other creatures walk: their probes and the feet.
6. **Before | after** with the same commands: box and visible per pose, life, each gesture, fps A/B with and without the
   creature, and a sheet of three key scenes (before on the left):
   `magick \( a_1.png d_1.png +append \) \( a_2.png d_2.png +append \) \( a_3.png d_3.png +append \) -append -resize 1600x -quality 80 sheet.jpg`
   (with 1920×1080 PNGs it comes out 1600×1350, ~270 KB).

## Blender actions for creatures
- Script as the source (no .blend by hand), export with vertex color as `modeling-faceted-lowpoly` asks.
- Stable action names; the game event on the impact frame.
- If the view moves the bones by code, the contract is names, hierarchy and rest pose, not clips.

## Starting values (creature of ~1 m; adjust with the probe)
- Acceleration 10-15 m/s²; braking `v <= sqrt(2·12·d)`; look ahead 1-2 bodies.
- Heading filter 8-10 /s, cap 540 °/s. Foot IK: blend 20-25 /s, max correction ~15 cm.
- Clip scale ×0.7-1.4. If a decision fixed another (e.g. march ×1.75), the decision rules; it is noted as an
  exception and the clip that removes it is proposed.

## Measuring without fooling yourself
- **Repeatable**: same fixture, seed and poses; real render for the visual; `--fixed-fps 60` in headless (without it,
  `move_and_slide` from `_process` gives false tunneling).
- **Control in red**: every new probe carries a self-test and a case that must fail; a global "OK" with OUT lines
  inside is not valid.
- **Changing fixture or draw uncovers latent issues**: measure the base with the new fixture before taking blame for a red.
- **fps**: machine free, alternating A/B, median of >= 3; a difference smaller than that of two identical passes is
  noise. After a long gate the hot machine gives p99 ~3 ms worse.
- **Images**: open every PNG or JPG before citing it; a measurement mask is not a capture; a black or
  flat capture is a tool failure, not the model's.
- **Reference numbers**: only with a source (decision or report) and from the same tree; otherwise the base is re-measured.
