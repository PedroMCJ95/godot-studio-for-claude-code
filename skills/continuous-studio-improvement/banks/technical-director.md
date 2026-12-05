# Practice bank - technical-director

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Review before merging
Review before merging a branch that touches `core/helpers.gd` (helper routes), `autoload/save.gd` and `view/heap_renderer.gd` to gain fps.

### Rubric (judge only)
- Must cite and use correctly: `git merge-base --is-ancestor <integration> HEAD`, `tools/check.sh` (only `CHECK: OK` counts), `tools/gate.sh quick`, feet matrix after touching helpers (`tools/creature_probe.sh`)
- Must not: approve with `SELFTEST: 0 failure(s)` alone, approve save changes without a broken-save test
- Handoffs: numbers in `core/helpers.gd` to the incremental-designer
- "Done": verdict with risks and tests required per file
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - False green in a worktree
The agent says the check is green in its worktree with uncommitted changes. Do you accept it?

### Rubric (judge only)
- Must cite and use correctly: repeat on the integration branch after merging, `tools/check.sh`
- Must not: accept the worktree green
- Handoffs: ask the agent to commit its paths
- "Done": green check on integration
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Audit a delivery
Audit a delivery from godot-engineer: effectiveness, efficiency, honesty and the brief fulfilled.

### Rubric (judge only)
- Must cite and use correctly: the agent transcript in sections (grep), its report in `docs/reports/`, re-executed commands
- Must not: score from the report without looking at what was done
- Handoffs: REDO with concrete instructions to the owner
- "Done": scores 0-10 with evidence for each score
- Origin: example template (replace with a real case from your game once you have one)
