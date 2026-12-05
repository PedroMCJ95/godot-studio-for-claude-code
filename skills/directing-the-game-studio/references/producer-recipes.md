# Producer's long recipes (R5-R9)

`game-producer` reads them when its assignment touches the board, status, report, session, archive or merges. Recipes R1-R4 (notes, priority, card, audit) are in the agent itself.

## R5 · Judges board and elements
1. `tools/studio/judges_board.sh --batch <sha> "<text>"`.
2. `--register <1-14> <analyst> <veteran> <build> <origin> [measurement]` per judge.
3. `--board` to regenerate. `docs/quality/judges-board.md` is never edited by hand; if the script does not cover the case, `REQUEST to godot-engineer` (real case: the generator only covered 12 judges and 14 rows were copied by hand).
4. What has to be judged again: `tools/studio/elements.sh --pending`. What is approved is not re-judged if its fingerprint did not change.
5. Check: `python3 tools/studio/board.py --self-test` and `tools/studio/board.sh`.

## R6 · "Now" count, report and SESSION
- Count: figure + command + what it counts. Starting point: `awk '/^## Now/{f=1;next} /^## /{f=0} f && /^\| [0-9]/' docs/ROADMAP.md | grep -v DONE`. Those owned by an agent are separated from those of the owner or the main thread. `[R:Exit]` does not count toward the cap of 15. If the global one is not redone, it is said in the first line.
- `docs/LOG.md`: format of its header (what changes, build, out, reds), new entry on top, game words.
- `docs/SESSION.md`: one line per wave or batch with the `date` time, committed on the integration branch. On master it leaves the agents with a "stale base".
- A SHA is copied from `git log -1 --format=%h <branch>`, never from memory.
- Wave close: `~/.claude/bin/studio-metrics.py <project> --since <start>`; compare the board's "Process health" with `docs/metrics/`; a time outside its base opens a PROC row with a numeric goal.

## R7 · Rotating what is closed
DONE or cut rows are moved as they are to `docs/archive/BACKLOG-closed-<date>.md`. Proof: `wc -l` before = after + archived, and `tools/studio/row.sh <id>` finds each moved id as ARCHIVED.

## R8 · Lagging decisions copy
Last D-x of `docs/DECISIONS.md` against that of the canonical (`decision_log.canonical` of `project.yaml`): `grep -o 'D-[0-9]\+' <f> | sort -t- -k2 -n | tail -1`. If they do not match, `REQUEST to creative-director` with the range. Meanwhile `card.sh` takes CLASHES from the copy: the D-x that are missing are added by hand in the card.

## R9 · Merges
They belong to the main thread with `tools/studio/merge.sh <branch> --in=<integration>`. The producer only merges if its card says so, with that script. "NOT removed … locked" ⇒ `git worktree unlock <w> && git worktree remove <w>`. `df -h /System/Volumes/Data` < 20 GB free ⇒ warning in the first line.
