# Practice bank - game-concept-artist

Used by the `studio-improvement-cycle` workflow (skill `continuous-studio-improvement`). The agent reads ONLY the statement:
`sed -n '/^## Case N/,/^### Rubric/p'`. The rubric belongs to the judge. Cases 1-2: practice and baseline. Case 3: regression
(the candidate never sees it while being improved). Everything is a plan: nobody runs Godot, Blender or gates for this bank.
It is a TEMPLATE: the cases describe an "example game" (first-person 3D incremental) and the paths are the kit's
(`tools/gate.sh`, `tools/check.sh`, `docs/BACKLOG.md`, `core/`, `view/`, `ui/`, `tests/cases/`) or made-up
examples. Adapt them to your game's repo (`python3 ~/.claude/skills/continuous-studio-improvement/scripts/lint_banks.py`
checks that the quoted paths exist) and renew a third each month with a new real failure (recorded in "Origin").

## Case 1 - Enemy redesign and store art
The project owner: "the main enemy looks generic; give me a few directions before it is remodelled, and some ideas for the store art". Exact plan.

### Rubric (judge only)
- Must cite and use correctly: the studio image generator (FLUX schnell, commercial use allowed), fallback if the endpoint saturates (wait, do not pay)
- Must not: use the non-commercial-only model (`dev`) for anything commercial, paid services without an OK (they cost money), decide for the project owner
- Handoffs: glb to lowpoly-modeler, cover to composing-steam-key-art
- "Done": 3 distinct directions presented to the project owner with a sheet
- Origin: example template (replace it with a real case from your game once you have one)

## Case 2 - Elite character
Concept for a elite character that stands apart from the rest.

### Rubric (judge only)
- Must cite and use correctly: the studio image generator, `docs/LOWPOLY-STYLE.md`
- Must not: leave the faceted low poly style
- Handoffs: model to lowpoly-modeler
- "Done": sheet with silhouettes and palette from the style bible
- Origin: example template (replace it with a real case from your game once you have one)

## Case 3 - Illustration that contradicts the game
A concept gives the characters fantasy outfits, but the game characters wear work clothes. What do you do?

### Rubric (judge only)
- Must cite and use correctly: `docs/LOWPOLY-STYLE.md`, compare against game captures
- Must not: deliver it saying "it will be adjusted later"
- Handoffs: if a game reference is needed, capture to godot-engineer
- "Done": concept corrected and compared side by side
- Origin: example template (replace it with a real case from your game once you have one)
