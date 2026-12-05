# Prototyping: modes, measurement and paid-for traps
Used by whoever writes the `game-prototyper` brief and whoever passes the prototype gate. The agent carries the execution detail.

## Which mode
| The question depends on… | Mode | Where | How it is measured |
|---|---|---|---|
| engine, physics, fps, readability, feel of a verb | A · isolated scene | `prototypes/<n>/scene.tscn` + `probe.gd` + `measure.sh` | the probe (`--script res://prototypes/<n>/probe.gd`) loads `scene.tscn` in `_initialize()`; real rendering for timings (frame ms, not fps: Metal caps at 60), `--headless` for logic; through the queue |
| economy, curve, helper creatures, purchases, mid-game novelties | B · variant behind a switch | `prototypes/<n>/proto.gd`, turned on with `--proto=<n>` | A/B on the same commit with the bot (e.g. `tools/round2.sh --base [--proto=<n>]`) |
In both modes the prototype may load production code and fixtures read-only (e.g. its own scene on top of `res://core` and an advanced-save fixture); it never edits them. `tools/trail.sh` does not forward `--proto`: for the creatures with the variant, use your own probe with `PrototypeGame.force("<n>")`.
Mode B requires a switch in the game (e.g. `core/prototype.gd`, a single read hook, off by default, `prototypes/*` in the `exclude_filter` of `export_presets.cfg`, no persistent writes while the switch is on). Without it, the engineer's row comes first.

## Minimal brief
`ROW · what is NOT prototyped and why (no chosen concept = stage 0 and touch 1, not a prototype) · question · criterion per metric (how it is computed, single reading, contiguous bands by direction: less is better `≤ X · (X, Y] · > Y`, more is better `≥ X · [Y, X) · < Y`) · mode · platform (chip, Hz, driver, resolution; Windows and Deck unmeasured) · baseline (fixture or scenario) · cap (≤ 60 min) and count passes × (baseline + variants) + references = N · commands · REPORT → docs/reports/<date>-game-prototyper-<ROW>.md · evidence → docs/evidence/<ROW>/ and <repo>-evidence/<ROW>/`.
If the game has a scenario catalog (e.g. `tools/saves_index.tsv`, `tools/try_on.sh`), the brief names the starting scenario: no whole playthroughs.

## Zero risk of mode B (all measured, not assumed)
- Switch off ⇒ bot and curve identical to HEAD; `--proto=null` identical; permanent switch case green (e.g. `proto_round2` in `tools/check.sh --only=proto_round2`).
- No new save keys or VERSION; no touching the tree or world data.
- The owner's playtest starts from source with a temporary HOME and without saving (e.g. `tools/play_round2.sh --proto=<n>`), with a 5-line script in `docs/prototypes/<n>-owner-script.md`.

## Measuring performance (mode A)
- Single formula: CPU = from the first `physics_frame` to `RenderingServer.frame_post_draw` (stamps with `Time.get_ticks_usec()`, phases of `view/cpu_diag.gd`; excludes the vsync wait); GPU = `viewport_get_measured_render_time_gpu` (after `viewport_set_measure_render_time`). Criterion: p99 of each against 16.7 ms + dropped frames (`delta` > 25 ms; empty baseline = 0). `delta` and fps stick to Metal's 60 cap: they only inform.
- Probe cost: `Time.get_ticks_usec()` around its per-frame work (pattern `tools/guide_conductor.gd`), declared in the report. The off/null identity belongs to mode B only.
- Render baseline of the game: `tools/fps_stress.sh` already takes the exclusive queue; it is wrapped only in a temporary HOME and its `docs/screenshots/stress.png` is not committed.
- Capture: `const SafeCapture := preload("res://tools/safe_capture.gd")` and `await SafeCapture.save(self, root, path, "<ROW>")` from the probe `extends SceneTree`.

## Reading the verdict
- CONTINUE: all key metrics pass with the reading written in the brief. If they pass only with another reading: PIVOT or INCONCLUSIVE, with both numbers.
- PIVOT: once per concept. KILL: the core loop fails or two metrics fail, or passing requires touching feet, creature routes, the save or a pillar.
- In a game in production the final CONTINUE is given by the owner playing 20-30 min (the per-milestone playtest rule); the agent's is a recommendation. With CONTINUE or PIVOT, a cost note `docs/prototypes/<n>-production-cost.md` (what is rewritten, which owner, how many rows).
- Gate: new game ⇒ `gate-prototype.md` (passed by someone else). Game in production ⇒ it does not change `stage`; the agent's `tools/gate.sh quick` and the main thread's review are enough.

## Traps already paid for
| Symptom | Cause | Step that avoids it |
|---|---|---|
| CONTINUE with 1 of 3 metrics met | criterion with two readings | single reading in the brief; table per metric |
| "22 % of the player" against 43-45 % measured | figure from another tool (`afk.sh`, round 1) | own baseline, same method and commit |
| +2.2 spurious min in the first batch | telemetry refreshed a game cache | probe-on/switch-off identity before measuring; contaminated batch renamed `-discarded` |
| Advanced-save fixture red on feet without any prototype | inherited red | baseline on the same fixture before the variant |
| 3 identical "seeds" | without hostiles the seeds give the same game | perturb dt 0.24 / 0.25 / 0.26 |
| Objective reached from the ground in ~1-1.5 s | the fixture already came with a mobility verb bought | check which verbs the fixture brings before fixing the threshold |
| Images of `docs/prototypes/<n>/` with `.import` in git | that folder has no `.gdignore` | captures in `docs/evidence/<ROW>/` |
| `rm -rf` of temporary HOMEs denied | environment permission | list the paths in the report (or have `g.sh` delete its own HOME on exit, as a prototype's `g.sh` does) |
| Plan with `SafeCapture.save(root, root, …)` | header of `tools/safe_capture.gd` out of date; real signature `save(tree, vp, …)` | `save(self, root, …)` + `preload` (there is no `class_name`) |
| "mean fps ≥ 59.5" that shows no margin and bands with a 59-59.5 gap | Metal caps at 60 fps (`tools/fps_game.sh:7`); badly split boundaries | p99 of CPU/GPU work in ms + dropped frames; contiguous bands by direction |
| Plan of ≥ 12 runs with a cap of 8 | variants and baseline added without summing | written count (by default `3 × (1 + 1) + 1 = 7 ≤ 8`); one variant per handoff |
| Identity "probe without resource = baseline" in mode A | it compares the run with itself: it cannot fail | mode A measures the cost of the probe |
| Plan cut before the part with no concept | the non-prototypable part went last | what is not prototyped goes first; plan ≤ 60 lines |
