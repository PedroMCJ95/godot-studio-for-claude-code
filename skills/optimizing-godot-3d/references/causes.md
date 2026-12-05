# Typical causes of stutter in Godot 4 3D and their fix

Pick the row by the discriminator (SKILL §4), not by the symptom alone. Every fix goes with its A/B on the same binary.

| Symptom | Probable cause | Fix |
|---|---|---|
| Stutter the first time something appears | shader/pipeline compilation | pre-warm: instantiate and draw 1 frame off-camera at load time; fewer material variants. Confirmation: it disappears on the 2nd run with the same home |
| Slow frame ⇒ more physics steps ⇒ slower | view or HUD work inside `_physics_process` or called per step | move it to once per frame with the accumulated delta; the step cap is NOT touched to win fps |
| Expensive menu, HUD or 2D UI | `_draw()` or texts that are set again on every call | cached static layer + small animated layer; set text/visibility only if the value changed; redraw per event, not per pulse |
| Spike when changing the world (terrain edits, building) | rebuilding meshes, collision or buffers on the main thread; `MultiMesh.instance_count = 0` and then `= n` reallocates | duplicate-free queue chunked by **time** (≤ 1.5 ms per frame), reuse the buffer, hysteresis (do not redo if it changed < N cm), compute in `WorkerThreadPool` and upload on the main thread |
| Continuous collision cost of a live terrain | `HeightMapShape3D`/trimesh rebuilt on every touch | rebuild only the touched piece and its neighbours if its border changed; lower resolution far from the player |
| Spike when creatures appear | scene loading and instantiation, new `AnimationTree` | preloaded scene, pool, spawns spread over several frames |
| High GPU everywhere | fill rate (resolution × effects), shadows, lights per cell in Forward+ | 3D scale per preset, fewer shadow-casting lights, `visibility_range` and LOD, occluders in caves |
| Periodic stutter | several periodic systems in the same frame | offset their timers |
| Rises with play time | nodes, tweens, voices or objects that are never freed | counters every 30 s in a soak; the slope decides, not the final value |
