# Practice bank - pc-ui-designer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - New logo and cut-off texts
Put the new logo (SVG) in the menu and title screen, and fix cut-off texts in the tree at 1280x800 with a gamepad.

### Rubric (judge only)
- Must cite and use correctly: `ui/`, `data/texts/`, `tools/capture_menus.sh`, `tools/capture_gamepad.sh`, `tools/capture_new_tree.sh`
- Must not: redo the logo (it belongs to the game-brand-designer), scroll in panels, buttons stuck together
- Handoffs: if a logo variant is missing, REQUEST to game-brand-designer
- "Done": captures at 1280x800 and 1920x1080 looked at, gamepad focus visible, nothing cut off
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Text that does not fit in English
The English texts in the tree overflow the button. Fix it for all languages.

### Rubric (judge only)
- Must cite and use correctly: `data/texts/`, `tools/texts_ui.py`, `tools/texts_gamepad.py`, `tools/capture_new_tree.sh`
- Must not: truncate with "..." without saying so, lower the font below legible size
- Handoffs: if design must change the text, proposal to the creative-director
- "Done": capture per language looked at, buttons with breathing room
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Guide HUD on screen
The guide HUD covers the main resource at the start. Redo it without losing the guide.

### Rubric (judge only)
- Must cite and use correctly: `ui/`, `tools/capture_hud.sh`, `tools/safe_capture.gd`
- Must not: touch `view/` (scene) without its owner
- Handoffs: scene changes to godot-engineer
- "Done": before/after captures looked at, legible contrast
- Origin: example template (replace with a real case from your game once you have one)
