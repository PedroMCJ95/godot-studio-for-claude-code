---
name: starting-a-new-game
description: >-
  Use when the project owner asks for a brand-new PC/Steam game in Godot ("make a new game", "start another game",
  "I have a game idea", "make me a game like X", "prototype a game", "I'm going away, you handle it"), or asks where
  a game stands or whether to move on ("what stage is it at?", "move to the next stage", "stage gate", "is it ready
  for production?"). For production of a game already under way, directing-the-game-studio.
---

# Create a new game, from idea to Steam

## Principle
A game is made in **stages with gates**: you do not enter the next stage without passing the gate of the previous one, and only the gate changes `stage` in `project.yaml`. Method adapted from donchitos/claude-code-game-studios (MIT, Copyright (c) 2026 Donchitos: `gate-check`, `prototype`, `vertical-slice`, templates); the text is original. Precedence: what the owner asks → the game's decision log → the repo's `CLAUDE.md` → this skill.

## Startup (always the same)
1. Name and folder: `bash ~/.claude/skills/starting-a-new-game/new-game.sh "<Name>" <projects-folder>/<slug>` (a repo with `project.yaml`, `CLAUDE.md`, `docs/`, `tools/` with gates, `tests/`, `docs/templates/`; `git init` plus an initial commit of the skeleton, no push). If the owner gave no folder, that is the default path: decide it and write it down.
2. Project memory: the literal request, the owner-decision log (`docs/DECISIONS.md`, see `decision_log` in `project.yaml`), `MEMORY.md`. Decision log from minute 1.
3. Read `project.yaml`: `stage`, `automation`, `max_godot_agents`, `always_ask`. With `autonomous`, or if the owner said "I'm away / don't ask me anything", **ask nothing outside the 3 touches below and the 4 categories**.
4. The skeleton's initial commit is made by `new-game.sh` itself (explicit paths, no push) so worktrees see `tools/` and `CLAUDE.md`. Later commits: only your own paths.

## Stages
| # | Stage (`stage:`) | Deliverables | Owner agent | Gate |
|---|---|---|---|---|
| 0 | concept | 3 one-pagers + 1 concept art each (made by `game-concept-artist`); the owner picks | `creative-director`, `game-concept-artist` | `references/gate-concept.md` |
| 1 | design | `docs/pillars.md`, `docs/DESIGN.md`, faceted low poly style bible (born from the chosen concept arts: hex palette and proportions measured by `game-concept-artist`), ADR-0001 | `creative-director`, `game-concept-artist`, `technical-director` | `gate-design.md` |
| 2 | prototype | disposable prototype + report with a measured CONTINUE/PIVOT/KILL verdict | `game-prototyper` | `gate-prototype.md` |
| 3 | slice | one playable piece at final quality + report | `game-producer` with the owners of each path | `gate-slice.md` |
| 4 | production | backlog closed in waves | `directing-the-game-studio` | `gate-production.md` |
| 5 | polish | feel, sound, fps, gamepad, Deck | `game-feel-artisan`, `game-sound-designer`, `fun-reviewer`, `godot-playtest-qa` | `gate-polish.md` |
| 6 | launch | checklist, certification, build on a non-public branch | `steam-release-engineer` (`publishing-godot-games-on-steam`) | `gate-launch.md` |
The templates are in `templates/` (and copied into the game's `docs/templates/`): pillars, design-document, adr, prototype-report, slice-report, launch-checklist, steam-certification; plus roadmap, quality-bars and newsletter (see "Quality first" below).

## Stage 0: concept (the only place where the owner chooses)
1. If the owner gave a reference ("like <published game> but in a forest"), it fixes the genre and the engine; the 3 concepts vary in fantasy, pacing and twist, and do not leave it.
2. 3 one-page concepts in `docs/concept/<n>-<slug>.md`: one sentence, fantasy, 10 s / 10 min / 10 h loop, what makes it different, first risk and its falsifiable question. Each with 1 concept art, made by `game-concept-artist` (variants, sheet and choice by criteria; in stage 1 its card feeds the style bible): `~/.claude/bin/img-gen.sh "prompt" docs/concept/<n>.png` (model `schnell`, commercial use OK; **never `--model dev`**; if the endpoint is saturated, retry later, with no `dev` fallback on an asset of a game that is sold). Look at the images before showing them.
3. **Touch 1**: PushNotification with the 3 headlines and the path of `docs/concept/`, and **wait for the owner's choice**. The studio does not choose the concept alone (it is `new_product`); while waiting, nothing is advanced or prototyped. If the owner does not answer, the notice is repeated when a session reopens; nobody chooses for them.

## Stage 2: prototype with a measured verdict
1. Brief for `game-prototyper` (in a worktree, handoff ≤ 60 min): question, **criterion per metric written before measuring** (how it is computed and CONTINUE/PIVOT/KILL bands with no gap; performance as p99 of CPU/GPU work in ms and dropped frames, not fps: Metal caps at 60), mode (A isolated scene / B variant behind a switch), measured platform (Windows and Deck unmeasured), baseline, run count against the cap, `REPORT → docs/reports/<date>-game-prototyper-<ROW>.md`. Recipes, measurement and paid-for traps: `references/prototyping.md`.
2. Delivery: `docs/prototypes/<name>.md` from `templates/prototype-report.md` (baseline and variant in the same table, no empty cells) + captures in `docs/evidence/<ROW>/` + verdict CONTINUE / PIVOT / KILL / INCONCLUSIVE read literally against the criterion.
3. **Touch 2**: KILL or PIVOT is decided by the owner (PushNotification with the data and a proposal); CONTINUE goes ahead on its own. A concept allows one PIVOT; if the second round fails, KILL is recommended and the question goes back to the owner as a product question.
4. The prototype code does not go into production: it is rewritten; the branch stays unmerged and is cited.

## How a gate is passed
1. Read `references/gate-<stage>.md` and **run every check**; a parse is not an execution, an agent report is not evidence (look at the capture, run the command).
2. Write `docs/gates/<stage>-<YYYY-MM-DD>.md` with each point, what was looked at and the result. The gate is passed by an agent other than the one that did the work (or the main thread by another route).
3. Verdict: **PASSES** → change `stage`, add a line to `docs/SESSION.md`, **PushNotification** ("<game>: stage X → Y") and a short report in `docs/LOG.md`. **RISKS** → in autonomous mode they are written in `docs/DECISIONS.md` with the why and work continues, unless they fall in the 4 categories (then that point is set aside and a notice is sent). **FAILS** → it does not advance; fix it and repeat **the whole gate**.
4. `stage` is never edited by hand, and a stage is never skipped "because it's almost there".

## The owner's touches
1. Choose 1 of 3 concepts (stage 0). 2. KILL or PIVOT a prototype (stage 2). 3. Publish on Steam (stage 6: prepare everything, upload to a non-public branch and wait for their explicit OK in that message). Besides, the 4 categories of `always_ask`: money (Steam fee, paid assets, APIs), security (credentials), irreversible (`git push`, publishing, deleting), new_product (changing a pillar). Everything else is decided, written in the log and work continues. Asking outside this is a failure.
4. **Their playtest at each milestone, 20-30 min (the owner).** When a milestone's gate is reached: build + a 5-line script of what to look at + PushNotification. The milestone stays "pending the owner" in the roadmap and **the studio does not stop**: it continues with the next items on the integration branch. The milestone is not considered passed without their playtest; their notes go first, are split into rows the same day, and they get an answer on what goes in and what clashes with a decision. It is not a question: it is showing them the game early, because their first playtests correct many of the decisions taken without them.

## Quality first, roadmap always (the owner)
- If quality and deadline clash, quality wins. Speed comes from removing waits, rework, paperwork and context, never from skipping verification.
- From day one the game has `docs/ROADMAP.md` (`templates/roadmap.md`: Now / Next / Later, lanes for features and for visuals and feel, "what you will notice · how it is measured") and its private page with captures; the backlog hangs from the roadmap (≤ 15 open rows in "Now").
- Quality per aspect: `templates/quality-bars.md` (10 aspects, grade of the worst criterion, bar per milestone) and `templates/newsletter.md` at each milestone. A rubric that would not have caught what the owner saw while playing is not valid: fix it the same day.
- **Milestones (equivalence with the stages above)**: M0 concept = stage 0 · M1 playable blockout (gray boxes, 10-minute loop, player measurements; tested BEFORE adding art) ≈ stage 2 · M2 visual target (one corner at final quality + bible + triangle and fps budget) = visual part of stage 1 · M3 first publishable playable (one zone with everything; CONTINUE / PIVOT / KILL) = stage 3 · M4 alpha (all features; afterwards only data and polish) and M5 beta (all content, 0 blockers) = stage 4 · M6 candidate (newsletter above the bar) = stage 5 · M7 submission (≥ 7 working days ahead) = stage 6. No topic is left open from milestone to milestone: what a milestone closes is not reopened without a note from the owner or a red.

## Production and after
- Concurrency (verified in a real project): a spend-guard hook may block more than 3 agents launched in the same turn and ask for an "ok agents" confirmation, which in a session with no human never arrives. Always launch in waves of ≤3 agents per message and wait for them to finish before the next one; do not block the stage waiting for that OK. With Godot: at most 2 agents at a time while the owner uses the Mac (with 3 Godot runs and the queue full, the machine ran out of resources) and one Godot run per agent, in series. `max_godot_agents` in `project.yaml` is the ceiling.
- Content prototypes in a game already in production (mid-game novelty, round 2, last third): mode B of `references/prototyping.md`, behind a switch that is off by default and outside the export. The skeleton does not ship it: when production starts, `godot-engineer` creates it: a single read hook in `core/prototype.gd`, off by default.
- Stage 4: `directing-the-game-studio` (briefs, waves, "done" by type, merge). Stages 5-6 use the same agents and the gates of `tools/gate.sh`.
- Test tools of the skeleton: `check.sh`, `smoke.sh`, `clean_exit.sh`, `seeds.sh`, `gate.sh` (skeleton with `quick|medium|closing`), all with `--self-test` and a temporary HOME. The game completes them with its bot, curve and probes (`testing-godot-games` §4 says in what order).
- The repo is born with `.claude/settings.json` (deny of `git reset --hard`, `stash`, `add -A`, `clean -f`, `rm -rf`; ask for `git push`), 3 hooks (`session-status`, `read-in-chunks`, `report-to-file`), 6 per-zone rules in `.claude/rules/` and `tools/studio/row_done.sh` ("done" by type), generalized from real projects; all with `--self-test`.

## Notice, report and log
PushNotification only at the touches, when a stage passes and when blocked on a category: one line (game, what, what I need). Report in `docs/LOG.md`; checkpoint in `docs/SESSION.md`; every decision in `docs/DECISIONS.md` and in memory. Agent reports go to `docs/reports/`, ≤10 lines, terse.

## Typical mistakes
| Excuse | Reality |
|---|---|
| "Concept 2 is obviously the best, I'll go on" | Choosing the concept is the owner's; without their line in the log, gate 0 FAILS. |
| "I'll reuse the prototype code" | It is rewritten; the prototype answered a question, it is not a base. |
| "The prototype says CONTINUE" | Re-read the table against the written criterion first; if it passes only with another reading (only 1 of 3 metrics met), it is PIVOT or INCONCLUSIVE. |
| "Almost everything passes, I'll change the stage" | Only the gate changes the stage; FAILS = it does not advance. |
| "I'll ask just in case" | Outside the 3 touches and the 4 categories, decide and write it down. |
| "I'll upload the game to Steam / push, it was ready" | Irreversible: only with their explicit OK. |
| "I'll use `--model dev` to make it look better" | Non-commercial only; a concept art that ends up on the store page uses schnell. |
