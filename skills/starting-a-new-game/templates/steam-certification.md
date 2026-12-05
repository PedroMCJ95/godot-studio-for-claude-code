<!-- Structure inspired by claude-code-game-studios (MIT, Copyright (c) 2026 Donchitos). Original text, adapted to the studio. -->
# Steam certification: __NAME__
Owner: `steam-release-engineer`. What Valve reviews before approving the build; each point with its proof. Different from the launch checklist: this one is about technical quality.

| Requirement | How it is checked | Result |
|---|---|---|
| Starts without a crash on current Windows 10/11 and macOS | exports started with a temporary HOME, `tools/clean_exit.sh` | |
| No errors in the log in a normal playthrough | `tools/smoke.sh` + long bot session, 0 SCRIPT ERROR | |
| Screen: resolutions 1280x720 to 3840x2160 and 16:9, 16:10, 21:9 | captures per size looked at | |
| Gamepad: the whole game playable with PS5/Xbox, visible focus, correct glyphs | scripted walkthrough with a gamepad | |
| Steam Deck: text ≥ 9 px at 1280x800, no intermediate launcher, stable fps | test on Deck or emulation with a capture | |
| Save: cloud without conflicts, migration from the previous version | two machines; save `tests/cases` | |
| Clean exit, no hanging processes | `tools/clean_exit.sh` | |
| Texts: no cuts or overlaps; declared languages complete | review of `ui/` by capture | |
| Performance: ≥ 60 fps target on the declared minimum PC | `tools/fps_*` with fixed cameras | |
| Third-party licenses and credits | list in `docs/STEAM.md` | |
| Content: matches the store page questionnaire | cross-review store page ↔ build | |

Verdict: READY / NOT READY + what is missing and whose it is.
