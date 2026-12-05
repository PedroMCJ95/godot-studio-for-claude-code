---
name: continuous-studio-improvement
description: >-
  Use when the game studio's own agents and skills (not the game) need measuring, practice or improvement:
  "improve the studio", "keep the studio alive", "how is the team doing?", "which agent fails the most",
  "review the latest deliveries", "what mistakes has the team made", "make the team learn from this",
  "undo the last change to agent X", or when the project owner asks for a studio-improvement cycle
  (only on demand; cron or after-merge runs need a recorded D- with daily and monthly caps).
---

# Continuously improving the studio ("living studio")

A loop that measures the team with real data, puts it to practice, turns failures into lessons and improves profiles with
a blind test before installing. Basis: the method that worked in the first version (baseline -> candidate -> blind test -> judge
-> round 2 -> critic -> installation with a backup), hardened against Goodhart (a fixed held-out case the lineage never saw, 3 judges with none against),
loops, attribution noise and overspending. Everything runs on Sonnet unless the project owner asks for Opus in that message.
Owner of this skill: the `studio-improvement-lead` agent. The main thread launches it (subagents do not launch workflows).
It includes the **delivery watcher**: a SubagentStop hook logs every delivery in a queue; every cycle (and on demand)
`watcher.py` reviews it by a separate route, logs the mistakes in an error log, proposes lessons and reviews itself against what
QA, judges or the project owner found afterwards. Always on only if the project owner records a standing permission (in the examples, `D-40`, with its caps); in that mode it does not slow
anyone down: it only reads and writes under `~/.claude/studio-live/`, with no extra agents. So that the team does not learn 48 h late, the main thread
also runs `watcher.py after-merge` after every merge (backfill + review --max 40 --seconds 60; scripts, 0 tokens, rc 0).

## 1. Pieces
| Path | What it is |
|---|---|
| `scripts/studio_board.py` | Dashboard per agent (TSV) + events (ids, no text). ~40 s with 7 days of transcripts. |
| `scripts/detect.py` | Worsening agents, repeated patterns, role gaps, broken handoffs, contradictions, rollback, priority, lint. |
| `scripts/estimate_cycle.py` | Expected agents and eq per mode (live mean from studio-metrics). |
| `scripts/live.py` | Durable state: lock, cursor, spend, bank notes, cooldowns, rotation, seen/held-out cases (`status --banks`, `seen`), the D- permission (`permission`) and the checkout to use (`repo`). |
| `scripts/install_piece.py` | prepare / validate / install / undo / list. The only way to touch `~/.claude/agents` and `skills`. |
| `scripts/watcher_hook.py` | SubagentStop hook: one line per delivery in `studio-live/queue-review.tsv` (< 1 s, never blocks or prints, does not open the transcript). |
| `scripts/watcher.py` | Watcher: `backfill` (safety net in case the hook does not fire), `review`, `after-merge`, `self-review`, `retract`, `own-validate`, `stamps`. |
| `scripts/lint_banks.py` | Every path cited in the banks exists in the repo (by default the most recent integration; what is not versioned, in the main checkout). |
| `scripts/workflow_dry_run.mjs` | Dry run of the workflow with stubs (decision, X/Y, caps, idempotence). `node ... [path.js]`. |
| `scripts/seam_test.py` | Two chained cycles through the CLI with real data read-only and a fake `~/.claude`. |
| `references/thresholds.md` | Thresholds, weights and budget (single place). |
| `references/patterns.tsv` | Failure taxonomy `category<TAB>regex` (+ `correction` for the project owner). |
| `references/self-review-patterns.tsv` | FROZEN copy that `watcher.py self-review` categorizes with (outside the self-proposal; only the main thread extends it; its sha shows up in the board). |
| `references/topics.tsv` | Topic of a project owner complaint -> owner (fps -> engineer...): last-resort attribution, medium confidence. |
| `references/pieces.tsv` | Allowlist agent -> skill -> neighbours (the workflow carries a copy: `detect.py --workflow` compares them). |
| `banks/<agent>.md` | >= 3 cases per agent (and `studio-improvement-lead.md`, watcher cases, only for its self-proposal) (`## Case n` + `### Rubric`, the rubric is for the judge only). Held-out = the largest unseen case; shown and dev rotate among the others. |
| `~/.claude/workflows/studio-improvement-cycle.js` | The workflow (phases Board -> Close). |
| `~/.claude/studio-live/` | `state.json`, `boards/`, `staging/`, `bak/`, `proposals/`, `cycles/`, `removed.json`, `lock/`; watcher: `queue-review.tsv` (append only), `watcher-state.json` (what was reviewed and the deferred proposals), `error-log.tsv`, `watcher-capture.json`, `retracted.tsv`, `watcher.lock`. |
| `~/.claude/studio-live/studio-changelog.md` | Append-only changelog (written by `install_piece.py`). |

All Python scripts: stdlib, no network, with a `--self-test` that must give OK before using them in a session. After touching the workflow or a script: `workflow_dry_run.mjs` and `seam_test.py` green.

## 2. Modes and when
| Mode | When | Agents | Cost |
|---|---|---|---|
| `board_only` | "how is the team doing?" | 1 Sonnet (or the lead by hand, 0) | ~0.4 M eq |
| `light` | the project owner asks to practice / look at the team; or cron with the D- | 7 Sonnet (8 with rows to the producer) | ~3.0 M eq |
| `improve` | Only the project owner (never cron); light suggests it with priority >= 8 | 24 Sonnet with 2 pieces and 2 rounds (18 with 1 round) | ~10.1 M eq |

**On demand only** (hard budget rule: no workflows unless the project owner asks for one in that message). The script
refuses `origin:'cron'|'merge'` without `ok_standing:'D-nnn'` and the Board validates it with `live.py permission` (it exists, is about
the living studio, carries "Project owner's exact words" and `studio_live_caps:`, not revoked); example permission: **D-40** (example identifier used by the code and its tests; example values: 1 light cycle a day, 10 M eq/day, 40 M eq/month, rows to the producer; adjust your own). Without the project owner present only light mode runs, and `thresholds`, `ok_owner` and `opus` from args are ignored: the caps
come from the D-. Caps: 1 improvement and 1 light cycle a day, 10 M eq a day, 40 M eq a month, 2 pieces per cycle. More, only with
`ok_owner:true` when the project owner said so in THAT message. Before launching, the main thread tells the project owner scope and cost in
one line (more than 3 agents = warning). The number comes from `estimate_cycle.py`, never from memory. Opus: `opus:true` +
`ok_owner:true`, only if the project owner asks for it (there is no standing authorization; see `thresholds.md`).

## 3. Launch
```
Workflow({name:'studio-improvement-cycle', args:{mode:'light', date:'<date +%Y-%m-%dT%H:%M>', project:'<absolute path of the game>'}})
Workflow({name:'studio-improvement-cycle', args:{mode:'improve', date:'...', project:'...', max_pieces:2}})
Workflow({name:'studio-improvement-cycle', args:{mode:'improve', date:'...', project:'<absolute path of the game>', pieces:['godot-engineer']}})
Workflow({name:'studio-improvement-cycle', args:{board_only:true, date:'...', project:'<absolute path of the game>'}})
```
`date` is required (the script cannot read the clock) and so is `project` (absolute path of the main checkout of the game: the script cannot read the environment; get it with `echo ~/Projects/<your-game>`). Other args: `since` (otherwise the cursor), `budget_agents`,
`rounds`, `thresholds` (object that overrides those of `DEF`; only with an origin that was requested), `ok_owner`, `opus`, `origin`, `ok_standing`,
`repo` (by default the most recent `integra-*` worktree; master can be many commits behind), `rows_to_producer`. If the
name does not resolve, the same `args` with `{scriptPath:'~/.claude/workflows/studio-improvement-cycle.js'}`.

Session cron: with a registered permission (example: `ok_standing:'D-40'`, see `INSTALL.md §5`). It only lives while the session is open,
and every cycle starts its report with the cost.

## 4. The cycle (what each phase does)
1. **Board** (lead, Sonnet): `live.py repo` (checkout everything is measured and checked against; warns if it is
   behind), `live.py permission` if it is cron/merge (before the lock), takes the lock, board since the cursor, `detect.py`,
   `live.py status --banks`, `estimate_cycle.py` and, except in board_only, the **watcher** (`watcher.py backfill`, `review
   --max 400 --seconds 240`, skipped ones do not use quota, `self-review --tsv`): Bash steps, 0 agents; its error never stops the cycle. No data, busy lock or a D-
   that is not valid: it stops.
2. **Estimate** (code): trims pieces and practices to `budget_agents` and the day's caps, and says so with
   `log()`. It never trims silently.
3. **Lessons** (Sonnet, in parallel): for every REJECT/CHANGES/REDO and every new project owner correction, a proposal in
   `studio-live/proposals/` with the template of `~/.claude/studio-live/learning-from-mistakes.md` and its destination. No duplicates
   (grep in memory). Game rows go to `proposals/rows.md`; if the D- (or the project owner) says so, the producer puts them under "Next" in the BACKLOG at Close. Input for the candidate.
4. **Practice** (light): 3 agents from the rotation (first those with no real assignments, then those who have gone
   longest without practice) solve a case from their bank (rotating, never the held-out one) with their real `agentType`, plan only. A judge with a
   rubric, ls/grep in the repo and `live.py bank`. Two drops in a row move the piece up to the improvement queue.
5. **Improvement** (per piece, pipelined). Fixed **held-out** case (the largest case the lineage never saw: it decides);
   **shown** (the candidate sees how the installed version solves it) and **dev** (its failures come back in r2) rotate
   among the others. On closing they become seen; the held-out one only if it decided an installation. With no free held-out case, the
   piece does not enter (proposal to renew its bank). Base (the 3 cases, installed version) -> candidate in
   `studio-live/staging/<cycle>/<piece>/r<n>` (`install_piece.py prepare`; inputs = real failures and lessons, not
   the exam) -> blind test (the 3 cases in one agent + `install_piece.py validate`) -> blind judge of the dev case (alternating
   X/Y; it does not see staging paths) -> r2 if it does not get there -> **3 judges** of the held-out case (plan from the last test) with
   alternating X/Y: mean, dispersion and judgments against. Same harness in both arms: base and test "act as" the definition file and
   solve ALL THREE cases in a single agent; that way the delta measures the profile and not the care of an agent with a single case.
   Shared skill (neighbours in `pieces.tsv`, or `directing-the-game-studio`/`starting-a-new-game`): without `ok_owner` only
   the agent is improved and the installed skill is not touched (its neighbours have no case of their own).
6. **Decision** (code): installs if on the held-out case the mean delta >= +1, no judgment against (delta < 0), 0 severe and 0
   nonexistent commands across the three judgments, the dev case of the last round is not below the base (delta >= 0, 0 severe, 0 nonexistent) and validate is ok.
7. **Critic** (only if something passes): team coherence; it can veto or make small fixes in staging.
8. **Close**: rows to the producer (`game-producer`, only `docs/BACKLOG.md`, "Next", commit with a path, no push)
   if the D- or the project owner say so; then the lead: `install_piece.py install` per piece, `live.py seen`, high-confidence
   rollback, harness and bank-renewal proposals, cooldown of what was processed, approximate real spend, `studio-live/cycles/<cycle>.md`, `live.py close` and `lock release`. Everything after
   the Board runs in `try/finally`: if something blows up or the Close dies, a short agent releases the lock (and the
   lock expires after 3 h).

## 5. Contracts
- `studio_board.py`: rc 0 and TSV (header with the method, columns `agent assignments assignments_prev qa_approve
  qa_rejects rate_rejection rate_rejection_prev audit_n audit_media audit_media_prev audit_detail note_bank
  note_bank_prev lost_reports corrections_high corrections_media retries eq_tokens eq_by_assignment
  patterns_top samples`); rc 2 = no assignments in the window. Special rows `_general-purpose` (role gap) and
  `_unattributed` (not penalized). `--events` = list with ids and paths, never text.
- Attribution: QA and audit -> `agentType` of the last `fix:<ROW>` (same journal, then others, then
  the card's `owner`); never to the evaluator. Lost report = `attachment` of the lost-report plugin with a real id,
  deduplicated. Corrections = messages typed by the project owner (no `isMeta`, `isSidechain`, `isCompactSummary`,
  `isVisibleInTranscriptOnly`, `tool_result` or text starting with "This session is being continued") and new D-
  entries that match `patterns.tsv:correction` (a D- for the same complaint within +-12 h is not counted again);
  high if they cite a row or agent, media if they cite a path (table of the CLAUDE.md; otherwise, the `.claude/rules` zone with a single owner) or a topic
  from `topics.tsv`.
- Priority: only someone with a QUALITY signal is a candidate (rejection, audit < 7, correction or two bank drops);
  normalized by volume (rejection rate with a floor of 4 evaluations, patterns per assignment); a lost report
  weighs 0 and goes to `harness` (it belongs to the harness, not the agent). Automatic rollback (high) only
  on a rise in rejection measured over >= 3 evaluations; a project owner correction = a proposal with its quote.
- `detect.py`: JSON `{worsen, patterns_repeated, gaps_role, broken_handoffs, contradictions, rollback,
  priority[{piece,skill,points,reasons}], lint, harness{lost_reports,by_agent,proposal}}`. Priority and weights in `thresholds.md`.
- `install_piece.py`: rc 0 ok - 3 lock - 4 validation - 5 the target changed since the baseline (another session).
- Cycle report to the thread: <=10 lines terse (installed with notes, discarded with reason, pending
  proposals, estimated vs real spend, next cycle).

- `watcher.py review`: JSON `{reviewed, skipped_items, pending, fresh_errors, by_category, proposals[], deferred_proposals, ...}`;
  `error-log.tsv` = `date agent category evidence cause proposal origin` (origin watcher|qa|project_owner|self_review;
  the evidence starts with the agentId; never project owner text: session and time). Own categories: false-green, foreign-path,
  red-foreign-path, foreign-request, long-report, general-purpose, classifier-denied (noise), serious-denied (security reason; both are logged but do not propose a lesson on their own: precision unchecked); expensive ones (lesson on the first occurrence):
  false-green, red-foreign-path, foreign-request, committed foreign-path. "Repeated" = >= 2 distinct deliveries (agentIds). Cap: 5 proposals a day (expensive ones first; the
  rest, deferred); qa-rejects does not count towards proposals. Evaluators (`verify:`/`audit:`/`critique:`): no paths, REQUEST or gate red; red-foreign-path
  requires touched paths. Green = real OK after the last code commit. A lesson
  that already exists: >= 2 keys between name and body.
- `watcher.py self-review`: `{findings, caught, rate_capture (null = no data), capture_txt, unattributable,
  unwatched, marks, false_positives, precision_txt, patterns_sha, ...}`; whatever was not caught -> row
  `studio-improvement-lead - watcher-missed` (with the first 10 sanitized words of the QA failure if it has no category,
  to name it); whatever was disproved (`watcher.py retract --aid --cat --who`, never the lead) -> `watcher-false-positive`.
  Categorizes with `self-review-patterns.tsv` (without it, "no data"). 14-day window.

## 6. Limits (non-negotiable)
- Allowlist: 20 agents and 15 skills of the studio (`pieces.tsv`). Outside: `studio-improvement-lead` and this skill, except its
  **self-proposal**: only in improve mode asked for by the project owner (`pieces:['studio-improvement-lead']` + `ok_owner`), never
  by priority or cron; candidate and 3 judges are other agents, same threshold (`thresholds.md` as installed, not args), it is
  installed by an agent that is not the lead (`install_piece.py --own --verdict`) and it goes in the changelog. It can only change
  the agent, this SKILL.md and `patterns.tsv` (add); `watcher.py own-validate` rejects touching thresholds, caps, scripts,
  banks, pieces or the frozen copy, removing a regex or a line with a threshold, cap or "never", a new regex for a
  category the watcher already flags and a new regex that matches > 20 % of the neutral corpus or the empty string.
- It never automatically touches `~/.claude/CLAUDE.md`, the repo's `CLAUDE.md`, `.claude/rules/`, `settings.json`, hooks,
  mods or the game repo. That goes to `studio-live/proposals/`. Only exception: with `rows_to_producer` (D- or
  the project owner) the `game-producer`, its owner, adds rows to `docs/BACKLOG.md` under "Next", commit of that path only on the
  `integra-*` branch (never master), no push and without touching a BACKLOG with someone else's changes.
- The candidate does not change `name`, `model` or `tools`; agent <= 150 lines, SKILL.md <= 500.
- Backups ONLY in `studio-live/bak/` (a `SKILL.md` inside a `.bak` folder under `skills/` would be loaded as a skill).
- Practice is a plan; real execution only cheap, in a disposable worktree, through `tools/lib_queue.sh` and with a temporary HOME
  (by default it is not done).
- No paid network, push or publishing. All Sonnet; Opus only for the candidate, judges and critic and only with
  `opus:true` + `ok_owner:true`.
- It covers "managing profiles and improving them"; "putting them to work" as practice (a plan over a bank) and as rows
  that the producer puts in the BACKLOG every cycle, and "continuously" with the cron every 2 days (what fits in 40 M/month): those two things only with the
  D- of `INSTALL.md §0` (without it, on demand and the main thread passes the rows).

## 7. Traps already paid for (when building it)
- The journals store the label (`fix:ROW:n`, `verify:ROW`, `audit:ROW:n`); the meta of `audit:` is the
  AUDITOR. If the `fix` is in another journal or another session, without the `owner` of the card as a fallback half of the
  rejections had no owner.
- The text `[lost-report] The subagent ${e.agentId}` appears in pasted code and tool results: only the plugin's
  `attachment` entries with id `a[0-9a-f]{8,}` count.
- `json.dumps` with spaces does not match the real jsonl (compact `"timestamp":"..."`): the self-tests write
  compact and the regexes accept both.
- `grep -P` does not exist in the macOS grep: in prompts and scripts, `awk -F'\t'`.
- `sed` ranges over the banks: the statement ends at `### Rubric`; if you change the heading, change the workflow.
- `rm -rf` of temporaries is denied by the classifier: the scripts clean up with `shutil.rmtree` in their own tmp.
- Compaction summaries (`isCompactSummary`, "This session is being continued...") are `type:user` lines that
  quote old corrections: in one test, almost all the "project owner corrections" detected were summaries and would have undone improvements out of noise.
- Giving the candidate the base plan of the cases that are later judged = teaching for the exam: it only sees the shown case.
- `tools/*.gd`, `*.gd.uid` and `autoload/*.gd` do not appear in the CLAUDE.md table: their owner is in the zones of
  `.claude/rules` (`tools/**`, `autoload/**` -> godot-engineer).
- Measuring against the `master` checkout (many commits behind the integration) gave false "nonexistent" commands
  and a false contradiction on `max_godot_agents` (4 vs 2): `live.py repo`. What is not versioned
  (`builds/`) is only in the main checkout.
- Any identifier shaped like a D- (any D-nnn, from another workflow) passed the cron gate on format alone: `live.py permission` now validates it.
- With absolute counts the agent with the most assignments (example: godot-engineer, an order of magnitude above the others) was always first.
- `general-purpose`: in the transcripts of one test there were dozens of launches, almost all research or skill writing, not rows.
  The board counts them as a role gap and separates those that carry a row (`with-row`).

- Watcher (dry run with a batch of real deliveries): the text of the `CLAUDE.md` ("GATE <level>: OK", "CHECK: OK")
  shows up in `cat` results: only lines that START with `GATE x:`/`CHECK:` in Bash results count.
  `git commit -q` prints nothing: it is valid if there is no error and no "nothing to commit". The mtime of the REQUEST is local and the
  transcript is in UTC: compare in epoch. Paths cited in reviewer reports (technical director, QA) gave 98 false
  reds: a foreign red only counts if the delivery ENDS in FAIL and the cause comes from its REQUEST or from the failing case
  looked up in `tests/cases`. The paths named by the card are authorized; `.import`/`.uid` are generated by Godot.
- Real capture of the watcher in the initial test: 0 of 15 with the same category (2 flagged for another reason): the REJECTs are about substance
  (goal, measurement), which the watcher does not look at. Counting "flagged for any reason" inflated it (1/14). It rises with self-proposals
  (new regexes), never by lowering the bar.

## 8. Maintenance
- A new lesson that detects a pattern -> a line in `patterns.tsv` (never delete: comment out with a date).
- Bank: every installation spends the held-out case of that piece (it stays out of improvement until renewed). The lead writes
  `## Case n+1` from a real REJECT (row + evaluator under "Origin") in `studio-live/proposals/banks/`; the main
  thread adds it to the installed bank (the lead does not edit its skill) and runs `lint_banks.py` to 0.
- If you change `pieces.tsv` or `thresholds.md`, change `PIECES`/`DEF` in the workflow; `detect.py --workflow` warns about the former.
- After every installation, 7 days of watch (by date, not by cycles; evidence = board since the installation,
  `detect.py --tsv-watch`) decide: if rejection rises (>= 3
  evaluations), automatic rollback; if the project owner corrects, a rollback proposal with the quote for the main thread to look at.
