# Measuring the balance of a Godot incremental (instruments and readings)

Reference for `balance-analyst` (and for anyone measuring pace or economy). Paths are those of the repo kit; if the game has others, the
equivalent ones. The hard rules on machine, targets and report live in the agent; here, how each instrument is used.

## §1 Instruments (choose by the clock they measure)
| Instrument | Clock | Queue | HOME |
|---|---|---|---|
| `tools/curve.sh --without-old [balance args]` | simulated min (fixed dt) | takes its own slot (`queue_take`, weight 3; 6 with old) | temporary per run |
| `godot --headless --path <root> --script res://tests/balance.gd -- --seed-n=1 --dt=0.25 --profile=human …` | simulated min | `tools/lib_queue.sh run <label> 1 -- <wrapper.sh>` | wrapper with `HOME=$(mktemp -d)` |
| `tools/guided_driver.sh --measure …` | driver's game seconds | exclusive (`--measure` sets it) | its own temporary |
| `tools/studio/cheap_judge.sh <logs-folder>` | reads logs, no Godot | none | not applicable |
| Python over logs and `data/*.json` | derived | none | not applicable |

- Curve logs: `CURVE_KEEP_LOGS=<folder> tools/curve.sh …` leaves `1.log 2.log 3.log` = dt 0.24 / 0.25 / 0.26.
- Purchase log (measurement only, the CURVE comes out identical): `--purchase-log --purchases-window=A-B
  --purchases-span=5` → lines `PURCHASE min=… type=… id=… gold=… points=…`, `PURCHASES_WINDOW a-b min: …`
  every 5 min.
- The `quick_curve.py` of this skill (`tools/`) is a napkin model: never an absolute figure for the game.

## §2 What each measurement really says
- **"3 seeds" = one run (seed 1) with 3 dt values** (per the project's ADR on the curve gate with perturbations).
  Milestones: the MEDIAN decides; GAP (maximum gap between upgrades): the dt 0.25 run decides; a range > 6 min between dt values = step-sensitive. Say it that way.
- **Profile**: `human` decides. `tests/bot.gd` defaults to `old`: when calling `balance.gd` directly pass
  `--profile=human`. Inert hostiles (flag in `core/hostiles.gd`). `--with-saving`, `--with-saver`, `--with-faithful` inform;
  `curve.sh --profile=<p>` makes that profile DECIDE: only for measuring, and it is declared.
- **Seconds**: driver ≠ human ≠ wall clock. The driver is several times slower than the human: to convert to human,
  convert by % looted against the human curve and label it [D]; never a fixed factor.
- **Real price** = the one charged: the `PURCHASE … gold=… points=…` line of the log, `next_cost` of `core/tree.gd` or
  `hire_cost*` of `core/helpers.gd`. The JSON may not be what the game charges.
- **Truncated gap** (reaches the end of the window or of a cut-short run): `truncated=1` and the time until the next real
  novelty if there is one. A "DOES NOT COME OUT" on a truncated gap is worthless.
- **Filtered probe** ("while the situation lasts") measures a ceiling. For a niche: seconds per episode (≥ 10-15 s) and a full-run
  A/B (`curve.sh` with and without the behaviour's flag).
- **Reproducibility before comparing**: the same command twice gives the same result
  (`tools/guided_driver.sh --compare a.jsonl b.jsonl`); if not, the difference is noise.
- **Clashing targets**: removing jams raises the gold and takes the curve out of its band. If two targets clash with numbers
  already measured, 2 lines with the figures and to the director before spending Godot.

## §3 Extract without dumping
From the output file, only `grep`/`sed -n`:
`grep -h -e '^CURVE seed=' -e 'GAP gap' -e '^PURCHASES_WINDOW' -e '^INCOME_WAIT'
-e '^CONTRIBUTIONS' <folder>/2.log`, and `PURCHASE min=` of the stretch ±2 min with `awk`.
Per gap of `GAP gap`: start, duration, % of the remaining resource, type that closes it.

## §4 Before/after between two SHAs
1. `git worktree add --detach .claude/worktrees/analyst-<row>-<sha> <sha>` per SHA (never a copy of the repo into the scratchpad).
2. Inside it, through a wrapper with a temporary HOME: `tools/ensure_import.sh` before measuring.
3. Same command, same dt values, same profile in both; output to a file with the SHA in its name.
4. `git worktree remove .claude/worktrees/analyst-<row>-<sha>` as soon as it finishes; if it says "locked", `git worktree
   unlock` and `remove` (a forgotten worktree is ~2 GB).

## §5 Streamer judges with bot data
`tools/studio/cheap_judge.sh <logs-folder>` reads GAP, THIRDS, PEAKS, INCOME_WAIT, milestones… and compares them with
`tools/studio/judge_thresholds.tsv`. With bot data it only gives a lower bound or NO-DATA, never "passes": the exit
judgement comes from the exported build.
