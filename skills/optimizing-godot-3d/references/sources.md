# Verified performance sources (research with Godot 4.7, Apple Silicon Mac and Steam)

Five research angles, each with the source actually read. Labels: **CONFIRMED** (source read and it says that) ·
**INFLATED** (the source says less than what was claimed) · **FALSE** (the source says the opposite or does not exist) ·
**NOT VERIFIED** (could not be opened or was not looked at). No figure here comes from your game: everything is measured
with `fps_budget.py` and A/B (SKILL §2 and §7). A technique enters as a candidate only with a file:line of your project.
The `file:line` paths come from an example project and may have changed: re-read before citing them.

## 1. Discriminate the environment before optimizing (cycle 0)
| Source | What it says (quote) | Label and scope |
|---|---|---|
| https://github.com/godotengine/godot/issues/114258 | "[macOS Metal] Severe process time increase when max_fps is capped"; contributor rsubtil: "It might just be that for Metal, the calculation for process time is including V-Sync time into account." | CONFIRMED as an open issue; it is a contributor's hypothesis, 4.5.1 on M4 Pro with max_fps capped; the figures "16-21 ms against ~1 ms" were NOT seen. Our measurement already forces VSYNC_DISABLED and max_fps 0 (`view/game.gd:207-209`): it is not shown that it applies the same way. Use: do not optimize waiting |
| https://github.com/godotengine/godot/issues/110600 | "[macOS 26] Stuttering and very unstable frame process time with vsync disabled" (4.5, M3 Pro, Forward+) | CONFIRMED, open, "needs testing", no PR. Comments: on 26.1 it seemed fixed; others point to Magnet or ProMotion. Before measuring: check that Magnet is not running; 1 empty-scene test with vsync off/on |
| https://github.com/godotengine/godot/issues/103723 | "4.4 (Metal): ~ 49-50 FPS, major stutters when moving in and out of view of render targets" | CONFIRMED open (M1/M2, 4.3/4.4). Metal not worse on average, worse in stutters. The render-target symptom does NOT apply: there is no SubViewport in `view/` or `autoload/` |
| https://github.com/godotengine/godot/issues/97164 | stuartcarnie: "run with --rendering-device vulkan --print-fps to compare" | CONFIRMED open, no cause (macOS 15.0, M2 Pro); the maintainer cannot reproduce it. Cheap discriminator: `DRIVER=vulkan tools/fps_game.sh` (the repo passes `--rendering-driver`; check which flag 4.7.2 accepts) |

## 2. Mac instruments (measurement, not optimization)
| Source | What it says | Label |
|---|---|---|
| https://developer.apple.com/documentation/xcode/monitoring-your-metal-apps-graphics-performance.md | `MTL_HUD_ENABLED=1` + `MTL_HUD_LOG_ENABLED=1`: "once per second … the HUD writes data … metal-HUD: <first-frame-number>,…,<first-frame-gpu-time>"; `MTL_HUD_LOG_SHADER_ENABLED=1`: "emits signposts for each compiled shader. The subsystem is com.apple.metal.hud" | CONFIRMED variables and format. GPU time < 8 ms with wall > 20 ms rules out the GPU (derived). The log goes to the console/unified logging, not to stdout: capture it with `log stream` and test before building a column. Not tested with Godot 4.7.2. The overlay shows up in captures |
| https://developer.apple.com/documentation/xcode/analyzing-the-performance-of-your-metal-app.md | "When the Display track spans multiple frame intervals and there are gaps in the shader core timeline, it indicates that your host app’s code is running long." | CONFIRMED: Game Performance template (Display, GPU, Thread State, Time Profiler, Thermal State). Instruments perturbs: the wall number comes from another run |
| https://github.com/godotengine/godot/pull/113279 | Tracy with GDScript zones, merged 2 Dec 2025, milestone 4.6 | CONFIRMED (it is in 4.6+, then in 4.7). Own build only; it does not capture engine calls made from GDScript; `profiler_track_memory` blows up memory. Exact scons command NOT VERIFIED |
| https://github.com/godotengine/godot/pull/113342 | `profiler=instruments`, merged 3 Dec 2025, milestone 4.6 | CONFIRMED; probably WITHOUT GDScript function zones (a reviewer leaves it as a stub). Own build only |

## 3. Pipelines and first-time stutters
| Source | What it says | Label |
|---|---|---|
| https://docs.godotengine.org/en/stable/tutorials/performance/pipeline_compilations.html | "Direct3D 12 and Metal have significantly slower initial shader compilation times than Vulkan"; Shader Baker (4.5+) bakes only the intermediate format; "material overrides can't be compiled on this step." | CONFIRMED. Shader Baker: off by default, per export preset, does not work with `--headless`, improves STARTUP and the first > 33 ms, NOT sustained fps. "20× less load" NOT VERIFIED. Pre-warm by really instantiating the nodes with `material_override` (62 uses in `view/`, reported). Export belongs to the release agent |

## 4. CPU and GDScript
| Source | What it says | Label |
|---|---|---|
| https://godotengine.org/article/gdscript-progress-report-typed-instructions | "Typed instructions are consistently faster in all tests." | CONFIRMED but from 2020 and on a debug build (operators 25-50 %, native calls 70-80 %): in release 4.7 the gain may be much smaller. Low risk; candidates: the calculation functions of the instance renderer and the helper `Array`s of `core/helpers.gd` |
| https://docs.godotengine.org/en/4.7/tutorials/performance/thread_safe_apis.html | "Accessing servers from threads is supported." | CONFIRMED the sentence, but it does NOT mention WorkerThreadPool nor give figures. Derived pattern: compute a pure PackedFloat32Array in `WorkerThreadPool` and assign `multimesh.buffer` on the main thread (the example instance renderer already assigns the whole buffer). Do not enable rendering on a separate thread (known failures). Always wait for the tasks |
| https://docs.godotengine.org/en/4.7/tutorials/performance/cpu_optimization.html | "you can sometimes get much better performance by removing nodes from the SceneTree, rather than by pausing or hiding them" | CONFIRMED; the threshold is "thousands to tens of thousands" of nodes: unlikely to be our bottleneck. The page does NOT mention RIDs or blocking on return values |
| https://docs.godotengine.org/en/4.7/classes/class_node.html | "During processing in a sub-thread, accessing most functions in nodes outside the thread group is forbidden." | CONFIRMED that `process_thread_group`, `call_deferred_thread_group`, `call_thread_safe` and `PROCESS_MODE_DISABLED` exist. No figure. Thread groups: last, and only with A/B (camera and bones are read from outside). Turning off what is inactive with `set_process(false)`: low risk |
| https://forum.godotengine.org/t/thousands-of-2d-enemies-in-plain-gdscript-flat-arrays-a-counting-sort-grid-and-multimesh/146378 | 1000/2000/4000 entities: 3.2/6.5/12.5 ms with flat arrays against 6.9/25.3/91.3 with nodes | INFLATED for us: 2D, against one CharacterBody2D per entity, an author who sells an addon, thousands of entities. `core/` is already data and the main resource already uses MultiMesh |
| https://benchmarks.godotengine.org/benchmark/2024-02-11_4e990cd7e | PackedFloat32Array faster than typed Array | NOT VERIFIED (the page did not open). Do not prioritize on that figure |

## 5. Animation
| Source | What it says | Label |
|---|---|---|
| https://github.com/godotengine/godot/issues/101494 | clayjohn: "with active=false on 4.4-dev7, 10.3 ms, slightly better but not close to 3.6" | CONFIRMED open (confirmed, performance). Turning the tree off gives ~7 % in their measurement: INFLATED as a gain; the big saving would be removing the `AnimationTree` (only uses: `view/ally_view.gd`, `view/ally_pose.gd`). A user says 4.7-dev3 is already much better: re-measure the base on 4.7.x |

## 6. Render
| Source | What it says | Label |
|---|---|---|
| https://docs.godotengine.org/en/stable/tutorials/3d/volumetric_fog.html | "Set a larger size for more detailed fog, set a smaller size for better performance."; removing a light from the fog "will also improve performance slightly" | CONFIRMED (Forward+ only, no figure). Repo finding: the `fog_res` key of `view/quality.gd` is read by nobody (the angle's grep; reported) and `project.godot` does not set `volume_size`/`volume_depth` (default 64). Wiring it CHANGES what is seen: a D- record from the creative director and an A/B with a capture. Height fog: `view/cave.gd` l.410-421 |
| https://docs.godotengine.org/en/stable/tutorials/3d/resolution_scaling.html | "On very slow GPUs, the cost of FSR1 may be too expensive to be worth using it over bilinear scaling." | CONFIRMED; class_viewport says FSR is "slightly more expensive" and recommends using it. An M3 is not a very slow GPU: A/B with the `--upscaler=fsr\|metalfx\|bilinear` that already exists (`autoload/settings.gd`). MetalFX only with Metal |

## 7. Do not propose again (FALSE or INFLATED, with the reason)
- `rendering/rendering_device/vsync/latency_mode`: commit <sha> (godotengine/godot, 19-05-2025) exists, but
  master's ProjectSettings does NOT contain it: it is not in the published engine. Only `frame_queue_size` (default 2) and
  `swapchain_image_count` (default 3) exist; raising the queue adds latency and does not fix a GPU bottleneck. FALSE for 4.7.
- Merging or removing a DirectionalLight "for cost": the 4.7 doc (https://docs.godotengine.org/en/4.7/tutorials/3d/lights_and_shadows.html)
  says "[DirectionalLight] is also the cheapest light to compute". INFLATED; cap of 8 visible confirmed. Touches art direction.
- RIDs and server blocking attributed to `cpu_optimization`: the page does not say them.
- The 2D forum figures (1000-4000 entities) applied to a few dozen creatures.
- "Shader Baker removes the stutter when loading a zone": it bakes the intermediate format, improves startup, not stable p99.
- "19 particle systems" without counting them in the repo.
- Refactoring the big creature to SkeletonModifier3D (discarded in the optimizer's design; no source here).

## 8. Cited in the design WITHOUT a URL in the brief (re-verify before using; no source label)
The optimizer's design cites them, but the research that reached the builder came truncated and did not bring its source.
No citation is reconstructed: they are treated as NOT VERIFIED until the source is read.
- PR #117277 (AnimationTree +20-50 % in the author's scenes, milestone 4.7): if true, re-measure the base with 4.7.x templates.
- CPUParticles3D without `fixed_fps` (4.7-stable code): count the systems before estimating.
- The big creature already updates the skeleton once per frame (skeleton_3d.cpp): the saving would be in not applying the pose off-frame.
- Metal without an on-disk pipeline cache (4.7-stable code).
- `distance_fade` on lights (if already in the ambience and light scripts), `MultiMesh.custom_aabb` in the instance renderer
  and `instance_count` against `visible_instance_count` (0.02 ms at rest in the example: look during the main action).
- Staggering the `accum` phase in `view/ally_view.gd:196` (invisible variant before lowering Hz): the studio's own idea, no external source.
