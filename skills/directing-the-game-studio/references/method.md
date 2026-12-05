# Studio method: rules drawn from published processes

Method distilled from the best published processes of level design and game development. Here are the rules the studio applies, each with its source in square brackets. The detail, the URLs and the reading mark of each source are in `method-sources.md` (same folder) and in the table at the end. What is marked *(own)* is the studio's adaptation, not a citation. It is reviewed in the retro of each milestone.

## Production and milestones
1. Preproduction ends with a **first publishable playable** (a zone with final behavior, art, light and feel, defined scope) and a macro design of ~5 pages; the zone-by-zone detail is written during production [Cerny].
2. If no first publishable playable comes out, or it shows it does not deserve to be published, **it is cancelled or pivoted**; cancelling is not bad management [Cerny]. The owner decides.
3. "Starting" is having something playable; the core has to be fun in its most basic interactions and is what is left when things are cut [Yu].
4. Menus, transitions, save and load are always underestimated and are what make the game look complete; the last 10 % takes far more than planned [Yu]. They are budgeted from the first playable *(own)*.
5. New ideas midway: "for the next game" or to "Later" in the roadmap [Yu].
6. Features first; after that the feature code is closed and only data, fixes and polish get in [Supergiant].
7. **Milestone exit criteria written before starting it**; near the close only fixes that affect those criteria get in, the rest moves to the next milestone [ZBB]. Severity (impact) and priority (order) are noted separately [Sauce Labs].

## Roadmap
8. Three horizons without dates —Now, Next, Later—; the only date is the one that comes from outside (Next Fest, launch) [Bastow].
9. Now = concrete and split up; Next = less detail, depends on what comes out of Now; Later = problems without a chosen solution. An item is specified when it moves up to Now, not before [Bastow].
10. In writing, what it takes to be in each horizon; items are player problems with their ideas hanging from them [Bastow]. Two lanes: features, and visuals and feel *(own)*.

## Levels and spaces
11. Before opening the editor: experience goal of the zone ("the player should…"), critical path, pacing by stretches and named reference points [LDB].
12. **Blockout with the player's measurements and a test BEFORE the art**: walls of 1.5-2 player heights, steps of >= 2 widths, ramps rather than stairs [LDB]. No art goes on geometry nobody has walked *(own; in a real project, the tunnels, walkways and stairs were redone late for not testing them before the art)*.
13. Feel test bench with primitives and a fixed unit (meters, jump heights): object placement is tuned against speed and jump [Swink].
14. Coherent affordances, big landmarks visible from afar, openings and lines that guide [Shaver]. Legibility before detail; review legibility after decorating [LMD].
15. Basic light already in the blockout; the final polish touches light, color, fog and particles [LMD]. Sound at the end [LMD].

## Feel
16. It is reviewed by six components: input, response, context, polish, metaphor and rules [Swink]. Immediate response and no binary movement: gradual acceleration and braking [Swink].
17. Particles at the instant of contact and proportional to speed and mass; camera that shakes only on big impacts [Swink]. One improvement at a time on an ugly prototype [Nijman, summary only].
18. **Swink gives no milliseconds or curves**: the studio's thresholds are its own hypotheses and are validated by watching someone play, not with invented figures. Each effect carries its design reason; excess costs immersion [Kelly]. Shake intensity option in settings *(own)*.

## Short incrementals
19. Exponential cost and linear or polynomial production; multipliers by quantity milestones; spreadsheets only as an approximation, validated with players [Pecorella-Math].
20. Smooth curves bore: irregular milestones and surprises; each upgrade changes behavior and **is seen** [Pecorella, Gnorp]. The first half cannot be passive [Nodebuster review].
21. Prestige that changes the rules, "not the same but faster" [Pecorella]; reference ratio of 3-4× to double [Pecorella-Math].
22. Short and declared duration (2-3 h), clear ending and matching price: the five short ones reviewed are between 92 % and 97 % positive reviews (correlation, not cause); "short" visible in capsule and trailer [Steam pages, MMO98].
23. Skippable results and animations and quality of life from day 1; the ending needs risk or novelty [Digseum and Nodebuster reviews].

## First minutes
24. Nothing is called "tutorial": the player does, not reads; doing an action once is enough; <= 8 words on screen; messages that do not pause and only for whoever gets it wrong; secondary mechanics spread out; an object's look says what it is for [Fan].
25. The player's first success in <= 2 minutes [Swink].

## Art
26. A visual-only slice before producing: one biome, character, key effects and a sketched interface, to fix the identity [KILL KNIGHT]. Art bible: essential when several people produce in parallel [Game Developer 2019]; with agents, always *(own)*.
27. Palette in a single shared resource; a few very good modules repeated beat many mediocre ones [LMD, Ng].
28. Gray does not always sell the experience: if the game lives on atmosphere, validate a zone with real light and art early [Ng].

## Playtest
29. Designs are hypotheses and playtest is the experiment; what they do is watched, not what they say [Valve].
30. 5 players find ~85 % of the problems; better 3 rounds of 5 fixing in between than one of 15 [Nielsen].
31. Each session starts with the questions it must answer; "I'm testing the game, not you", without helping, thinking aloud; ~1 problem per minute of notes; afterwards, open questions and do not ask them to design [Schell].
32. Friends and developers bias [Schell]. **An agent that plays does not replace an observed person**: bots are good for regression, not for feel or comprehension *(own)*. That is why the owner's test is a gate of each milestone, and before the candidate new players are needed.

## Steam launch
33. "Coming soon" page >= 2 weeks before; store page and build review 3-5 business days each; submit >= 7 business days before; the launch is a manual button [Steamworks].
34. Next Fest: a single edition per game; demo to review >= 5 weeks before if it goes out before the press preview (starts 11 days before) or >= 3 weeks if it goes out at the start; it lasts one week [Steamworks; re-verify in the official documentation before planning].
35. Demo months before Next Fest, and Next Fest the last festival before launching; 68-88 % of the festival's wishlists come from people who did not play the demo: capsule, screenshots and description are product; enter with >= 2,000 [Zukowski 2025].
36. Deck Verified: 30 fps at 800p, text >= 9 px at 1280×800, glyphs of the active gamepad, everything reachable with the default configuration [Steamworks].

## Sources and how much was read
| Key | Source | Reading |
|---|---|---|
| Cerny | "The Cerny Method", slides | in part (no audio) |
| Yu | Derek Yu, "Finishing a Game" | in full (archive.org copy) |
| Supergiant | Game Developer, Hades process | in part |
| ZBB | Microsoft, "Zero Bug Bounce" (2005) | in full |
| Sauce Labs | severity versus priority | in full (secondary) |
| Bastow | ProdPad, "Now / Next / Later" | in full |
| LDB | The Level Design Book (preproduction, layout, blockout, playtesting) | in part |
| Shaver | 80.lv, blockmesh tips | in part |
| Swink | "Game Feel: The Secret Ingredient" | in full |
| Nijman | "The Art of Screenshake" | **third-party summary only** |
| Kelly | "Don't Juice It or Lose It" (coverage) | in full |
| Pecorella-Math | "The Math of Idle Games" I and III | in part |
| Pecorella | "Idle Chatter" GDC 2016, slides | in part |
| Gnorp | interview with Myco, Game Developer | in full |
| Steam pages, Digseum and Nodebuster reviews, MMO98 | store, useful reviews, Laura Michet's blog, secondary newsletter | in part |
| Game Developer 2019 | "Who needs an art bible" | in full |
| Fan | 10 Plants vs. Zombies tutorial tips (coverage) | in full |
| KILL KNIGHT | Unity blog | in part |
| LMD | 80.lv, Lonely Mountains: Downhill | in full |
| Ng | interview with Jane Ng, Firewatch | in part |
| Valve | "Valve's Approach to Playtesting", GDC 2009 | 20 pages |
| Nielsen | NN/g, 5 users | in full |
| Schell | "Playtesting Games 101" and Schell Games guide | in full |
| Steamworks | review, launch, demos, Next Fest, Deck | in full |
| Zukowski | howtomarketagame.com, 2025 | in full |

They were read by an agent with an automatic extractor, except Next Fest, which the main thread checked. **No open source** (no rules drawn): "Juice it or lose it" (technique list), the Screenshake video, Vollmer, the Spelunky book, Deep Rock Galactic, the Firewatch talk, Fullerton, release candidate criteria in games, "beauty corner / target render", first 10 minutes of incrementals.
