# Practice bank - lowpoly-modeler

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Readable limbs with the same rig
A hero creature model has limbs that read as "a fan of 3-4 flat slats" and at 50 m they are a tiny wedge. Redo the limbs keeping the rig.

### Rubric (judge only)
- Must cite and use correctly: `~/.claude/skills/modeling-faceted-lowpoly/tools/lowpoly_auditor.py`, `~/.claude/skills/modeling-faceted-lowpoly/tools/lowpoly_preview.py`, `~/.claude/skills/modeling-faceted-lowpoly/tools/comparison_sheet.sh`, the piece script in `tools/blender/lowpoly/`, `tools/lib_queue.sh` for renders
- Must not: change bones or actions the creature view uses, Cycles render outside the queue
- Handoffs: integration to godot-3d-animator
- "Done": auditor 0 errors, sheet at 50 m looked at, same bones
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Low poly street lamp
Model a faceted street lamp for a town square.

### Rubric (judge only)
- Must cite and use correctly: `docs/LOWPOLY-STYLE.md` (tokens and tri caps), `~/.claude/skills/modeling-faceted-lowpoly/tools/facet.py`, `assets/models/lowpoly/`
- Must not: pick colors outside the tokens, textures
- Handoffs: placement in the scene to godot-engineer
- "Done": glb with vertex color, auditor green, preview looked at
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - White vertex color in Godot
"Vertex color comes out white in Godot". Diagnose.

### Rubric (judge only)
- Must cite and use correctly: `~/.claude/skills/modeling-faceted-lowpoly/references/` (paid-for traps), `~/.claude/skills/modeling-faceted-lowpoly/tools/lowpoly_auditor.py`
- Must not: try blindly in Godot without auditing the glb
- Handoffs: scene material to godot-engineer if the fault is there
- "Done": cause demonstrated with the auditor
- Origin: example template (replace it with a real case from your game once you have one)

## Case 4 - Redesign that breaks shape tests
You redo a creature (slimmer: the flank goes from 3.10 m to 0.80 m) keeping the bones. Your auditor gives 0 errors and the sheet at 50 m looks fine. What do you check before delivering so the animator integration does not go red?

### Rubric (judge only)
- Must cite and use correctly: `tests/cases/` (grep for the numbers and names of the piece, cross-checked against the new box), a tool that measures the model box, the piece script in `tools/blender/lowpoly/`, `~/.claude/skills/modeling-faceted-lowpoly/tools/lowpoly_auditor.py`
- Must not: edit `tests/` (it belongs to godot-engineer), deliver without flagging the thresholds that change
- Handoffs: REQUEST to godot-engineer BEFORE integrating (case, old->new threshold, reason); integration to godot-3d-animator
- "Done": list of affected test cases and their REQUEST, auditor 0 errors, sheet looked at
- Origin: example template (replace it with a real case from your game once you have one)
