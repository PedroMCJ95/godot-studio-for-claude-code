---
name: designing-incrementals
description: >-
  Use when designing, tuning or diagnosing the economy of an incremental/idle game on PC (Godot or another engine;
  e.g. One Million Coins or Cookie Clicker style): upgrade tree, costs or prices in points, curves, "it grows too
  slowly/fast", "it stalls halfway", "every upgrade must be felt", gap between big upgrades, max-gap metric or a red
  curve, late wall, bot pace, automation, helpers, prestige, restart or replay. For economies with real mobile
  purchases, use a mobile F2P monetization skill (not included in this kit).
---

# Designing and balancing incrementals

## Principle
An incremental is a race between **what the next thing costs** and **what you earn**. The wait for each purchase
is `cost / income`. Every diagnosis starts by putting those two curves side by side; every fix changes one of the two
with a number and measures it with the player that decides (e.g. the human profile).

Before the first change, read your game's sheet (create it with your project's measurements and paths): where each number lives (e.g. whether prices are in a progression currency and not in the income currency),
gate bands, exact commands, how the human buys and paid-for traps. To measure without changing anything (instruments and how to read each measurement): `references/measuring-balance.md`.

## The napkin model
- Cost per row or level: `base × r^n` (typical r 1.07-1.15 for repeated purchases; 1.5-2 between rows of a tree).
- Income: grows through purchased multipliers and through layers (manual → helpers → automation).
- With a separate progression currency (points earned when depositing the main resource: point n costs `g1·n^b` of
  gold-value), the wait is `price_in_points / points_per_min`, and points per minute grow SLOWER than gold
  (root with exponent 1/b). A price in points that "looks cheap" at minute 20 may be expensive at minute 60.
- **Wall** = a stretch where `r^n` grows faster than income: the wait rises even though nothing is broken. It is fixed with
  a noticeable, affordable **intermediate step**, or with a **new income layer**; not by lowering all costs
  (that speeds up the whole game and breaks the milestones that were already fine).
- Before proposing, write the calculation with the game's numbers (price, income at that minute, wait). If the order of
  magnitude does not close, the proposal dies there.

## "Big upgrade" is defined by effect, not by type
Big = raises the main pace the player feels by **≥ 20-25 %**, or gives them a **new verb** (tool,
skill, automation, helper). A node marked "major" that changes nothing perceptible does not count. No node
below the design minimum (e.g. +8 % per rank). If the player only contributes a fraction of the income
(e.g. ~20-35 %), a player upgrade needs ×(1 + 0.25/fraction) on its part to reach ×1.25 overall:
calculate that before promising a "peak".

## Two players, always
- **Optimal bot**: buys by gain/cost. It gives the floor of the time.
- **Human profile**: buys what is visible and cheap, does not save up, loses time walking; takes ~1.5× the bot. If it buys the
  cheapest thing, **the purchase order is the price order**: making a weak node cheaper moves it earlier and delays the big one.
- A change is worth it if it improves the one that decides without breaking the other (e.g. the human profile decides; the other profiles inform
  but a FAIL of theirs goes in the report).
- **Changing the bot to pass a metric is covering up the red**, unless the new behaviour is that of a real
  player: then its owner proposes it, it is declared in the decision log and the human profile is measured too.
  The threshold of the metric is never changed to turn it green.

## Starting bands
Purchases and big upgrades per phase, automation and prestige: `references/reference-games.md` §0 (indicative;
the project's own rule).

## Method (one row)
0. **Premises.** Resolve every name in the sheet to its real id (`grep` in the data); an id that does not exist is stated in
   the 1st line. Read the decisions the sheet cites (or `grep D-nnn`, never the whole log). Check that the
   targets in the sheet are compatible with each other and that the BASE does not already break them: if they exclude each other or the base fails,
   write it with numbers and ask for a decision before changing anything.
1. **Pre-flight without the engine.** With existing bot logs (purchase list with minute and price), calculate the wait
   of the purchase in question and of the next 3, the income per window and where the gap would fall after the change.
   Tool: `tools/bot_purchases.py`. Competing hypotheses (≥ 2, one in another layer):
   - cost wall (price out of reach for that minute's income);
   - flat income layer (helpers or automation that do not scale): touching prices only MOVES the gap;
   - the player does not value or cannot buy the upgrade (purchase rule, tool use, jumpy balance);
   - symptom badly measured (the metric counts something else, the tail, a filtered situation).
   Each hypothesis with ITS signal (table in your game's sheet); two with the same signal are not
   separated. The first change goes to the test that separates them, not to the prettiest one.
2. **Measured baseline** with the project's bot (e.g. a cheap curve with a purchase list; see your game's sheet),
   raw output to a file. If there is no recent log of the same base, this run is the base; if there is one and the base did not
   change, reuse it and say so.
3. **One hypothesis per change**, first in data and generator. Beforehand, read the EFFECTIVE value in the played JSON and which
   generator layer sets it (it is common for several layers to overwrite the same price). Regenerate, never by hand. Run once.
   Compare with `bot_purchases.py <base> --after <variant>`: did the gap move to another stretch?
4. **Attack the result:** all milestones inside? any node under the minimum? did the gap move? does another trio of
   steps or seeds break it (the bot is chaotic: a green with margin 0 is not closed)? does the old save load
   (same ids; if a price drops, refund per the log)? did another profile get worse?
5. **Stop rule:** at the 3rd variant that does not converge on the same target, stop. Deliver the table of what was tried
   (variant, change, figures per run, verdict) and the decision needed (relax target, another layer, another owner).
6. **Delivery:** before/after per run and per profile, what the player will notice within ≤ 10 s, which decision is respected.

## Tools
- `tools/bot_purchases.py` (no engine, seconds; `--self-test` before first use): reads the lines
  `PURCHASE min=… id=… points=…` of the bot and gives income per window, biggest gaps, wait of an id (`--id`), minute
  before/after (`--after`) and, with `--usage <tool> --since A --until B`, that tool's share in the 15 min
  before (`TOOL_TRACE_MIN` lines): the signal of the purchase-by-usage rule. It is installed with the whole folder
  (`cp -R`); if missing, say so and count by hand with `grep "PURCHASE min="`.
- `tools/quick_curve.py` (no engine): simulates a generic tree (JSON of nodes with cost, effect, req) with a
  bot and a human profile. Use it to design or compare STRUCTURES. If the game charges in a currency different from the one the tool simulates, the shape is NOT
  reliable (milestones can be far off): it does not decide prices.
- The project's bot (e.g. `tools/curve.sh`) is the truth; the two above only discard ideas.

## Common mistakes
| Mistake | Fix |
|---|---|
| Lowering the global cost scale or the per-row multiplier to close a late gap | intermediate step or income layer in that stretch |
| Making the weak nodes in the gap cheaper (the human buys more weak ones before the big one) | make the specific candidate that closes the gap cheaper, or raise the income of the stretch |
| Counting as "big" what is not felt | classify by effect (≥ 20-25 % or new verb) and by the fraction of income it touches |
| Fixing only for the bot or only for one profile | measure the one that decides and look at the lines of the others |

## References from the best incrementals
To compare pace, power peaks, prestige and typical complaints ("takes too long", "wall", "I don't feel stronger")
with numbers from real games: `references/reference-games.md` (each datum with URL and a source/blog/assumption label,
bot metric and red/green threshold). The review is done by the `incremental-mechanics-reviewer` agent; the numbers
are changed by `incremental-designer`.
