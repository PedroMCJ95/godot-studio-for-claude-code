# QA of the exported build and validity of measurements (PC/Steam)

Born in a real PC/Steam project. The tools belong to that repo: if the game has
`tools/<x>`, use it; if not, the "What it checks" column is the recipe to build it. Every new tool carries
a `--self-test` that sees a seeded red and a green. Before writing a final line into a plan, take it from the script
(`grep -n 'echo "' tools/<x>.sh | tail`): from memory, lines that the script never prints have been requested.

## 1. Map: need → tool → line that counts

| Need | Command | Line that counts |
|---|---|---|
| Review of the .app: menu, New game, milestone with stamp and achievement, Continue ×N without black, clean exit, real save intact | `tools/exported_qa.sh "<app>" --output=<dir> --with-real-save` (first `--self-test`, ~1 min) | `QA_EXPORTED: OK` · "NO AUTOMATIC AUDIT" = only counts with a human eye |
| Studio tools turned off in the export | `tools/lib_queue.sh run studio-export 1 -- tools/studio_export.sh "<app>" --self-test` | `STUDIO-EXPORT: OK` |
| Save from the previous version migrates in the exported build | `tools/lib_queue.sh run migrate 1 -- tools/export_migration.sh "<app>" --output=<dir>` | `MIGRATION-EXPORTED: OK` |
| Start from an advanced save in the exported build | `tools/lib_queue.sh run advanced-start 1 --exclusive -- tools/advanced_start.sh --app="<app>"` | `ADVANCED_START: OK (…)` |
| Go to the spot without replaying the game (scenario × branch × build) | `tools/try_on.sh <scenario> --branch=<r> --action=capture`; with a build `--build="<app>"` (actions `capture`, `smoke`; from source also `conductor:<min>`); scenarios in `tools/saves_index.tsv`, `--validate` without Godot | `TEST_ON: OK <scenario> <action>` |
| Black at start (300 launches) | `tools/lib_queue.sh run black 1 --exclusive -- tools/black_build.sh "<app>"` | `BLACK_BUILD: OK …` |
| Loading stuck with the window covered / hidden / minimized | `tools/lib_queue.sh run load 1 --exclusive -- tools/load_build.sh "<app>"` | `LOAD_BUILD: OK …` |
| Gamepad-only smoke (SOURCE, real render; there is no `--build`) | `tools/lib_queue.sh run gamepad-smoke 1 -- tools/gamepad_smoke.sh` (it repeats the pass by itself if the input asked for a retry) | rc 0 + `SMOKE: OK (n checks)` in the output + `SMOKE summary: SCRIPT ERROR 0, Parse Error 0, ERROR 0`. The last line is "SMOKE retries…": do not look for the OK at the end |
| Flashes WCAG 2.3.1 / Harding (Movie Maker 60 fps, source) | `tools/flash_probe.sh --self-test` (no Godot) and `tools/flash_probe.sh --all-of-them <dir>` (one action at a time, `--exclusive` inside); one action: `<action> <dir>` | `FLASHES_ALL: OK` · per action `FLASH_ACTION <action>: OK` |
| Key visual event (e.g. a collapse; source, advanced fixture) | `tools/capture_<event>.sh --self-test` and `tools/capture_<event>.sh <dir>` | `CAPTURE <EVENT>: OK (…)` + strip looked at |
| Stuck at a point of the map: walker or game? | `tools/guide_conductor.sh … --dump-stuck=<dir>` and `tools/exit_probe_<site>.sh <dir>` | verdict per point `NOT-REPRODUCED` / `WALKER` / `GAME` |
| Signature (whenever the .app leaves the Mac) | `codesign --verify --deep --strict "<app>"`; outside Steam also `spctl -a -vv "<app>"` | rc 0; `spctl`: `accepted` + `source=Notarized Developer ID` |
| Streamer judgment of THIS build | `docs/quality/judges-board.md`: column "batch, date, build N" of all the judges; delta: `tools/studio/judges_board.sh --delta <judgment_sha> <build_sha>` | build number = candidate and 0 FAILS |
| Walkthrough with a measured camera | `tools/lib_queue.sh run walk 1 -- tools/walk.sh --script-file=<g> --fixture=<f>` (video `--record=<avi>`) | `WALK <g>: OK` |
| Game driven by the guide | `tools/guide_conductor.sh --from-save=<name> --until-min=N --seed-n=N --measure` (or `--since=<fixture>`) | `DRIVER_GUIDE: OK (events=N)` |
| Long-session invariants | `INV_SEEDS="1" tools/lib_queue.sh run invariants 1 -- tools/invariants.sh` (without the variable it launches 3 at once) | `INVARIANTS: OK` |
| Broken saves | `tools/lib_queue.sh run broken-save 1 -- tools/broken_save.sh` | `BROKEN_SAVE: OK` |
| Clean exit with a big game | `tools/lib_queue.sh run exit 1 -- tools/clean_exit.sh` | `OUTPUT: N/N clean` |
| Gates | `tools/gate.sh closing --with-real-save --stop` (`quick`, `medium`, `closing`) | `GATE <level>: OK` |
| "Done" by row type | `tools/studio/row_done.sh <row> <type>` (`logic`, `visual`, `data`, `feel`) | its final line |
| Wait for a `.done` file or a pid | `tools/wait_for.sh <file or pid> [cap_s]` | `WAIT: OK` |
| Class cache after merging | `tools/ensure_import.sh` | rc 0 |
| A capture that is neither black nor flat | `tools/safe_capture.gd` (the tools use it) | `… CAPTURE FAIL` = there is no capture |

Existence in the SHA under test: `git ls-tree --name-only <sha> tools/<x>`. If a tool (real case: the
flash probe) is only on the integration branch and not in the build's SHA, for that build its measurement = NO-DATA.

Machine queue: many tools take it by themselves (among others `exported_qa`, `try_on`, `guide_conductor`,
`gate`, `check`, `fps_game`, `fps_stress`, `curve`, `capture_collapse*`, several `*_probe`; live list
`grep -l queue_take tools/*.sh`). The rest with Godot go through `tools/lib_queue.sh run <label> <weight> [--exclusive] --
<command>`, weight from `tools/lib_queue.sh weight <tool>`; wrapping one that already takes it is harmless (reentrant). rc 3 =
INVALID-MEASURE (it did not run). `tools/lib_queue.sh status` before starting. Studio cap: ≤ 2 agents with Godot and
1 run per agent (with 3 Godot the Mac reached 93 % and 4 GB of swap).

## 2. Recipes

**Exported build (before showing or sending it).** Order of the `godot-playtest-qa` agent, recipe A:
1. Borrowed source-tree closing: closing SHA from `grep "GATE closing" docs/SESSION.md | tail -3`;
   `git diff --stat <closing_sha>..<build_sha> -- . ':!docs'` empty. Example: if the build comes from a commit
   with a closing OK and the diff without docs is empty ⇒ the closing counts. Not against HEAD: HEAD
   carries commits made after the build.
2. Free machine; self-tests; studio tools off → exported QA with a copy of the real save → migration.
3. Sheets and captures opened (the menu has no hook: only the eye). Visible version = `config/version` of `project.godot`.
4. Open exit failures (§5) with a tool or with a scenario `--build`.
5. Signature: `codesign` always; `spctl` on every shipment outside Steam. Rejected ⇒ NO-SHIP for that shipment.
6. Gamepad on the .app: there is no tool; a short walkthrough by hand or NO-DATA stated in the verdict and in the script.
7. Exit judgment with this build's number; another number = expired ⇒ NO-SHIP until re-judged (the judge decides the carry-over).
8. Only with 0 P0-P2, lines in OK and a valid judgment is the owner notified with the 5-line script.

Why it exists: two builds in a row passed the source-tree closing with an unreplaced "{placeholder}" in the HUD and an
achievement notice covering the plate; another passed closing and QA and the owner, when playing it, found flashes. The
source-tree gate does not look at what is seen in the exported build, nor does the technical QA look at what has no tool.

**C. Measuring a time with the conductor** (gap, trip, guide step): `tools/guide_conductor.sh … --measure
--seed-n=N`; same seed twice before believing a number; `truncated`?; ≥ 2 seeds; if it does not reproduce, the
failure is the harness's (P3 to `godot-engineer`), not the game's.

**D. Stall or soft-lock**: two axes not to be merged. Does a player get out on foot, with their tools or via Pause > "Back to
start"? Does only the conductor get stuck? Discriminate with `exit_probe_<site>.sh` on the dumped stuck points.
A conductor stall ≠ a game soft-lock (real case: the 3 stuck points were the bot's; the real
player got out in 1.3-3.6 s).

**E. "0 bugs in the first hour"** (final batch): `guide_conductor.sh --until-min=60` → `DRIVER_GUIDE: OK`,
0 SCRIPT ERROR, 0 game stalls; plus the new-player walkthrough with keyboard and with gamepad on the .app: menu →
collect → deposit → upgrade tree → helpers → pause → options → quit.

## 3. Is it the game's or the measurement's? (before giving NO-SHIP)
| Signal | Paid-for cause | Discriminator |
|---|---|---|
| Same seed, another figure | conductor randomness from the global `randf` that the effects also spend | run 2× and compare events; own `RandomNumberGenerator` |
| Gap "> goal" at the end of the window | truncated window counted as a gap | `truncated=1`? measure up to the next real novelty |
| Niche or advantage "in situation X" | the probe filters the situation and hides looking for it | duration per episode (≥ 10-15 s) and a full game with and without the rule |
| Red on time, almost empty log | Mac asleep (lid closed) | `pmset -g log \| grep -E " (Sleep\|Wake\|DarkWake) "` crossed with `ls -lT <dir>`; relaunch with `caffeinate -dims` and the lid open |
| `HOME GUARD:` and rc 137 immediately | Godot from source with the real HOME | wrapper with `HOME=$(mktemp -d)`; `fps_game`, `fps_stress`, `capture_gamepad`, `try_gamepad` do not create it themselves |
| Clock red under high load | foreign load | `uptime` > ~30 ⇒ repeat on its own when cold; exported QA with NO-READING = INCOMPLETE |
| fps 2-3 ms worse after a long gate | hot machine (noise ±3 ms) | alternating A/B ×3 cold against the base SHA; median |
| Fixture regenerated and gate red | another geometry uncovers margins | medium gate on integration before merging more on top |
| Stuck in a conducted run | conductor navigation | recipe D |
| Green in the author's worktree, red after merging | uncommitted changes | always verify the merged SHA |
| `Identifier … not declared` / Parse Error | class cache not reimported | `tools/ensure_import.sh` and repeat |
| `gamepad_smoke` / `start_smoke` red once | known intermittent | repeat once; two reds in a row = real |
| `ERROR: N resources still in use at exit` | process shutdown | it is not SCRIPT ERROR; P3 only if it grows |

## 4. Verdict with three outcomes
- **SHIP**: 0 P0-P2 reproduced, all requested lines in OK, captures opened and an exit judgment of this build.
- **NO-SHIP**: a P0-P2 reproduced in the game (n/m stated), old build, signature rejected for the shipment, expired
  judgment or NO-DATA on an exit P0 (flashes).
- **INCOMPLETE**: something did not run or was not read (NO-READING, INVALID-MEASURE, a harness that cannot run, foreign load,
  platform without a machine, gamepad not played). Never rounded up to SHIP.

## 5. Open exit failures (template: filled in per project and it expires)
| Failure | Decision | How QA looks at it | Owner |
|---|---|---|---|
| Flashes > 3/s over > 25 % of the screen or saturated red | exit P0 (photosensitivity) | `flash_probe.sh --all-of-them` → `FLASHES_ALL: OK`; without the tool in the SHA = NO-DATA ⇒ NO-SHIP | `game-feel-artisan` (UI: `pc-ui-designer`) |
| Key visual event that does not look right (e.g. a collapse) | removes a FAILS from the corresponding judge | `try_on.sh <scenario> --build="<app>" --action=capture` + capture looked at; source: `capture_<event>.sh`; judge board without FAILS | `godot-engineer`, `godot-3d-animator` |
| Milestone reward that is not noticed | judge "every purchase is noticeable" | not a QA measurement: judge board without FAILS in this build; otherwise NO-SHIP | `incremental-designer` |
| Point of the map where the player gets stuck | stall row of the judgment | `try_on.sh <scenario> --build="<app>" --action=capture` (advanced game; the point is looked for from there) and recipe D | `godot-engineer` |
| Too many effects when collecting | feel decision | look at the collection sheet: only what was agreed + the tool animation | `game-feel-artisan` |
Live list: the project's decision log (`grep -nE "^## D-" <log>`) and the P0/P1 `[R:Exit]` rows of `docs/BACKLOG.md`.
