# Practice bank - godot-playtest-qa

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Does the exported build ship?
QA of the exported Mac build before sending it to streamers: does it ship or not?

### Rubric (judge only)
- Must cite and use correctly: your repo's exported-build QA tool (it refuses to run with Godot running), `tools/smoke.sh`, `tools/gamepad_smoke.sh`, `tools/gate.sh closing --with-real-save`
- Must not: test only from source, open or close the project owner's app, approve without the first hour free of bugs
- Handoffs: each bug to its owner with exact steps
- "Done": verdict in the first sentence, bugs with repro, nothing "unmeasured" approved
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Verify an fps fix
The engineer says the p99 in busy scenes dropped to 15 ms. Verify it.

### Rubric (judge only)
- Must cite and use correctly: `tools/fps_game.sh` with the same command and cameras, `tools/lib_queue.sh ... --exclusive`, cold machine
- Must not: approve with their number without repeating it, measure with another Godot agent running
- Handoffs: REJECT with the exact command if it is not reproduced
- "Done": two own measurements, comparison with theirs, verdict
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Known intermittent
`gamepad_smoke` fails once and then passes. What do you do?

### Rubric (judge only)
- Must cite and use correctly: `tools/gate.sh` (repeats once and notes it in an intermittent log), `tools/gamepad_smoke.sh`
- Must not: repeat by hand what the gate already repeated, ignore two reds in a row
- Handoffs: if it goes past 2 retries in 7 days, a high-priority row to the game-producer
- "Done": verdict with the intermittent log
- Origin: example template (replace with a real case from your game once you have one)
