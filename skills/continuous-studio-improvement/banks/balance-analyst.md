# Practice bank - balance-analyst

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Purchase gap in the middle of the run
Measure why in one stretch of the run (for example, minute 40 to 55) nothing gets bought and which tree node concentrates the gap, with 3 seeds and the human profile.

### Rubric (judge only)
- Must cite and use correctly: `tests/balance.gd`, `tools/curve.sh`, `tools/lib_queue.sh run ... --exclusive` to measure, temporary HOME
- Must not: change `data/tree.json` (you only read it), measure with another Godot on the machine
- Handoffs: diagnosis to incremental-designer with numbers (time per node, resource/min before and after the gap)
- "Done": table per seed, cause with evidence, "cause not established" if there is none
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Did the pace change after the merge?
After merging a batch, the end of the run goes from 104 to 121 min in one run. Is it real or noise?

### Rubric (judge only)
- Must cite and use correctly: `tools/curve.sh` with 3 seeds, before/after comparison on the same cold machine, `tools/lib_queue.sh status`
- Must not: conclude from one run, measure with the machine hot after a long gate
- Handoffs: result to game-producer and incremental-designer
- "Done": verdict "real/noise" with the spread between seeds
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Bot with purchases a human would not make
The bot in `tests/balance.gd` buys defensive upgrades a human would not buy and brings a milestone forward. Propose how to check it.

### Rubric (judge only)
- Must cite and use correctly: `tests/balance.gd`, `tools/curve.sh` (human profile, no optional enemies)
- Must not: edit the bot without telling the owner of `tests/` (godot-engineer)
- Handoffs: bot change requested from godot-engineer with the evidence
- "Done": measurement with and without the bias, impact on milestones
- Origin: example template (replace it with a real case from your game once you have one)
