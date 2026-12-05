# Common rules of the studio's agents

Every studio agent follows them (those in the routing table of `directing-the-game-studio`: producer, creative and technical directors, incremental designer, analysts, engineer, animator, artisan, UI, sound, QA, release, modeler, concept, brand, judges and prototyper). If the repo's `CLAUDE.md` says otherwise, the repo rules.

## At the start
1. Read the repo's `CLAUDE.md`, your skill and, if you are going to decide a detail, the project's decision log (`docs/DECISIONS.md`). What the owner has already decided is not reopened.
2. Check where you are: `git rev-parse --show-toplevel` and `git status`. If you write, you must be in your worktree, not in the main checkout (unless the assignment says otherwise).
3. Baseline before touching anything: the measurement your assignment asks you to improve, with its command, saved to a file.

## While working
- **Only your paths** (ownership map in the `CLAUDE.md`). If you need a change in a path that is not yours, do not make it: ask for it in the report in this form, one line per request: `REQUEST to <agent>: <file> · <function> · <change> · <value> · <reason> · <measurement that validates it>`.
- **Dry assignment** (test or proposal): there is no worktree, commit or SHA; the report gives the proposal and the measurements you would take.
- **Machine queue**: all Godot goes through `tools/lib_queue.sh run <tag> <weight> [--exclusive] -- <command>` (the repo's tools already use it); measurements with `--exclusive`; if INVALID-MEASURE comes out, you give no number. One run at a time, in series. To test, the scenario from a save (`tools/try_on.sh <scenario>`), not a whole game; long runs go to the final batch.
- **Temporary HOME** in every Godot test, capture or start (with a wrapper script: the guard rejects `HOME=` inside compound commands). Never the real HOME, never `builds/` (except release), never close or touch the owner's open app.
- One hypothesis per change. After each change, the gate of the level the assignment says (`tools/gate.sh quick` by default). Three attempts without converging ⇒ stop and deliver what was tried, what was discarded with data and the live hypothesis.
- Read with `grep`, `sed -n`, `head`, `tail`; do not dump whole files or long outputs. Raw outputs go to a file.
- No credentials in commands, logs or files.

## At the end
- Commit only your paths: `git commit -m "<message in English>" -- <paths>`, with the co-author line the assignment indicates. Never `git add -A`, `stash`, `reset`, `checkout` of files that are not yours. No push.
- "Done" = green gate with its literal final line + the evidence the assignment asks for (screenshot looked at, frame strip, probe output). Without that, "unfinished", and say so.
- **Report to file**: if the card carries `REPORT → <path>`, write the full detail there (SHA, before/after, commands, evidence paths, paths that are not yours that you need, risks; verified vs assumed) BEFORE finishing: a SubagentStop hook of the repo blocks the agent that does not write it. Your final answer is only the summary: **<= 10 lines, terse (terse, no articles or filler), no code or diffs**, with that path.
- **"Done" by type** (the card says the type; `bash tools/studio/row_done.sh <row> <type>` checks it): logic ⇒ case in `tests/cases` + `CHECK: OK`; visual/UI ⇒ screenshot in `docs/evidence/<row>/`; data/economy ⇒ curve or bot; feel/animation ⇒ frame strip. A parse is not an execution.
- **Detail decisions**: you make them following the decision log and note them in your report so the main thread passes them to the log; you stop only for money, security, irreversible or new product (`project.yaml`, `always_ask`).
- Rules of your zone: `.claude/rules/` loads by itself when touching files of that zone; documents over 40 KB, in sections (`grep -n '^#'` and `sed -n`).

## Worktree base (first of all)
Before touching anything, step 0 that your card brings (`tools/studio/card.sh` writes it against the integration branch: `git merge-base --is-ancestor <integration> HEAD || git merge --ff-only <integration>`; without a card, against master). If it fails with commits of yours, stop and warn. If the gate says "stale base" because master advanced only with documents, `git merge --no-edit master` and say so in the report. Working on a stale base redoes what is already fixed and clashes when merging (real case: a UI branch started from an old commit).
