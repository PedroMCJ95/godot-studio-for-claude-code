# Godot Studio for Claude Code

A team of agents and skills for [Claude Code](https://docs.claude.com/en/docs/claude-code) that helps make PC/Steam games with Godot 4: design, incremental-game economy, faceted low poly art, creature animation, UI for mouse and gamepad, sound, testing, performance, Steam release, and a continuous-improvement cycle for the team itself.

The Claude Code main thread (the conversation you talk to) directs the work: it routes each job to a specialised agent and checks every delivery against measurable gates before calling it done. Nothing is "done" because an agent says so; it is done when a script, a test or a captured frame says so.

## What is in the repository

| Folder | Contents |
|---|---|
| `agents/` | 22 agents, one `.md` file each (Claude Code subagent format). |
| `skills/` | 16 skills, one folder each with its `SKILL.md`, references and tools (Python, shell, GDScript, Blender scripts). |
| `workflows/studio-improvement-cycle.js` | The workflow that measures, exercises and improves the team. |
| `bin/` | Two helper tools the skills call: `img-gen.sh` (concept images through an image API) and `studio-metrics.py` (token-usage meter). |
| `docs/game-studio.md` | One-page map: which skill or agent to use, and when. |
| `INSTALL.md` | Installation and the optional standing-permission, cron and self-update procedures. |

### Agents

| Agent | Role |
|---|---|
| `creative-director` | Decides whether a feature, art or UI change fits the game's pillars; keeps the design and decision log. |
| `technical-director` | Reviews a branch before merging (APPROVE / CHANGES / REJECT), architecture records, fps and memory budgets. |
| `game-producer` | Turns playtest notes into backlog rows with owner and measure; orders waves of agents. |
| `godot-engineer` | Simulation core, saves and migrations, test tools, CPU/GPU performance. |
| `incremental-designer` | Upgrade tree, prices, curves, prestige; proves each change with the game's bot. |
| `balance-analyst` | Measures pacing and economy without changing the game. |
| `incremental-mechanics-reviewer` | How progress feels over a stretch of play, compared with the best incrementals. |
| `fun-reviewer` | Plays routes and checks moment-to-moment fun. |
| `game-feel-artisan` | First-person feel: hits, pickups, camera, hands, hit-stop, photosensitivity checks. |
| `godot-3d-animator` | Creature animation: AnimationTree, foot IK, crowds, Blender actions. |
| `pc-ui-designer` | HUD, menus, focus and gamepad navigation, text scale, aspect ratios. |
| `game-sound-designer` | Sound and music: mix, limiter, sync with animation, generated or CC0 audio. |
| `lowpoly-modeler` | Faceted low poly assets by headless Blender script, exported as glb. |
| `game-concept-artist` | Decides how a piece looks before it is modelled (generated concept images). |
| `game-brand-designer` | Logo, emblem and brand manual drawn by hand in SVG. |
| `game-prototyper` | Throwaway, measured prototypes that answer one design or technical question. |
| `godot-playtest-qa` | Plays a build like a player and finds what breaks the experience. |
| `godot-performance-optimizer` | Sealed fps matrix after each merge, regressions per commit, next optimisation. |
| `steam-release-engineer` | Exports, signing, depots, Steamworks, Steam Deck. |
| `release-critic` | Plays the game and scores it per section (technical, visual, design, commercial) before release. |
| `streamer-judge` | Predicts how two fictional streamer archetypes (the analyst and the veteran) would react on stream. |
| `studio-improvement-lead` | Measures and improves the team itself; runs the delivery watcher. |

### Skills

| Skill | Use it for |
|---|---|
| `directing-the-game-studio` | Big or cross-discipline requests on a game in progress: routing, cards, gates, merging. |
| `starting-a-new-game` | A brand-new game: stages with gates and a repo template created by `new-game.sh`. |
| `designing-incrementals` | Economy of incremental/idle games: curves, costs, prestige, a quick curve simulator. |
| `first-person-3d-game-feel` | Juice for first-person actions, measured on real frames. |
| `animating-godot-creatures` | Creatures that look rigid or fake. |
| `optimizing-godot-3d` | Low fps, stutters, budgets per system (`fps_budget.py`). |
| `designing-pc-and-gamepad-ui` | UI for mouse, keyboard and gamepad on monitor, TV and Steam Deck. |
| `publishing-godot-games-on-steam` | Exports, builds for testers, the road to Steam. |
| `reviewing-game-fun` | Whether routes and loops are fun. |
| `testing-godot-games` | A fast, trustworthy headless test cycle for Godot 4. |
| `modeling-faceted-lowpoly` | Faceted low poly art with headless Blender, auditor and previews. |
| `composing-steam-key-art` | Key art and store capsules rendered from the game's own models. |
| `designing-game-brands` | Logo and brand kit. |
| `critiquing-games-before-release` | A professional pre-release review with a /5 score per section. |
| `judging-like-incremental-streamers` | Judging an incremental as two streamer archetypes would. |
| `continuous-studio-improvement` | Measuring, practising and improving the agents and skills themselves. |

## Requirements

- Claude Code.
- Godot 4 (the test tools run it headless).
- Python 3. Most scripts use only the standard library; `palette_from_captures.py` and render measurements also need `numpy` and `Pillow` (the skills run them with `uv run --with numpy --with pillow`); SVG logo export uses `cairosvg`.
- Blender (tested with 5.2), for low poly art, key art renders and the tools that import `bpy` (`facet.py`, `lowpoly_auditor.py`, `lowpoly_preview.py`, `framing.py`).
- ImageMagick (`magick`, `montage`), used by `keyart.sh` and `comparison_sheet.sh`.
- `ffmpeg` / `ffprobe`, `jq`, `git`.
- Node.js 22 or later, only for the workflow dry run (`workflow_dry_run.mjs`).
- Optional: an API key for `bin/img-gen.sh` (concept images). Everything else works without it.

## Quick start

1. Install (details and options in [`INSTALL.md`](INSTALL.md)):

   ```bash
   git clone https://github.com/PedroMCJ95/godot-studio-for-claude-code.git
   cd godot-studio-for-claude-code
   mkdir -p ~/.claude/agents ~/.claude/skills ~/.claude/workflows ~/.claude/bin
   cp agents/*.md ~/.claude/agents/
   cp -R skills/* ~/.claude/skills/
   cp workflows/* ~/.claude/workflows/
   cp bin/* ~/.claude/bin/ && chmod +x ~/.claude/bin/*
   ```

2. Restart Claude Code.
3. Ask for what you need:
   - New game: "make a new game" / "I have a game idea". `starting-a-new-game` creates a starter repo with `new-game.sh "<Name>" <folder>/<slug>` (`project.yaml`, `CLAUDE.md`, `docs/`, `tools/` with gates, `tests/`) and takes it through stages with gates.
   - Game in progress: "improve the game", "audit the game", "what do I do first". `directing-the-game-studio` reads your repo's `project.yaml` and `CLAUDE.md` and routes the work.
   - The team itself: "improve the studio", "how is the team doing?". Read `skills/continuous-studio-improvement/SKILL.md` first: the workflow needs `date` and `project` arguments and has spending caps.

Every tool has a self-test. To check an install: `python3 ~/.claude/skills/designing-incrementals/tools/quick_curve.py --self-test`, `bash ~/.claude/skills/starting-a-new-game/new-game.sh --self-test`, and so on (each skill's `SKILL.md` lists its tools).

## What you adapt

- **Your game's own record.** Skills and agents refer to a per-game record (decisions, state, pillars, numeric targets). The `starting-a-new-game` template creates the structure; you fill it in.
- **Example values.** Numbers, piece names and decisions in the skills come from an example game and are illustrative. Tools cited as `tools/...` are created in your game's repo by the template, or are conventions each project writes; the skill that cites one says what it must do.
- **Case banks** of the improvement cycle (`skills/continuous-studio-improvement/banks/`): example templates. Replace them with real cases from your game before trusting the scores.
- **Thresholds and spending caps** (`skills/continuous-studio-improvement/references/thresholds.md`): example values; set your own.
- **Project paths.** A few scripts default to `~/projects/example-game`; pass your game's path with their `--project`, `--proj`, `--repo` or `--main` arguments (see each script's `--help`).

## Optional external skills

Eight third-party skills are mentioned as optional helpers and are NOT included: `godot-nodes-scenes`, `godot-export`, `godot-shaders`, `godot-physics`, `godot-ui-control`, `level-design`, `game-ai` and `steam-publish`, from [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Apache-2.0). Install them separately if you want them; the studio's own skills take precedence.

## Safety model

- Agents never push, publish, upload to Steam or spend money on their own; those steps are prepared and left to you.
- Secrets are read from environment variables by reference and are never printed (`bin/img-gen.sh` masks its own output).
- The improvement cycle only runs when you ask for it in that message, unless you record a standing permission with explicit caps (`INSTALL.md` §0).

## Contributing

Issues and pull requests are welcome; see [`CONTRIBUTING.md`](CONTRIBUTING.md). Security problems: see [`SECURITY.md`](SECURITY.md). Changes: [`CHANGELOG.md`](CHANGELOG.md).

## License

Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Part of the studio method is adapted from [claude-code-game-studios](https://github.com/Donchitos/Claude-Code-Game-Studios) (MIT); its notice is kept in `NOTICE`.

Claude, Godot, Steam and Blender are trademarks of their owners; this project is not affiliated with or endorsed by them.
