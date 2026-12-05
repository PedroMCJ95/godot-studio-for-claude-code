---
paths:
  - "view/**"
  - "**/view/**"
  - "scenes/**"
  - "**/scenes/**"
  - "assets/**"
  - "**/assets/**"
---
# 3D view zone (scenes, creatures, lighting, feel)

Witness: WITNESS-VIEW

**Owner**: scenes and lighting: `godot-engineer`, with a capture that someone looked at. Creatures and animation (`view/*_view.gd`): `godot-3d-animator`. First-person feel (camera, effects): `game-feel-artisan`. Models: `lowpoly-modeler`.

**Do not touch**: `core/` (the simulation); `ui/`. A view change does not change numbers or rules.

**Pitfalls**
- Faceted low poly: one colour per face, no textures, flat shading; models go through the `modeling-faceted-lowpoly` auditor.
- A view that reads state from `core/` does not write to it.
- "Loads without errors" is not "looks right": a real capture that someone looked at (temporary HOME) and, for motion, a frame strip in `docs/evidence/<row>/`.
- fps: measure with fixed cameras and no agents running; budget in the ADR.

**Minimum gate after touching the zone**: `tools/gate.sh quick` and the capture or strip looked at by the main thread.
