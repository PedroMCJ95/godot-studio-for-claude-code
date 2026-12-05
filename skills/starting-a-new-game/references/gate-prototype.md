# Gate 2 → 3: prototype → vertical slice
Agent: `game-prototyper` (measures); the main thread or another agent passes the gate. Deliverable: a report with a measured verdict. Modes, measurement and traps: `prototyping.md`. A prototype inside a game already in production does not pass this gate (it does not change `stage`): `tools/gate.sh quick` and the main thread's review are enough.

## Required
1. `docs/prototypes/<name>.md` from `templates/prototype-report.md` with a falsifiable question, **a criterion per metric dated before the first measurement** (`git log --format=%ci -- docs/prototypes/<name>.md | tail -1` against the date of the first measurement output) and a "measured" table with baseline and variant, no empty cells.
2. Recomputable criterion: each metric with contiguous CONTINUE/PIVOT/KILL bands in its direction (less is better `≤ X · (X, Y] · > Y`; more is better `≥ X · [Y, X) · < Y`), no gap or overlap (whoever passes the gate tests a value at each boundary); run count `passes × (baseline + variants) + references` ≤ cap and reconciled with the logs in `<repo>-evidence/<ROW>/` (`ls | wc -l`); platform line (chip, Hz, driver, resolution, "Windows and Deck unmeasured"). Performance on Metal: p99 of CPU/GPU work in ms + dropped frames, never "mean fps ≥ 60" nor "frames > 16.7 ms" (they saturate at the 60 cap).
3. Baseline measured by the agent with the same method, fixture and commit as the variant (not a figure from another tool).
4. Evidence: bot/probe output in `<repo>-evidence/<ROW>/` and a capture in `docs/evidence/<ROW>/`, opened and looked at by whoever passes the gate (the agent's report is not enough). A parse is not an execution.
5. One-word verdict (CONTINUE / PIVOT / KILL / INCONCLUSIVE) that comes from reading the table **literally** against the criterion. Whoever passes the gate recomputes it; if it comes out different, the recomputed one wins and it is noted.
6. If KILL or PIVOT: the owner decides (`new_product`). PushNotification with the data and a proposal; without their line in `docs/DECISIONS.md` nothing advances and nothing is thrown away. With an approved PIVOT the stage is repeated with the new question (a single PIVOT per concept).
7. Only with CONTINUE: the code in `prototypes/` is NOT copied into production; `docs/prototypes/<name>-production-cost.md` or an ADR says what is rewritten and which owner.
8. `bash tools/gate.sh medium` OK.

## Recommended
9. A second prototype if the first risk passed with a margin < 20 % of the threshold.
10. Prototype time within the agreed cap (handoffs ≤ 60 min).
11. Owner playtest done with the script `docs/prototypes/<name>-owner-script.md` when the question is about fun.

## Verdict
- PASSES: every point met. Change `stage` to `slice` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/prototype-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
