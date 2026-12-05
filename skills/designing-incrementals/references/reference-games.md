# Incremental references: how they keep upgrades coming at a steady pace

For the reviewer (`incremental-mechanics-reviewer`) and the designer. Each row: pattern · number · source · bot metric · threshold. Labels: **[code]** read in the game's open repository (commit and file:line in §7); **[source]** read at the URL; **[blog]** an author's rule of thumb, not measured; **[assumption]** mine, no source, to be validated with the bot. Researched in two passes, the second with code; pages that returned 403/402/404 (Kongregate, fandom, Reddit, Melvor wiki) were not used. Code gives ratios, steps and requirements; it does NOT give play minutes (those only come from playing or from forums).

**What supports a red:** only [code], [source] or a repo goal of its own (DECISIONS/DESIGN). [blog] (even with a URL) and [assumption] guide and are cited as "indicative", never as a red. The "Red/green" cells of tables with [blog]/[assumption] are working thresholds, not verdicts. A request from the project owner (e.g. "every power milestone is felt", measurable ×≥ 1.25) counts as a repo goal and supports a red from the moment it is written into DECISIONS. If a [blog] guides and the skill says something else, the skill's band rules. **Equivalences with the repo's data:** [V] verified = measured; [R] reported; [D] derived; [P] decided without implementing = "decided-not-implemented" (not "estimated"). **Notable upgrade** = ≥ 20 % or a new verb; the gate decides with ≥ 8 % (GAP): always compare both. **Scaling by duration:** the reference's minute × (your game's duration ÷ the reference game's duration); 110-130 min against dev.to's 30 min = ×4; indicative result, not a red. No datum on Egg Inc/Realm Grinder comes from a design talk of their own, only from Pecorella.

## 0. Starting bands (indicative; the project's own rule)
| Phase | Any purchase | Big upgrade |
|---|---|---|
| First 10 min | every 15-45 s | every 2-3 min |
| Middle | every 1-2 min | every 4-6 min |
| End | every 2-3 min | every ≤ 6 min, no gap > 2× the mean |
- Automation: appears when the manual work is already repetitive (≈ 20-30 % of the run) and ends up moving most of the gold.
- Prestige: the prestige currency grows with a root of the total earned (Cookie Clicker: cube root), so a new run
  is always worth a little more and never explodes; the second run lasts ~1/3 of the first and the tree is not completed
  in one.

## 1. Costs and multipliers
| Pattern | Number | Source | Metric (bot log) | Red / green |
|---|---|---|---|---|
| Exponential cost per repeated purchase | `base × r^owned`; r = 1.07 (AdCap lemonade), 1.15 (Cookie Clicker), 1.1 (Derivative Clicker, base 5) [source]; [code] 29 of 44 Kittens buildings at 1.15; Trimps 1.10-1.24; Paperclips 1.1 and 1.07 | [P1](https://www.gamedeveloper.com/design/the-math-of-idle-games-part-i), [P2](https://www.gamedeveloper.com/disciplines/the-math-of-idle-games-part-ii), [CC wiki](https://cookieclicker.wiki.gg/wiki/Building) | ratio cost_n+1 / cost_n per row | Repeated purchase (≥ 20 units): r > 1.25 without a milestone multiplier = red; 1.07-1.15 = green. Higher r (1.75-2.5) only for items bought ≤ 10 times [code: Kittens barn 1.75, hut 2.5]. r drops with the tier (Trimps 1.24 to 1.10, §7) |
| Exponential cost is offset with multipliers, not by lowering costs | "its purpose is to bring production closer to the costs" [source] | P1 | income/min before and after each milestone | a milestone that does not raise income by ≥ ×1.25 (the skill's "big" effect) = red |
| Milestones by owned quantity | ×2 at 25 and 50 (AdCap); ×4 every 25 (Clicker Heroes); 15 ×2 upgrades per building (Cookie Clicker) [source]; Antimatter Dimensions: ×2 every 10 purchases (block cost ×1e3 to ×1e15 by tier) [code] | [GDC slides](https://www.slideshare.net/slideshow/quest-for-progress-gdc-europe-2016/65405507), CC wiki | minutes between multiplier milestones | gap > 2× the mean between multipliers = red |
| Old purchases keep being useful | every tier-1 level purchase gives +0.05 % to all of tier 1 [source] | P2 | % of income that still comes from rows bought > 30 min ago | old stuff at 0 % = green for "replace"; red if the old stuff is in the way (mandatory purchase with no effect) |
| Upgrade of an object/verb > percentage | "+10 % mining" is much less fun than a pickaxe that makes rocks explode [source] | [Forager](https://www.gamedeveloper.com/design/when-grinding-is-fun-i-forager-i-s-compelling-approach-to-idle-game-design) | number of "new verb" purchases per hour | < 1 per 15 min in the middle stretch = red [assumption] |

## 2. Pace between purchases and power peaks
Note: the times (<60 s, <3 min, 3-5 min, 10-15 min) come from games of 30 min to a few hours; for a 2 h game scale them by duration with the bands in SKILL.md. The "> 5 min" row has no reliable URL: indicative, it does not support a red.
| Pattern | Number | Source | Metric | Threshold |
|---|---|---|---|---|
| First upgrade very early | < 60 s [blog] | [dev.to](https://dev.to/aguier/i-built-7-idle-games-in-30-days-what-i-learned-about-incremental-design-5d3f) | minute of the 1st purchase | > 60 s = red; > 2 min = critical |
| First automation | < 3 min in a short game [blog]; in long games, after 20-30 % of the run (the skill already says so). [code] AD: arrives WITH the first reset (reward of challenge 1 = autobuyer of dim. 1); Paperclips: the 1st clipper upgrade appears when buying the 1st clipper and WireBuyer after 15 wire purchases | dev.to; code in §7 | minute of the 1st purchase that removes a manual task | red if the player repeats by hand > 30 % of the run |
| Phase transition | 3-5 min of active play [blog]; "new feature every 3-5 min" [blog; dev.to/tanishpaul1106 devlog, only seen in search, not read] | dev.to | gap between "novelties" (verb, zone, helper, mechanic) | > 5 min in the first 2 h = red; see the bands in SKILL.md for long games |
| Waiting > 5 min for something significant = lost pace | 5 min [blog] | search result attributed to a design article; page not verified (bugnet.io returned only an index) | largest gap between notable upgrades | > 6 min middle/end stretch (skill band) = red |
| Show the next 2-3 upgrades, not 20 | 2-3 [blog]; [code] Paperclips chains each project to the previous one (trigger `boostLvl==n`) and the cost of the next milestone rises ×1.25-2.3 (750, 1750, 2500, 3500, 5000, 7500, 12000, 15000 ops) | dev.to; code in §7 | UI, not bot: is there a visible goal with cost and estimated time? | no visible goal = red |
| Novelty before boredom; repeating is tolerable if automating is the reward | qualitative [source] | Forager | % of time with "nothing new to buy" | > 20 % of the time with nothing affordable = red [assumption] |
| Short session as the unit | sessions ~10 min, D1 63-81 % in Idle Miner Tycoon [source] | [Kolibri](https://www.gameanalytics.com/blog/making-a-hit-idle-game-eight-lessons-from-kolibri-games) | how many notable upgrades fall in each 10-min window | a 10-min window with none = red for a short-session game; for a long-session game (1-2 h) see the skill's bands |

## 3. Prestige and run 2
| Pattern | Number | Source | Metric | Threshold |
|---|---|---|---|---|
| Prestige currency with a root | AdCap `150·√(total/1e15)`; Cookie Clicker `∛(total/1e12)`; Egg `(run/1e6)^0.14` [source] | [P3](https://www.gamedeveloper.com/design/the-math-of-idle-games-part-iii) | prestige earned vs gold earned in the run | gain linear in TOTAL GOLD = red (explodes). Linear in a counter that grows logarithmically with gold (Kittens: kittens) is normal [code] |
| How much must be earned to double prestige | RG ~4×, AdCap 3-4×, CC ~8×, Egg 128× [source] | P3 | gold factor to double | < 3× = red (trivial reset) [source P3]. The "> 10× = wall" was [assumption] and the code contradicts it: AD asks for ×10^92.7 of antimatter to double IP (root 308, §7) with no wall because antimatter rises orders of magnitude per minute. Measure in extra run minutes to double prestige, not in gold factor |
| When to reset | on gaining +50 % to +200 % of the current prestige [source, talk] | GDC slides (slide 50) | potential / current prestige at the optimal reset minute | < +50 % = the player will not know when; > +200 % = waited too long |
| First prestige | 10-15 min in a short game [blog]; CC: first ascension recommended at 365 chips (hundreds of hours of previous play, no data in minutes) [source] | dev.to, [CC wiki](https://cookieclicker.wiki.gg/wiki/Ascension) | minute of the first available prestige | see the milestones in the game's `docs/DESIGN.md`; incompatible with "no first reset": measure the 1st run |
| Run 2 noticeably faster | "visibly faster in the first 30 s" [blog]; CC: Starter kit (10 cursors), Starter kitchen (5 grandmas) [source] | dev.to, CC wiki | time to recover the end-of-run-1 power | run 2 ≥ run 1 = red; the skill ALWAYS says ~1/3 |
| Sub-prestige / layers | Egg ~5× per sub-prestige step [source] | P3 | number of active income layers per hour | [assumption] ≥ 1 new layer per stretch |
| Resetting twice in a row at the same point must gain nothing | RG formula [source] | P3 | gain when repeating a reset without progressing | > 0 = exploit |

## 4. Offline, goals, overkill
| Pattern | Number | Source | Metric | Threshold |
|---|---|---|---|---|
| Trimmed offline | 50 % of active [blog]; Egg cap 2 h, and its author cites it as a cause of abandonment [source] | dev.to, GDC slides (slide 55) | offline gold / active gold; cap in hours | cap < 8 h with complaints = risk; (if the game has no offline, it does not apply) |
| Timed events as a second layer | 10-40 min "dynamic again"; every 12-24 h [source] | [Gold & Goblins](https://www.pocketgamer.biz/deconstructing-a-100m-idle-game-what-5-years-of-gold-and-goblins-reveals-about-live-ops-and-retention/) | applies to live-ops; in a Steam game without a service use only per-run "challenges" | n/a |
| Overkill when returning to old content | [assumption, no source read] return to an old zone and have it melt in seconds | — | time in an old zone with current power vs on entering | old zone not faster than before = red |
| Few dominant routes | no route > 10-15 % more efficient than another [blog] | [manu-site](https://manu-site-astro.pages.dev/blog/progression-systems-that-respect-your-brain/) | total time per purchase profile | a route > 15 % better = the tree reduces to one |

## 5. Wall signals and how to break them
- **Signal 1**: a growing "notable" purchase gap between each consecutive pair in 3 pairs in a row (cost grows faster than income). Antidote: affordable intermediate step or a new income layer (skill, §Model).
- **Signal 2**: income/min flat for > 5 min in the log. Antidote: multiplier per quantity milestone (×2 at N), do not lower costs.
- **Signal 3**: the final upgrade "does nothing" or is +1-2 % (a repeated complaint in itch.io comments seen in a search summary; links not opened one by one). Antidote: last stretch with a new verb or layer.
- **Signal 4**: lurching pace (very slow and then very fast after unlocking automation). Antidote: staged automation, not all at once.
- Pecorella: prestige when "things really slow down" ([P1](https://www.gamedeveloper.com/design/the-math-of-idle-games-part-i)). That without a reset the wall drives the player away is forum/blog opinion (search, not read).

## 6. Typical complaints and their antidote
| Complaint (summarized quote) | Source | Measurable antidote |
|---|---|---|
| "The first upgrade takes too long, and the next one more" | itch.io comments (search summary) | 1st purchase < 60 s; the 2nd < 2× the 1st |
| "Irregular pace: slow, then very fast after automating" | itch | split automation into 2-3 steps |
| "The last upgrades are minor, they do nothing" | itch | last stretch with an effect ≥ 20-25 % or a new verb |
| "There is no auto-sell / repetitive things are not automated" | itch | automate before the player repeats > 30 % |
| "Waiting with nothing to buy" (waiting simulator) | general topic | ≤ 20 % of the time with nothing affordable [assumption] |
| "I don't feel stronger" (a project-owner request not yet in `docs/DECISIONS.md`) | the project owner | every power milestone carries visible feedback (income per second, tool size, helpers on screen) and a measurable ×≥1.25 |
| "Offline trimmed / no offline" | GDC slides | if the game has no offline, it does not apply |

## 7. Open source: numbers read (commit and line)
Route: `gh api repos/<repo>/contents/<file> --jq .content | base64 -d | grep -n …`. All [code]. None gives minutes played.
| Game (repo @ commit) | Datum | File:line | What it implies for your game |
|---|---|---|---|
| Antimatter Dimensions (IvarK/AntimatterDimensionsSourceCode @ 5409e32) | Base cost of dims 10, 100, 1e4, 1e6, 1e9, 1e13, 1e18, 1e24; the cost of the block of 10 rises ×1e3, 1e4, 1e5, 1e6, 1e8, 1e10, 1e12, 1e15; every 10 bought gives ×2 | `core/dimensions/antimatter-dimension.js:337-339`, `:632-634` | Every new layer (tier) starts more expensive but its step is steeper and is offset by the ×2 milestone: new tiers = a new income layer, not the same node costing more |
| AD, tickspeed | +12.45 % per purchase (1/1.1245), base cost 1000, step ×10 | `core/tickspeed.js:41`, `:155-157` | [derived] An expensive global upgrade per purchase with a small effect: it works as a sink, not as a pillar of the pace |
| AD, internal resets | Dimension Boost: 20 units of tier (n+3), then +15 per boost, power ×2; Galaxy: 80 + 60 per galaxy (from dim. 8). LINEAR requirements | `core/dimboost.js:99-110`, `:22`; `core/galaxy.js:42-74` | Cheap mini-resets with a linear requirement and a fixed effect (×2) inside the run: the player grows stronger between prestiges without a wall. An idea to study for gaps in the run (a product decision for the project owner: it may clash with a pillar such as "nothing punishes what was earned") |
| AD, first reset | Infinity goal = 1.7976e308 (`Decimal.NUMBER_MAX_VALUE`); IP = 10^(log10(AM)/308 − 0.75) after Break Infinity (before, a fixed 1 IP); Break Infinity costs 1e4 to 1e15 IP; rebuyables 1e6 ×5 | `core/player.js:969-972`; `game.js:89-103`; `core/secret-formula/infinity/break-infinity-upgrades.js:31-100` | Prestige with root 308 (much flatter than AdCap's square root); [derived] it holds because production grows exponentially. No minutes in the code |
| AD, automation | Challenge 1 (complete at the first Infinity) gives the upgradable autobuyer of dim. 1; every upgrade costs IP ×2 and cuts the interval ×0.6, minimum 100 ms; challenges 2-8 and tickspeed follow | `core/secret-formula/challenges/normal-challenges.js:8-20`; `core/autobuyers/autobuyer.js:145-148` | Staged automation (Signal 4): one autobuyer per tier, each with its own ladder of upgrades, not a switch |
| Kittens Game (bloodrizer/kittensgame @ 4dc4a21) | priceRatio: 29 of 44 buildings at 1.15; field 1.12; hut 2.5; barn 1.75; the rest 1.10-1.25 | `js/buildings.js:358`, `:491`, `:799` and grep `priceRatio` | 1.07-1.15 band confirmed; high ratios only on objects with few units |
| Kittens, reset | Karma: 1 per kitten above 35, and ×3, ×4, ×5, ×10, ×15 per kitten above 60, 100, 150, 300, 750; paragon = kittens − 70; every paragon +1 % production, the first 75 % of the cap with no diminishing returns and a cap at 2× | `game.js:5470-5502`, `:5549`; `js/prestige.js:557-567`; `game.js:2726-2734` | Reset gain in increasing steps per unit over a counter, with a cap: neither linear in gold nor without a ceiling |
| Trimps (Trimps/Trimps.github.io @ b9edb1d) | Cost ratio per housing tier: Hut 1.24; House 1.22; Mansion 1.20; Hotel 1.18; Resort 1.16; Gateway 1.14; Wormhole 1.10; Gym 1.185; Warpstation 1.4 | `config.js:11509-11690` | The ratio DROPS as the tier rises: new stuff is scaled cheaper |
| Trimps, portal | A talent allows the Portal "immediately after clearing Z20" (without the talent, the zone of the first Portal was not verified) | `config.js:1889`; `main.js:13279` | Reset available very early in the progression (zone 20 with the talent); the rest of the game repeats with a bonus |
| Universal Paperclips (jgmize/paperclips @ d1e9177, mirror of the original) | AutoClipper 1.1^n + 5; MegaClipper 1000 × 1.07^n; advertising ×2 per level; marketing effect 1.1^(n−1); Space Exploration asks for 120,000 ops + 10M MW-s + 5 oct clips | `docs/main.js:1673`, `:1686`, `:2364`, `:3355`; `docs/projects.js:1116` | Long phases with a change of currency scale (clips to ops to yomi to MW-s): each phase opens a new currency |

## Research gaps (not invented)
- No source: NGU Idle (Fandom wiki, blocked; Steam forums advise ~30 min rebirths at the start, not read in depth), Melvor (official wiki 403; the XP table looks like RuneScape but was not verified), Realm Grinder, Idle Slayer.
- Short Steam incrementals (1-5 h): no pace data. Only search headlines: Digseum "about 2.5 h" and 98 % of 1,639 reviews (GamesRadar, genre not confirmed); IncreKnight criticized as short (≈ 2 h at 100 %). Steam allows a refund up to 2 h of play.
- Times to the first Infinity (AD), the first Kittens reset (≈ 71 kittens) and Trimps (zone 20) in MINUTES: the code only fixes the threshold; the minutes come from forums.
