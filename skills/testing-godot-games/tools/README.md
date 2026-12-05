# Tools (copies from a real mobile game; adapt to the project)

| File | Origin | Adapt |
|---|---|---|
| `selftest.gd` | `tests/selftest.gd` | name of the autoload that processes the game (`Game`) |
| `a_load_cases.gd` | `tests/cases/a_load_cases.gd` | `DIRS` |
| `check.sh` | `tools/check.sh` | paths of `fingerprint()`; path of Godot |
| `shot.sh` | `tools/shot.sh` | nothing if the main scene understands `--shot`, `--out`, `--res`, `--no-png`, `--audit` |
| `ui_audit.sh` | `tools/ui_audit.sh` | table `profile()` and the `SCREENS` list of screens |
| `long_session.sh` | `tools/long_session.sh` | name of the `user://` folder and arguments that the game's `.gd` understands |
| `balance_pair.sh` | `tools/balance_pair.sh` | path of `core/` in the hash; name of the harness script |
| `arrival.py` | `tools/arrival.py` | format of the per-day line (`day N: wX hist wY`) and where the unlocks are |
| `gate.sh` | `tools/gate.sh` | the steps of each level |
| `ui_audit.gd` | see the mobile-UI skill's `tools/ui_audit.gd` (not included in this kit) (copy with `class_name UIAudit`) | metas |

The `.gd` files that belong to the game (the main scene with the arguments, `shot.gd` with `_prepare`, `long_session.gd` with the invariants, `balance.gd` with the goals and the bot) are not copied: they are written in each project with these pieces as a pattern.
