---
name: publishing-godot-games-on-steam
description: >-
  Use when a Godot 4 PC game has to be exported, handed out or prepared for Steam - exporting a candidate build or a
  build "to share", checking what the .pck or .exe contains, Steamworks, the Steam Direct fee, App ID, earliest release
  date, GodotSteam, achievements, stats, leaderboards, Steam Cloud, Steam Input, depots, beta branches, SteamCMD, the
  "Coming soon" page, capsules and screenshots, AI disclosure, Steam Deck Verified, Linux or Proton build, Mac signing
  and notarization, Windows icon and metadata, "I want to release it on Steam", "what is missing for Steam". For the App
  Store, publishing-godot-games-on-ios (not included in this kit).
---

# Publishing a Godot game on Steam

## Principle
A build that ships is a **green SHA turned into verified files**, not an export that finished without error. Shipping
on Steam is also a chain with **Valve clocks** that do not speed up and **steps only the owner takes**: you plan
backwards from those clocks, you test with the real Steam client and nothing is asserted "from memory".

Commands and project state: your game's card (create it with the measurements and paths of your project). List for a Windows / Deck / Ally tester:
`references/tester-list.md`.

## 1. Build types (decide which one before starting; it goes on the first line of the report)
| Type | What for | Gate | "Done" |
|---|---|---|---|
| candidate | Steam, the owner's test, release judgment | the project's close cited + code-free delta | §2 complete |
| share | tester or analyst, at the owner's request | none, and it is said | folder `…-share-<sha>`, "NO GATE" in the report and `README.txt`, §3 contents, start |
| instrument | validating a test tool on an already judged build | none | folder `…-instrument-<row>`, "not for the owner or Steam", live test of the instrument |

A "share" or "instrument" build is never named with the public version nor replaces plan B. Steam, demo and
sending to content creators are always **candidate** with the project's release gate.

## 2. Recipe for the candidate build
1. **Gate cited, not remembered.** Literal line of the close (in the session log or in git) with its SHA. Delta:
   `git diff <gate-sha> <export-sha> -- . ':!docs'` empty. If only release paths change (presets, version), no
   new close is needed: §3 and the QA of the exported build cover it, and it is said. Any other code ⇒ expired gate:
   a close is requested and nothing is exported.
2. **Clean tree.** `git status --porcelain` empty: the build stamp marks `dirty` also for untracked files.
   Base: `git merge-base --is-ancestor <integration> HEAD`.
3. **New worktree ⇒ import first** (`"$GODOT" --headless --path . --import`, through the queue, with the SAME binary
   as the exports): without `.godot/` the first export imports cold inside the export itself; separately, an import
   failure is not confused with an export one. With a native extension (GodotSteam) the binary is the one it asks for and the
   installed templates must be of that exact version; the version of every export line goes in the report.
4. **Export in series through the queue**, with `--export-release`, to a new folder with date and SHA, without overwriting the owner's
   open app. The lines of the three exports must give the same engine version, build number and SHA.
5. **Contents** (§3) before running anything.
6. **Execution** on the platform you have: windowless start with temporary HOME, log without `ERROR`,
   `SCRIPT ERROR` or `handle_crash`, clean exit (code 0), QA of the exported build with a COPY of the real save
   (sha of the real files the same before and after) and every capture sheet opened.
7. **What you cannot run** (Windows or Linux from a Mac): "exported, untested" + the tester's list.
8. **Delivery**: 5-line script for the owner, "what you will notice" from `git log <plan-B>..<sha>` (labeled "according to
   commits" if it was not played), plan B named.

## 3. What to check in the contents (every candidate; without opening the game)
| Check | How | Fails if |
|---|---|---|
| List of the `.pck` | `.pck` reader without Godot (look at `head -3` first: the path format decides the pattern; a `grep` with the wrong prefix always gives 0) + **positive control**: a path that MUST be there and an old build where the forbidden thing did appear | `tests/`, `tools/`, `docs/`, `steam_appid.txt`, art excluded by decision, studio captures appear |
| Metadata of the `.exe` | PE resource reader: icons, version, `CompanyName` | default Godot icon, version different from the game's, any `PENDING`/placeholder |
| Preset | `grep -n PENDING export_presets.cfg`; `company_name`, `copyright`, `bundle_identifier` | placeholder, name of a company that is not the owner's, personal email or address |
| Studio tools | start with empty settings and `--status` of those tools | debug menu, playtest notes or shortcuts active in release |
| `steam_appid.txt` | outside the build folder and the `.pck` | present (Steam would start with the test id) |
| Stamp | `build_info.json` inside the `.pck` | `dirty: true`, SHA or number different between platforms |
| Template | `release` export | `debug` (e.g. test app id and "development version" notice) |

Export templates **ignore `--script`**: for scripts over the exported content the `.pck` is loaded with the
normal Godot (`--main-pack`), and the executable's start is tested separately.

## 4. Platforms the studio cannot run
- A green QA on Mac **does not cover** Windows or Linux/Deck: the driver, the window, the DPI and the performance are different. In
  a real project, the external analysis of 1.0 found three Windows-only failures (minimizing in fullscreen, windowed
  mode that opens fullscreen, fps on the Ally in low mode) that no step on Mac could see.
- The build is delivered with `references/tester-list.md` fillable and the tester cites the main menu footer (version,
  build, SHA): without that you do not know which build they tested.
- Linux: the `user://` path and the GodotSteam libraries stay "unconfirmed" until a real start.

## 5. Valve clocks
Each figure with its page; note the date you re-read it. Before giving the owner a date, re-read the pages that day
(`partner.steamgames.com/steamdirect`, `/doc/gettingstarted/onboarding`, `/doc/store/releasing`,
`/doc/store/review_process`); the Steamworks panel rules over the docs.

| Clock | Figure | Source · re-read | State |
|---|---|---|---|
| Fee payment (100 USD) → able to launch | 21 days (old copies: 30) | `steamdirect`, `onboarding` | reported; confirm in the panel |
| Paperwork: bank, taxes, identity | 15-30 days | `steamdirect`, `onboarding` | reported |
| Public "Coming soon" before launch | >= 2 weeks | `steamdirect`, `releasing` | reported |
| Store page review | 3-5 working days; submit >= 7 days before | `releasing`, `review_process` | reported |
| Build review | no figure of its own (only a general "1-5 days") | `steamdirect` | unconfirmed: plan 7 working days per round |
| Reviewed build | `default` branch, played >= 5 min from Steam in the last 7 days | `review_process` | reported |
| Launch | the owner's "Release App" button; Valve does not launch on its own | `review_process` | reported |
| Mac | 64-bit and notarized for new apps (2019 text) | `/doc/store/application/platforms` (reported in the project's `STEAM.md`) | re-read the day it is decided; notarizing requires a paid Apple Developer account ⇒ the owner's money decision |

Earliest date = max(payment + wait, store page approved + 2 weeks, build approved) and the paperwork runs in parallel from
day 1. If a figure has not been re-read today, the date is given as a range with the two figures. Every sum of days is
calculated, not counted: `date -j -v+21d -f %Y-%m-%d <YYYY-MM-DD> +%d-%m-%Y` (macOS; on Linux `date -d '<YYYY-MM-DD> +21 days'`)
and the output is pasted.

## 6. Owner only
Steamworks account in their name (personal; no company that is not theirs), payment, tax and bank details, 2FA,
registering achievements/stats/leaderboards/cloud/Steam Input in the panel, uploading with SteamCMD, submitting for review, price, age,
content and AI questionnaire, "Publish", Apple Developer account to notarize, a Deck or a Windows PC to
test, and the company and copyright text of the metadata. The studio leaves everything ready (achievements CSV with ids and
icons, `.vdf` without credentials with the ids blank, texts, captures, exact command) and a list "step ⇒ what it
unblocks". Credentials never in chat, commands, logs or repo.

## 7. Technique in Godot
- **GodotSteam**: *spike* in its own worktree with the **exact** Godot version of the project (if the extension asks for
  another minor one, use that one in the exports and say so): init, name, overlay, one achievement with test App ID 480 and the
  Steam client open. With no version for that Godot: precompiled template or own build, decided with data.
- `Steam.run_callbacks()` every frame; `steam_appid.txt` only in development (in `.gitignore` and in
  `exclude_filter`). Real App ID written by the owner of that code when it arrives; if the code falls back to a test id
  or to 0 silently, the build does not talk to Steam and nobody says so: check the id on every candidate.
- **Achievements**: closed list before registration (final ids, those that can be earned in this version); when starting
  Steam, resynchronize all locally unlocked ones (idempotent); the panel is not valid until published there.
- **Cloud**: Auto-Cloud per system with the real `user://` paths (Windows `WinAppDataRoaming`, macOS
  `MacAppSupport`, Linux `LinuxXdgDataHome`; subfolder `Godot/app_userdata/<name>`, on Linux `godot/…` unconfirmed).
  Save, records and achievements yes; video/gamepad settings no. Test the conflict with two HOMEs before shipping.
- **Windows**: embedded icon without rcedit or Wine with `application/modify_resources=true` (Godot 4.7 edits the PE from
  the Mac); file and product version = game version; no console.
- **Mac**: universal (requires `import_etc2_astc` in `project.godot`), ad-hoc signing for tests; for Steam, Developer
  ID + notarization (`notarytool`, `stapler`, `spctl -a -vv`). With GodotSteam: `disable_library_validation` and
  `com.apple.security.cs.allow-dyld-environment-variables` (the overlay is injected through dyld).
- **Linux/Deck**: native x86_64 preset or Proton with the `.exe`, decided and tested on the Deck; 1280×800 legible, everything
  with a gamepad including menus, Steam Input glyphs, on-screen keyboard if there is text, performance measured on the Deck.
  "Verified" is given by Valve with no date: at most "Playable" is promised.
- **Depots**: one per system; `.vdf` as a template with empty ids; the upload verifier must stop with a loose
  `steam_appid.txt` or a forbidden path in the `.pck` (self-test in red and in green).

## 8. Traps already paid for
- QA of the exported build with the machine loaded by foreign processes: time-based failures that were not the game's. High load ⇒
  wait or declare "unfinished"; never force with "unchecked free".
- Save migration that gives `FAIL harness` because the owner's save already migrated: not a build failure; its
  self-test counts and it is said.
- A script error in a release template does not close the process (reported in the analysis of a crash of a real project):
  a close a tester sees points to the engine or memory; a hang or a broken flow can be script. Always ask
  for its log (`user://logs/godot.log`).
- Store capture with text composed by the tool (not by the game): look at every capture and note the command
  and the flags it was taken with, to be able to repeat it on the new build.
- Studio test file inside the `.pck` because the exclusion filter did not name it: positive control in
  the `.pck` list of every candidate.
- GodotSteam moved to Codeberg. It is a third-party binary: its download always asks for the owner's OK (and if the
  classifier blocks the web, the owner does it); it is not worked around.

## 9. Standard plan (backwards from release)
1. Day 1: the owner opens the account and pays (paperwork and wait start), gives the OK to the GodotSteam download and decides
   whether to pay for Apple Developer; the studio does the GodotSteam *spike*.
2. Week 1: achievements closed and resynchronization; presets without placeholders; export and upload verifier green;
   capsules and captures of the version.
3. Week 2: real App ID; store page to review (public >= 2 weeks before); achievements, cloud, Steam Input registered;
   cloud conflict test with two HOMEs; first build on a beta branch installed from Steam and tested. The demo, if
   decided, is another app with its own store page: it does not block the full version.
4. Week 3: Deck, real Windows, notarized Mac; candidate build.
5. Week 4: freeze; QA on the build installed from Steam; review in a loop until 0 failures; build to `default`.

## 10. Final verification
Each step is tested with the build **installed from Steam**: real achievement unlocked, cloud that travels between two
machines, overlay, gamepad in menus, Deck if there is one. The project's close gate green and cited before every upload.
