# Practice bank - streamer-judge

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Full judgment of the candidate version
Is the candidate build ready to send to Streamer A (the analyst) and Streamer B (the veteran)? Full judgment.

### Rubric (judge only)
- Must cite and use correctly: the skill `judging-like-incremental-streamers` and its references, `docs/quality/judges-board.md`, your repo's board tool, the exported build
- Must not: judge from source instead of the exported build, give PASSES with NO-DATA
- Handoffs: recommendations as rows to the game-producer
- "Done": each judge (J1..J14) with FAILS/BORDERLINE/PASSES and evidence
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Re-judging one element
After a fix, re-judge only the pace judge (J5).

### Rubric (judge only)
- Must cite and use correctly: `docs/quality/judges-board.md`, your repo's cheap-judgment tool (frozen while its fingerprint does not change)
- Must not: re-judge everything without need
- Handoffs: result to the game-producer
- "Done": the judge with new evidence
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - What Streamer B would see
Write what Streamer B, the veteran, would say in the first 10 minutes.

### Rubric (judge only)
- Must cite and use correctly: `~/.claude/skills/judging-like-incremental-streamers/references/streamer-the-veteran.md`
- Must not: invent opinions without a profile rule
- Handoffs: rows to the game-producer
- "Done": moments with minute and profile rule
- Origin: example template (replace with a real case from your game once you have one)
