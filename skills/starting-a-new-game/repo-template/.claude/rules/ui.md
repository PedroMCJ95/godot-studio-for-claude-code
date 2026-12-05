---
paths:
  - "ui/**"
  - "**/ui/**"
  - "data/texts/**"
  - "**/data/texts/**"
---
# UI zone (HUD, menus, gamepad, texts)

Witness: WITNESS-UI

**Owner**: `pc-ui-designer` (`ui/`, `data/texts/`).

**Do not touch**: `core/` or the economy; the simulation. The tone of in-world texts is set by `creative-director`.

**Pitfalls**
- Gamepad and mouse: everything reachable with a visible focus; glyphs follow the device in use.
- Buttons always with breathing room, nothing stuck together or cut off, avoid scrolling in panels.
- Test at 16:9, 16:10 and 21:9, and at 1280x800 (Deck): texts not cut off or overlapping.
- Texts in every declared language, with key parity.

**Minimum gate after touching the zone**: `tools/gate.sh quick` and captures per size, looked at.
