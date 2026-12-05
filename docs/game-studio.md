<!-- Summary of which studio skills and agents to use and when. The details live in each SKILL.md and in each agent. -->

## Game studio for PC/Steam games in Godot (3D, incrementals) - which skills and agents to use and WHEN

Goal: a complete video game development studio for Claude Code. Each project carries its rules in its repo's `CLAUDE.md`; the example game targets **PC/Steam**. For **mobile F2P** games a different set of skills has to be used; this one is for **PC/Steam with Godot**, without microtransactions.

| Skill | When |
|---|---|
| `directing-the-game-studio` | big or cross-discipline request ("improve the game", "like a studio", "what do I do first", "audit the game"): routes to agents and skills, sets gates, cycle request → card → branch → gate → screenshot → note |
| `starting-a-new-game` | NEW game ("make a new game", "game idea", "prototype of a game", "what stage is it at?", "move to the next stage"): 7 stages with a gate (concept → design → prototype → slice → production → polish → Steam), `new-game.sh` creates the repo, autonomous mode; the game's owner only chooses 1 of 3 concepts, kills or pivots a prototype and publishes |
| `designing-incrementals` | tree, costs, curves, "big upgrade every N min", automation, prestige, pacing with the bot |
| `first-person-3d-game-feel` | "it doesn't feel right", "it lacks juice", viewmodel, camera, hit-stop, flying objects, layered audio |
| `animating-godot-creatures` | stiff creatures, helpers and elites, sinking feet, AnimationTree, crowds |
| `optimizing-godot-3d` | fps, stutters, MultiMesh, LOD, shadows, profiling with fixed cameras |
| `designing-pc-and-gamepad-ui` | HUD, menus, on-screen tree, gamepad focus and glyphs, 16:9 and Steam Deck |
| `publishing-godot-games-on-steam` | GodotSteam, achievements, cloud, depots, Deck, notarization, store page |
| `reviewing-game-fun` | "is it fun?", "good feeling", boring routes, narrow stairs, transitions that feel like teleports, dead time; before showing a build |
| `testing-godot-games` (exists) | windowless test cycle, gates, bot, long session |
| `modeling-faceted-lowpoly` (exists) | faceted low poly models by Blender script |

**Third-party supporting skills (from `gamedev-skills/awesome-gamedev-agent-skills`, Apache-2.0, reviewed: no hooks or network, read-only scripts; the router and the rest of the 77 were NOT installed so as not to bloat the context):** `godot-nodes-scenes` (scene structure, autoloads; its `scripts/check_godot_project.py <project>` checks `res://` references, uids and ExtResource without touching anything: run it in the closing gates; e.g. it caught an orphan `.uid`), `godot-export` (presets and headless exports), `godot-shaders`, `godot-physics` (layers/masks, Area, raycast, Jolt), `godot-ui-control` (anchors, containers, themes, focus), `level-design` (blockout, pacing, critical path), `game-ai` (FSM, steering, A*), `steam-publish` (SteamPipe, depots, branches, checklists; its `scripts/check_steam_build.py <app_build.vdf>` verifies the vdf files before `steamcmd`). **They are GENERIC: in the game the studio's own skills and the repo's `CLAUDE.md` rule; these only fill gaps** (GDScript/Godot 4.7 API, checklists, verifiers). Whoever uses them cites which one each datum comes from.

Studio agents (global, Sonnet unless noted): `game-producer`, `creative-director`, `incremental-designer`, `balance-analyst` (read only), `incremental-mechanics-reviewer` (read only: compares pacing and power spikes with the best incrementals), `godot-engineer`, `godot-3d-animator`, `game-feel-artisan` (Opus), `pc-ui-designer`, `game-sound-designer`, `godot-playtest-qa` (read only), `fun-reviewer` (read only: plays, records and measures routes), `steam-release-engineer`, `technical-director` (reviews branches before merging, ADR, budgets; reads the game only), `game-prototyper` (disposable prototypes with a CONTINUE/PIVOT/KILL verdict), `lowpoly-modeler` (Opus, exists), `game-concept-artist` (FLUX schnell → sheet → modeling card → `lowpoly-modeler`; writes only `docs/art/`: if there is no concept artist, first a concept with FLUX and then to Blender).

**Rules:** precedence what the game's owner asks for → decision log and the project's bible → skill. At most 2 agents with Godot at a time and 3 launches per message, each in its own worktree and only on its paths (map in the repo's `CLAUDE.md`), report <= 10 lines in terse style. Nothing "done" without the repo's gate green and a real screenshot looked at. If a skill or agent in the table does not exist yet, use the closest one.

**Art and brand team.** Agents `game-concept-artist` (redesigns from the glb in Blender; FLUX only as inspiration, the `dev` model is forbidden for commercial use), `lowpoly-modeler` (rig contract: names, hierarchy, lengths, rest pose) and `game-brand-designer` (SVG logo by agency process: brief, 3 directions, the owner chooses, kit and manual; pass `model: "opus"`); skills `modeling-faceted-lowpoly`, `designing-game-brands` (tools brand_check/board_sheet/trace_text in §9; method from kaankiziltug/logo-design-skill and rampstackco brand-identity, MIT, cited) and `composing-steam-key-art` (Steam covers in Blender with real models; scripts framing.py and keyart.sh in zsh).

**Team quality.** Each agent and each skill is improved with rounds of blind testing (baseline, candidate, independent judge) and is installed with a backup of the previous version. Typical repo pending items when installing: `zones.tsv`/`docs/audit`, gaps in the ownership table and the Godot agent cap in `project.yaml`.
