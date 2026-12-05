# Store and payment tests without a window (fake StoreKit, fake clock, invariants)

The store is the part of the game where a failure costs money or an Apple rejection, and the one least tested because "it needs the iPhone". It does not: the logic is tested entirely in the windowless check with two doubles and a list of invariants; the iPhone is left for the real payment sheet (sandbox) and the localized price.

## Doubles
- **Fake StoreKit**: a class with the same surface as the plugin (`request(name, data)` + signal `response(name, data)`), which records the requests and returns whatever the test tells it to. Pattern from a real project (`tests/cases/shop_iap_cases.gd`, class `FakeIAP`): `shop.iap = fake`; it is checked that at startup it requests, in this order, `startUpdateTask`, `proceedUnfinishedTransactions`, `products`, `purchasedProducts`; a purchase is simulated with `_response("purchase", {result, productID, json:{transactionId, productId}})`; the subscription with `_response("purchasedProducts", {productIDs:[…]})`.
- **Fake clock**: `game.clock_fn = func(): return 1.7e9` (and `+ 86400` for "tomorrow", `+ 7*86400` for the week) for periods, countdowns, streaks and daily caps. Nothing in the logic reads `Time` directly: everything goes through the injectable clock.
- **Separate save**: save and transaction paths in `user://test_saves_*`, deleted on cleanup (a test save that survives contaminates the next check).

## Invariants every store must have as a case (each one fails if the rule is broken)
| Invariant | Case |
|---|---|
| The gacha probabilities add up to 100 and the UI draws them from the same constant | sum of `p` == 100 (base); the probabilities dialog reads `VDefs.CAPSULE` and no other table (ui) |
| The guarantee fires | opening N−1 without a rare prize gives no guarantee; the N-th does; the counter resets |
| One purchase per period, in local time | buying the daily offer leaves it "bought"; the second attempt neither emits a purchase nor opens a sheet and warns with reason `already`; with the clock at +86400 it is available again; the day change respects the player's `tz_min` |
| Every paid transaction is delivered once | `grant` of an already bought offer delivers anyway (gate ≠ delivery); the same `transactionId` twice grants one (delivered log in `user://`) |
| The one-time pack | it is marked used; if it arrives paid again (another device) it delivers at least the coin |
| The subscription is dictated by the store | `purchasedProducts` with the pass → active and sign-up gift ONCE per game; without the pass in the list → deactivated at that moment; the sign-up gift is not repeated on reactivation |
| Localized price | with products returned by the fake, the button shows `displayPrice`, not the literal from `defs` |
| Restore | `restore` returns the non-consumables and the pass; no consumables |
| Ads: cap and wait | after watching: not available with reason `wait`; remaining wait ≈ the declared one; when it elapses, available again up to the daily cap; the next day the cap resets; the first minutes of the first game offer no ad |
| Coupon | the server rules: the UI translates `ok` / `already_redeemed` / `inactive` / `invalid` and the reward enters through the same function as purchases |
| Visible compliance | the probabilities table is a visible child of the dialog before the pay button; "Restore" exists in Store and in Settings; the pass screen contains price, period, renewal, cancellation, terms and privacy (checked by i18n keys) |
| Reduce motion | with the animation off the state after buying is identical (firewall: the animation does not decide) |
| Guaranteed by id | the guaranteed prize is looked up by id, not by position in the table (reordering the table does not change it) |
| Transaction without id | a transaction **without** a `transactionId` does not skip the deduplication |
| Delivered log | it survives a restart and fails LOUDLY if it cannot be written |
| Clock going backwards | moving the clock backwards does not block the subscription's daily payout |
| Data parity | game catalog ↔ store page (ids, type, price) and i18n texts with figures ↔ constants |

## More traps (moved from SKILL.md)
- **The double inside the tree** when the logic looks at `is_inside_tree()`: waits and retries that only run in the
  tree are not tested with a loose node; it is instantiated under the test root.
- **Statistics where they belong**: the table that is shown is the real one (N seeded openings, each rarity within
  tolerance; expected value of the capsule computed), not just "adds up to 100".
- **Ads**: a double or late signal rewards once; a mute provider does not block.

## In the balance harness
A "paying with offers" profile besides "no helpers", "ads" and "paying": it buys the daily offer every day and the pass; the time-to-X of that profile has to be distinguishable from the ads one (if not, paying buys nothing).

## What is only tested on the iPhone (sandbox, distribution build)
Real payment sheet, real localized price, cancelling on the sheet, no network, restoring on a second device, accelerated subscription renewal and expiry. List in `references/storekit2-godot.md` of the iOS publishing skill (not included in this kit).

## Example (real project, `tests/cases/`)
There exist: fake StoreKit with the startup order, purchase and pass (`shop_iap_cases.gd`); offer per period with a fake clock, "already", delivery even if bought, back the next day (`shop_cases.gd`); wait and cap of the free ad reward (`ads_cases.gd`); capsule and chest sum 100 (`base_cases.gd`). What is missing comes from comparing this table with your project's cases.
