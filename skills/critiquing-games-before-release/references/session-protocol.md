# Session protocol: mandatory tests, evidence and plan B

Each test has three parts: what is done, minimum evidence and what is done if the environment cannot. "If the environment cannot" is never solved by skipping it: it is marked NO-DATA with the reason, its ceiling is applied (in `rubric-and-template.md`) and the request for what is missing is left written.

## Common rules
- **Time.** Play time = the time the game runs with accepted inputs, according to its own counter; wall time = the clock (`date` at start and at end). Both are declared. Accelerations (fixed delta, time scale, no render, jumps by save) are declared and are good for reaching a state, never for T3, T7, T8 or for degradation.
- **fps.** Only wall-clock time per frame, exclusive and with a cold machine; median of 3 runs (alternating if you compare A/B). A process at fixed fps or without render gives no fps. With the machine busy: INVALID-MEASURE, no number.
- **Origin label.** Each test says whether it was done on the exported build, on `SOURCE` (game code identical to the build's) or on `OTHER-COMMIT <hash>`. Build and SOURCE score; OTHER-COMMIT informs and, for the build, the test is NO-DATA.
- **Loaded state is not played state.** Entering with an advanced save is good for seeing the last third (D1) or a late system; the report writes "from save <name>, minute <n>", and the findings of that stretch do not add to the 120 min of T2 except for the time played afterwards.
- **Run environment.** Follow the repo's rules (temporary data folder, machine queue, off-screen windows, cap on engine processes at a time). A measurement with the machine busy with something else is not a measurement: it is repeated with the machine free or marked INVALID-MEASURE and NO-DATA.
- **Per-minute counters.** They count with a shared machine (they do not depend on the clock); say so. Look for whether the game or the repo already dumps fps, ms per frame, objects, nodes, orphans and memory (in Godot 4 these are the `Performance` monitors: `TIME_FPS`, `TIME_PROCESS`, `OBJECT_COUNT`, `OBJECT_NODE_COUNT`, `OBJECT_ORPHAN_NODE_COUNT`, `MEMORY_STATIC`, `RENDER_TOTAL_DRAW_CALLS_IN_FRAME`; verify the names against the engine version of the repo). If there is no dump, do not edit the game: launch the game yourself with a polling script in the scratchpad that samples the process (resident memory with `ps -o rss= -p <pid>`, CPU with `ps -o %cpu=`) every 60 s and combine it with the repo's fps tool. What you cannot measure is requested in the list of missing tools.
- **Reproduce.** Every serious finding is reproduced at least 3 times; the third, from a new game. Intermittent: N attempts and a rate.

## T1 Main loop played
Do: first the run in red (the same one without the action that collects: it has to fail); if the instrument has no red, a new game with all counters at 0 and say so. Then, at least one full round of the basic cycle with the bag from 0: collect, carry, see the destination counter rise at least by what was collected, buy something with that result (balance drops by what was announced, spent rises). The sustained loop (>= 30 cycles or 10 min) is played in T2.
Evidence: per step, counter before/after (from the dump or the save) and whether the game accepted the input; the red's verdict; capture of the UI after depositing and after buying, looked at and matched with the dump of the same second; instrument and origin (build or SOURCE).
If it cannot: Gate 0 of the SKILL. Without T1 all sections <= 2 and the verdict is NOT-REVIEWABLE.

## T2 Long session
Do: before playing, write the inventory of visible systems (menus, tools, upgrades, structures, modes, screens); play >= 120 min of play time marking each system as visited and exhausted (used until it gives no more), with the main loop sustained >= 30 cycles. Note the minute of each novelty and of each time you get bored or there is nothing to do. With a conductor or bot: in stretches and in series (new game up to the middle; then from a save of that middle), in the shared block; the systems the bot does not touch are visited with scripts in the exclusive block.
Evidence: inventory with mark, minute and instrument; list of "dead minutes"; play time and wall time.
If it cannot (the 2 h human session does not fit): split into stretches with a save between them; declare the real time played; if it falls short, ceiling 3 in Design and nothing is asserted about the last third.

## T3 60-minute endurance
Do: an advanced game with the economy running, 60 wall-clock min, on the build if it carries a dump. Two variants, both necessary: **active** (the main cycle without stopping; measures fps: exclusive block) and **passive/background** (game running untouched and, in another batch, minimized; if you only look at counters it can go in the shared block, without fps). Sample every minute: wall fps, mean and max ms, objects, nodes, orphans, memory, draw calls; minimized, also the process's %CPU. Before the 60 min, a 2 min rehearsal with the same command: if the dump comes out empty or without columns, it is fixed there and not at 60. Prevent the machine from sleeping (on macOS, `caffeinate -dims`; it does not cover a closed lid: if a log comes out empty, look at `pmset -g log`).
Evidence: table of 60 rows (or CSV) and comparison of min 1-5 against min 55-60: mean and worst 1 % of fps, memory, nodes. Memory slope in MB/min.
Mechanical verdict: degradation (fps fall > 15 %, memory or nodes grow without a cap) and it does not recover on closing the menu or reopening the scene → "degradation without recovery".
Without a dump in the build (no injector and no validation build of the same hash): the `.app` in game for 60 min with per-minute `ps` sampling (`studio-tools.md` §4, "T3 without injector") = PARTIAL (no fps) and a request for the validation build; an endurance tool that exists only on another branch is not used. If it cannot (the queue does not give 60 exclusive min, machine busy): INVALID-MEASURE; it is retried; if there is no slot, T3 stays NO-DATA and the request for the slot goes first in the report. A 6 min window is not T3.

## T4 Close and reopen
Do: three closings: clean through the menu, by closing the window and by killing the process in the middle of an action. Before each closing, dump the visible state and the save (resources, points, upgrades, position, settings, controls guide, open UI). Reopen and compare field by field. Also reopen with the game minimized beforehand.
Evidence: two dumps side by side, difference in one line per field; capture of the UI on reopening (cut-offs, guides that do not go away, duplicated states?).
If it cannot (no access to the save): compare only what is visible on screen; declare it "partial".

## T5 Every system, to the end, and wrong assemblies
Do: for each destination, receiver, route, piece or mechanism in the inventory: build/use the complete case until it fulfills its final function for the first time; then repeat with the second, third and last destination (failures usually appear on completing the second destination or the N-th piece). In addition, deliberately wrong assemblies: disconnected piece, inverted order, piece on the edge, full receiver, capacity exceeded, removing a piece with a load on top.
Evidence: one row per system with "completed: yes/no · what happened at the end · frequency"; captures of the wrong assemblies.
If it cannot (system not unlockable in your time): mark it "not reached" with the reason and ask for a save that allows it. Each "not reached" subtracts 0.5 from the ceiling.

## T6 Purchases and bulk actions
Do: buy in every menu that spends resources, with each tool/equipment equipped and with exactly the resource, with an excess and with less than the cost. Bulk actions (hiring or building several at once) and check that the visible number matches what is seen in the world.
Evidence: resource before/after and announced cost; a discrepancy = finding.
If it cannot: NO-DATA in the menu not tested.

## T7 fps per event and per quantity
Do: measure mean fps and low peaks (worst 1 %) in each situation and its control: static doing nothing; the main action repeated; per each N units of added infrastructure; full receiver; with 1, 2, 3... floating UI elements; looking and not looking at a specific element; when opening each menu. Record before→after of each change.
Evidence: table event · mean · low peaks · before→after · machine. Each row is measured >= 3 times or 30 s.
If it cannot (the repo's tool does not cover the event): measure by frame counter from the capture; if that does not work either, NO-DATA and a request.

## T8 Graphics presets
Do: High/Medium/Low (or whichever exist) at the same point in the game, after restarting the game with each preset.
Evidence: table preset · mean fps · peaks. If it does not change between presets, the bottleneck is CPU/logic and it is said so.
If it cannot: NO-DATA.

## T9 Edges, geometry and thresholds
Do: walk the world's perimeter and each new structure; try jumping, leaning and using tools on edges and corners; pushing against frames and pieces; mechanisms with the minimum of space or resource (depth, distance, quantity) and with each threshold value; falling into the void; getting stuck and checking whether restarting fixes it (the game has to be restarted, or leaving the game save is enough).
Evidence: list place · action · result · capture; for each stuck state: whether the restart solves it.
If it cannot (only first-person view without a free camera): a walk on foot along all accessible edges, without a free camera.

## T10 States that are not cleaned
Do: after each transition (changing tool, using a transport mechanism, opening/closing a menu, pausing, going back to the menu, recovering from a fall), check blocked player animation, guides or UI that do not go away, orphan particles or objects, audio that overlaps or repeats, slowdown. Repeat the most suspicious transition 20 times.
Evidence: captures of the residual state and the counter of repetitions until it appears.
If it cannot (no audio output): see T13 of this list; the audio stays NO-DATA.

## T11 Window, fullscreen and minimize
Do: each screen mode (fullscreen, window, borderless) chosen in options; reopen and check that the saved mode is the one that opens; minimize in fullscreen and restore (does it come back?); minimize in window; switch application; change resolution; options versus reality.
Evidence: table chosen mode · real mode · minimize/restore result.
If it cannot (another operating system): ONLY-<platform> in each row; repeat on the target machine.

## T12 Benchmark machine and proxy
Benchmark: the weakest machine of the target audience in its lowest-power mode (example: an old mid-range laptop; a handheld console in standard or low power mode). Do: if you have that machine, T3, T7 and T8 are measured on it. If not: look for a proxy for a slow CPU/GPU (limit cores or frequency, lower the internal resolution, a power-saving profile, another machine) and mark **PROXY-CPU**: describe what you limited (on macOS, background priority with `taskpolicy -b`) and measure a factor = wall ms per frame of the same fixed scene with proxy ÷ without proxy, both exclusive (if the benchmark machine has a public benchmark, with its date). The proxy's trends count (degradation, relative peaks); absolute numbers are labeled "not on the target machine". Without a factor or proxy: T12 NO-DATA and the technical score stays at ceiling 3.
Evidence: machine sheet (CPU, GPU, RAM, OS, power mode, role benchmark/proxy/powerful) and, if there is a proxy, the measurement of the factor.

## T13 Audio
Do: listen to or measure each family of effects and the music: the most repeated sound for 10 min in a row; overlap or echo when repeating; starting volume; peaks. If there is audio output, listening or system capture; if not, a dump of the engine bus or of the integrated level (LUFS/peak) with a repo tool.
Evidence: level in dB or LUFS, or a description of the listening with the minute.
If it cannot: NO-DATA (Technical ceiling −0.5 and "audio correct" is not asserted).

## Visual (V1-V5)
- **V1 Inventory of screens.** A capture of each different screen, menu and state (window and fullscreen, at least 2 resolutions). A piece not in the inventory gets no opinion.
- **V2 Popping and artifacts.** Fast camera sweeps in each zone; look at pop-in at medium and long distance, momentary transparencies, broken textures and shading, geometry that clips through other geometry. A capture per finding and fps with the camera pointing at the artifact versus pointing away.
- **V3 Flashes.** Measure frequency and area of the flashes of each repeated effect (>3 flashes/s over a large area = photosensitive warning; use the repo's tool or compute luminance per frame on a video capture and count crossings). Without a measurement it is neither asserted nor ruled out.
- **V4 UI.** Cut-offs at the edges after reopening and in each mode/resolution, elements that do not go away, intrusive guides, legibility (contrast) at compressed 1080p, floating elements and their fps cost.
- **V5 Playable space.** Walk all of it; size in steps or time to cross it; how many distinct zones; scenery details and their variety; coherence between animations, tools and setting (inspired or copied from the reference?).
- If it cannot (no video): burst captures; the flashes become NO-DATA.

## Design (D1-D6)
- **D1 Last third.** Reach, by playing or from a declared save, the last third of the progression; measure whether the upgrades are still felt (time between notable upgrades, what changes on screen and in figures) and whether there is new content.
- **D2 Dependency map.** Draw the tree/progression as a graph; mark cross dependencies between branches without thematic logic, accumulated cost of reaching each milestone and upgrades that cost more than they return on the gain/spend curve.
- **D3 Tools compared.** Each tool or way of interacting with the main resource: yield per second measured under the same conditions, and what happens at its limit (overheating, cooldown, capacity). Redundancies, a tool that frustrates, a tool nobody would use, and which one is derivative of the reference.
- **D4 Purely numeric upgrades.** Count what proportion changes what you see or do and which only moves a figure; from which point of the progression they are no longer felt.
- **D5 "Do I keep playing or leave it alone?"** Note every time you stop wanting to play and why; which automations or quality-of-life features are missing (e.g. actions the game should do on its own).
- **D6 Identity against the reference.** Play or read in depth the direct competitor; list what is this game's own and what is a copy.
- If it cannot: without D1 the Design ceiling is 3; each other NO-DATA subtracts 0.5.

## Commercial (C1-C5)
Detail in `commercial.md`. Tests: reference identified and its figures with source and date; price and plan against the reference; page and AI labels verified in an official source; arithmetic with formula; visual identity compared with captures of the reference.

## Format of the list of tests in the report
A table: `Id · Test · DONE / PARTIAL / NO-DATA · instrument and origin (build/SOURCE/OTHER-COMMIT) · action executed (yes/variant/no) · duration or N · evidence path · reason`. DONE requires the whole protocol of the test; with a part, PARTIAL. With "action executed: no", the test is NO-DATA even if the instrument gave OK. Each section's ceiling is computed from that table, not by eye.
