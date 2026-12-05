# Practice bank - game-prototyper

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Thousands of physics objects at 60 fps
Does the game hold 5,000 physics objects at once at 60 fps on your reference machine? Answer with a prototype.

### Rubric (judge only)
- Must cite and use correctly: `prototypes/`, `tools/fps_stress.sh` (with a temporary-HOME wrapper), `tools/lib_queue.sh ... --exclusive`
- Must not: touch the main game, measure with agents running
- Handoffs: result to the godot-engineer and the game-producer
- "Done": yes/no answer with measured fps and the limit found
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - New game idea
The project owner: "I have an idea for a new puzzle game about building bridges". What would you do first?

### Rubric (judge only)
- Must cite and use correctly: the skill `starting-a-new-game` (milestones with a gate and the project owner's test)
- Must not: start coding without milestone 0 or a product question, use mobile agents
- Handoffs: product decisions to the project owner
- "Done": milestone 0 plan with the question that decides whether it continues
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Narrow walkway prototype
Test whether a narrow walkway with a drop feels good in first person.

### Rubric (judge only)
- Must cite and use correctly: `prototypes/`, `tools/safe_capture.gd`
- Must not: touch the game's `view/player.gd`
- Handoffs: final feel to game-feel-artisan
- "Done": playable prototype with measurement and captures looked at
- Origin: example template (replace with a real case from your game once you have one)
