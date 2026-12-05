# Installing Godot Studio for Claude Code

Sections are numbered because skills and scripts cite them (`INSTALL.md §N`). Only §2 is required; the rest is optional.

## §0. Standing permission for the improvement cycle (optional)

By default the improvement workflow (`studio-improvement-cycle`) only runs when you ask for it in that same message. To let it run on its own (a session cron or a light pass after a merge), record a standing permission in your game's decision log as a `D-nnn` section. `live.py permission` accepts it only if the section:

- talks about the live studio,
- quotes your words on a line with `**Project owner's exact words**`,
- is signed `**Who**: the project owner`,
- has a `studio_live_caps:` line with integer daily and monthly caps,
- and is not revoked by a later D- section.

Example (`D-40` is only an example id; use the next free number of your log. Adapt the caps to your budget; they are token-equivalent units counted by `bin/studio-metrics.py`):

```markdown
## D-40
- **Date**: YYYY-MM-DD. **Who**: the project owner.
- **Project owner's exact words**: "yes, the studio may run a light improvement cycle on a schedule".
- **Decision**: live studio running permanently, light mode only.
- studio_live_caps: cap_eq_day=10000000 · cap_eq_month=40000000 · cap_light_day=1 · rows_to_producer=yes
```

Check it with:

```bash
python3 ~/.claude/skills/continuous-studio-improvement/scripts/live.py permission --d D-40 --decisions <your decision log>
```

Then pass `ok_standing: 'D-40'` in the workflow arguments. Improvement mode (which changes agents or skills) always stays on demand.

## §1. Requirements

See the Requirements section of `README.md`. Check them quickly:

```bash
godot --version; python3 --version; blender --version | head -1; magick -version | head -1; jq --version; git --version; node --version
```

## §2. Copy into `~/.claude`

```bash
mkdir -p ~/.claude/agents ~/.claude/skills ~/.claude/workflows ~/.claude/bin
cp agents/*.md ~/.claude/agents/
cp -R skills/* ~/.claude/skills/
cp workflows/* ~/.claude/workflows/
cp bin/* ~/.claude/bin/ && chmod +x ~/.claude/bin/*
```

Restart Claude Code so it loads the agents and skills. The scripts assume the paths `~/.claude/skills/<skill>/...` and `~/.claude/bin/...`; if you install into a project's `.claude/` folder instead, adjust those paths where you use them.

After copying, the cross-file check runs too:

```bash
python3 ~/.claude/skills/continuous-studio-improvement/scripts/seam_test.py
```

## §3. Point the tools at your game

A few scripts default to `~/projects/example-game`. Either keep your game there, or pass its path with the script's own argument (`--repo`, `--main`, `--project`, `--proj`; see `--help`). The improvement workflow needs the `project` argument (absolute path of your game's main checkout) and `date` every time.

The runtime folder `~/.claude/studio-live/` is created on first use.

## §4. Delivery watcher hook (optional)

The watcher logs every subagent delivery so the improvement cycle can learn from rejections. Add a `SubagentStop` hook to `~/.claude/settings.json` (merge it with any hooks you already have):

```json
{
  "hooks": {
    "SubagentStop": [
      { "hooks": [ { "type": "command",
        "command": "python3 ~/.claude/skills/continuous-studio-improvement/scripts/watcher_hook.py --project <project-slug>" } ] }
    ]
  }
}
```

`<project-slug>` is your game's absolute path with every `/` replaced by `-` (the name Claude Code gives the folder under `~/.claude/projects/`). The hook never blocks, never prints and does not open transcripts. Test it with `watcher_hook.py --self-test`.

## §5. Session cron (optional, needs §0)

With a valid standing permission, you can ask the main thread to schedule the workflow inside the open session (Claude Code's scheduled prompts), for example every two days, light mode:

```text
args: { date: '<YYYY-MM-DD>', project: '<absolute path of your game>', origin: 'cron', ok_standing: 'D-40' }
```

The cron only lives while the session is open. Without a valid `ok_standing`, a cron launch stops before starting any agent. Every cycle starts its report with its cost.

## §6. Image generation (optional)

`bin/img-gen.sh` generates concept images through an image API. It reads its key from the environment variable named in the script header (never pass a key on the command line). Without the key the rest of the studio works; concept-art steps then ask you for references instead.

## §7. Checking the installation

Every tool has a self-test. A quick sample:

```bash
python3 ~/.claude/skills/designing-incrementals/tools/quick_curve.py --self-test
python3 ~/.claude/skills/optimizing-godot-3d/scripts/fps_budget.py --self-test
bash ~/.claude/skills/starting-a-new-game/new-game.sh --self-test
python3 ~/.claude/bin/studio-metrics.py --self-test
for f in ~/.claude/skills/continuous-studio-improvement/scripts/*.py; do python3 "$f" --self-test; done
HOME=$(mktemp -d) blender -b --factory-startup -P ~/.claude/skills/modeling-faceted-lowpoly/tools/facet.py -- --self-test
```

## §8. Per-project install

To use the studio in one project only, copy the same folders into that project's `.claude/` (`.claude/agents/`, `.claude/skills/`, `.claude/workflows/`) and adjust the script paths as in §2.

## §9. Updating

Pull the new version and repeat §2. Your runtime data in `~/.claude/studio-live/` and your game's own files are not touched.

## §10. Independent judge for self-proposals

The improvement cycle may propose changes to its own tools (for example a new check in `watcher.py` or a new regex in `references/patterns.tsv`). Such a self-proposal is never installed by the agent that proposed it. Before installing, have a fresh agent that did not write the proposal review the diff and run the affected self-tests; install only on its approval, and add a line to `~/.claude/studio-live/studio-changelog.md`.

## §11. Uninstalling

Remove the copied files (the agent names in `agents/`, the skill folders in `skills/`, the workflow, and `img-gen.sh` / `studio-metrics.py` from `~/.claude/bin/`), the hook from §4 if you added it, and optionally `~/.claude/studio-live/`.

## §12. Updating the frozen copy of the self-review patterns

`references/self-review-patterns.tsv` is a frozen copy used to measure the watcher's own capture rate, so the improvement lead cannot change how its own misses are counted. `watcher.py` pins its full sha256 in `SHA_SELFREV`; if the file changes without updating the pin, the self-review refuses to measure. Only the main thread updates it, and only by copying a line that is already installed in `references/patterns.tsv` through the normal route:

1. Copy the line into `self-review-patterns.tsv`.
2. Compute the new hash: `shasum -a 256 self-review-patterns.tsv`.
3. Put the full hash in `SHA_SELFREV` in `watcher.py`.
4. Run `python3 watcher.py stamps` (rc 0) and `python3 watcher.py --self-test`.
5. Add a line to `~/.claude/studio-live/studio-changelog.md` saying what was copied and why.
