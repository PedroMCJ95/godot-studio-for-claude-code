---
name: first-person-3d-game-feel
description: >-
  Use when a first-person 3D game (Godot 4, PC/Steam, keyboard or gamepad) "doesn't feel right", "lacks juice", a hit,
  tool or pickup has no weight, feels "sticky", abrupt or nauseating, has "too many effects", flashes or flicker that can
  trigger photosensitive epilepsy, or when you must touch camera, hands/viewmodel, hit-stop, shake, FOV, braking, flying
  objects, impact particles, vibration or the sound of an action. For 2D or mobile games, polishing-mobile-game-look
  (not included in this kit).
---

# Giving feel to a first-person 3D game

## 1. Principle
Feel is five measurable things: **latency** (press → impact), **magnitude** (how much it moves, sounds or jumps), **sync** (everything on the same frame), **hierarchy** (the repeated small, the rare big) and **safety** (no dangerous flash, §6).

It is measured before and after on real frames. Taste is decided by whoever plays. Feel is presentation: it does not change cadence, economy, hit windows, collision or the order of the simulation.

**Project tools:** your game's card (create it with the measurements and paths of your project) says which probe is for what, whether it enters the queue by itself and which final line decides. **Godot traps already paid for:** `references/known-pitfalls.md`: the table of the area you are about to touch, or whenever a symptom sounds familiar.

## 2. Before touching anything
1. **Prior work.** `git log --all --oneline -i --grep=<topic>` (row, "flash", the tool's name, the action) and `git branch -a --contains <sha>`. An unmerged branch on the same topic ⇒ start from its report (measured, pending, cheapest experiment). What is done is not redone.
2. **The instrument exists on your base.** `git cat-file -e <integration>:<path>` for each probe you will use. Missing in your worktree and present on integration ⇒ stale base: update it, do not reimplement it.
3. **Action test.** Before reading any number, the log proves the action happened with what you think: tool equipped, hit that lands (impacts > 0), objects in flight. A probe that "did nothing" gives perfect numbers.
4. **Baseline and number of runs.** With the code untouched; compare the continuous number, not the verdict.
   - **Flashes** (rate, area): ×3 per condition, always. The same code has given 0 %, 0 % and 24 %: two zeros in a row prove nothing.
   - **Frames or cm** (latency, hand and camera peaks, hit-stop): two runs. Identical ⇒ ×1 per intermediate lever and ×2 at the close; different ⇒ ×3.
   - All values go into the report. If they vary a lot, fix the measurement before the game.
5. **Reference, not invented.** Video of the reference game at 60 fps, `ffmpeg` to PNG and count frames: gesture start → impact, impact → first response, shake duration. The keypress is not visible on video: input latency is estimated as gesture start → impact. Without a reference, the table in §3, and it is said so.
6. **Frequency.** Per action: how many times per minute does it happen over hours? It decides the column of §3.
7. **Run plan.** Conditions × repetitions × minutes per run, before launching the first one, within the card's budget. Runs chopped into <= 8-10 min.

## 3. Starting ranges (indicative; adjust with the reference)
| What | Repeated (>= 1 per s) | Rare (skill, full inventory, milestone) |
|---|---|---|
| Press → impact | <= 120 ms | <= 200 ms with visible anticipation |
| Hit-stop | 30-60 ms | 80-150 ms |
| Camera (rotation only) | <= 0.5° | 1-2° |
| Hands / tool (push at the impact) | 2-4 cm, 1-3° | 5-8 cm |
| FOV pulse | none | +1.5-3°, back in <= 200 ms |
| First visible response (from the impact) | <= 50 ms (<= 3 frames) | same |
| Audio | 2-3 layers, pitch ±5-8 %, do not repeat the sample | extra low layer + tail |
| Gamepad vibration | 0.2-0.3 strength, 60-80 ms | 0.6-0.8, 150-250 ms |
| Light, emission, glow, pulsing rings | none | only if it passes §6, never full-screen |

"Repeated" = any gesture the player chains (2-3 hits per second counts as repeated).

Shake by trauma squared with decay (the GDC 2016 talk "Juicing your cameras with math"). The idea of exaggerating and then taking away: the talk "The art of screenshake".

## 4. First-person rules
- **Comfort.** What shakes first are the hands and the tool. The camera only rotates, little, and never translates or rolls on repeated actions. Two settings: "shake intensity" 0-100 % and "reduce motion", which sets camera, hands and FOV to 0.
- **Fatigue.** An action repeated for 2 hours does not carry the shake of a rare event. If everything is big, nothing is.
- **Trauma only for the rare.** With trauma² a low value (0.12 ⇒ 0.014) is not seen. For the repeated, the push goes as a direct impulse to the hand and camera springs.
- **Latency with the impact baked into the animation.** From rest, start the first gesture already advanced: `seek(t_impact − target_latency × anim_speed)`, not past the end of the anticipation. Or speed up only the stretch before the impact and compensate it afterwards. The sustained chain does not change. Then recalibrate what depends on the impact instant: hit windows, object tipping.
- **Local hit-stop.** Freeze together the animation, the particles and the objects of the hit. Never a global `Engine.time_scale`: it breaks physics, audio and UI.
- **Cadence intact.** If a change touches the impact instant, prove average cadence ±2 % (interval between impacts with and without the change).
- **Collision and movement are not presentation.** A change in the controller (collision margin, friction, braking, snap) changes all of the player's movement. It requires the project's braking, feet and routes green, and collision belongs to its owner. If the response to a parameter is not monotonic (it sticks at 0.005, comes out at 0.01, sticks at 0.0075), the cause is elsewhere: values are not tried at random.
- **One lever at a time.** Each change with its before/after (the probe with the runs of §2.4, and the strip). After the first two big levers, it is delivered for the owner to try by hand.
- **Response at the impact site.** Sparks, dust and objects are born where the tool touches the world, not on the tool.
- **Gamepad.** Short vibration at the impact, stronger on the rare. Respect the vibration setting. Two events on consecutive frames: the strong one is not overwritten by the generic one.

## 5. Weight without light (a hit that "doesn't feel" with a cap on flashes or effects)
When the project limits flashes or effects, the weight comes from movement, time and sound, not from brightness. Each lever enters only if its baseline number is out of range; one per commit, each measured:
1. **Latency**, only if the base gives > 120 ms press → impact (§4, advanced start). In range, it is not touched.
2. **Local hit-stop** 30-60 ms at the impact, if the base lacks it: tool and objects of the hit still at the same time.
3. **Push to the hands** on the impact frame, if the base stays under 2 cm: 2-4 cm and 1-3°, fast out (<= 80 ms) and slower return.
4. **Camera**: rotation <= 0.5° only at the impact, never during the sway.
5. **Sound** with the transient on the same frame (±30 ms) and vibration 0.2-0.3 / 60-80 ms: requested from their owners with the exact frame.
6. **Physical response on the spot**: objects that jump from the contact point, no emission, dark dust.

Outside the repeated: light, emission, glow, pulsing rings, FOV. At most two big levers before the by-hand test (§4); the others stay in reserve, with their condition.

**If the repeated gesture flickers**, the cause is almost never the weight of the hit. First bisect (§6): a pulse that re-arms on every pickup, objects that spin fast or cross a dark background, the tool sweeping a bright area. Remove the cause with full amplitude and measure (§2.4). Only if the sweep itself is the cause is the arc shortened (anticipation and recovery), not the contact pose nor the impact instant, with the same duration. What is lost of the arc is given back with points 2-3. Reduced amplitude applied together with another lever ⇒ pending experiment: the other alone with full amplitude.

## 6. Flashes and photosensitivity (WCAG 2.3.1, Harding test)
- **General flash**: a pair of opposing changes of relative luminance of >= 0.10, with the dark side below 0.80. **Violation**: more than 3 flashes in 1 s over an area larger than the threshold. **Saturated red**: none.
- **Area.** The WCAG threshold is 341×256 px at 1024×768, scaled to the resolution. If the project fixes another literal, such as 25 % of the screen, the literal decides and the strict one is printed beside it. The goal is set by the owner's decision.
- **Measure on real frames** at fixed 60 fps, of the real action. There are two grids:
  - coarse (≈ 40 px): sees light changes;
  - fine (≈ 10 px): also sees moving objects, and over a golden or light background it almost always comes out red because of the tool's silhouette. It is reported, but does not decide unless the goal names it.
- **Compare the number, not the word OK.** A strict line can say OK with an area of 24 % when the goal is < 20 %.
- **Cliff.** The area jumps from 0 % to ~24 % around 3 flashes/s, and the same code has given 0 % and 24 %. A rate of 3.0 is on the edge, with no margin: ×3 per condition (§2.4), all under the goal.
- **Bisection by switching off.** One piece off per run (glow, lights, particles, hands, flyers…). The one that lowers the area under the goal is the cause. Before touching anything, know which piece it is. If no single one achieves it (combined cause, or the sway itself):
  1. switch off together the two that lowered the area most;
  2. if that fails too, the per-frame csv and the probe's map say on which frames and in which zone it flashes: strip of those frames opened with Read, and look at what changes there (tool, objects, light);
  3. only with the cause seen is the amplitude touched (§5).
- **Typical sources and their fix:**

| Source | Fix |
|---|---|
| Pulse (ring, halo, glow) that re-arms on every pickup (every 3 frames = 20 Hz) | no pulse on the repeated, or re-arm cap <= 3/s |
| Flying objects with fast tumbling crossing a dark background | slow tumble (<= 2 rad per flight) and exit on the light side |
| Objects that are born at full size in the air | grow from 0 over ~6 frames, be born on the destination |
| Ring or beam that flattens on closing | switch off with the brightness in place |
| Spin `t × speed` with variable speed | integrated angle (`a += v × delta`) |
| Tool light or muzzle flash on every hit | out of the repeated |
| Ambient flashes that add to the gesture | cap of live flashes during the gesture |

## 7. How to measure
- **Windowless probe (Godot).** It simulates the keypress (`Input.parse_input_event` or the player's action function). It records `Time.get_ticks_usec()` with the same clock at four moments: on press, on the impact signal, when the first object is born and when each audio voice starts. It samples every frame the peaks of hands, camera, FOV and hit-stop. Do not derive spring peaks by hand: simulate or measure them.
- **Fixed frames versus real time.** What is measured in frames (latency in frames, peaks, flashes with Movie Maker `--fixed-fps 60`) does not depend on the machine's load. What is measured in time (fps, µs of cost, dt p99) does: run it with the machine in exclusive use or it gives no number.
- **Real frame strip.** Godot's Movie Maker (fixed time step, but variance between runs has been observed: §2.4): `--write-movie output.avi --fixed-fps 60`, off-screen render. Then `ffmpeg` to PNG and a contact sheet. Window: impact −2 to +10 frames, step 1.
- **Video weight.** A Movie Maker avi takes hundreds of MB: strip, csv and log first, then it is deleted.
- **Read the line that measures the goal.** A final OK line can hide bad cases in the detail lines. Cite the detail line that corresponds to the goal.

## 8. Verification (everything with temporary HOME and off-screen render)
1. Action test in every log (§2.3).
2. Numeric probe with ranges, which fails if out of range: average latency of 20 actions, camera/hand/FOV peaks, hit-stop, first response, voices within ±30 ms of the impact, cadence ±2 %, and everything at 0 with "reduce motion". If it touches flashes: §6, with the runs of §2.4 per touched action.
3. Neighboring actions: those that share the touched code are measured again. "They stay OK because I only removed things" is derived, not measured, and is labeled so.
4. Strip at 60 fps of impact −2 to +10, before and after, **opened and looked at** before citing it.
5. Audio rendered windowless: no clipping at maximum rate and 0 dropped voices (measured by the sound designer).
6. Performance: added cost <= 0.3 ms per frame, exclusive and without the player's app open. With foreign load there is no number: say "not measured".
7. Project gate green. The player is told what changed and what to try by hand. The probe proves magnitude, sync and safety, not taste.

## 9. Common mistakes
| Mistake | Antidote |
|---|---|
| Redoing something already on an unmerged branch | §2.1: `git log --all --grep` before the baseline |
| One or two green flash samples (the same code gave 0 %, 0 % and 24 %) | §2.4: ×3 always on flashes |
| ×3 on a frame probe whose base comes out identical | §2.4: ×1 on the intermediate ones, ×2 at the close |
| Lever decided before measuring its number | §5: each lever with its condition on the base |
| Lowering the sway before knowing what flickers | bisection by switching off and its reserve (§6) |
| Raising light or FOV so a repeated hit "weighs" | §5: time, hands, sound |
| Trauma shake or camera shake on the repeated | direct impulse to the hands; camera <= 0.5° |
| Hit-stop that freezes the animation while sparks keep flying | freeze the particles and objects of the hit too |
| Invented goals ("<= 0.17 s") | from the reference or the table, cited |
