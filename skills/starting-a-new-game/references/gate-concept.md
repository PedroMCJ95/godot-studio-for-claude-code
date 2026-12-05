# Gate 0 → 1: concept → design
Agent: `creative-director`. Deliverables: 3 concepts, the one chosen by the owner, pillars.

## Required
1. There are 3 one-pagers in `docs/concept/` (`ls docs/concept/*.md | wc -l` = 3 or more), each with a falsifiable design question and its main risk.
2. Each one-pager has its concept art: `ls docs/concept/*.png`, made with `~/.claude/bin/img-gen.sh` model schnell (never `dev`; no `-DEV-NONCOMMERCIAL` suffix), and looked at by the main thread.
3. The owner chose ONE: a line in `docs/DECISIONS.md` with date, chosen concept and source (the owner's message). Without that line, FAILS: choosing the concept is `new_product`, the studio does not decide alone.
4. `docs/pillars.md` exists from `templates/pillars.md`: 3-5 pillars, each with a measurable test and an anti-pillar (`grep -c '^| [0-9]' docs/pillars.md`).
5. Valid `project.yaml`: `stage: concept`, `platform.store: steam`, the 4 categories of `always_ask`.
6. The concept fits Godot + Steam only (no mobile, no own server) and does not copy the name or art of an existing game.

## Recommended
7. References with "what is taken and what is not" (≥ 2).
8. First design risk named: it will be the question of the first prototype.

## Verdict
- PASSES: every point met. Change `stage` to `design` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/concept-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
