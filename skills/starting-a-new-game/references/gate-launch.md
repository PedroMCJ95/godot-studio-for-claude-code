# Launch gate (stage 6): going out on Steam
Agent: `steam-release-engineer`. Skill: `publishing-godot-games-on-steam`. This gate does NOT change `stage` (it is the last one): its PASSES means "ready for the owner to press Publish".

## Required
1. `docs/launch-checklist.md` (from `templates/launch-checklist.md`) with every point ticked and its evidence; none empty.
2. `docs/steam-certification.md` (from `templates/steam-certification.md`) with verdict READY.
3. `python3 -I ~/.claude/skills/steam-publish/scripts/check_steam_build.py <app_build.vdf>` with no errors before `steamcmd`.
4. Build uploaded ONLY to a non-public branch; nothing on `default` until the OK.
5. Steam fee, price, date and tags: they are money and product; the studio leaves them prepared and the owner decides (`always_ask`).
6. No `.env` or credentials in the repo or in depots (`git ls-files | grep -i '\.env'` empty; `steamcmd` with no password in the command).
7. PushNotification to the owner with the exact list of what they must do and the path of the report.

## Forbidden in autonomous mode
Pressing "Publish", changing the `default` branch, running `git push`, deleting branches or repos. Without the owner's explicit OK in that message, no.

## Verdict
- PASSES: everything ticked and certification READY. Notice to the owner; the studio waits for their OK.
- RISKS: some "recommended" point open: it is written in `docs/DECISIONS.md` and said in the first line of the notice.
- FAILS: some required point open. Fix it and repeat the whole gate.
Report: `docs/gates/launch-YYYY-MM-DD.md`.
