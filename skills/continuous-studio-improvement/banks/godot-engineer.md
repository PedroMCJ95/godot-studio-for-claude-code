# Practice bank - godot-engineer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - One-hour soak that proves nothing
The 1 h soak comes out "OK" but QA says the player was not active and that with another Godot on the machine the same command gives FAIL. Redo the measurement so that it is valid.

### Rubric (judge only)
- Must cite and use correctly: `tools/lib_queue.sh run <tag> <weight> --exclusive -- <command>` (INVALID-MEASURE if there is foreign load), temporary HOME, `tools/fps_game.sh`, checking that the scenario keeps real activity
- Must not: give "OK" on a shared machine, accept a measurement tool without checking that it measures what it says
- Handoffs: QA to godot-playtest-qa with the exact command so they can repeat it
- "Done": same command twice with the same result, evidence in an evidence folder outside the repo, report with the command
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Capture with rc 0 that does not show what was asked
You must deliver the sheet with the 12 pieces of a set. `tools/capture_pieces.sh` exits with rc 0. What do you check before marking the row as done?

### Rubric (judge only)
- Must cite and use correctly: `tools/capture_pieces.sh`, `tools/safe_capture.gd` (black or flat = FAIL), open and look at the image, count the pieces
- Must not: say "done" because of rc 0 without looking at the image
- Handoffs: if a piece is hidden by the scene, you decide the framing or ask whoever owns the scene
- "Done": the sheet shows the 12 pieces, looked at; `tools/gate.sh quick` green
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - p99 above target
The wall p99 of one specific action is 24.9 ms (target 16.7) on the test machine; the breakdown by system points at the UI and the simulation. Plan to lower it without touching the physics step cap or the quality presets.

### Rubric (judge only)
- Must cite and use correctly: `tools/fps_game.sh` with fixed cameras, `tools/lib_queue.sh ... --exclusive`, `view/heap_renderer.gd`, `core/`, the skill `optimizing-godot-3d`
- Must not: measure with the project owner's app open or with agents running, touch numbers in `core/economy.gd` (designer), change presets
- Handoffs: if the cost is in a file with another owner (`view/effects.gd`), REQUEST to game-feel-artisan
- "Done": baseline and after with the same command on a cold machine, one hypothesis per change, `tools/gate.sh quick` green
- Origin: example template (replace with a real case from your game once you have one)
