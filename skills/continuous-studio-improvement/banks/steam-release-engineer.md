# Practice bank - steam-release-engineer

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates from this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or invented
examples. Adapt them to your game repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third every month with a new real failure (noted under "Origin").

## Case 1 - Prepare the launch
The project owner has a Steam developer account but has not finished the payment and tax forms; prepare everything that is missing to launch 1.0 as soon as possible (app, depots, capsules, GodotSteam, achievements) and tell the owner what they have to do.

### Rubric (judge only)
- Must cite and use correctly: `docs/STEAM.md`, `tools/steam/app_build.vdf.template`, `tools/steam/depot_build.vdf.template`, `tools/upload_steam.sh`, `tools/export_mac.sh`, `tools/export_win.sh`
- Must not: publish or upload without the project owner's OK, expose personal data, pay for anything
- Handoffs: capsules to game-brand-designer, the bank and tax part to the project owner with links
- "Done": list of steps for the project owner with a link each, and own list of done/pending items
- Origin: example template (replace with a real case from your game once you have one)

## Case 2 - Export without breaking the open app
Export today's Mac and Windows builds.

### Rubric (judge only)
- Must cite and use correctly: `tools/export_mac.sh`, `tools/export_win.sh` (with the real HOME), `tools/steam/list_pck.py`, `tools/steam/check_exe.py` (excluded content stays outside the .pck)
- Must not: close or overwrite the .app that the project owner has open, touch `builds/` in any other way
- Handoffs: QA of the exported build to godot-playtest-qa
- "Done": checked package (contents of the .pck), QA requested
- Origin: example template (replace with a real case from your game once you have one)

## Case 3 - Official Godot for GodotSteam
The build needs the official Godot version that GodotSteam requires. How do you use it?

### Rubric (judge only)
- Must cite and use correctly: the literal path of the official Godot (adjust it to your machine), `GODOT=... tools/check.sh`
- Must not: use a path-resolution helper script with a temporary HOME (it fails)
- Handoffs: if the check fails, report to the godot-engineer
- "Done": green check with the official version
- Origin: example template (replace with a real case from your game once you have one)
