<!-- Structure inspired by claude-code-game-studios (MIT, Copyright (c) 2026 Donchitos). Original text, adapted to the studio. -->
# Prototype report: <name>
Owner: `game-prototyper`. Path: `docs/prototypes/<name>.md`. The code in `prototypes/<name>/` is disposable: it does not go into production, it is rewritten.

- Row: `<ROW>`   Date: `YYYY-MM-DD`   Time spent: `<h>`   Agreed cap: `<h>, <N> runs>`
- Mode: `A isolated scene | B variant behind a switch (--proto=<name>)`   Measured commit: `<sha>`
- Platform: `<chip (sysctl -n machdep.cpu.brand_string)> · <display Hz> · <driver> · <resolution>`. Windows and Steam Deck unmeasured: not extrapolable.
- Run count: `<passes> × (1 baseline + <variants>) + <references> = <N> ≤ <cap>` (warm-up = 1st second of each run, discarded).

## Falsifiable question
`<A question with a yes/no answer. E.g.: with 5,000 Jolt rigid bodies at 1920x1080, are the p99 of CPU work (first physics → end of draw) and of GPU ≤ 12 ms with 0 dropped frames (> 25 ms)? Metal caps at 60 fps: mean fps is not a criterion.>`

## Criterion (written and committed BEFORE the first measurement)
| Metric | How it is computed (single reading) | CONTINUE | PIVOT | KILL |
|---|---|---|---|---|
| | | `≤ X` | `(X, Y]` | `> Y` |
Bands with no gap or overlap, each boundary once (tested with one value at X and another at Y). If more is better: `≥ X · [Y, X) · < Y`.

## Method
What was built, fixture or starting scenario, tool (bot, probe, `tools/round2.sh`, `tools/trail.sh`, `tools/fps_*`), runs (seeds or dt 0.24/0.25/0.26), queue (`--exclusive` for timings), temporary HOME.
Command to reproduce: `<exact command>`

## Results (measured; median of 3 unless stated)
| Metric | Baseline | Variant | Δ | Band of the variant |
|---|---|---|---|---|
| | | | | CONTINUE / PIVOT / KILL |
Zero risk (mode B): off = HEAD `<YES/NO>` · `--proto=null` = HEAD `<YES/NO>` · switch case green `<YES/NO>` · no save keys or VERSION `<YES/NO>`.
Probe cost (mode A): `<µs per frame measured with Time.get_ticks_usec() and % of the budget>`.
Evidence: `docs/evidence/<ROW>/` (captures opened and looked at) and `<repo>-evidence/<ROW>/` (outputs). Discarded batches and why: `<path -discarded or "none">`.

## Verdict: CONTINUE / PIVOT / KILL / INCONCLUSIVE
Deciding datum: `<metric: value and the band it falls in>`. If any metric admits another reading, both with their number.
- If PIVOT: proposed variant and new question (a single pivot per concept).
- If KILL: what is learned, unmerged branch `<branch/sha>`, which alternative moves up.
- If INCONCLUSIVE: what is missing and the cheapest measurement that closes it.
- Owner playtest: `<command>` + script `docs/prototypes/<name>-owner-script.md`, or "not applicable".

## What is rewritten in production
`<list with an owner per row; nothing is copied as is>` → detail in `docs/prototypes/<name>-production-cost.md`.

## Findings that are worth keeping even if it is killed
`<what was learned about the game: bugs, inherited reds, non-comparable metrics>`
