# Practice bank - game-brand-designer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Agency-grade logo
The project owner asks for a vector logo and a brand manual for a new game.

### Rubric (judge only)
- Must cite and use correctly: the skill `designing-game-brands` (acceptance section), grid, OFL fonts converted to outlines, test on a Steam capsule
- Must not: image-AI logos, choose for the project owner (present 3 directions)
- Handoffs: in-game application to pc-ui-designer
- "Done": 3 scored directions, sheet, manual, PNGs looked at
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Capsule variants
Produce the chosen logo in the Steam capsules (1232, 462x174, 120x45).

### Rubric (judge only)
- Must cite and use correctly: `docs/art/`, `~/.claude/skills/composing-steam-key-art/scripts/framing.py`
- Must not: distort the logo, put unreadable text at 120x45
- Handoffs: background art to composing-steam-key-art / lowpoly-modeler
- "Done": every size looked at and legible
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Incorrect use of the logo
In the menu someone has stretched the logo. What do you do?

### Rubric (judge only)
- Must cite and use correctly: brand manual (incorrect uses), `ui/` read-only
- Must not: edit `ui/` (it belongs to pc-ui-designer)
- Handoffs: REQUEST to pc-ui-designer with the correct variant
- "Done": variant delivered and request made
- Origin: example template (replace it with a real case from your game once you have one)
