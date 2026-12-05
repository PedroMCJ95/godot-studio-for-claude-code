---
paths:
  - "core/**"
  - "**/core/**"
  - "autoload/**"
  - "**/autoload/**"
---
# Core and autoload zone (logic, save, settings)

Witness: WITNESS-CORE

**Owner**: `godot-engineer` (`core/`, `autoload/`). Economy and pacing numbers belong to `incremental-designer`; `autoload/audio.gd` to `game-sound-designer`.

**Do not touch**: `data/` or the economy numbers (ask their owner); `view/` and `ui/` from here; `docs/DECISIONS.md`.

**Pitfalls**
- The simulation (`core/`) does not know `view/`: the view reads the state, never the other way round (base ADR in `docs/adr/`).
- Changing the save = a versioned migration, tested on a COPY of the real save, never the owner's (temporary HOME).
- `SELFTEST: 0 failure(s)` is not enough: the selftest does not count `SCRIPT ERROR`s inside a case. Only the `CHECK: OK` line of `tools/check.sh` counts.
- An economy or pacing change moves the curve: measure with the bot before closing.
- High risk (economy, save, simulation): separate branch and its own wave, away from any upcoming demo.

**Minimum gate after touching the zone**: `tools/gate.sh quick`; if it touches the save, the economy or the simulation, `medium` before merging and `closing` before exporting. One new case in `tests/cases` for every logic change.
