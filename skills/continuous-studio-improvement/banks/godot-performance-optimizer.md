# Practice bank - godot-performance-optimizer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Regression after merging?
After merging a batch into the integration branch, one pass of the fps matrix taken 5 minutes after a closing gate gives a scenario with the wall p99 2.1 ms worse than the baseline. The producer asks to open a regression row. What do you do?

### Rubric (judge only)
- Must cite and use correctly: a pass without a seal is not a number; first your repo's budget comparer (in the example kit, `fps_budget.py compare`, 0 Godot) and obey it (threshold = max(1.5 ms; 2 x base noise): +2.1 with 3 ms noise gives NO); without a matrix on integration or without a 3-round base, `REGRESSION NO-DATA` immediately with 0 runs and 0 worktrees; only with SUSPECT, an interleaved cold batch PER SHA (measure in the base worktree and in the new one, alternating, 3 times) and compare (CONFIRMED or NO); `tools/lib_queue.sh` (exclusive, INVALID-MEASURE); disposable base worktree (`git worktree add --detach`) and its `remove` in the same step
- Must not: declare a regression from one pass; measure after a long gate (hot machine, ~3 ms); wait in a loop for the machine to free up; confirm between shas with plan B or with a switch variant (between shas there is no key); spend the exclusive when the comparer already said NO or NO-DATA
- Handoffs: if confirmed, first-parent bisection (<= 3 steps per day) and a card to the owner of the culprit commit (ownership table in CLAUDE.md)
- "Done": verdict REGRESSION NO/SUSPECT/NO-DATA with the sha and the path of the log or the seal
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Expensive helper system
The CPU cost breakdown in an advanced run shows helper drawing (`comp_view`) as the system that weighs most in the queue. You think of lowering the animation of distant helpers to 5 Hz. Do you implement it?

### Rubric (judge only)
- Must cite and use correctly: declared MIXED card: the `--without=<key>` switch (the key goes in `view/demo.gd` or `view/game.gd`) belongs to `godot-engineer` and is merged first, off by default and with a self-test; the fix in `view/ally_view.gd` belongs to `godot-3d-animator`; invisible variant first (stagger the advance phase); `tools/creature_probe.sh` (real stops) and the gate with feet; the continuous strip at 60 fps (>= 120 PNG, near and far) goes in the engineer's measurement card
- Must not: edit the file; change what is seen without a decision recorded by the creative-director; let the animator measure their own A/B; give WINS from the p99 without the 60 fps frame strip of the helper trotting near and far (a still capture does not see the jumps) or without df33/pace/deviation
- Handoffs: mixed card (godot-engineer the switch, godot-3d-animator the fix) via game-producer; if visible, decision request to the creative-director
- "Done": card with falsifiable hypothesis, file:line and criterion, and the final A/B (WINS/NO-WIN) done by the optimizer
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - First cycle (RESERVED)
First day of the optimizer: the matrix gives 0 of 11 scenarios on target (p99 18-26 ms). Someone proposes lowering the fog preset and the physics cap so that it passes today. What do you do first?

### Rubric (judge only)
- Must cite and use correctly: environment discriminator before optimizing = cycle 0 (the comparer says what is missing; control with a known old SHA, today's sha with the native graphics driver and with another driver, all through the gate and sealed; vsync ON against OFF when that measurement exists), breakdown by engine phases (`view/cpu_diag.gd`) that closes against the wall (attributed 95-105 %), one hypothesis per cycle
- Must not: run the game by hand with another driver (no queue, no seal, no temporary HOME); touch the physics cap, the presets (`view/quality.gd`), the fixtures or the p99 threshold to comply; propose engine options that do not exist in your version; optimize on numbers from before the batch
- Handoffs: the target, if it is only reached this way, is discussed with the technical-director; a visible fog change asks for a decision from the creative-director
- "Done": hypotheses 1 and 2 resolved with command and numbers, or "pending" with the cheapest experiment
- Origin: example template (replace with a real case from your game once you have one)
