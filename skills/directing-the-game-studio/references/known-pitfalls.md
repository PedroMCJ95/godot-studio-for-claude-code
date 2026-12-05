# Pitfalls already paid for while directing the studio

Each line says how the failure appeared and how to avoid it (with the exact command). They come from real projects of the method; the paths are those of the repo's kit. They are only looked at when a situation sounds like something already lived through. If the project keeps lessons in its memory, the matching entry is linked there.

| Symptom | Antidote |
|---|---|
| Times and dates invented after compacting (10 h off), copied by the agents | `date` in the same turn; to date something already done, `git log -1 --format=%ad <sha>` |
| `MERGE: FAIL (conflict…)` without a real conflict and `?? docs/reports/…` on integration | REPORT with a relative path (`card.sh` already puts it). To get out: `diff -q <(git show <sha>:<path>) <path>`, then `rm <path>` and merge again |
| Agent's gate: "stale base" | SESSION and DECISIONS are committed on integration, not on master. If it already happened: `git merge --no-edit master` on the branch |
| Master receives hundreds of integration files without a close | the branch whose step 0 was an ff to integration goes to integration; first `git diff --name-only` is looked at and it is merged in another step |
| Green in the agent's worktree and red (`Parse Error`) on integration | `git -C <wt> status --short` empty before merging; verification is done afterwards, on integration |
| `No space left on device` when creating a worktree (tens of GB in `.claude/worktrees`) | `git worktree unlock` + `remove` on receiving "NOT removed … locked"; `df -h /System/Volumes/Data` >= 20 GB before a batch |
| Five stretches without converging because of incompatible goals | at the second "not ready", two lines with which goal clashes with which and the director's verdict; the row is mixed and carries the designer |
| "NO-SHIP" with a seed that fixes nothing; truncated gap measured | tool with its own seeded RNG and `--compare`; summary with `truncated` (0 or 1); after regenerating fixtures, medium on integration before merging more |
| A judge in FAILS because of sticking that was the bot's, not the game's | tell bot from game before fixing: exact dump + player probe + screenshot |
| 3.5 h agent with 25-minute games in series | scenarios from a save (`tools/try_on.sh`, `tools/saves_index.tsv`) and relays <= 60 min |
| Close red for time with empty logs | the Mac went to sleep (lid): `pmset -g log`; relaunch with `caffeinate -dims` and the lid open |
| Load 6 and full swap with 3 Godot: "the machine stalled" | <= 2 agents with Godot always (the owner uses the machine at the same time), even if `project.yaml` says more; one run per agent, through `tools/lib_queue.sh` |
| Agents "stopped" for hours in the panel even though they had already delivered | `TaskStop` when merging or when setting aside their branch |
| Second report lost ("Nothing was sent") | when resuming, ask for the answer with `SendMessage({to:"main"})`; read the transcript if "completed" arrives |
| Screenshot published without opening it (it was the probe's mask) | Read each image before citing it |
| Card that contradicted an already logged verdict | `grep` of VERDICTS and D-x before assigning |
| Copy `docs/DECISIONS.md` lagging behind the canonical; `card.sh` takes CLASHES from the copy | compare the last D-x of the two in pre-flight, assign the copy to the director and add by hand in the card the D-x that are missing |
| Producer plan that measured something already decided, with the branch done | `grep` in the canonical + `git log --all --oneline --grep=<ROW>` before opening a measurement |
| Plan that put in AI concept before a cover with a look already decided, risking AI in the capsule | concept only without a decided look; no image AI in game or store unless the log says otherwise |
| Plan without waves or cost, or with a pacing reading assigned to the analyst (read only) without who changes | plan contract (waves <= 2 Godot, <= 3 launches, cost); "Changes" column |
| `try_on.sh <scen> --action=probe:<n>` cited as "measure on the spot" | probes do not read `TRY_ON_SAVE` (script header): fps with `tools/fps60.sh`, looks with `--action=capture` |
| `judges_board.sh` only accepted 12 judges and the producer edited the md by hand | constant `N_JUDGES`; if the script does not cover the case, ask the engineer |
| `.claude/rules/docs.md` says `row.sh` only reads backlog ids | false today: it reads any id and also searches the archive (script header) |
