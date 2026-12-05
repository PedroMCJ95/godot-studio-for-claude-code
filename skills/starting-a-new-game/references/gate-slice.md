# Gate 3 → 4: vertical slice → production
Agents: `game-producer` (report), `fun-reviewer` and `godot-playtest-qa` (read only). Deliverable: a playable piece at product quality.

## Required
1. `docs/reports/slice-*.md` from `templates/slice-report.md`, quality table complete.
2. `bash tools/gate.sh closing` OK on the slice branch.
3. `fun-reviewer` report in `docs/audit/fun*.md`: first 15 minutes played and measured, dead time with a number.
4. `godot-playtest-qa`: verdict SHIP (0 hangs, 0 SCRIPT ERROR in a long bot session).
5. Captures of the final style in `docs/evidence/slice/`, looked at: the faceted low poly style matches the bible.
6. Performance measured with fixed cameras: fps ≥ the ADR budget (`tools/fps_*`, with no agents running).
7. Production backlog in `docs/BACKLOG.md`: rows with owner, type and falsifiable goal; estimated cost of the waves stated in the report.

## Recommended
8. Save tested with a version migration.
9. Gamepad walked through end to end (focus and glyphs).

## Verdict
- PASSES: every point met. Change `stage` to `production` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/slice-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
