---
paths:
  - "data/**"
  - "**/data/**"
  - "tools/gen_*"
  - "**/tools/gen_*"
---
# Data zone (economy, upgrade tree, JSON content)

Witness: WITNESS-DATA

**Owner**: `incremental-designer` for the balance `data/*.json` files and their generators `tools/gen_*` (generated files are regenerated, never edited by hand). `data/texts/` belongs to `pc-ui-designer`.

**Do not touch**: `core/` (logic belongs to the engineer), `docs/DESIGN.md` and `docs/DECISIONS.md` (creative director).

**Pitfalls**
- Before briefing or doing a row: read the current VERDICTS and D-x entries in `docs/DECISIONS.md`; a fixed brief can clash with a decision already taken.
- Balance with the bot on 3 seeds and the pacing bands of the design document; no plateau.
- A measurement taken in a filtered situation gives the ceiling: measure with the real game before accepting a value.
- A price or pacing change = high risk (balance and save): separate branch.

**Minimum gate after touching the zone**: `tools/gate.sh quick`, plus the game's balance curve or bot (or `closing`, which includes it). The curve output, with its numbers, goes in the report.
