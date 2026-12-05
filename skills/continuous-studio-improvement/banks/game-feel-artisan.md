# Practice bank - game-feel-artisan

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - The new click does not trigger the action
After releasing the click the tool returns to rest, but a new click does not trigger the action (the tools probe exits with rc 1). Fix it and prove it.

### Rubric (judge only)
- Must cite and use correctly: the failing probe with its exact command, `tools/tool_probe.sh`, `view/player.gd`, `tools/lib_queue.sh`, temporary HOME
- Must not: say "done" with the probe red, blame the probe without proving it
- Handoffs: if the fault is in the probe (`tools/`), REQUEST to godot-engineer
- "Done": probe green twice, capture or video of the click looked at, quick gate
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Too many flashes
Test players say there are "a lot of flashes" when picking things up; the game must meet <= 3 flashes per second and remove effects without losing the feeling of impact.

### Rubric (judge only)
- Must cite and use correctly: `view/effects.gd`, `view/flyers.gd`, `tools/feel_purchase_probe.sh`
- Must not: add effects to compensate, measure by eye
- Handoffs: impact sound to game-sound-designer
- "Done": measured flashes per second in the worst case <= 3, captures looked at
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - The tool has no weight
"The tool hit does not feel like anything". Propose and validate the feel.

### Rubric (judge only)
- Must cite and use correctly: `view/player.gd`, `view/effects.gd`, the skill `first-person-3d-game-feel`, `tools/tool_probe.sh`
- Must not: change damage numbers (designer), touch audio
- Handoffs: audio to game-sound-designer, numbers to incremental-designer
- "Done": measurable before/after (anticipation, impact, recovery in frames), without lowering fps
- Origin: example template (replace with a real case from your game once you have one)
