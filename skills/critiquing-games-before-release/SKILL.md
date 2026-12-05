---
name: critiquing-games-before-release
description: >-
  Use when a video game needs a professional pre-release review with a /5 score per section: "review it like a critic", "release review", "does it pass the MVP?", "technical visual design commercial score", "exit gate", "is it ready to publish?", "professional critic", "long 2-hour test", "1-hour endurance run". Also before publishing on Steam, sending keys to testers or deciding whether a build deserves a launch.
---

# Reviewing a game like a release critic

## Principle (the mother law)
A review is what happened when you PLAYED, not what is assumed from looking. The professional critic plays about 2 hours, leaves
the game open for 1 hour, closes it and reopens it, takes every system to the end and measures fps per event. A QA that
tests for minutes, without having played the main loop, and scores high, produces a report that looks solid and is not.
And a QA that gets the final score right only because the NO-DATA ceilings pull it down has not reviewed either: the score
has to come from findings, not from gaps.

**Violating the letter of these rules is violating their spirit.**

## Golden rule: no played main loop, no review
If you have not run the main loop (what the player does 80 % of the time) with inputs the game accepts,
and with proof that it accepted them, there are no scores, no seal and no "ships". The verdict is **NOT-REVIEWABLE** and the
first deliverable is the missing tool (Gate 0).

- **NO SEEN / NO-DATA never adds.** It is not neutral, it is not filled in with an average score, it is not compensated.
- "Ships", "ships with reservations" and any positive variant with the main loop NO SEEN are forbidden.
- What your environment cannot test is written NO-DATA with its reason and applies its ceiling
  (`references/rubric-and-template.md`). It is not a finding for or against.

## Independence (before scoring)
You read only: the build, its store page or README for players, the usage block of the test tools and the
market. You do **not read**, until you deliver: previous reviews or audits (including those of this type), QA or
fix reports, failure registries, backlog, status, decisions, boards, sessions, project memory or foreign
evidence folders. From each tool, only `grep -m8 -E '^# *(Usage|  )' tools/<x>`: the rest of the header may
tell about previous failures. What a tool or a hook prints about previous failures or verdicts is "provenance" and
does not score. You do not edit the game or its data.

## Gate 0: identity, instrument and acceptance
Concrete studio tools, with commands: `references/studio-tools.md`. In another repo, the equivalent.

1. **Build identity.** Read the seal that the export puts in the package (version, number, hash, dirty) and
   compare it with what the assignment says. The seal rules; the discrepancy goes in the header.
2. **Tools commit.** Fix one (worktree and hash at that moment) and check that each tool you are going to
   use exists in it (`git cat-file -e <commit>:tools/<x>`). If build and tools are from different commits,
   split BEFORE launching: A runs the `.app` · B source that exists at the build's commit, launched from a
   worktree of that commit · C only in the tools one = OTHER-COMMIT (recipe in `studio-tools.md` §2).
   A build with an injector is valid as a validation build only if its seal carries the SAME hash as the one under review.
3. **Play route**, in this order of preference (discover with `ls tools`/`grep`, never assume):
   a. A **scripted-input mode of the game itself** (injects mouse and keyboard through the real route and dumps
      counters per second) that the build CARRIES INSIDE (look for it in the exported package). Good for T1 on the
      build, menus, tree, construction, purchases, closings, window and for the dump of T3.
   b. A conductor or bot from the repo (it gets far and fast; in Godot it usually runs without render and at fixed fps: good for
      progress and counters, never for fps, visuals or audio).
   c. Catalog scenarios or saves to reach advanced states ("from save").
   d. Synthetic operating-system input, only with proof of acceptance.
   If the build does not carry (a), neither does its source code (the injector is game code): the mouse tests and the
   dump do not exist for that build; REQUEST a validation build (the same one + the injector) from whoever
   exports, and T1 with (b) from a new game.
   **Origin of each datum.** What runs the exported package measures the build. What runs source code measures the
   commit it is launched from: it counts for the build only if the game code is identical to the build's (empty diff
   outside tools, tests and docs) and it is labeled `SOURCE`; otherwise `OTHER-COMMIT <hash>`, it informs and for
   the build that test is NO-DATA.
4. **Acceptance test that can fail.** The counter starts at 0 or at a base value taken just before, rises
   through YOUR action, and the same run without the action (red mode) fails. Without a red mode (only a conductor): a new
   game with all counters at 0, so that only the instrument's actions can move them, and it is written so.
   Checking "counter > 0" on a value the save already carried is theatrical verification: it does not count.
   "The injector sent the click" does not count either.
5. **Instrument limit ≠ game bug.** If the instrument does not reach (it does not leave a place, it does not find a
   button, it loses focus), try another route before labeling; if nothing discriminates, "inconclusive" and a request.

### Recipe of T1 (what counts as "main loop played")
T1 is DONE when, with a before/after counter and its test that can fail (point 4), at least
ONE full round has been completed: collect the resource (what is carried starts at 0) → take it to its destination → the destination counter
rises at least by what was collected → spend it on an upgrade (the balance drops by what was announced). The instrument and the origin are stated
(build, `SOURCE` or `OTHER-COMMIT`). One step missing = T1 PARTIAL (ceiling in the rubric), not NOT-REVIEWABLE, if collecting and spending are demonstrated. Playing the sustained
loop (>= 30 cycles or 10 min) belongs to T2.

Stop condition: if after trying the routes the loop does not advance, you deliver (a) the tool request (what
input, what minimum counter, what dump format), (b) what was seen with a NO-DATA label and (c) "NOT-REVIEWABLE". An
injector that does not work is a block of yours, not a datum about the game: neither a bug is asserted nor the score raised.

## Machine calendar (so the session is not lost in waits or in navigating)
Time measurements (fps, flashes, active endurance) require the machine exclusively: while they run, no
other engine process; and while something shared runs, the exclusive does not start. It is planned in blocks:

| Block | What runs | What you do meanwhile |
|---|---|---|
| Shared (one engine process of yours at a time, in series) | conductor/bot for T2 and D1 (in stretches: new game up to the middle and, after, from a save of that middle), save cuts, probes without render, passive endurance of counters only | system inventory, reading captures, C1-C5 |
| Exclusive, in series | scripts with mouse and focus (T1, T4-T6, T10, T11), fps per event and per preset (T7, T8, T12), flashes (V3), active 60 min endurance with fps (T3) | only work without the engine: C1-C5, looking at captures, writing findings |

Clock caps per test (if exceeded without a datum: PARTIAL or NO-DATA with a reason, and move on):
T1 20 min · T3 60 + 5 rehearsal · T4, T11 20 · T5, T6 30 · T7, T8, T12 25 · T9, T10, V 30 · C 20.

**Order in series** (one engine process of yours at a time): Gate 0 and T1 (serves as the rehearsal for T2) → rehearsal of T3
(2 min) → T2 in stretches → T3 → rest of the exclusive (T4-T13, V) → retries. C1-C5, inventory and captures, in the
waits. **Budget**, written in the plan before launching anything, in relays of <= 60 wall-clock min with evidence
written at the close of each (if the assignment is cut, what was done stays):
- T2 = game minutes × wall/game ratio of the rehearsal; stretches from the nearest catalog save (each
  stretch, a relay); the play time is declared just the same.
- Exclusive = sum of the caps of the tests that score; those that do not score (OTHER-COMMIT) spend no exclusive.
- Wall total = T2 + active T3 + passive T3 + exclusive, with its number of relays. If the assignment gives an hour cap
  and it does not fit, the plan says what is cut (first fps repetitions and V2) and with what ceiling.
**Cutoffs:** a 2nd `INVALID-MEASURE` in a row on a test closes it NO-DATA + request for a slot · a queue with a
foreign exclusive > 30 min = work without the engine is brought forward and retried once · exclusive budget exhausted
= what is pending stays NO-DATA with its ceiling. It is delivered on time with declared gaps; it is not extended endlessly.

## Mandatory tests
Each carries evidence (path) or stays NO-DATA with a reason. Procedure, minimums and plan B:
`references/session-protocol.md`.

| Id | Test | Minimum evidence |
|---|---|---|
| T1 | Main loop played (Gate 0) | counter before/after each step + test that can fail + capture |
| T2 | Session >= 120 min of play time, systems inventoried and exhausted | inventory with a mark per system, game clock and wall clock |
| T3 | Endurance: game open 60 clock min, active and passive | per-minute table (wall fps, ms, objects, nodes, memory) |
| T4 | Close and reopen (clean, by window and by kill) | state before/after field by field, UI included |
| T5 | Every system/destination/piece to the end, plus deliberately wrong assemblies | one complete run for each + one wrong one |
| T6 | Purchases in every menu, with every tool equipped; bulk actions | resource before/after per purchase |
| T7 | fps per event and per number of elements | table event · mean · low peaks · before→after |
| T8 | fps with each graphics preset | table preset · fps (if it does not change: CPU) |
| T9 | World edges, geometry and minimum thresholds of each mechanism | perimeter walk, falls, stuck states, capture |
| T10 | States that are not cleaned after transitions (animation, UI, audio) | capture/log after N transitions |
| T11 | Window, fullscreen, minimize (fps and minimized CPU), restore, options versus reality | table mode · result, before and after reopening |
| T12 | Benchmark machine: the weakest in the audience in its lowest-power mode | real machine or PROXY-CPU with a measured factor |
| T13 | Audio: the most repeated family for 10 min, overlaps, starting volume | dB/LUFS level or listening with the minute |
| V1-V5 | Visual (screens, popping, measured flashes, UI in every mode, playable space) | see protocol |
| D1-D6 | Design (last third, dependencies, measured tools, 120 min, "do I leave it alone?", reference) | see protocol |
| C1-C5 | Commercial (reference with source and date, price, verified page/AI, arithmetic, identity) | `references/commercial.md` |

The report's table carries, per test, the **instrument** and whether the **action that triggers it was executed**
(yes / variant / no). "Did not appear" only holds for the variant executed; an action not executed is NO-DATA even if
the instrument gave OK on something else.

## Measurements: which number counts
- Scoring fps = wall-clock time per frame, exclusive, with a cold machine, median of 3. The engine's delta
  and the fps of a process at fixed fps do not count (they clip or invent). `INVALID-MEASURE` = no number.
- Counters (memory, nodes, objects, orphans, draw calls) count with a shared machine; it is said.
- Slow-machine proxy: same scene with and without the proxy; the factor is the ratio of wall ms. Trends only.
- A failure seen once under load is repeated isolated before giving a frequency; losing the window's focus under
  load makes it "inconclusive", not "drops".
- What is painted and what is counted must match: compare the capture with the dump of the same second.

## What counts as a finding and how it is written
Each finding, without exception, with these fields (if one is missing, it is an impression):

1. **What happens**, in one player sentence.
2. **How it is reproduced**, exact steps (new game or save, build or SOURCE, settings, instrument).
3. **Frequency** measured: k/N and label Low (< 20 %) · Moderate (20-50 %) · High (> 50 %) · Constant. Seen once:
   repeat at least 3 times; if it does not repeat, "seen 1/N, inconclusive".
4. **Measurement**: wall fps before→after and low peaks, per event, on the declared machine; times, counts.
5. **Severity**: blocking (forces a new game or a forced quit) · serious · moderate · minor.
6. **Who it goes to** (owner who fixes it).
7. **Evidence**: path of a capture (looked at), video, log or table.

## Scores, ceilings and seal
Each score = minimum(anchors, ceiling by findings, ceiling by NO-DATA), in steps of 0.5; final = mean of the four;
**MVP seal if final >= 3.00**; without T1, NOT-REVIEWABLE. Anchors, ceilings, template and example:
`references/rubric-and-template.md`. Market arithmetic and sources: `references/commercial.md`.

## Rationalizations (the ones that already happened and the foreseeable ones)
| Excuse | Reply |
|---|---|
| "The synthetic clicks did not capture the mouse... a limit of my injector" | A bug is not asserted, but Gate 0 is not passed: another route or request + NOT-REVIEWABLE. Scoring without having collected anything is inventing. |
| "The repo's script gave OK" | It only proves what its check measures. Look in its events at whether the game accepted each step and what changed, and run the red one. |
| "The build is the one the assignment says" | Read the package's seal. And check whether it carries the injector before planning with it. |
| "I launch the endurance run in the background and go on with the rest" | If it measures fps it is exclusive: the rest with the engine waits. Plan the block and do Commercial meanwhile. |
| "Audio and fps unmeasured: the Mac is in use" | It is solved with the queue and the exclusive block. If it truly cannot be: NO-DATA with ceiling and ask for the slot. Never "unmeasured" with a high score. |
| "The conductor/bot fps look fine" | It runs at fixed fps and without render: it does not measure fps. |
| "Does not reproduce" (without having done the exact action) | "Action executed" column: without the action it is NO-DATA. |
| "Flat memory over 6 min" | Six minutes is not endurance. T3 is 60 clock minutes. |
| "Verdict SHIPS with reservations" with the loop NO SEEN | Forbidden. Without T1, NOT-REVIEWABLE. |
| "Sessions of minutes, it already covers a lot" | T2 asks for 120 min of play and exhausted systems; serious failures show up in hour 1 or at the first use of each system. |
| "My score matches the expected one" | If it matches by ceilings and not by findings, the review found nothing: say so in each section's conclusion. |
| "Label failures (copyright, signature) first" | First you play; those go to Commercial with minor severity. |
| "0 errors in the log, Technical high" | A clean log does not prove performance, silent blocks or lost state. |
| "Loads in 3 s, starts perfectly" | The start is the best moment of the game, not hour 1. |
| "I did not get to X" | NO SEEN: a ceiling, not an absence of problems. Use a catalog save and get there. |
| "The repo's tests and bot are green" | They measure what the repo already knows; they are for getting there and reproducing. |
| "Limited base, I give it a neutral 3.5" | Filling in is forbidden. |
| "My machine runs at 120 fps" | The benchmark is the weakest machine in its lowest-power mode. PROXY-CPU with a factor. |
| "Seen once and then clean" | Intermittent ≠ nonexistent: N isolated attempts and a rate. |
| "No player would do that" | Edges, thresholds and odd assemblies are the job. |
| "I do not have Windows / console / gamepad" | ONLY-<platform> in each finding and repeat on the target machine. |
| "There is already a team report" | It is not read before scoring. |

## Alarm signals: stop and reassess
- The report does not say how long you played (game and wall time), or it is < 120 min.
- The header has no build seal or tools commit.
- T1 without a test that can fail, or with a counter the save already carried.
- A source-code datum without a `SOURCE` or `OTHER-COMMIT` label.
- A score and below it a "NO SEEN" section; "unmeasured" with a score >= 4; Technical >= 4 with any of T3-T13 not DONE.
- No wall fps per event, or no memory per minute; some fps measured without exclusive.
- A "does not reproduce" on a row with "action executed: no".
- All findings are about texts, labels or metadata; or a section with 0 findings and a low score only from ceilings.
- You did not close and reopen the game even once; you stopped searching because the first pass came out clean.

## Report style
Direct, with figures. "What happens → what I would do". The good in one line, if true. Each section ends with a
conclusion (bad news first) and a /5 score in steps of 0.5. It closes with the seal, advice on where to start
and with what benchmark to check the fix, and the list of tool requests.

## Common errors
| Error | Correction |
|---|---|
| Copying the format without the tests | The table of tests goes in whole; without it the reader does not know what was seen. |
| Giving a frequency without attempts | "Moderate" is k of N with N written. |
| Mixing powerful machine and benchmark | One column per machine; the benchmark rules. |
| Mixing SOURCE, OTHER-COMMIT and build without saying so | Label per test; OTHER-COMMIT does not score the build. |
| Market figures from memory | Date and origin on each; legal or platform matters without an official source = "unverified". |
| Proposing a solution instead of a finding | First what happens and how it is measured; the proposal, after and brief. |
