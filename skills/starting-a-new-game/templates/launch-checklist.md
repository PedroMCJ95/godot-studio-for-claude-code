<!-- Structure inspired by claude-code-game-studios (MIT, Copyright (c) 2026 Donchitos). Original text, adapted to the studio. -->
# Steam launch checklist: __NAME__
Owner: `steam-release-engineer`. Publishing on Steam is irreversible: the last step is taken by the owner. Tick with evidence (path, command or capture).

## Account and store page
- [ ] Steamworks: app created, fee paid (money: the owner does it), `steam_appid.txt` — 
- [ ] Store page: description, 5+ captures at 1920x1080 looked at, trailer, capsules (all sizes), tags, languages — 
- [ ] Age rating and content questionnaire — 
- [ ] Price, regions, release date — the owner's decision

## Build
- [ ] Windows/Mac (and Linux/Deck) exports start and exit cleanly: `tools/clean_exit.sh` — 
- [ ] `tools/gate.sh closing` OK — 
- [ ] Mac signed and notarized — 
- [ ] `check_steam_build.py` on the vdf files before `steamcmd` — 
- [ ] Depots and `default` branch non-public until the OK — 

## Steam features
- [ ] Achievements (each one unlockable and tested) — 
- [ ] Cloud: save uploads and downloads between two machines — 
- [ ] Steam Deck: controls, readable text, 800p, performance — 

## Quality and legal
- [ ] No crashes in a long bot session; migratable save — 
- [ ] Credits and asset licenses (those generated with FLUX schnell: Apache 2.0; never `dev`) — 
- [ ] Privacy policy if there is network access — 

## Release
- [ ] Page in "Coming soon" ≥ 2 weeks ahead (if done)
- [ ] Day-1 patch ready and a branch rollback plan
- [ ] Explicit OK from the owner to press "Publish" — recorded in `docs/DECISIONS.md`
