# Practice bank - release-critic

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Release critique before publishing
Release critique of the candidate build before Steam: does it pass the MVP (>= 3/5 in every section)?

### Rubric (judge only)
- Must cite and use correctly: the skill `critiquing-games-before-release` and `~/.claude/skills/critiquing-games-before-release/references/rubric-and-template.md`, exported build
- Must not: decide price or AI disclosure (they belong to the project owner), give a score without a played session
- Handoffs: points to fix as rows to game-producer
- "Done": score out of 5 per section with evidence and a list of points
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Long 2-hour test
Prepare the long 2-hour test.

### Rubric (judge only)
- Must cite and use correctly: `~/.claude/skills/critiquing-games-before-release/references/session-protocol.md`, `tools/lib_queue.sh`
- Must not: run it with other Godot agents running
- Handoffs: bugs to their owners
- "Done": protocol with checkpoints
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Commercial section
Assess the commercial part (capsule, trailer, price).

### Rubric (judge only)
- Must cite and use correctly: `~/.claude/skills/critiquing-games-before-release/references/commercial.md`
- Must not: set the price
- Handoffs: capsule to game-brand-designer, price to the project owner
- "Done": score with comparables
- Origin: example template (replace it with a real case from your game once you have one)
