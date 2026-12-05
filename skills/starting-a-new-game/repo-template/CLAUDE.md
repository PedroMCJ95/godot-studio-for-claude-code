# __NAME__ — studio rules for this repo

PC/Steam game made with Godot 4.7 (GDScript with tabs, Forward+, Jolt). Steam only, never mobile. Status and stage: `project.yaml`. Skeleton created on __DATE__ by the `starting-a-new-game` skill; concept, pillars and decisions live in `docs/`.

- Current design: `docs/DESIGN.md`. Status: `docs/STATUS.md`. Backlog: `docs/BACKLOG.md`. Owner decisions: `docs/DECISIONS.md` (the decision log; see `decision_log` in `project.yaml`).
- Studio (global skills and agents): installed in `~/.claude/` (see the studio's `INSTALL.md`). Production orchestrator: `directing-the-game-studio`. Stages and gates: `starting-a-new-game`.

## Autonomous mode
Read `project.yaml` when a session opens. With `automation: autonomous` the studio only stops for the owner on the `always_ask` items (money, security, irreversible, new_product). Everything else is decided following what the owner already said, written down in `docs/DECISIONS.md`, and work continues. Notify (PushNotification) on a stage change or when blocked. Short report in `docs/LOG.md`; append-only checkpoint in `docs/SESSION.md` (read it before touching anything after a context compaction).

## Locks and zone rules
`.claude/settings.json` denies `git reset --hard`, `git stash`, `git add -A`, `git clean -f`, `rm -rf` and asks before `git push`. The hooks in `.claude/hooks/` show the status when a session opens, force large `docs/*.md` files to be read in chunks, and require each subagent's report file. Each zone's rules (`.claude/rules/`) load on their own when its files are touched. Closing a row: `bash tools/studio/row_done.sh <row> <type>`.

## Stages
`stage` in `project.yaml` is changed ONLY by the stage gate (`starting-a-new-game/references/gate-<stage>.md`), with a report in `docs/gates/<stage>-<date>.md`. Nobody edits `stage` by hand.

## Gates (nothing is "done" without them)
`tools/gate.sh quick|medium|closing` (one final line `GATE <level>: OK|FAIL`). The agent runs quick + its zone's checks after every change; medium once per batch on the integration branch (main thread; red ⇒ `git revert -m 1` of that merge); closing, in full, before master, before exporting or before handing anything to the owner. Only the `CHECK: OK` line of `tools/check.sh` counts (`SELFTEST: 0 failure(s)` is not enough). Also: a real capture someone looked at, and review in a loop until 0 failures. Every tool has a `--self-test`.

## Temporary HOME (always)
Every test, capture or Godot start runs with `HOME=$(mktemp -d)`: the owner's real save and `app_userdata` are never touched (the tools in `tools/` already do it). Exports run with the real HOME. The worktree guard rejects `HOME=…` in compound commands: use a wrapper script.

## Git
- Commit only your own paths: `git commit -m "…" -- <paths>`. Never `git add -A`, `git commit` without paths, `stash`, `reset` or `checkout` of other people's files.
- No push without the owner's OK in that message. Publishing on Steam, deleting branches or repos: irreversible, ask first.
- One agent = one worktree in `.claude/worktrees/`. Step 0: `git merge-base --is-ancestor master HEAD || git merge --ff-only master`. The main thread merges after verifying by another route; when merging, `git worktree remove` in that same step.
- Nothing heavy in git: captures, videos and long logs go to the evidence folder outside the repo (`../<repo>-evidence/<row>/`); in the repo, at most 2 JPGs ≤ 400 KB per row. Copying the repo to a scratchpad is forbidden.
- `.env` never in the repo (`.gitignore` already covers it); before a commit: `git ls-files | grep -i '\.env'` must be empty.

## File ownership
| Paths | Owner |
|---|---|
| `docs/BACKLOG.md`, `docs/STATUS.md`, `docs/SESSION.md`, `docs/LOG.md` | `game-producer` |
| `docs/DESIGN.md`, `docs/DECISIONS.md`, `docs/pillars.md` | `creative-director` |
| `docs/adr/`, branch review | `technical-director` (only reads the game) |
| `prototypes/`, `docs/prototypes/` | `game-prototyper` (its code never goes to production) |
| economy data and balance numbers | `incremental-designer` |
| `core/`, `tests/`, `tools/*.sh`, save | `godot-engineer` |
| creature animation, `view/*_view.gd` | `godot-3d-animator` |
| first-person feel (camera, effects) | `game-feel-artisan` |
| `ui/`, texts | `pc-ui-designer` |
| audio | `game-sound-designer` |
| `tools/export_*.sh`, `builds/`, `export_presets.cfg`, `docs/STEAM.md` | `steam-release-engineer` |
| `assets/models/`, `tools/blender/` | `lowpoly-modeler` |
Read-only: `balance-analyst`, `godot-playtest-qa`, `fun-reviewer`. A change in someone else's path is requested from its owner. Adjust this table as the repo grows folders.

## How the main thread works
- No code in the main thread: subagents write it; the owner gets the result.
- Quality first: `docs/ROADMAP.md` (Now / Next / Later; features and visuals) rules over the backlog, with ≤ 15 open rows in "Now"; quality bars and a quality bulletin per milestone in `docs/quality/`; a daily build with 5 lines of "what you will notice"; the owner plays 20-30 min at each milestone (notify and keep working; the milestone does not pass without that playtest).
- Spend: a brief with everything inside (the agent does not read BACKLOG, DECISIONS or STATUS), one row and one hypothesis per agent, long outputs to a file and only the verdict back, no waiting loops; never `general-purpose` for a row; Opus only where the owner chose it, passing `model` at launch. Meter: `~/.claude/bin/studio-metrics.py`.
- At most `max_godot_agents` heavy Godot agents at once (`project.yaml`), Sonnet by default, report ≤10 lines and the file `REPORT → docs/reports/<date>-<agent>-<row>.md`.
- "Done" by type: logic ⇒ a case in `tests/cases` + `CHECK: OK`; visual/UI ⇒ a capture in `docs/evidence/<row>/` that someone looked at; data ⇒ bot or curve; feel ⇒ frame strip.
