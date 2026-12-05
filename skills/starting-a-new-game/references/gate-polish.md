# Gate 5 → 6: polish → launch
Agents: `fun-reviewer`, `godot-playtest-qa`, `game-feel-artisan`, `game-sound-designer` (feel and sound), `steam-release-engineer`.

## Required
1. Complete `fun-reviewer` pass (first minutes, routes, rewards): serious findings closed, the rest in the backlog with a number.
2. `godot-playtest-qa`: verdict SHIP on the exported build, not on the editor.
3. Feel: frame strip of the 5 main actions in `docs/evidence/polish/`, looked at.
4. Performance: fps ≥ budget on the declared minimum PC and on Deck (`tools/fps_*`), with no agents running.
5. `bash tools/gate.sh closing` OK (plus the real-save step if the game's gate has one); `tools/clean_exit.sh` clean on the exported `.app`/exe.
6. Basic accessibility: text ≥ minimum size, measured contrast (≥ 4.5:1), full gamepad support.
7. Zero cut or overlapping texts at 16:9, 16:10, 21:9 (captures looked at).

## Recommended
8. Sound: mix without clipping, voice limit, music that does not tire in 30 min.
9. Final pass by `creative-director`: tone and texts.

## Verdict
- PASSES: every point met. Change `stage` to `launch` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/polish-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
