# Gate 1 → 2: design → prototype
Agents: `creative-director` (design), `technical-director` (technical). Deliverables: design document, style bible, base ADR.

## Required
1. `docs/DESIGN.md` follows `templates/design-document.md`: core loop at 4 scales, ≥ 3 systems with formulas and edge cases (`grep -c '^### ' docs/DESIGN.md`).
2. Each system and each feature cites the pillar it serves (`grep -c 'Pillar' docs/DESIGN.md` ≥ number of systems); whatever serves none is cut.
3. Style bible `docs/LOWPOLY-STYLE.md` (faceted low poly, one color per face, no textures, palette with roles and light); the `modeling-faceted-lowpoly` auditor exists to validate it.
4. `docs/adr/ADR-0001-*.md`: engine/render/`core`↔`view`↔save structure (`ls docs/adr`).
5. Ordered list of design risks; the first one is the falsifiable question of the prototype, with a numeric threshold.
6. `bash tools/gate.sh quick` prints `GATE quick: OK` in the skeleton.
7. Decisions taken in this stage, written in `docs/DECISIONS.md`.

## Recommended
8. Slice scope bounded (what goes in and what does not) in `docs/DESIGN.md` §7.
9. fps/memory budget per stage fixed in the ADR.

## Verdict
- PASSES: every point met. Change `stage` to `prototype` in `project.yaml` (only this gate does it), add a line to `docs/SESSION.md`, PushNotification to the owner.
- RISKS: some "recommended" point fails. Autonomous: write each risk in `docs/DECISIONS.md` with its why and keep going, unless it falls in `always_ask` (money, security, irreversible, new_product): then that point is set aside, PushNotification, and the stage does not advance.
- FAILS: some "required" point fails. It does not advance; fix it and repeat the WHOLE gate.
Report: `docs/gates/design-YYYY-MM-DD.md` (points, command/file looked at, result, verdict). Written by whoever passes the gate, not by whoever did the work.
