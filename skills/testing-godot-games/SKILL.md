---
name: testing-godot-games
description: >-
  Use when setting up, speeding up or trusting the TEST CYCLE of a Godot 4 game (GDScript, mobile or desktop/Steam)
  — "make testing faster", "windowless / headless tests", "it steals my focus", "the check takes minutes",
  "run it several times", "balance harness", "long session", "quality gate", "don't stop until everything is
  validated", "QA of the exported build", "should we send it to streamers?", signing or Gatekeeper of the .app,
  flashes/epilepsy, "is this measurement valid or is it the harness?", "the machine is collapsing", when starting
  a new game in Godot — or when testing a STORE and PAYMENTS without a window ("what tests is the store missing",
  fake StoreKit, fake clock, probabilities, single delivery, pass, ads, catalog-store page parity).
---

# Testing Godot games fast and without windows

A game is tested at four speeds and each one has its tool. What makes it "go fast" is not running fewer tests, but **not opening windows, not repeating work and stopping at the first failure**. Everything here was measured in two real projects. In a mobile game (Godot 4.7, iPhone): the check went from 8 min to 5 s for a normal edit, the audit of 976 screens stopped stealing focus and the long sessions run three at a time in the background. In a PC game (Godot 4.7, Mac, Steam) the QA of the exported build, the machine queue, starts from a save and the measurement traps were added (§1.7-11, §3, §6).

## 1. Principles (the ones that matter)

1. **No window for anything that is not a PNG.** The layout audit is geometric (it walks the `Control`s), the long session presses buttons with synthetic events, the balance harness does not draw. None of that needs rendering. Only the PNG to look at (or for the store) and the fps measurement need a window, and those go to the night run.
2. **A tool that does not fail on a seeded failure is worthless.** Before trusting an auditor, a check or an invariant: break something on purpose (on a copy; never `git checkout` over a file with changes) and check that it sees it. In the mobile game this was paid for twice: "OK" captures with 57,000 `SCRIPT ERROR`s behind them, and a check that said green with a case cut short by a script error.
3. **Measure before speeding up.** Per-file timings in the selftest and a table (`docs/TIMINGS.md`) with date and machine load. 99 % of the mobile game's check was ONE test (a bot with infinite sparks); without measuring, the import would have been "optimized".
4. **One command per confidence level and one final line.** `gate.sh 0` after every edit (seconds), `1` before a commit (minutes), `2` when closing a block, `3` at night. Fail-fast: the first step that fails cuts the run.
5. **Wall-clock cut on every windowless launch.** A headless Godot that does not compile its script stays alive, silent and with the autoloads active (see traps): the shell kills it, not Godot itself.
6. **The bot plays like a player, not like a script.** It buys the most profitable thing, uses abilities, prestiges THROUGH THE INTERFACE, changes options at random and checks invariants non-stop. What is not in the bot is not measured.
7. **A scenario that promises to show something fails if it does not show it.** An auditor that only looks for bad things gives green over an empty or black screen (real case: a milestone "gave OK" without a stamp). A black or flat capture (deviation from gray < 0.03) is not a capture.
8. **Go to the spot, do not replay the game.** Saves dumped at any minute or event + a launcher `scenario × branch × build × action`; long tests (hours-long bot, curve, closing, exported QA) in ONE final batch, not in every iteration.
9. **The machine is the limit of parallelism.** A global queue of Godot processes with a weight per tool and an exclusive mode for measuring; one Godot per agent at a time; a measurement taken under foreign load is not a number (INVALID-MEASURE), it is repeated.
10. **Every measurement reproducible before deciding with it.** Own seeded randomness in conductors and probes (never the global `randf`, which the view also spends), the same seed twice gives the same events, and the window says whether it truncated.
11. **The source-tree gate does not see what the player sees in the exported build.** Before showing a build: QA on the exported build with a copy of the real save (§6).

## 2. The pieces (in `tools/`, born in a mobile game; adapt names)

| Piece | File | What it does | How it is wired |
|---|---|---|---|
| Selftest | `selftest.gd` | Windowless `SceneTree` that loads `tests/cases/*_cases.gd` (each one `func run(t)` with `t.ok`/`t.eq`); `--only=a,b`, `--stop`, `--fast` (skips the `const SLOW := true` files), ms per file and the three slowest; turns off `Game.set_process(false)` so that no case with frames writes the real save; last line `SELFTEST: N failure(s)` | Copy; name the game's clock autoload |
| Full load | `a_load_cases.gd` | Loads ALL the project's `.gd` files: a parse error fails even if the import is skipped | Adjust `DIRS` |
| Check | `check.sh` | Import only if something that needs it changed (stamp with the fingerprint of `project.godot`, the list of `.gd`/`.uid`, `class_name` lines, assets/scenes/resources/addons); selftest with the arguments; if the selftest complains about an undeclared class, import and repeat; fails on any `SCRIPT ERROR`; last line `CHECK: OK` | Copy; paths |
| Layout auditor | `ui_audit.gd` (+ README in a mobile-UI skill, not included in this kit) | OVERLAP, TOUCHING (measured with a halo), ZONE, SAFE, MARGIN, EDGE, TEXT over the visible `Control`s; geometric, works without a window | Metas `halo`, `group`, `touch`, `graphic`, `dialog`, `auditable_zones()` |
| Windowless captures and audit | `shot.sh` (+ pattern of `shot.gd`) | One screen per name (`_prepare` prepares the state with a fixed seed; never the clock), `--audit`, `ENGINE=headless` with no PNG (`--no-png`); with `--res=WIDTHxHEIGHT` the game sets `root.size` (without a window `--resolution` does nothing); `AUDIT_END` carries the logical size | Copy `shot.sh`; in the main scene: `if DisplayServer.get_name() == "headless": get_window().size = …` |
| Device matrix | `ui_audit.sh` | profiles × languages × text size × screens, `xargs -P`, windowless by default, `ENGINE=window` as a canary, `PROFILES`/`LANGUAGES`/`TEXTS`/`SCREENS`; modes `quick` and `full`; profiles `se notch pro promax` | Table of profiles (width height insets) in `profile()` |
| Long session | `long_session.sh` (+ pattern of `long_session.gd`) | Hours of play with the real UI: bot, prestiges through the UI, random options, invariants, auditor every so often, two phases (save → reopen); windowless, several at once (`--tag` = own save folder), wall cut `CAP_REAL`; cadences of touches/options/audits in GAME TIME (with `--fixed-fps` the delta is fixed and a 10 h session would touch nothing); prints `prestiges_ui=N` per phase | The `.gd` belongs to the game: own invariants |
| Balance harness | `balance_pair.sh`, `arrival.py` (+ pattern of `balance.gd`) | Goals per profile (no helpers / ads / paying) with an exit code; seeds in parallel with a quota, cache by hash of `core/` + arguments; `--days=N` (2 h of play + 22 away) and arrival of any threshold from the per-day table without re-simulating; prints `BALANCE_PAR: <off> off target …` | The `.gd` belongs to the game |
| Gates | `gate.sh` | Levels 0-3 with one final line `GATE L<n>: OK|FAIL (<step>)` and a log | Adjust the steps to the game's tools |
| Auditor self-test | `autotest/run.sh` of the mobile-UI skill (not included in this kit) | Seeds 3 errors and demands to see them | Run after touching the auditor |

## 3. Windowless Godot 4 traps (paid for, not assumed)

- **`--script` compiles before the autoloads.** A runner `extends SceneTree` that references a game class that uses an autoload (e.g. a theme that calls `Audio`) does NOT compile, `_initialize` never runs and the process stays alive and silent (the `SCRIPT ERROR` goes to stderr). Load the game's classes with `load("res://…")` inside `_initialize`.
- **That zombie rewrites the real save.** With no main script but with autoloads, the game's `_process` runs at thousands of frames per second and saves every few real seconds to `user://`: it made a "the real save was not touched" test fail six times in a row. After any windowless launch, `pgrep -fl godot` and kill ONLY your own hung PIDs.
- **`--resolution` does nothing without a window**: dummy 100×100 window and a square logical canvas (844×844 with stretch `expand` over 390×844). `root.size = Vector2i(width, height)` does set the logical one with the same stretch (375×667 → 474×844; with a window 475: 1 px). Alternative: a `SubViewport` of the logical size.
- **What DOES work the same**: real TextServer (ICU/HarfBuzz: `get_string_size` and `Label.get_minimum_size()` give the same), `_draw` runs (the `SCRIPT ERROR`s in `_draw` still fire), signals and `process_frame`.
- **`--fixed-fps 60`** makes the delta fixed (16.7 ms): the "real" time measured by delta becomes virtual. Fine for reproducibility; bad for caps (put them in the shell) and for cadences (put them in game time).
- **A temporary `.gd` in `tests/cases/`** (instrumentation, mutation) is executed by the selftest: delete it before any gate.
- **Several instances and the same `user://`**: everything that saves needs its own folder per instance (`--tag`); otherwise phase 2 of one loads another's save.
- **Arrays sized to a catalog** (`[0, 0, 0, 0, 0, 0]` for 6 satellites): when the catalog grows they go out of index on every frame and the captures hide it. A guard in the selftest that searches for literals of N equal values in `core/ view/ ui/ autoload/`.
- **Mutation with `git checkout`** over a file with uncommitted changes = lost changes. Copy first (`cp f f.bak`) and restore from the copy.
- **Real HOME = the player's save touched.** Every test from source with `HOME=$(mktemp -d)` (in a wrapper script if the environment rejects `HOME=…` in compound commands); better still, an autoload that kills the game if `user://` does not hang from a temporary folder (e.g. a `HomeGuard` autoload, rc 137). `check.sh` too: without its own HOME it rewrote the real settings.
- **`SELFTEST: 0 failure(s)` is not green**: it does not count the `SCRIPT ERROR`s. Only the final line of the check counts.
- **Class cache after merging**: a checkout with new `class_name`s without reimporting gives `Identifier … not declared` or a Parse Error that looks like it is in the code. Check the cache (`.godot/global_script_class_cache.cfg`) against the `class_name`s and import only if one is missing.
- **`ERROR: N resources still in use at exit`** when closing a headless run: a benign shutdown leak, not a `SCRIPT ERROR`. Count it separately.
- **A red "did not finish in time" with an empty log** = Mac asleep (lid closed) or foreign load, not a regression: cross the time with `pmset -g log` and `uptime` before looking in the code; `caffeinate -dims` does not prevent lid sleep.
- **Waiting**: `until ! pgrep -f pattern` never ends if the loop contains the pattern; wait by PID or file with a cap, a single waiter per target.
- **With a window, the window needs focus**: without it Godot does not repaint and pauses; minimized it receives no keys. External capture (`screencapture -l <id>`) to know whether the black is presented by the game or is only the viewport read.

## 4. Setting it up in a new game (order)

1. `tests/selftest.gd` + a `tests/cases/a_load_cases.gd` + `tools/check.sh`. Gate 0 working on day one.
2. Captures by name (`tools/shot.gd` with `_prepare(name)` per state) and an auditor with its metas; `tools/shot.sh` with `ENGINE=headless`; the game's device matrix.
3. Bot (`core/bot.gd`: buys the most profitable thing, plays actively, decides prestige) and a harness with goals per profile (`tests/balance.gd`); `balance_pair.sh`.
4. Long session with the real UI and the game's invariants (what "cannot happen": bar ≠ hired, stuck dialog, state with NaN, auditor with the same finding twice in a row).
5. `tools/gate.sh` with the four levels and `docs/TIMINGS.md` with before/after measurements.
6. Seed a failure in each tool and check that it sees it (`--self-test` in red and in green). Note it in the game's STATUS.
7. Machine queue (semaphore of Godot processes with a weight and an exclusive mode) as soon as there is more than one agent or timing measurements.
8. Dump of saves at any minute or event with a catalog, and a launcher "scenario × branch × build × action".
9. For desktop: QA of the exported build (§6) before showing it to anyone.

What is specific to the game (pacing goals, invariants, screens, device profiles) goes in the game's repo; this skill only brings the skeleton and the traps. If a piece here is improved in a game, the canonical copy is that of the game where it was measured: bring it here with the date.

## 5. Store and payments: tested without a window (extension)

The store logic is tested entirely in the check with two doubles (a fake StoreKit with the plugin's surface, an injectable clock) and one invariant per case; the iPhone is left for the real payment sheet. The ones most often forgotten: **every paid transaction is delivered once** (gate ≠ delivery, same `transactionId` = one, without an id the deduplication does not fire), probabilities drawn from the same constant, guaranteed by id, restoring does not celebrate, catalog ↔ store page parity. Doubles, the full table of invariants, traps (`is_inside_tree()`, real statistic) and the "paying with offers" profile of the harness in `references/store-and-payment-tests.md`: read it whole before touching a store.

## 6. QA of the exported build and validity of measurements (PC/Steam)

What the player sees is in the exported build, not in the source: two builds of a real project passed closing with a `{placeholder}` in the HUD and a notice covering the plate, and another passed closing and QA with flashes that the owner saw when playing it. A map need → tool → line that counts, recipes (build, measure, soft-lock, first hour), a "is it the game's or the measurement's?" table, the verdict and open exit failures are in `references/qa-build-and-measurements.md`. The minimum:

1. Test the merged SHA and the build that comes out of it (number and SHA in the folder and in the build commit). A borrowed source-tree closing: the closing SHA from `docs/SESSION.md` and `git diff --stat <closing_sha>..<build_sha> -- . ':!docs'` empty; against the build's SHA, never against HEAD.
2. The final line is taken from the script (`grep -n 'echo "' tools/<x>.sh | tail`), not from memory. E.g.: `gamepad_smoke.sh` ends with "SMOKE retries…"; what counts is rc 0 + `SMOKE: OK (n checks)` + `SMOKE summary: SCRIPT ERROR 0, Parse Error 0, ERROR 0`.
3. Self-test of each verifier before trusting it; free machine; copy of the real save with sha before = after; tool present in the SHA under test (`git ls-tree`), otherwise NO-DATA.
4. Open every capture and sheet; the menu without a hook is seen only by the eye; visible version = the project's.
5. What exists only in the .app is looked at in the .app: signature (`codesign --verify --deep --strict` always; `spctl -a -vv` on every shipment outside Steam, rejected = NO-SHIP for that shipment), scenarios with `--build`, gamepad (no tool: by hand or NO-DATA stated).
6. Open exit failures of the game (e.g. flashes that exceed the photosensitivity limit, a collapse that cannot be seen, a hole where the player gets stuck): each with its tool or scenario; NO-DATA on an exit P0 = NO-SHIP.
7. The exit also requires the streamer judgment of THIS build: another build number = expired = NO-SHIP until re-judged.
8. Before a NO-SHIP over a figure: same seed twice, window not truncated, no foreign load; if it does not reproduce, the failure is the harness's.
9. Verdict SHIP / NO-SHIP / **INCOMPLETE** (something did not run or was not read): never rounded up to SHIP.
