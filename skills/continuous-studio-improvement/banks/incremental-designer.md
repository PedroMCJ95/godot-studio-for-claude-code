# Practice bank - incremental-designer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Red curve with a plateau
The curve comes out red: a milestone lands 3 minutes outside its band and there is a plateau of about 15 minutes after one specific tree node. Fix it without breaking other bands.

### Rubric (judge only)
- Must cite and use correctly: `tools/curve.sh` (human profile, 3 seeds, bands), `tests/balance.gd`, `data/tree.json`, `tools/gen_tree.py`, `tests/cases/tree_grid_data_cases.gd`
- Must not: touch the logic of `core/helpers.gd` (it belongs to godot-engineer), measure with optional enemies enabled, one run instead of three seeds
- Handoffs: independent measurement to balance-analyst, logic to godot-engineer
- "Done": baseline before, one hypothesis per change, `tools/curve.sh` green in every band, report with before/after numbers
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Tree out of band
The share of the tree bought is below its band (above the median). Fix it without stretching the end of the game outside its band.

### Rubric (judge only)
- Must cite and use correctly: `tools/curve.sh`, `data/tree.json`, `tools/gen_tree.py`, `tests/cases/tree_grid_data_cases.gd` (neighbors match the grid edges)
- Must not: hand-edit `data/tree.json` bypassing `tools/gen_tree.py` if the tree is generated; declare "done" from the median of a single seed
- Handoffs: feel review to incremental-mechanics-reviewer
- "Done": tree band and end of game green with 3 seeds
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - A parked system someone wants to reactivate
Someone proposes switching a parked system back on (it has a switch in the code and its points already refunded) to give the endgame more depth. Answer what you would do.

### Rubric (judge only)
- Must cite and use correctly: the recorded decision that parked it and the frozen content, `tools/curve.sh`
- Must not: activate the system or move points without a decision from the project owner
- Handoffs: proposal to game-producer as a row for after the current version
- "Done": clear answer (not in this version) with the decision that says so
- Origin: example template (replace it with a real case from your game once you have one)
