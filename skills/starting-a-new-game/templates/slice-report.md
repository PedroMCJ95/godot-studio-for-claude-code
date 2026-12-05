<!-- Structure inspired by claude-code-game-studios (MIT, Copyright (c) 2026 Donchitos). Original text, adapted to the studio. -->
# Vertical slice report: __NAME__
Owner: `game-producer`. Path: `docs/reports/slice-YYYY-MM-DD.md`. Slice = a complete playable piece at product quality (final art of the style, UI, sound, save), not a prototype.

## Scope built
Minutes of play covered: `<n>`. Systems included: `<list>`. What is missing on purpose: `<list>`.

## Measured quality
| Area | Proof | Result |
|---|---|---|
| Stability | `tools/gate.sh closing` | |
| Performance | `tools/fps_*` with fixed cameras, 60 fps target | |
| Pacing | bot on 3 seeds inside the band | |
| Fun | `fun-reviewer` report | |
| Feel | frame strip in `docs/evidence/` | |
| UI and gamepad | gamepad walkthrough, texts without cuts | |
| Save | loads with a copy of the real one and migration | |

## Is it fun? (evidence, not opinion)
What the reviewer did at minute 1, 5 and 15 and what they felt; measured dead time.

## Remaining risks and production cost
| Risk | Probability | Mitigation | Backlog rows |
|---|---|---|---|
Production estimate: `<n waves × 3 agents>`, cost `<M tokens>`.

## Gate verdict
PASSES / RISKS / FAILS (see `docs/gates/slice-YYYY-MM-DD.md`).
