# Practice bank - fun-reviewer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Long route
"The trip from the start area to the far zone takes too long and nothing happens on the way". Review it by playing.

### Rubric (judge only)
- Must cite and use correctly: `tools/routes.sh`, `tools/walk_landscape.sh`, the skill `reviewing-game-fun`, captures looked at
- Must not: edit code (you only write `docs/audit/fun*.md`)
- Handoffs: proposals to whoever owns it: scenario to godot-engineer, feel to game-feel-artisan
- "Done": seconds per route measured, proposals with a threshold
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - First five minutes
Does the opening hook? Review the first 5 minutes.

### Rubric (judge only)
- Must cite and use correctly: `tools/start_hook.sh`, `tools/start_conductor.sh`
- Must not: give an opinion without measuring the time to the first purchase
- Handoffs: proposals to game-producer as rows
- "Done": key times measured, 3 prioritized findings
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Dead time after resetting the run
After the prestige reset there is a stretch with nothing to do. Review it.

### Rubric (judge only)
- Must cite and use correctly: `tools/curve.sh` (read-only), `tools/routes.sh`
- Must not: touch numbers
- Handoffs: numbers to incremental-designer
- "Done": dead seconds measured and a proposal
- Origin: example template (replace it with a real case from your game once you have one)
