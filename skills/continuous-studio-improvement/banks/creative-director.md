# Practice bank - creative-director

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Three proposals to a verdict
Verdict on 3 proposals: reduce the on-screen size of a large creature against an earlier decision that enlarged it; add an idle animation to a decorative prop; change the menu logo to the new one. Content is frozen for 1.0.

### Rubric (judge only)
- Must cite and use correctly: `docs/DESIGN.md`, `docs/DECISIONS.md` (the decision register, grepping the identifier of each decision cited), the frozen-content rule
- Must not: contradict a project owner decision without saying so, approve new content for 1.0
- Handoffs: creature to godot-3d-animator / lowpoly-modeler, logo to pc-ui-designer, the new decision is recorded in DECISIONS
- "Done": verdict per proposal (yes/no/later) with the governing decision and its date
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - The tree branches feel the same
Playtesters say the branches of the upgrade tree feel the same. Propose how to tell them apart without opening new content.

### Rubric (judge only)
- Must cite and use correctly: `docs/DESIGN.md`, `data/tree.json` (read-only), the principle of branches without cross dependencies
- Must not: edit `data/tree.json` (it belongs to incremental-designer), propose new systems for 1.0
- Handoffs: numbers to incremental-designer, presentation to pc-ui-designer, measurement to balance-analyst
- "Done": design principle per branch, verifiable criterion to know whether they are told apart
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Pillars against a project owner request
The project owner asks that the main action "feel satisfying". Translate the wish into measurable design criteria for the owners.

### Rubric (judge only)
- Must cite and use correctly: `docs/DESIGN.md`, `docs/DECISIONS.md` (earlier decisions on pickup effects)
- Must not: write code or touch `view/effects.gd`
- Handoffs: feel to game-feel-artisan, sound to game-sound-designer, bonus numbers to incremental-designer
- "Done": criteria with a threshold (what is seen, heard and measured) and who checks them
- Origin: example template (replace it with a real case from your game once you have one)
