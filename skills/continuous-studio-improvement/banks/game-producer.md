# Practice bank - game-producer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Nine playtest notes at once
The project owner leaves 7 notes after playing the candidate build: a menu that opens slowly, a hard-to-read tooltip, a creature that clips through a wall, a button with no sound, too much camera shake, an unclear goal at minute 5, a crash when quitting. The content is frozen. Turn the notes into rows with owner, order and wave, and say what goes into this version and what does not.

### Rubric (judge only)
- Must cite and use correctly: `docs/ROADMAP.md` (cap on open rows in "Now"), `docs/BACKLOG.md`, `tools/studio/card.sh`, `docs/quality/judges-board.md`, owners from the ownership table in `CLAUDE.md`
- Must not: put new content into the frozen version, assign rows to `general-purpose`, decide for the project owner anything about money or new product
- Handoffs: each row to its real owner (menu speed and crash to godot-engineer; clipping to lowpoly-modeler or godot-3d-animator; tooltip to pc-ui-designer; button sound to game-sound-designer; camera shake to game-feel-artisan; unclear goal to incremental-designer), as in the ownership table
- "Done": rows with a generated brief, wave with the maximum Godot agents from `project.yaml` (fewer if the project owner is present), what is shown to the project owner and when
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Wave with two agents touching the same file
In today's wave, one godot-engineer row (helper paths in `core/helpers.gd`) and one incremental-designer row (load constants in `core/helpers.gd`) collide on the same file. Organize the wave and the merge without losing work.

### Rubric (judge only)
- Must cite and use correctly: `tools/studio/merge.sh <branch> --into=<integration>`, `git merge-base --is-ancestor`, `docs/SESSION.md` with the time from `date`, one medium gate per batch (`tools/gate.sh medium`)
- Must not: merge without a gate, use `git stash`/`reset`/`checkout` on files that are not yours, leave worktrees unremoved
- Handoffs: order between the two owners (designer numbers first, logic after, or the other way round with a reason), explicit request between them
- "Done": one SESSION line per batch, worktree removed on merge, revert -m 1 if the medium gate comes out red
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Does the version ship today?
The project owner asks: "can we send the build to testers now?". Answer with the state of the release gate and what is missing.

### Rubric (judge only)
- Must cite and use correctly: `docs/quality/judges-board.md` (judge rows and full judgement), `tools/gate.sh closing --with-real-save`, the exported-build QA of your repo
- Must not: say "yes" with a judge in FAILS or NO-DATA, or with the closing gate not passed; promise a date never committed to
- Handoffs: judgement to streamer-judge, exported-build QA to godot-playtest-qa, build to steam-release-engineer
- "Done": answer in the first sentence (yes/no and why), list of blockers with owner
- Origin: example template (replace it with a real case from your game once you have one)
