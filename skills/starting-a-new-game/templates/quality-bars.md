# Quality bars of __NAME__

Live copy in the game's `docs/quality/quality-bars.md`. It is filled in at M2 (visual target) and reviewed at each milestone. The newsletter (`newsletter.md`) is written with it. The bar: high quality in every aspect.

## How it is scored
- Grade 1-5 per aspect: **1 broken** (prevents playing or is embarrassing to show) · **2 weak** (noticed within 2 minutes) · **3 correct** (does not bother, does not stand out) · **4 good** (holds up against the reference) · **5 exquisite** (someone would point at it as the best thing in the game).
- The grade of an aspect is that of its **worst criterion**, not the average: a square tunnel lowers "art" even if the rest shines.
- Every criterion carries its proof: a measurement with a probe, or a capture or video that was looked at. A criterion without proof = "not evaluated" and counts as not passed.
- An agent that did not do the work evaluates. For "interface" and "first experience" it evaluates **cold**: without reading the design or the backlog before playing.
- What the owner sees while playing rules over the grade. If they point at something no criterion would have caught, the criterion is added here the same day.

## Bar per milestone
| Milestone | Bar |
|---|---|
| M3 first playable | the aspects of the playable zone ≥ 3; feel ≥ 4 |
| M4 alpha | all ≥ 3 |
| M5 beta | all ≥ 4 except two, which may be at 3 with an open row |
| M6 candidate | all ≥ 4 and the game's pillars at 5; owner playtest passed |

## The 10 aspects
For each one: reference (a specific game and what it does well, written here), criteria and who evaluates. The criteria below are the minimum; the game adds its own.

1. **Loop and fun** — `fun-reviewer`. Is the 10 s loop, the 10 min loop and the whole-game loop worth repeating? No dead time > 20 s without a decision or reward; every long trip has something to look at or do; no route feels like a teleport.
2. **Pacing and economy** — `incremental-mechanics-reviewer` + `balance-analyst`. Curve inside the band on 3 seeds; a noticeable improvement every N minutes (the game fixes N); no gap larger than the cap; **no mechanic breaks progression** (look for the exploit: whatever gives an advantage at no cost); first prestige and round 2 as planned.
3. **Feel** — `game-feel-artisan` as author, `fun-reviewer` as judge. Every main action responds in ≤ 100 ms with anticipation, impact and follow-through; braking, turning and starting within the goal; a camera that does not cause nausea; nothing "sticky".
4. **Art, light and living world** — `game-concept-artist`. **0 breakages** in a full walkthrough with a capture every stretch (holes, black faces, seams, flicker); **no space reads as a box**: natural shapes with history (beams, rocks, signs of use); detail density per screen comparable to the M2 visual target; light with contrast and dark zones, guiding toward the objective (neither flat nor burnt); whatever should move moves (lava, fire, water, dust); the game's star element dominates its shot.
5. **Solidity of the world** — `godot-playtest-qa`. **Everything that looks solid collides** (solids auditor + a walkthrough pushing against every kind of prop); **the player and the creatures stand on the ground** (no floating over hollows or sinking in); what cannot be walked on reads as such and does not let anyone through; there is no way out of the map.
6. **Animation and creatures** — `godot-3d-animator` as author, `fun-reviewer` as judge. Feet that do not skate or float, no zigzag or sudden stops, natural turns, living idles, a crowd without military marching; a frame strip looked at for each creature.
7. **Interface, HUD, gamepad and texts** — `pc-ui-designer` as author, `godot-playtest-qa` cold as judge. **The HUD style belongs to the game's world** (materials, typography), with no extra frames; **every icon is understood without text** (the cold judge says what each one does; hits ≥ 90 %); clear hierarchy of the main datum; **every player action can be undone or reached** (remove what they placed, leave where they entered); **when building or placing, you can see where it rests and how it ends up** (nothing at heights that cannot be controlled or read); correct gamepad focus and glyphs; no scrolling or cut text at 16:9, 16:10 and Deck; ES and EN on par.
8. **Sound and music** — `game-sound-designer` as author, `fun-reviewer` as judge. Every main action makes a sound, with variation; mix without clipping; the music does not tire at 30 min; silence where it belongs.
9. **Performance, stability and save** — `godot-engineer` + `godot-playtest-qa`. Budget fps with fixed cameras (and on Deck); 0 hangs and 0 errors in the log in a long bot session; a save that loads after an abrupt close and after migration; clean exit.
10. **First experience** — `godot-playtest-qa` cold + the owner. First 10 minutes without help: understands what to do in < 60 s, first reward in < 2 min, first improvement that is noticed in < 5 min, no stall > 2 min; the initial menu does not look provisional.

## Test of this rubric
Run it on paper against a list of notes from a real playtest of your game: every note must fall under one aspect. If a note fits none, add the aspect it reveals. Repeat this test with each owner playtest.
