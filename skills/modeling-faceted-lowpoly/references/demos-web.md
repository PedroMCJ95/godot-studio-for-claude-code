# Open-licence demos and models to study (and the ones NOT to)

Licences read in their file or page (not from memory; check them again before using them). Studying = measuring numbers
(lights, fog, tris, colours) with `tools/study_web_demo.md`; never copying code or assets into your game unless the owner
decides so and it is recorded in `assets/LICENSES.md`. The findings of each study go to `references/web-findings.json`
(not created yet: no study done; rea needs a Chrome with a debugging port opened by the owner).

| What | URL | Licence (checked in) | What it is good for |
|---|---|---|---|
| three.js examples (code) | https://threejs.org/examples/ | MIT — github.com/mrdoob/three.js/blob/dev/LICENSE | seeing how fog (`Fog`/`FogExp2`), `HemisphereLight`, `flatShading`, `vertexColors` are set up |
| RobotExpressive (low poly model in `webgl_animation_skinning_morph`) | https://threejs.org/examples/#webgl_animation_skinning_morph | CC0 1.0 — examples/models/gltf/RobotExpressive/README.md (Tomás Laulhé, modified by Don McCurdy) | budget of an animated low poly character. Audited: 3,314 tris, 19 primitives, 3 materials WITHOUT `COLOR_0` (colour per material, not per vertex), 87.8 % flat faces: it is "material" low poly, not pure faceted |
| Sketchbook (swift502, three.js + cannon.js) | https://jblaha.art/sketchbook/latest | MIT code — github.com/swift502/Sketchbook/blob/master/LICENSE; **models with no declared licence** in the README | lights/fog/camera only; do NOT extract its models |
| Babylon.js (engine; `convertToFlatShadedMesh`, `useVertexColors`) | https://playground.babylonjs.com/ | Apache-2.0 — github.com/BabylonJS/Babylon.js/blob/master/license.md | faceting in another engine; every third-party playground carries its author's licence: check first |
| Kenney (low poly 3D packs) | https://kenney.nl/assets | CC0 — kenney.nl/support (game assets in the public domain, commercial use allowed) | auditing real tris/colour budgets per class |
| Quaternius (low poly 3D packs) | https://quaternius.com | CC0 — quaternius.com/faq.html (CC0, commercial use allowed) | same; rigged low poly characters |

## No
- **The Aviator** (Karim Maaloul / Codrops): NOT MIT; Codrops' own licence (use in projects, do not redistribute as is).
  It is not studied with rea and nothing is taken from it.
- Commercial games (Lonely Mountains, Deep Rock, Hydroneer, Astroneer and any other): only official screenshots and
  measurement; no rea, no extraction, no ripping of models or textures.
- Any demo without a readable LICENSE: treated as proprietary.
