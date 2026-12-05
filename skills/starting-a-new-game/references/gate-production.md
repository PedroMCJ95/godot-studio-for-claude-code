# Gate 4 → 5: production → polish
Agents: `game-producer` (status), `godot-playtest-qa` and `balance-analyst` (read only). Production runs with `directing-the-game-studio`; this gate decides when to stop adding.

## Required
1. All rows of `docs/BACKLOG.md` marked "in" are closed with their evidence by type (`bash tools/studio/row_done.sh <row> <type>`).
2. Complete content: no "TODO", placeholders or cube art (`grep -rniE 'TODO|placeholder' core view ui data docs/DESIGN.md | wc -l` reviewed one by one).
3. Curve or bot on 3 seeds inside the band and with no plateau (`balance-analyst`).
4. `bash tools/gate.sh closing` OK; `docs/STATUS.md` up to date and under 40 KB.
5. Save: loads with a copy of the real one and migration from the previous version.
6. Content freeze: list of what stays out (v2) in `docs/DESIGN.md` §7 and a record in `docs/DECISIONS.md`.

## Recommended
7. ADRs up to date; fps budget met.
8. Texts/languages complete, parity between the declared languages if more than one is declared.

## Verdict
- PASSES: every point met. Change `stage` to `polish` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/production-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
