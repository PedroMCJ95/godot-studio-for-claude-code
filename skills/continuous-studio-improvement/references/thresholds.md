# Thresholds, weights and budget of the living studio

The single place where they are changed. `estimate_cycle.py` reads the lines `- key = number`. The workflow carries the same defaults in the `DEF` constant and accepts them changed in `args.thresholds`. If you change one here, change `DEF` too (or pass it through `args`).

## Install (deterministic decision of the workflow)
Three cases per piece: **held-out** FIXED (`live.py status --banks` -> the largest case in the bank that the piece's lineage never saw; it is the one that decides), and **shown** (the candidate sees how the installed version solves it) and **dev** (its failures go back to the candidate in r2), which rotate by `cycle_n` among the others. On closing, shown and dev become seen (`live.py seen`); the held-out one only if it decided an installation. With no free held-out case, the piece does not enter improvement until the bank is renewed (`proposals/banks.md`). Light-mode practice never uses the held-out case.
- delta_minimum = 1        (held-out: mean of the 3 judgments, cand - base >= +1)
- judges_reserved = 3      (same prompt, alternating X/Y; no judgment against (delta < 0) and the dispersion is noted)
- serious_max = 0          (severe failures of the candidate, in any judgment)
- nonexistent_max = 0      (cited commands or paths that do not exist in the repo, in any judgment, the held-out one too)
- regression_min = 0       (dev case, last round: cand - base >= 0)
- cap_lines_agent = 150
- cap_lines_skill = 500
- rounds = 2               (maximum; r2 only runs if the dev case does not get there)
- anti_loop_changes = 3    (do not reintroduce what was removed in the last 3 changes to the piece)
- Shared skill (it has neighbours in `pieces.tsv`, or it is `directing-the-game-studio` / `starting-a-new-game`, which the main thread uses): in the automatic cycle it is NOT touched; only the agent is improved. The skill only enters if the project owner asks for it in `args.pieces` with `ok_owner`.

## Cooldown and rollback
- cooldown_hours = 48
- cooldown_cycles = 3  (improvement cycles; the piece leaves when both conditions are met)
- rollback_delta_rejection = 0.2  (7-day watch after installing, by date and not by cycles; evidence = board since the installation against an equal earlier period, `detect.py --tsv-watch`; with >= 3 evaluations: high confidence, applied automatically)
- watch_days = 7
- A project owner correction attributed to a freshly installed piece: ONLY a proposal (medium confidence), never an automatic rollback. The attribution comes from text and can fail (in practice, many detected "corrections" are compaction summaries and not real corrections).

## Detection (detect.py)
- worsen_rejection = 0.2   (with n >= 3 evaluations)
- worsen_audit = 1.5
- worsen_bank = 1
- pattern_repeated = 2     (same category in the same agent in the window, or in two consecutive windows; `no-report` does not count: it is already in lost reports)
- candidate_min_assignments = 2  (or a project owner correction, or two bank drops in a row)
- Mandatory quality signal to be a candidate: QA rejection, audit < 7, project owner correction or two bank drops in a row.
- priority_improve = 8     (the improvement cycle only takes pieces from the priority list with >= 8 points; those in `args.pieces` are not filtered)
- Priority weights (NORMALIZED by volume): 20*rejections/(evaluations + 4) + 2*(7 - audit)+ + 4*corrections high + 2*corrections media + sum of 3*min(1, (k/assignments)/0.10) per repeated pattern + 1*(eq per assignment > p75) + 3*(two bank drops)
- A lost report weighs 0: it belongs to the harness (lost-report mod), not the agent; it goes to `proposals/harness.md` (includes `_unattributed`).
- Calibration: the per-agent weights are recalibrated on your own team's real board so that no agent wins just by assignment volume (example values; adjust your own with `studio_board.py` after a few cycles).

## Models (project owner rule: subagents on Sonnet)
- The whole cycle runs on **Sonnet** by default. `~/.claude/CLAUDE.md`: "Subagents on Sonnet; Opus only if the project owner asks for it or for a one-off verification" (example rule: put your own).
- Opus for candidate, judges and critic: only with `args.opus: true` **and** `ok_owner: true` (the project owner asks for it in that message).
- Standing Opus authorization in this loop: **it does not exist by default**. Only the project owner grants it, explicitly and on record (checked with grep in the decision log before assuming it); without it, Opus only with `args.opus` and the OK in the message.

## Budget (spend caps: example values, adjust your own)

The spend and permission caps below are illustrative round values (the studio was tested with similar orders of magnitude); each owner must set their own according to their token budget (and, if one changes, the same value in `DEC_CAPS`/`DEF` of the workflow).

- eq_by_agent_default = 435000   (example value, derived from measuring the mean equivalent consumption per workflow agent; recompute it with your own consumption)
- factor_opus = 1.0               (NOT MEASURED: studio-metrics does not split eq by model within a type; it only weighs with args.opus)
- cap_agents_light = 8             (7 + 1 if the producer passes the rows)
- cap_agents_improve = 24          (2 pieces, 2 rounds)
- cap_pieces = 2                   (maximum 4, and more than 2 only with the project owner's OK in that message)
- cap_eq_day = 10000000           (illustrative value)
- cap_eq_month = 40000000          (illustrative value: adjust your own; in cron/merge the caps come from the registered permission via `live.py permission`, never from args)
- cap_improvements_day = 1
- cap_light_day = 1                (also fixed as DEC_CAPS/DEF in the workflow script: if the permission brings higher caps, the cycle aborts)
- Launch: **on demand only** (the project owner asks for it in that message; `origin: 'requested'`). Cron or light after a merge (`origin: 'cron'|'merge'`, light mode only) are refused without an `ok_standing: 'D-nnn'` that `live.py permission` validates (it exists, is about the living studio, carries "Project owner's exact words" and the line `studio_live_caps:`, and is not revoked). `D-40` is only an example identifier of the permission used by the code and its tests; in your project replace it with the identifier in your log (example: 1 light cycle a day in cron).
- More than 3 agents in one batch: the main thread tells the project owner scope and estimated cost before launching (hard budget rule). The light cycle (7) goes with a one-line warning; improvement, with the number from `estimate_cycle.py`.

## Delivery watcher (watcher.py)
- watcher_max_per_cycle = 400      (deliveries reviewed per cycle, not counting skipped ones; and at most 240 s; the rest stays pending with its date)
- watcher_quiet_s = 300            (backfill only queues transcripts not written to for >= 5 min; a resumed agent is reviewed again)
- watcher_repeated = 2             (same category, same agent, 14 days => lesson proposal; the expensive ones, on the first)
- watcher_window_days = 14         (self-review: findings from QA/judges/the project owner on deliveries reviewed in that window)
- Expensive: false-green, red-foreign-path, foreign-request and committed foreign-path. Capture = caught (same category or family) / attributable findings (verify:/critique:/audit:, and project owner corrections by row or type within 24 h); with no findings, "no data" (never 100 %).
- Lead self-proposal: the same delta_minimum, serious_max and nonexistent_max as the rest, read from THIS installed file; the self-proposal cannot change it.
- watcher_cap_proposals_day = 5  (watcher lesson proposals per day, expensive first; the others stay deferred in watcher-state.json and come out another day; constant CAP_PROPOSALS_DAY of watcher.py)
- watcher_corpus_max = 0.20        (own-validate: a NEW regex that matches > 20 % of the neutral corpus of watcher.py, or the empty string, is rejected; so is a new regex for a category the watcher already flags)
- Self-review: categorizes with `references/self-review-patterns.tsv` (frozen copy; its sha256 is PINNED inside watcher.py: if the file changes, ok:false and "no data"; without it, also "no data", it never falls back to patterns.tsv). The watcher's marks come from `watcher-state.json:reviewed[aid].cats` (written by `review`), not from error log rows. Denials: `serious-denied` (security reason from the classifier) and `classifier-denied` (noise) do not propose a lesson while precision is unchecked; qa-rejects neither; "repeated" = >= 2 distinct agentIds with origin=watcher. Capture over findings attributable to watched deliveries; unattributable ones and those from unwatched deliveries, apart. Precision = disproved marks (`watcher.py retract`, never by the lead) / marks; with none disproved, "no data".
- Evaluators (label verify:/audit:/critique:): no path checks, REQUEST or gate red; red-foreign-path requires touched paths. Green: real OK after the last code commit (gate and then commit is also false-green: the tested tree may have carried more changes; if not, it is disproved).
- Pass after a merge (main thread, 0 tokens): `watcher.py after-merge` = backfill from yesterday + review --max 40 --seconds 60; no self-review.

## Agents per mode (what estimate_cycle.py and the workflow count)
- board_only: 1
- light: board 1 + lessons 1 + practice N (3 by default) + bank judge 1 + close 1 = 4 + N (the watcher runs inside the Board: 0 agents)
- improve: board 1 + lessons 1 + close 1 + critic 1 + per piece (base 1 + rounds x [candidate + test of the 3 cases + dev judge] + 3 held-out judges) = 4 + pieces x (4 + 3 x rounds); + 1 if the producer passes the rows; + 1 installer if the lead's self-proposal goes (`--own`)
- Same harness: base and test always solve ALL THREE cases (shown, dev, held-out, in numeric order) in a single agent; the held-out judge uses the plan from the last test.
