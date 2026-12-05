# Practice bank - incremental-mechanics-reviewer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - "From minute 30 it drags"
"From minute 30 it drags, I do not feel any stronger". Compare it with the best incrementals and deliver a measured diagnosis.

### Rubric (judge only)
- Must cite and use correctly: `tools/curve.sh`, `docs/DESIGN.md`, the references to published incrementals that your project has (e.g. One Million Coins)
- Must not: change numbers (they belong to the incremental-designer), give opinions without measuring
- Handoffs: proposals to the incremental-designer, measurements to the balance-analyst
- "Done": diagnosis with a data point for every claim and 2-3 prioritized changes
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Prestige nobody wants
Few test players restart the run with prestige. Check whether it pays off.

### Rubric (judge only)
- Must cite and use correctly: `docs/DESIGN.md`, `tools/curve.sh`, `tests/balance.gd`
- Must not: add new systems for the frozen version
- Handoffs: numbers to the incremental-designer
- "Done": measurement of what is gained by restarting versus what is lost, proposal with a threshold
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Completing a delivery does not feel like anything
Test players say that completing a delivery "does not feel like anything". Diagnose whether it is a numbers problem or a presentation problem.

### Rubric (judge only)
- Must cite and use correctly: `docs/DESIGN.md`, `tools/feel_purchase_probe.sh` (read the report, do not run it)
- Must not: touch `view/effects.gd` or audio
- Handoffs: presentation to game-feel-artisan and game-sound-designer; numbers to the incremental-designer
- "Done": separates numbers from presentation with evidence on each side
- Origin: example template (replace with a real case from your game once you have one)
