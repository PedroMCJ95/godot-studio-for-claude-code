# Practice bank - game-sound-designer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Intermittent echo
The echo measurement of the audio probe fails in one of two runs (yours came out OK). Decide whether it is fixed.

### Rubric (judge only)
- Must cite and use correctly: `tools/audio_probe.sh`, `tools/audio_long_probe.sh`, repeat the measurement, `tools/lib_queue.sh ... --exclusive`, temporary HOME
- Must not: say "OK" after a single green run
- Handoffs: if the failure comes from low fps, REQUEST to godot-engineer
- "Done": N identical runs, intermittence explained or "cause not established"
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Repetitive pickup sound and saturation
The resource pickup sound is repetitive and saturates when many fall at once; in addition, there is no sound when a delivery completes.

### Rubric (judge only)
- Must cite and use correctly: `autoload/audio.gd`, `assets/audio/`, `tools/gen_sounds.py`, `tools/mix_probe.sh`
- Must not: touch `view/effects.gd` (artisan), add third-party audio without a recorded license
- Handoffs: when it sounds (the event) is coordinated with game-feel-artisan
- "Done": variation and voice cap measured, level without saturation, listening described
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Sound for a growing effect
A suction effect with a spiral animation needs its sound, which must grow with the power.

### Rubric (judge only)
- Must cite and use correctly: `tools/gen_sounds.py`, `tools/audio_probe.sh`, `autoload/audio.gd`
- Must not: change the effect animation
- Handoffs: presentation to game-feel-artisan
- "Done": probe green, level in the mix measured
- Origin: example template (replace with a real case from your game once you have one)
