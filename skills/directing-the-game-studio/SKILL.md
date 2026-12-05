---
name: directing-the-game-studio
description: >-
  Use when a PC/Steam game made with Godot (3D, incremental, first person) gets a big or cross-discipline request
  - "improve the game", "like a studio", "audit the game", "what do I do first", "launch whatever agents are needed",
  "I'm showing it tomorrow", "don't ask me anything", "I'm going to sleep", "keep going on your own", "autonomous",
  several requests at once after playing, playtest notes - or when deciding which studio agent and skill take a job,
  how many run at once, how they merge and when something is "done" or can ship. For mobile F2P games, use the
  agencia-juegos-movil-f2p skill (not included in this kit).
---

# Directing the studio

## Principle
The main thread does not do the work. It **splits it into cards**, **routes** it to the owning agent with its skill, **limits** what runs at the same time, **merges** and **checks by another route** before saying "done".

The repo's rules (gates, temporary HOME, machine queue, git, file ownership) are in its `CLAUDE.md` and in `project.yaml`: they are read first and rule over this skill. Precedence: what the owner asks for → the project's decision log → the repo's bible and `CLAUDE.md` → skill.

This skill does not copy project figures. Caps, bands and gates are read from their source: `project.yaml`, the repo's `CLAUDE.md` and the `# Usage` header of each tool. The lessons the method already paid for are in `references/known-pitfalls.md`; the producer's long recipes, in `references/producer-recipes.md`.

## When opening a session, after compacting or on receiving an order
1. `date '+%Y-%m-%d %H:%M %Z'`. No time is written without reading it in that same turn.
2. `docs/SESSION.md` (only appended to at the end) and then `docs/STATUS.md` in sections (`grep -n '^#'`, `sed -n`).
3. `project.yaml`: `stage`, `automation`, `max_godot_agents` and `always_ask`.
4. Real state, which rules over what the panels say: `git worktree list`, `git log --oneline -5 <integration>`, `pgrep -fl -i godot` and `tools/lib_queue.sh status`.

## Autonomous mode
Method adapted from donchitos/claude-code-game-studios (MIT, `automation-modes.md`). If there is no `project.yaml`, work is autonomous only if the owner said "don't ask me"; if they did not say it, ask as usual.

With `automation: autonomous`, the owner is stopped **only** for four things:
- **Money:** paid assets or APIs, fees.
- **Security:** credentials.
- **Irreversible:** push, publishing on Steam, deleting branches or repos.
- **New product:** the concept of a new game, killing or pivoting a prototype, changing a pillar.

Everything else is decided **following what the owner has already said**. Each decision is noted in the log (canonical, plus the copy `docs/DECISIONS.md`) with date, decision, source and how it was applied, and work continues. Asking outside the four categories is a failure.

- **Row in one of the four categories:** it is set aside (branch and note in `docs/LOG.md`) and the wave continues with the others.
- **Notices to the owner:** PushNotification only when changing stage or when blocked on a category.
- **"Don't ask me"** does not remove the "done" by type, the agent cap or the report to file.
- **Owner test per milestone:** 20-30 min. The owner is left a build, a 5-line script and a PushNotification. The milestone is marked "pending the owner", work continues on integration and the owner's notes come first. It does not count as asking.
- **Never stop:** no turn is closed without something in flight. When an agent delivers, the next one is launched in the same turn.
- **Quality first:** `docs/ROADMAP.md` rules over the backlog. Each row hangs from a roadmap item and "Now" has <= 15 open (the `[R:Exit]` ones do not count). A new finding enters "Now" only if it blocks the milestone's exit. If quality and deadline clash, quality wins: speed comes from removing waste, not verification. Per milestone, a quality bulletin with `docs/quality/quality-bars.md` (templates in `starting-a-new-game/templates/`). Daily build with 5 lines of "what you will notice".
- **Exit freeze:** if the log freezes the content for the release, only fixes, polish, Steam and whatever removes a FAILS get in. Everything else goes to "Later" with its D-x.
- **New game** (concept, design, prototype, slice, launch): skill `starting-a-new-game`. This one covers **production**.

## Routing
| Request | Agent (`subagent_type`) | Skill it loads |
|---|---|---|
| curve, costs, tree, prestige, pacing | `incremental-designer` | `designing-incrementals` |
| measure pacing or difficulty without changing anything | `balance-analyst` (read only; if it comes out of band, the change belongs to `incremental-designer` on a separate branch) | `designing-incrementals` |
| "it drags", "wall", "I don't feel stronger", compare with the best | `incremental-mechanics-reviewer` | `designing-incrementals` (+ `references/reference-games.md`) |
| "it doesn't feel right", camera, hands, resources flying toward the player, flashes | `game-feel-artisan` (`model: "opus"`) | `first-person-3d-game-feel` |
| creatures, helpers, enemies, elite, feet, animations | `godot-3d-animator` | `animating-godot-creatures` |
| HUD, menus, on-screen tree, gamepad, cut-off text | `pc-ui-designer` | `designing-pc-and-gamepad-ui` (+ `godot-ui-control`) |
| sound and music | `game-sound-designer` | `first-person-3d-game-feel` ("Audio" row of the range table). With frozen content: SFX variants and pitch; no new music |
| simulation, save, migration, tests, tools, fps | `godot-engineer` | `testing-godot-games`, `optimizing-godot-3d` |
| scenes, autoloads, uids, shaders, physics, creature AI | `godot-engineer` (feel shaders: `game-feel-artisan`) | `godot-nodes-scenes` (+ `tools/check_godot_project.py` at close), `godot-shaders`, `godot-physics`, `game-ai` (supporting) |
| concept art, "how should X look", piece **without a look decided in the log** | `game-concept-artist` → its card goes to `lowpoly-modeler`. With the look already decided this step is skipped | `modeling-faceted-lowpoly` (§ "From concept to model"). FLUX only as internal reference; no image AI in the game, capsule, cover or logo, unless the log says otherwise |
| new or remade low poly model | `lowpoly-modeler` (`model: "opus"`) | `modeling-faceted-lowpoly` |
| logo, brand, manual, app icon | `game-brand-designer` | `designing-game-brands` (hand-made SVG, 3 directions; the owner chooses; never image AI for the logo) |
| cover, key art, Steam capsules | `lowpoly-modeler` (Opus) with the director reviewing; Blender render with real models, no concept if the look is already in the log | `composing-steam-key-art` |
| does this belong in the game? tone, pillars, verdicts | `creative-director` | this one |
| backlog, roadmap, order, STATUS, report, judges board, notes → rows | `game-producer` | this one |
| play the build and look for failures | `godot-playtest-qa` | `testing-godot-games` |
| "would the streamers like it?", judgment before keys or demo | `streamer-judge` | `judging-like-incremental-streamers` |
| "review it like the critic", /5 grade, MVP, is it ready to publish? | `release-critic` | `critiquing-games-before-release` |
| is it fun? routes, dead time, "good feeling" | `fun-reviewer` | `reviewing-game-fun` (+ `level-design`) |
| export, Steam, Deck | `steam-release-engineer` | `publishing-godot-games-on-steam` (+ `steam-publish`, `godot-export`; `check_steam_build.py` of `steam-publish` before steamcmd) |
| review the branch before merging, ADR, fps or memory budget | `technical-director` | this one (read only; writes `docs/adr/` and a report) |
| disposable prototype, spike CONTINUE/PIVOT/KILL | `game-prototyper` | `starting-a-new-game` (stage 2, `references/prototyping.md`) and this one (`prototypes/`, report in `docs/prototypes/`; its code does not go to production) |

- **Third-party supporting skills:** generic. The studio's own and the repo's `CLAUDE.md` rule over them.
- **Before routing:** `ls ~/.claude/agents ~/.claude/skills`. If the agent is missing, use the closest one in the table with the role copied into the card (never `general-purpose` for a row). If the skill is missing, use the closest one and say so.
- **Worktree:** every agent that writes is launched with `isolation: "worktree"`.
- **Opus:** only on the agents the owner chose, passing `model: "opus"`, because the `model` in the agent's file is not enough. QA and verification, on Sonnet.

## Pre-flight (before launching the first one)
1. What the agents have to read is **committed on the integration branch**: worktrees start from HEAD and do not see what is not tracked.
2. Worktrees and processes of other sessions are set aside or waited for; otherwise they dirty the baseline.
3. `df -h /System/Volumes/Data`. Each worktree with an imported `.godot` takes about 2 GB; with less than 20 GB free, clean first (§ Merge and close). Before each wave, also `git worktree list | wc -l` <= 10: with more, `unlock` + `remove` the delivered ones, or do not launch.
4. Baseline with no agents running, to a file.
5. Ledger in the scratchpad: literal request, assumptions, base SHA and branches.
6. If a metric has no probe, the first assignment is the probe with its baseline. The fix comes after.
7. If the last D-x of `docs/DECISIONS.md` lags behind the canonical log, the director is assigned the copy before launching: agents and the CLASHES of `card.sh` read the copy. Meanwhile, the missing D-x are added by hand in each card.
8. For each note or row, `git log --all --oneline --grep='<ROW or word>'`: if a branch with the work already exists (e.g. a `<ROW>` branch already done for an already logged decision), the row is merging it and verifying it, not starting from scratch.
9. **Plan to the owner or the producer:** always closes with the waves (rows, agents, how many with Godot <= 2, <= 3 launches per message, what goes in series) and the estimated cost. Without those two blocks, do not launch.
10. The card of every agent that launches Godot (also `general-purpose`) carries: "check, gate or measurement without a final line: do NOT relaunch; look at the log size and `df -h /`; <= 1 relaunch, with the cause stated". The 12 profiles already carry it; the card repeats it.
11. If something stops on ENOSPC, diagnose before asking the owner to delete: `df` twice 15 s apart, `lsof -p <godot pid>` (REG files open for writing) and `ps -o ppid,command`; stop the agent that relaunches (TaskStop) and `kill` the specific PIDs (the generic `pkill -f` is denied by the classifier). Real case: a view `while` loop without an exit wrote ~250 MB/s of SCRIPT ERROR to the check's temporary log and the agent kept relaunching it.

## Assignment card
It is generated with `tools/studio/card.sh <id> --agent <type> --type logic|visual|data|feel` and is not written by hand. The script puts in the row, the JUDGE and CLASHES blocks, the method, the evidence by type, the `REPORT →` line with a **relative** path, step 0 against the integration branch and the limits. Before launching it, add:
- `grep` of VERDICTS and of the D-x that cite the row. A fixed card once clashed with an already logged verdict.
- **SCENARIO**: the save to test from, `tools/try_on.sh <scenario> --action=capture|smoke|probe:<n>`, with the catalog in `tools/saves_index.tsv` (`--validate <scenario>` without Godot). `probe:<n>` runs that branch's probe but NOT from the scenario (no probe reads `TRY_ON_SAVE`). fps: `tools/fps60.sh --only=<scenario>` (the project's fps matrix). No whole games to iterate.
- **Relay**: <= 60 min, with a falsifiable deliverable. Verification is done by ANOTHER agent.
- **Godot:** "one run at a time, in series, through the machine queue".
- **Release-critic section** if it touches performance, stability or looks.

If the repo has no `card.sh`, the same parts are written by hand: role and skill · finding and falsifiable goal · own paths and what it does NOT touch (with the D-x) · method (baseline, one hypothesis per change, level gate, three attempts without converging ⇒ stop) · evidence and type · `REPORT → docs/reports/<date>-<agent>-<row>.md` · summary of <= 10 lines in terse style.

## "Done" by type (blocks closing the row)
| Type | Minimum evidence |
|---|---|
| logic | new case in `tests/cases` that fails without the change + `CHECK: OK` |
| visual / UI | screenshot in `docs/evidence/<row>/` **opened with Read by the main thread** (each image; the name is not enough) |
| data / economy | curve or bot (3 seeds) within band, in the final batch; while iterating, the scenario |
| feel / animation | frame strip in `docs/evidence/<row>/` looked at |
| documents | each new row is split with `tools/studio/row.sh <id>`; the cited paths exist |

- **Check:** `bash tools/studio/row_done.sh <row> <type>`.
- **A parse is not an execution:** "loads without errors" closes nothing.
- **Mixed row:** one piece of evidence per type.
- **No evidence:** it stays "unfinished" and is said so in the report.
- **Numbers that scale:** after changing a fixed number into one that scales, the screenshot and the probe are repeated on the advanced fixture.

## Risk before ordering
| Class | Examples | Rule |
|---|---|---|
| High | economy, save and migrations, simulation, update order | separate branch; with a demo or delivery near it **does not enter** that build: it is left on its branch and said so |
| Medium | animation, creature AI, performance | enters if it passes the batch's medium gate and the screenshot |
| Low | feel, particles, texts, isolated UI | enters with the quick gate and screenshot |

- **Simulation fix that moves gold per minute:** it is a **mixed** row (logic + data) and carries the economy designer from the start.
- **Before a demo:**
  - The last green build is kept as plan B and the new one is exported to another path.
  - **Cut-off time** = demo − (close + export + start, ~1 h). Whatever is not green at that time stays on its branch.
- **The owner asks for something this table leaves out of the demo and also says "don't ask":** it is done on a branch, does not enter, and the owner is told in the launch message.
- **Rows waiting for the owner's judgment:** they are not touched. A before/after is prepared for the owner.

## How many at once and how much it costs
- **Agents with Godot: <= 2, always** (the owner uses the machine while the studio works; with 3 a load of 6 and full swap were measured). It rules over `max_godot_agents` in `project.yaml` when that is higher. Each one does one run at a time, through the machine queue.
- **Without Godot** (documents, cards, analysis): free in parallel.
- **Launches:** the harness's spend-limiting mod, if installed, allows **3 per message**, so launch in waves.
- **More than 3 in total, or an audit:** scope and cost **before**, in one line. If there is a standing permission in the log, it is reported in the report and work continues.
- **Cost:** estimate `n_agents × 2.4 M eq` (an agent goes from ~50k to ~195k of context); measured with `~/.claude/bin/studio-metrics.py <project> [--since <date>]` (in the measured example, subagents were 84 % of the spend).
- **Wave close:** meter with `--since`, 6 lines in `docs/LOG.md`, "Process health" against `docs/metrics/` (detail in `references/producer-recipes.md` R6).
- **How to bring it down:** card with everything inside (the agent does not read BACKLOG, DECISIONS or STATUS); one row and one hypothesis per agent; long outputs to file; no wait loops; hard diagnosis in the main thread and code on Sonnet; status documents by script or one per wave.
- **Watching:** agent worktrees are checked every 5 min. A new commit raises an alert (it is merged as soon as it arrives), and so does an agent idle >= 10 min with no files or processes. The panel's state is not valid: a "completed" may be waiting for its children.
- **Long tests, at the end:** full conductor, curve and 3-seed bot, close with a real save, full judgment and exported QA go in ONE final batch before the build. While iterating: scenario + the agent's quick gate + medium per batch.
- **Disk:** `df` before and after each wave; if it drops several GB in 15 s or ENOSPC appears, the wave is stopped and Pre-flight 11 is followed; the owner is never asked to delete without a diagnosis.
- **Workflows:** never, unless the owner asks for it in that message.

## Judges and critic inside the loop
Judgment does not generate data: it translates measurements. That is why it comes in earlier, at three levels.

| Level | When | What | Cost |
|---|---|---|---|
| Row | when writing the card for what the player sees, hears or expects | **affected judge** (the N of `N_JUDGES` in `tools/studio/judges_board.sh`; 14 in the example), **judge's goal** with the tool that measures it, **clash** with D-x and release-critic section | 0 agents |
| Batch | after each merged batch | `tools/studio/cheap_judge.sh <gate logs>` and `judges_board.sh --delta <base-sha> <sha>`: only what the batch touches is re-measured. The plateau judges (4 and 5) never come out PASSES from here | 0 agents |
| Milestone | when the board has gone 3 batches without judgment, unless the log says to leave the long one for the final batch | full judgment with `streamer-judge` | 1 agent + measurements |
| Exit (final batch) | before handing out a build for keys, demo or Steam | full judgment with `streamer-judge` + review with `release-critic` on the **exported** build | 2 agents + measurements |

- **Exit gate:** the one in the repo's `CLAUDE.md`. Example exit gate (the project sets its own):
  - no analyst or veteran judge in FAILS (BORDERLINE goes to patches);
  - release-critic grade >= 3/5 (MVP);
  - 0 bugs in the first hour;
  - `GATE closing --with-real-save` green.
  NO-DATA or expired = it does not ship. It goes in the first line of any exit proposal.
- **Judge or critic recommendations:** they are rows that are launched without asking, except money, security, irreversible actions, price and AI disclosure (the owner decides).
- **Approved elements:** frozen until their fingerprint changes (`tools/studio/elements.sh --pending`).
- **Board:** only by script, with `judges_board.sh --batch|--register|--board` and `tools/studio/board.sh`. Never by hand.
- **Preflight of numeric goals:** before spending Godot, derive the result with a script on already measured data. If the arithmetic does not close, the goal or the lever changes there.
- **Second "not met":** two lines with which goal clashes with which, using the figures already measured, and the director's verdict. There is no third blind delivery.
- **The instrument before the measurement:** if the tool does not represent the player (it does not buy what the player buys, the bot gets stuck where the player gets out, it cuts off before the end), the first row is fixing it.
- **Gap goals:** "<= N s in a window" is first asked whether the gap is truncated before accepting it.
- **Measurements under high load:** if the queue says INVALID-MEASURE, no number is given.

## Merge and close
- **The main thread does it**, on the integration branch, from lowest to highest risk, with `tools/studio/merge.sh <branch> --in=<integration> [--docs-only] [--check=…]`. The script verifies the clean worktree, the paths, the base and the zone, and removes the worktree.
- **Before merging:**
  - `git -C <worktree> status --short` empty. What is uncommitted does not travel: the green it gave in the worktree is not valid.
  - `git diff --name-only <integration>...<branch>` read.
  - Verifying and merging never go in the same command.
- **Branch whose step 0 was an ff to integration:** it is merged into integration, never into master.
- **Gate per batch:**
  - The agent already passed the quick one and its zone's. On integration, **one medium per batch**.
  - If the batch goes to master or to a build in the same batch: **direct close with `--stop`**, because the close already contains the medium.
  - Red ⇒ `git revert -m 1` of that merge and the rest continues.
  - Long gates with `caffeinate -dims`. A red for time with an empty log is first the Mac asleep: `pmset -g log | grep -E ' (Sleep|Wake) '`.
- **Own verification:** after merging, on integration, not in the agent's worktree. If integration breaks, the agents that branched from it are notified.
- **Cleanup:**
  - If `merge.sh` says "NOT removed … locked", `git worktree unlock <w> && git worktree remove <w>` in that same turn (without `-f`; if it is dirty, it is not touched and that is said).
  - Agent delivered and merged ⇒ `TaskStop` of its id. Otherwise the owner sees it "stopped" for hours.
- **Agent resumed with SendMessage:** it is asked to answer with `SendMessage({to:"main"})`, because SubagentHandback delivers a single report. "Completed" without a message ⇒ the report is in its transcript.
- **Conflicts:** they are resolved by the owner of the path.
- **Master:** advances only after the whole close. No push without OK.
- **"Ready"** = green close + screenshots looked at by the main thread + save tested with a copy of the real one + exported build started + exit gate if it is for outside. If something fails, fix it and repeat the whole review. What did not close goes in the first line, with its number.
- **Messages to the owner:** one when launching (scope, cost, what is not touched and why) and one when finishing (what changes, build path, what was left out, reds).

## Session state and per-zone rules
- **`docs/SESSION.md`:**
  - Only appended to at the end. One line with the `date` time when launching a wave, per merged batch and when closing the wave.
  - It is committed **on the integration branch**. Committing it on master leaves the agents with an "stale base" and the gate refuses.
  - If an agent says "the gate refuses: stale base", master is merged into its branch and the main thread passes the gate.
- **Zone rules:** `.claude/rules/<zone>.md` load by themselves when touching files of that zone. They are not copied into the card.
- **Documents over 40 KB:** read in sections.
- **Closed rows:** rotated to `docs/archive/`, with proof that not a single line is lost.
- **`tools/studio/board.sh`:** generates the owner's local page. `merge.sh` and `gate.sh` call it.

## Audit by discipline
1. Baseline without agents: medium gate, reference screenshots, fps at rest.
2. Read-only auditors, 3 at a time, each with its skill. Each writes `docs/audit/<role>.md` with <= 20 findings in the format finding · data · rule · metric · cost, and separates what is verified from what is assumed.
3. `game-producer` consolidates into the BACKLOG (one row per cause, silent and expensive first) and `creative-director` gives the verdict: enters, changes or is cut.
4. The main thread checks 3 random findings by another route. The owner receives a short list to choose the next sprint.

## Playtest notes
1. What the owner dictates or leaves in the game is noted verbatim in memory and in `docs/STATUS.md`, with the date from `date`.
2. `game-producer` splits it into rows with an owner (its "Triage measurements" table names tool, scenario and goal per symptom).
3. **Ambiguous note:** two "missing measurement" rows, one per reading, and the measurement decides. Whoever measures and whoever changes can be different agents: both are named.
4. **Note that clashes with a D-x or one already decided:** the D-x of the canonical log is cited; if the D-x already says what to do, the row is applying it, not measuring or asking.
5. **Answer to the owner:** what enters, in what order (waves and cost) and what stays out because of the freeze.

## Method with sources
`references/method.md`: rules from published processes (milestones, roadmap, levels, feel, incrementals, first minutes, art, playtest, Steam), each with its source. Its section is read when planning a milestone, a new space, a playtest or the launch. The levels rule that removes the most rework is to do the blockout with the player's measurements and the route BEFORE the art.
