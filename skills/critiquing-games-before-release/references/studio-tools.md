# Studio tools (Godot games): what to use for each test

Map of instruments for the game's repo (`<project-path>`). The tool names (`guide_conductor.sh`,
`entry_script.sh`, `lib_queue.sh`...) are those of an example project: replace them with the equivalents in your repo.
Only methods and commands: there are no findings here. In another project, look for the equivalent with Gate 0 of the SKILL. From each tool you read only
its usage block (`grep -m8 -E '^# *(Usage|  )' <path>/tools/<x>`); the rest of the header may cite previous
failures and that is provenance, not data. The flags change between tools (`--app=` in some, `--app <path>` in
others, `--build=` in `try_on.sh`): copy them from its usage block, not from this table.

## 1. Identity of the build, of the injector and of the validation builds
- Seal (version, number, hash, dirty, date) read from the exported `.pck`:
  `python3 -I -c 'import re,sys; d=open(sys.argv[1],"rb").read(); m=re.search(rb"\{[^{}]{0,200}\"hash\"[^{}]{0,200}\}",d); print(m.group(0) if m else "NO SEAL")' "<.app>/Contents/Resources/<name>.pck"`
  `dirty: true` or a hash different from the folder's `builds/<date>-<hash>/` = it is said in the header. The NUMBER in
  a folder name may not be the seal's: the seal rules.
- Does it carry the injector? `LC_ALL=C grep -c -a entry_script "<.pck>"`. 0 = neither the build nor its source code accept
  scripts or dump (the injector is game code): T1 by script, T5, T6, T10, T11 with mouse and the dump of
  T3 do not exist for that build.
- **Validation builds** (`builds/*validation*`, or another with the injector): for each one, seal + count, and
  "valid for <n>" ONLY if its hash is that of the build under review. One with the injector but another hash measures ANOTHER game: it is
  written "NOT VALID for <n>" in the plan and it is not used for T1 or T3. With none valid: REQUEST to
  `steam-release-engineer`: "build <hash> + the injector, no other change, with its seal".
- Nobody else has the game open (not even the project owner): `pgrep -x "<binary name>"` empty.

## 2. Paths and origin of each datum
### 2a. Paths (fix before the first command)
- `git -C <repo> worktree list` shows where each branch is. The main checkout is usually on `master` and the
  integration branch (more tools) is in `.claude/worktrees/integrate-*`: that is `TOOLS`. Note its hash at that
  moment (`git -C $TOOLS rev-parse --short HEAD`): the branch advances while you review.
- Each tool you are going to use: `git -C <repo> cat-file -e "${H}:tools/<x>" && echo YES`, at the hash of `TOOLS` and
  at that of the build (in zsh, `$H:t...` without braces is the `:t` modifier and gives "unknown revision"). One that is only on an unmerged branch (`worktree-wf_*`, `worktree-agent-*`) is not used.
- Always launch with an absolute path (`$TOOLS/tools/<x>`, `$WB/tools/<x>`): each script computes its ROOT from its own
  path and runs the game of THAT tree. `git -C` only for git commands.

### 2b. A/B/C split when the build's code is not that of TOOLS
`git -C <repo> diff --stat <build hash> <TOOLS hash> -- . ':(exclude)tools' ':(exclude)tests' ':(exclude)docs' | tail -1`
- Empty: everything from source launched from `TOOLS` is `SOURCE` and scores.
- Not empty: each tool falls into a class, written in the plan:
  - **A — runs the `.app`** (scores): `exported_qa.sh <.app>`, `try_on.sh <scenario> --build=<.app>`
    (capture, smoke), `save_cut.sh --app <.app>`; with a valid injector, also `entry_script.sh --app=` and
    `close_reopen.sh --app=`. Launched from `TOOLS`.
  - **B — from source and exists at the build's hash** (scores as `SOURCE`): launched from `WB`, a worktree at
    that hash. Recipe:
    1. `df -h /System/Volumes/Data`: a worktree with import weighs ~2 GB. With < 4 GB free it is not created: B becomes
       NO-DATA and disk space is requested from the main thread.
    2. `git -C <repo> worktree add --detach <repo>/.claude/worktrees/critic-<hash> <hash>` (in `.claude/worktrees/`,
       never in `/tmp` or in the scratchpad).
    3. Import: `$WB/tools/ensure_import.sh` (final line `IMPORT: ...`) with a temporary HOME through a wrapper and through the
       queue (`lib_queue.sh run import 1 -- <wrapper>`), before the first tool of `WB`.
    4. When done: `git -C <repo> worktree remove <WB>` without `-f` (if "locked": `worktree unlock` first);
       `git -C <repo> worktree list | grep critic-` empty. If it stays dirty, it is not forced: it is said in the report.
    With `WB` created, the stretches from a save go with `$WB/tools/guide_conductor.sh --since=<fixture>`.
    `$TOOLS/tools/try_on.sh <scenario> --branch=<hash> --action=conductor:<min>` creates ANOTHER ~2 GB worktree
    in `$TMPDIR`: only without `WB` and with disk space for it (`--validate` first). A new game (T1) only from `WB`.
  - **C — exists only in TOOLS**: `OTHER-COMMIT <TOOLS hash>`. It does not score the build; it is launched only if its result
    serves a request, and it is labeled so. Its test stays NO-DATA for the build.

## 3. Machine queue and temporary HOME
- The queue is one per user (`/tmp/game-queue-<uid>`), common to all worktrees. `$TOOLS/tools/lib_queue.sh status`
  before starting (removes orphans). Exclusive = 0 foreign slots; an exclusive that waits blocks the new ones.
- Wrapping: if the `Usage:` line starts with `tools/lib_queue.sh run`, it is copied as is (with an absolute path); if the
  script takes the queue inside (`grep -c queue_take <path>/tools/<x>` > 0), it is launched without wrapping. Without a queue and without a
  command with a queue: `$TOOLS/tools/lib_queue.sh run <tag> 1 [--exclusive] -- <command>` (exclusive if it measures time or paints).
- Temporary HOME: the tools set it inside. To launch the `.app` yourself, a wrapper script in `EV`
  (the guard rejects `HOME=...` inside compound commands).
- No tool is used that writes into the tree that launches it (e.g. `fps_stress.sh` → `docs/captures/` (example)).

## 4. Test → tool
| Test | Tool (usage block) | Runs | Queue | Good for | Not good for |
|---|---|---|---|---|---|
| Gate 0, T1 with injector | `entry_script.sh --script-file=$TOOLS/tools/entry_scripts/loop_round.txt --app=<.app> --output=<EV>/t1` and before it the same with `--red` (absolute paths: the `.app` does not carry `tests/`) | app (valid validation build) | wrap, exclusive | complete round by counters | scoring fps |
| T1 without injector | `$WB/tools/guide_conductor.sh --until-min=10 --output=<EV>/t1` without `--since` (new game); serves as the T2 rehearsal | SOURCE (B, or TOOLS if the diff is empty) | inside, shared | state log (resource in hand, accumulated resource, balance, deposited) before/after + `log.jsonl` (purchases with cost and balance); counters from 0. A missing step in the log = T1 PARTIAL | mouse acceptance |
| Checking the instrument | `entry_script.sh --self-test` (without Godot) and `--self-test --live --app=...` | app or source | wrap, exclusive (live) | whether the injector accepts clicks in that build | — |
| T2, D1, D4, D5 | `guide_conductor.sh [--since=<fixture>] --until-min=<n> --output=<dir>`; rehearsal `--until-min=10` first: the `WALL` line gives the wall/game ratio (the script's default cap: 3 × end + 300 s) | SOURCE (B, or TOOLS if the diff is empty) | inside, shared | progress, novelties per minute, dead minutes | fps, visuals, audio (`--headless --fixed-fps 60`) |
| T3 with injector | own script in `EV` like `tools/entry_scripts/long_idle_60s.txt` with `wait 3600`, `entry_script.sh --app=<.app> --cap=3780`; rehearsal with `wait 120` first | app (valid validation build) | wrap, exclusive | wall fps, ms, nodes, objects, orphans, memory per second | — |
| T3 without injector | own wrapper in `EV`: temporary HOME, a copy of a scenario as `game_save.json` in its `app_userdata` (as `try_on.sh --build` does; the save cannot be newer than the build), binary from `Contents/MacOS/` with `-- --enter-game --without-steam --audit-hud=<EV>/t3/hud.txt`, window out of view, and `ps -o rss=,%cpu= -p <pid>` every 60 s to CSV for 60 min. 2 min rehearsal first: if `hud.txt` does not show the live game (growing lines, % of progress of the save) or the save does not change, the game is in the menu: T3 NO-DATA, not PARTIAL | app | `lib_queue.sh run t3 1 --` (shared: counters only) | memory and CPU per minute, passive | fps: T3 PARTIAL (ceiling in the rubric) |
| T4 | `save_cut.sh --app <.app> [N]` (kill), `exported_qa.sh <.app> --output=<dir>` (menus, Continue); `close_reopen.sh --app=` only with injector | app | see each one's usage | state field by field after closing | — |
| T5, T6 | scripts in `$TOOLS/tools/entry_scripts/` (index `index.tsv`; "UNDER ADJUSTMENT" = do not score) or own ones in `EV` | app with injector | wrap, exclusive | purchases and assemblies by counter | — |
| T7 | `fps_tool.sh --scenario=<catalog> --tool=<h>` if it exists in the scoring origin; otherwise `fps_game.sh --tool=<0..4>` | SOURCE | inside, exclusive | `SCRIPTED-WALL`/`SCRIPTED-FPS` or wall fps per tool | engine delta |
| T8 | `fps_game.sh --quality=high` and `--quality=medium` at the same point | SOURCE | inside, exclusive | fps per preset | — |
| T12 | `fps_tool.sh ... --proxy-cpu` and without proxy; factor = proxy wall ms / normal | SOURCE | inside, exclusive | trend on a slow machine | absolute benchmark number |
| T9 | `edge_probe.sh` and walk probes | SOURCE | wrap | falls, stuck states, thresholds | — |
| T10 | `focus_load.sh <focus, no_focus or hidden> --cycles=<n>` | SOURCE | wrap, exclusive | stalled loads, residual state | — |
| T11 | script `tools/entry_scripts/window.txt` on the `.app` | app with injector | wrap, exclusive | window modes (ONLY-<OS>) | another system |
| T13 | `long_audio_probe.sh [seconds]` and `audio_probe_*.sh` | SOURCE | wrap | voices that grow, losses | human listening: it is declared |
| V1, V4 | `try_on.sh <scenario> --build=<.app> --action=capture` and `exported_qa.sh` | app | inside, exclusive | captures of the build | fps |
| V3 | `flash_probe.sh <action> <dir>` or `--all-of-them <dir>` | SOURCE | inside, exclusive | flashes/s and area (WCAG 2.3.1) | — |
| Reaching a state | `tools/saves_index.tsv`, `tests/fixtures/example_game_*.json`; `saves_catalog.sh --only=<a>` | — | — | D1 and late systems "from save" | T2 time |

Each "SOURCE" row counts only if its tool exists in the scoring origin (2b); if it is only in TOOLS with a
non-empty diff, it is C: NO-DATA for the build.

## 5. Readings that are not negotiable
- Scoring fps: wall-clock time, cold machine, exclusive, median of 3 (alternating A/B if you compare). An
  `INVALID-MEASURE` line has no number; the 2nd in a row on the same test closes it as NO-DATA. Right after
  a long gate it comes out worse: wait for the load to drop (`lib_queue.sh status`).
- The conductor does not render and runs at fixed fps: play time ≠ wall time; declare both.
- A script in OK only proves what its `require` measures. Look in `events.jsonl` at the `accepted` field of each step and
  the `changes`; a step with `accepted=NO` and an OK verdict does not prove the verb.
- Capture and dump of the same instant must match; if not, it is repeated before making a finding.
