---
name: optimizing-godot-3d
description: >-
  Use when a Godot 4 3D game for PC/Steam/Steam Deck has low fps, occasional stutters, drops when modifying the world
  or using tools, spikes when opening a menu or when something new appears, a 2D UI that is slow to draw, p99 above
  the target, or when you need to set performance budgets, a quality preset, measure before/after a change,
  attribute ms to systems, or prepare the game for Steam Deck. For mobile, use a mobile-specific skill (not included
  in this kit).
---

# Performance in Godot 4 3D (PC and Steam Deck)

Stutters live in the **tail** of the distribution (p99, frames > 33 ms), not in the mean. Fixed order: a probe that can
fail → a reproducible baseline → a discriminator that splits the cost → one hypothesis per change → A/B on the same
binary → close with the table. Tools, switches, targets and paid-for traps live in your game's own sheet (create it with
your project's measurements and paths): read it before the first run.

## 1. Question → tool (before measuring anything)
Write in one line which question you are answering and pick the tool that measures it **in the player's situation**:

| Question | What you need |
|---|---|
| "It drops when using X on Y" | sustained use of X in a real save, camera moving, HUD and creatures alive |
| "Stutter the first time that…" | two runs with the same home (the 2nd with a warm shader cache) |
| "Slow with N creatures / objects" | scenarios 0 / N/2 / N from the same save, player standing still |
| "Is it the GPU?" | lower the 3D resolution to 50 % of the pixels: if p99 does not move, it is not fill rate |
| "Which system eats it?" | split by system and by frame phase (§4) |
| "Does it hold for an hour?" | soak with counters (nodes, objects, memory, voices, tweens) every 30 s |

Read the **header of the tool in your base** (`git show <base>:tools/x.sh | sed -n '1,25p'`) before the first run: which
flags it accepts, which line decides, which target its verdict uses. A flag the tool does not pass to the game, or that
the game reads in a different way, is silently ignored (see the `fps_game.sh` trap in the reference).

## 2. Measure properly
- **Wall time, not delta.** The frame the player feels is the wall-clock time between frames. If physics runs several
  steps per frame, the simulation dilates: `pace = sum_delta / sum_wall`; with pace < 0.99 the "delta" fps lies. Also
  note how many frames had 0, 1, 2… physics steps. Check which line the tool takes its verdict from: if it reads the
  delta, its "OK" does not prove a wall-clock target, and before/after are read from the wall line.
- **Per frame**: p50/p95/p99/p99.9/max, count of frames > 20 / > 33 / > 50 ms and the 5 worst with what ran in each one.
- **3 passes, median, cold.** Noise between passes on a laptop is ±3 ms of p99; right after a long gate the machine
  comes out ~3 ms worse. A 2-3 ms "regression" does not exist until an interleaved A/B.
- **Interleaved A/B on the same binary**: BEFORE = the switch that turns your change off (`--without=<key>`), AFTER = without
  it, alternated A/B/A/B/A/B in the same batch. If there is no switch, use a worktree of the base SHA and alternate builds.
- **Exclusive**: no other Godot, no player app, no agents running, with the 1- and 5-min load below ONE single threshold
  (the queue's, cores − 2, until calibrated: 3 runs at low load against 3 at medium load; if the p99 noise does not
  change, the measured ceiling is valid; it is recorded in a D- record) and with minutes since the last slot released
  (cooldown). With foreign load there is no number (`INVALID-MEASURE`), even if the queue says it is free.
- **Refresh cap**: with the screen on at 60 Hz the window can stay quantized to 60 fps even if vsync is removed;
  a p99 of 25 ms under a cap is not comparable with one without a cap. Control: a known old SHA that used to give
  > 100 fps; if today it gives 60, it is the environment, not the code.
- **The diagnostic costs CPU**: the run with the per-system split does not give the wall number; the number comes from
  another run without diagnostics.
- **GPU**: `RenderingServer.viewport_set_measure_render_time(vp_rid, true)` before reading
  `viewport_get_measured_render_time_cpu/gpu` (otherwise 0). On Metal the GPU may come out 0: one pass with
  `--rendering-driver vulkan` (MoltenVK) only for the probe, and say so.
- **2D UI**: `Time.get_ticks_usec()` around `_draw()` / around the work, not the frame time (on macOS an off-screen
  window has a floor of 8-17 ms that falsifies the measurement).
- **Irregular pace**: 8, 25, 8 ms is felt as a stutter even if the mean is good: look at the deviation as well as the p99.
  An A/B only WINS if in addition the frames > 33 ms do not rise, the pace stays ≥ 0.99 and the wall deviation does not
  get worse (a missing field does not count as 0). If measured without vsync, the target is confirmed with a vsync ON
  pass (what the player sees).
- **Animation**: lowering the cadence (Hz, LOD, `advance` every N) wins ms and may look jumpy; a still capture does not see it.
  Require a strip of consecutive frames at 60 fps (2-3 s) near and far, looked at, and the creative director's decision.
- **Heat**: once per milestone, 10 minutes in a row; a fanless Mac and the Deck at 15 W lower their frequency.
- **Pending environment discriminator ⇒ do not optimize.** While it is unknown whether the tail is the game's own work
  or waiting on the engine/OS (Metal without vsync on macOS: godot issues #114258 and #110600, open), resolve that first
  (control with an old SHA, vsync ON against OFF, `--rendering-driver vulkan`); no view or core row before that. It is
  "cycle 0": `fps_budget.py cycle0` says which measurement is missing and `measure --driver=vulkan` seals it.

## 3. The probe must be able to fail
Before believing an "OK", seed an artificial spike (sleep 40-60 ms every 2 s in `_process`) and require the probe to see
it (FAIL for > 50 ms). If it does not see it, the probe is worthless and nothing is measured with it. A measurement with
"0 objects moved", "0 valid cases" or with the wrong fixture is not a measurement: abort the sweep and fix the instrument.

## 4. Attribute: the discriminator before the fix
1. **Split by system**: `Time.get_ticks_usec()` marks around every system of the loop (simulation, creature view, HUD,
   collisions, instantiated resources…) and a "rest" = wall − sum of marks.
2. **Split by phase** of the frame with the engine signals (`physics_frame`, `process_frame`, `frame_pre_draw`,
   `frame_post_draw`): wait (vsync / cap), physics, process, draw. The four cover the wall.
3. **Reconcile before deciding**: sum of marks + rest = wall of the same frame, in the same units. Never add ms from
   different scenarios, flags or instruments. If a number comes from another run (slow-CPU proxy, another scenario,
   another tool), note its provenance and re-measure it in your scenario.
4. **Per step ≠ per frame**: a system called on every physics step costs `cost × steps`; if the frame runs slow there are
   more steps and the cost grows (spiral). Compare physics steps per frame between scenarios before comparing ms.
5. **`--without=<system>` switches one by one**, with a budget: table
   `system → ms won in wall p99 → % of the frame → file owner`. A `--without` turns a system off to measure its
   ceiling; it is not the fix.
   - Cost: `runs = keys × 2 (A and B) × n`; minutes ≈ runs × (sec + startup) / 60. Startup is derived (load it with
     `date` on the 1st run and recalculate). Write it in the plan before launching.
   - Order: first ONE run with the split (step 1); keys are screened in the order of their weight in the worst frames,
     at short `sec` and n = 1. A key that does not win the step-6 threshold is cut; only the winner goes to long `sec` × 3
     alternations. Example: 6 keys × 2 × 3 at 60 s ≈ 40-55 min of exclusive time; screening 3 keys at 20 s and n = 1 and
     then 1 key at 60 s × 3 ≈ 10-15 min.
6. **Decide by the table**: attack what wins the most p99 per unit of risk. Set a threshold beforehand ("< 15 % of the
   frame ⇒ this route is not enough") and stop if it is not reached. A calculated "ceiling" (how much it would win at
   most) is *derived*: say so with its assumption; if the change moves the assumption, it is not a bound.
7. **Periodic or constant spike**: look at the instant of the worst frames. Spikes at a fixed interval = timers that
   coincide; constant = per-frame cost.

## 5. Causes and fixes
Symptom → cause → fix table in `references/causes.md` (shaders, per-physics-step work, 2D UI, rebuilding when modifying
the world, live collision, creature spawns, GPU fill rate, timers, leaks). Open it after the discriminator.
Verified sources (techniques, Mac instruments and what is NOT proposed again, each with its label):
`references/sources.md`. A technique from there only enters with a file:line of your project and its A/B.
If the fix falls in a file owned by someone else, the discriminator and the measurement are yours; the change goes as a
REQUEST to its owner.

## 6. Starting budgets (the project may set others; theirs rule)
- Reference PC: stable 60 fps, p99 ≤ 16.7 ms wall, 0 frames > 33 ms after warm-up, pace ≥ 0.99.
- Main thread: no loose event > 3 ms; 2D UI ≤ 3 ms per redraw; chunked work ≤ 1.5 ms per frame.
- Steam Deck (1280×800): 60 fps on its preset or a stable 40 (p99 ≤ 28 ms); preset chosen only when the Deck is detected
  (Linux + 1280×800, or the `SteamDeck` variable that Steam sets: check it on the Deck). Forward+ goes with native
  Vulkan; the Mobile renderer is plan B only if the GPU does not make it, measured. The Deck is not promised without
  measuring it on the Deck (or Proton with the Windows build); a Mac with a low preset and 1280 width is only an
  approximation, and you say so.
- What is never touched to meet a target: physics step cap, quality presets, measurement fixtures and probe thresholds.
  If the target is only reached that way, the target is discussed with the project owner, not disguised.

## 7. Close
Same command and scenarios as the base, on the **final code** (no experimental variants inside), interleaved A/B and
median of 3. If the change did not move the tail, it is reverted even if it "should" help. Deliver this table in the report:

```
scenario | exact command | BEFORE p50/p99/>33 | AFTER p50/p99/>33 | pace | Δp99 | valid (objects/cases) | log
```
Plus: a capture that shows it looks the same, the project's gate green, every figure labelled measured / derived /
assumed, and what was not measured in a separate list (other platforms, other scenarios).
