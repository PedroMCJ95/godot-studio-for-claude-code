# Traps already paid for (Godot 4, first-person feel)

Each row: symptom → cause → fix. Read the table of the area you touch; if the symptom shows up, apply the fix without trying again the path that already failed.

## Render and effects
| Symptom | Cause | Fix |
|---|---|---|
| ~1 m black dome or blotch at an emitter's origin | `CPUParticles3D` in continuous emission draws particles not yet born, black and at the origin | `one_shot` bursts from a rotating pool; nothing continuous |
| White cloud of huge motes | billboard without `billboard_keep_scale`: the motes come out 1 m wide | `billboard_keep_scale = true` and size in meters |
| Cone effect or surface invisible from the hand | it is seen edge-on from the camera | geometry with a cross-section (tubes, helices) oriented along the view axis |
| Dust or effects stuck to the stairs or the wall | the floor height near the edge returns steps and wall | limit the effect points to the central zone and discard points well above the floor |
| A one-frame hitch after closing a menu throws hands or camera tens of cm | a spring integrated with a big delta after the pause | springs with substeps <= 1/60 s and total delta capped at 1 s (e.g. a `spring_advance` function in `view/player.gd`); test with dt 1/240 … 5 s |
| The strong vibration is not felt | the generic event arrives one frame earlier and its little tap overwrites it | the strong one goes out after the generic one (~50 ms, measured in the probe) or the generic one is silenced in that window |

## Probes and measurements
| Symptom | Cause | Fix |
|---|---|---|
| Measurement dirtied by collected resources nobody asked for | the capture collects by itself | `--without-pickup` or equivalent |
| Conductor or probe not reproducible with the same seed | the test tool draws its randomness from the global one, which effects and flyers consume every frame | own seeded `RandomNumberGenerator` in the test tool (the game is not reseeded); self-test that runs twice and compares |
| Log overwritten or mixed | generic name in a scratchpad shared by several agents | name with the row and the attempt in every file |

## Repo, worktree and gate
| Symptom | Cause | Fix |
|---|---|---|
| "Could not find type" in a freshly created worktree | `.godot` missing (not imported) | import once (temporary HOME) before the first test; it is not a red of the change |
| Gate red after creating a `.gd` | its `.gd.uid` not committed | commit the `.uid` together with the `.gd` |
| Error in the logic tests when touching the camera | the tests' player has no camera | guard `if cam == null: return` in the presentation code |
| `git show $I:tools/x` fails in zsh | `$I:t` is a zsh modifier | `${I}:tools/x` |
| `sed -i` fails on macOS | BSD sed asks for a suffix | `sed -i '' …` or edit with the edit tool |
| Branch that cannot be merged whole | it carries a test change on a path that must not enter | before delivering, a commit that returns that path to the state of integration |

The traps that are already rules live in their place: flashes in the skill §6, measurements in §2 and §7, collision in §4, queue and waits in your game's card (create it with the measurements and paths of your project).
