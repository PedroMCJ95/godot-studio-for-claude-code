# Method sources, second pass

Marks: [READ in full] = opened and read completely; [READ in part] = opened, only a part or only bullets; [SUMMARY ONLY] = only a third-party summary or listing, without the primary content; [NOT OPENED] = could not open; no rule is drawn.
Method warning: the web pages went through an automatic extractor (WebFetch), I did not read them raw. Exceptions read raw: Derek Yu (copy from web.archive.org via curl) and the Schell slides (PDF with pdftotext). Figures are literal from the sources; what is my adaptation I mark "(adaptation)".
Already read earlier by the project owner and NOT repeated: Level Design Book, Valve GDC 2009, Math of Idle Games I and III, KILL KNIGHT (Unity), Hades (Game Developer), Steam review and Deck pages.

---------------------------------------------------------------
## 1. Mark Cerny, "Method"
- Opened: https://www.slideshare.net/slideshow/the-cerny-method/71184108  [READ in part] (slides, no audio or transcript)
- Note: I could not confirm that the talk was at D.I.C.E. 2002; other results place it at GDC Europe 2002 (unverified). The slides are indeed "The Cerny Method".
- Video/audio of the talk: [NOT OPENED]
Rules:
1. Preproduction ends with two mandatory deliverables: a "publishable" First Playable and a 5-page macro design (slides 14 and 24).
2. Publishable First Playable = 2 levels at publication quality, with player and enemy/obstacle behavior fully defined, all local features, some variety, game scope defined, basic technology done and art direction fixed (slides 16-17). (adaptation: 2 complete zones with final art, light and feel before producing the rest).
3. In preproduction the design is worked, not "the game": focus on the 3 Cs (character, camera, control), the look and the key technology; each prototype is treated as a level (slides 5 and 7).
4. The macro design contains: character and moveset, exotic mechanics, structure/size/number of levels, content of each level, overall structure and a macro chart. It serves to plan precisely, measure progress and stop feature creep (slides 24-26).
5. The micro design (level-by-level detail) is written during production, not before (slide 28).
6. Cancellation criteria: no publishable First Playable is achieved; the First Playable shows it is not worth publishing; or the project will not improve in production (slides 18-19 and 33). Cancelling is not a sign of bad management (myth 6). "Alpha = First Playable" is a myth (myth 5).

---------------------------------------------------------------
## 2. Derek Yu, "Finishing a Game" (15 tips)
- Opened: https://web.archive.org/web/2023id_/https://makegames.tumblr.com/post/1136623767/finishing-a-game  [READ in full] (the original https://makegames.tumblr.com/post/1136623767/finishing-a-game gives 403; text read raw from the archive.org copy, published "Sep 17")
- Spelunky book (Boss Fight Books): [NOT OPENED]; I only saw publisher pages, with no text about scope. No rule is drawn from the book.
Rules:
1. "Starting" is having something playable; writing the idea, the design document, putting a team together or doing art/music does not count (tip 2).
2. Do not make your own engine if you do not need to; Spelunky was finished in Game Maker (tip 3). (adaptation: Godot already covers the engine).
3. Prototype first with whatever there is; the core must be fun to execute in its most basic interactions, and that core is what is left when things have to be cut (tips 4, 5, 13).
4. Count on the "grind": menus, screen transitions, save and load are always underestimated; scale the project so as not to drown (e.g. animating 100 characters) and remember that those boring parts are what make the game look complete (tip 7).
5. Use real external dates (festivals, contests) as deadlines; they forced decisions and a realistic view of the calendar (tip 8). (adaptation: Next Fest as a hard date).
6. If you get stuck, move on: make the next level or enemy to see how the whole plays, like an outline before polishing sentence by sentence (tip 9).
7. Do not restart over "ugly code": it always is; if it gets in the way, point surgery, and if it works even if sloppy, carry on (tip 11). New ideas midway: "save it for the next game" (tip 12).
8. Cut down to the edge of the demonstrably fun core; the rest is filler that covers the best part (tip 13).
9. If you have to abandon, the next project is reduced, not enlarged; finishing is a skill (tip 14).
10. The last 10 % takes much longer (details, making it big and bug-free); there will be several "final lap sprints" before the real one (tip 15).

---------------------------------------------------------------
## 3. Steve Swink, Game Feel
- Opened: https://www.gamedeveloper.com/design/game-feel-the-secret-ingredient  [READ in full] (2007 Gamasutra article, now on Game Developer)
- Opened: https://www.gamedeveloper.com/design/principles-of-virtual-sensation  [READ in part] (excerpt, qualitative)
- Excerpt: https://www.gamedeveloper.com/game-platforms/feature-game-feel---the-secret-ingredient-  [READ in part]
- Book and chapters: [NOT OPENED]
- IMPORTANT NEGATIVE FINDING: neither the article nor the excerpts give response milliseconds or ADSR/envelope values. Any figure of that kind does not come from Swink; if the studio sets thresholds, they must be presented as its own hypotheses and measured.
Rules:
1. Review feel with 6 components: Input (feel of the controller, natural mapping, sensitivity), Response (how the system modifies the input; it can be very sensitive even if the input is simple), Context (the environment gives meaning to movement), Polish (effects that convey physics), Metaphor (it must read as what it represents), Rules (long-term goals; sustainability test).
2. Include feel from preproduction and prototype with the real input device, because it changes the perceived quality.
3. Build a test bench ("Magic Garden") with primitives of varied sizes and shapes and a standard unit (e.g. jump height in tiles); level constraints define the feel and object placement is a variable tuned against speed and jump. (adaptation: meters/blockout boxes in 3D).
4. Immediate response and no binary movement: gradual acceleration and deceleration, outgoing movement overlapped with incoming, weaker control in the air (feel by state).
5. Polish: in the prototype, only what is essential; particles at the instant of contact with intensity proportional to speed and mass (neither "small pop" nor "big pop" out of proportion); exaggerate bounces and pushes; camera shaking only on big impacts; massive objects slow and heavy, small ones fast; visual speed reference (patterned floor).
6. How to measure it (only qualitative in the source): watch others play, look for "happy accidents" and "crescendos of enjoyment", check whether you are tuning or just "fiddling", and if challenging and fun goals are not achieved, change or abandon the mechanic. The player's first success must come in "two minutes or less".

---------------------------------------------------------------
## 4. "Juice it or lose it" and "The Art of Screenshake"
Screenshake (Nijman, INDIGO Classes 2013):
- Opened: https://theengineeringofconsciousexperience.com/jan-willem-nijman-vlambeer-the-art-of-screenshake/  [SUMMARY ONLY]: there is no transcript; a list of timestamps written by a commenter, not by the speaker.
- Opened: https://gamedeveloper.com/design/vlambeer-co-founder-shares-advice-on-building-better-action-games  [READ in part]: gives only 2 of the 30 improvements (shake against the shooting direction; 1 in 3 enemies dies without a damaging explosion) and says the talk lasts almost 45 min.
- Video https://www.youtube.com/watch?v=AJdEqssNZ-U : [NOT OPENED] (YouTube subtitles not accessible without tools; nothing was installed).
Rules (order of the commenter's list, not verified against the video):
1. Start from an ugly prototype and add one improvement at a time: basic animation and sound, less enemy health, more fire rate, more enemies, bigger and faster bullets, muzzle flash, less accuracy.
2. Then impact: effects where bullets hit, hit animation, enemy recoil, and "permanence" (corpses, marks, smoke that stay).
3. Then camera and body: camera lerp, camera position, screen shake, player recoil, hit-stop (brief pause on hit), weapon delay and recoil, shell casings.
4. Then audio and scale: more bass in the sound, explosions and more permanence; "meaning" (being able to die, death animation) and balancing at the end (the list places balancing as the last step).
5. Warning about excess in the source: only readers' comments (shake should be adjustable or disable-able unless it is part of the intended feel). Nothing from the speaker. (adaptation: "shake intensity" option in settings and a per-frame cap.)
Juice it or lose it (Jonasson and Purho, GDC Europe 2012):
- Opened: https://gdcvault.com/play/1016487/Juice-It-or-Lose  [SUMMARY ONLY]: only the abstract (paywalled); there is no technique list.
- Video (https://www.youtube.com/watch?v=Fy0aCDmgnxg): [NOT OPENED]
- Counterpoint: https://gamedeveloper.com/design/video-indies-resist-the-urge-to-juice-it-or-lose-it-  [READ in full] (coverage of Folmer Kelly's talk "Don't Juice It or Lose It", GDC Europe 2014)
Rules:
6. Kelly holds that heavy juice costs immersion and that the polish decision must come from the design and the game's context, not be added by default. (adaptation: each juice effect carries a design reason; after adding them, check whether they bother in 2 h sessions.)
- Gap: there is no open source with Juice it's ordered list or its warnings about excess.

---------------------------------------------------------------
## 5. Incrementals
### 5a. Pecorella
- Opened: https://www.slideshare.net/slideshow/idle-chatter-gdc-2016-59734260/59734260  [READ in part] (GDC Europe 2016, only titles and bullets, truncated after slide 100)
- Opened: https://www.kongregate.com/pages/quest-for-progress-the-math-of-idle-games  [READ in full] (summary entry; no pacing guide or figures)
- 2015 talk on GDC Vault (https://gdcvault.com/play/1022066/Idle-Games-The-Mechanics-and): [NOT OPENED] (paywalled). 2015 Kongregate blog: gives 404.
- GAP: I did not find an open source with "pacing of the first 10 minutes" or concrete "unlock cadence".
Rules:
1. No lose conditions; rising costs act as a natural timer, without an energy currency or forced appointments.
2. Each return of the player must be rewarding, and a longer absence must give more reason to come back.
3. Smooth curves bore: put in irregular milestones and surprises.
4. Prestige: reset in exchange for stronger runs; prestige currency that acts as a logarithm of the main one to brake it; change the rules at each prestige ("not the same, but faster"); a meta-prestige gives cut-off points to introduce new features.
5. Give build goals beyond "bigger numbers" (builds, subsets of heroes or properties).
6. Auto-clickers are a design problem: replace repetitive clicks with holding and allow saving builds.
7. Offline progress: compute it the same as online or let the player choose, using exponential growth as a soft cap.
8. Kongregate/Sheet 1e: multipliers that activate on reaching ownership thresholds change which generator is best over time and give variety.
### 5b. Short incrementals with good Steam reviews
Data from the Steam pages (WebFetch of store.steampowered.com and the public search API; prices in EUR from the page and in USD from the API, may be discounted on the day of the query; reviews in English only):
- (the) Gnorp Apologue  https://store.steampowered.com/app/1473350/the_Gnorp_Apologue/  [READ in part]: released 14-Dec-2023, 95 % of 7,439 reviews (Overwhelmingly Positive), €5.69 / 6.99 USD, no demo on the page.
- Nodebuster  https://store.steampowered.com/app/3107330/Nodebuster/  [READ in part]: 13-Aug-2024, 97 % of 10,733, €2.99 / 2.99 USD, "short, experimental incremental game", no demo on the page.
- Digseum  https://store.steampowered.com/app/3361470/Digseum/  [READ in part]: 9-Dec-2024, 97 % of 6,512, €2.99, "Short and sweet" with about 2.5 h, no demo; "Short and Sweet Incrementals" bundle with Nodebuster at €5.38.
- Tower Wizard  https://store.steampowered.com/app/3372980/Tower_Wizard/  [READ in part]: 19-Jun-2025, 96 % of 7,328, €2.99, "Definite ending", no demo; bundles with other incrementals (incl. Gnorp).
- To The Core  https://store.steampowered.com/app/1988550/To_The_Core/  [READ in part]: 10-Aug-2023, 92 % of 3,647 (Very Positive), €7.79, no demo on the page.
What they praise and criticize (text):
- Most useful reviews of Digseum  https://steamcommunity.com/app/3361470/reviews/?browsefilter=toprated&filterLanguage=english  [READ in part] (10 reviews, all positive, from 1.8 to 5.9 h): they praise the scaling ("not every incremental has to be a slow months-long one") and the charm; they criticize little content, little depth, lack of quality of life and results screens that cannot be skipped after each dig.
- Laura Michet on Nodebuster  https://blog.lauramichet.com/played-nodebuster/  [READ in part]: praises ~3 h "short enough to be harmless" and small, clear mechanics; criticizes few skills, a slow start (damage arrives mid-game), upgrades without visual feedback, an ending without risk and flat, and that what hooks is the numbers.
- Interview with Myco (Gnorp)  https://gamedeveloper.com/design/interview-the-gnorp-apologue  [READ in full]: no controllable character so as not to get in the way of watching the numbers grow; each upgrade changes the behavior of a gnorp; visible individual simulation (2,000 gnorps, 20,000 shards); monochrome art where color enters with progress; legs not animated because they looked bad; buildings cut because the interface got saturated. The interview gives no development time or price.
- MMO98 (secondary: gamedevreport newsletter)  https://gamedevreport.beehiiv.com/p/lessons-from-a-hit-incremental-game-and-john-carmack-s-advice  [READ in full] (not the original postmortem, which I did not find): 2 people, about 100 days, 27,000 wishlists at launch, 73,886 USD gross in ~3 weeks, ended Mixed (59 %) because of mismatched expectations.
- Postmortems of Nodebuster, Digseum, Tower Wizard, To The Core: [NOT OPENED] (I found none; no interviews or development figures).
Rules:
1. Short and declared duration: Digseum announces ~2.5 h, Nodebuster is around 3 h and Tower Wizard has a "definite ending"; the 5 titles reviewed are between 92 % and 97 % (correlation, not cause). (adaptation: aim for 2-3 h with a clear ending and say so.)
2. Low price for 2-3 h games: 2.99 on three of the five; Gnorp and To The Core cost 6.99-7.99 USD (I have no data on their duration or why they cost more). (adaptation: do not charge more than it lasts.)
3. Put "short" in the capsule, the title or the trailer and not only in the description; MMO98 put it at the top of the description and still ended Mixed because buyers decide by trailer and capsule.
4. Scaling must be fast and visible; the first half cannot be passive (Nodebuster takes half a game to give offensive power).
5. Every upgrade must have visible feedback (criticism of Nodebuster about armor and damage to the enemy).
6. Skippable results and animations and quality of life from day 1 (criticism of Digseum).
7. If the ending has no risk or novelty, the close becomes a chore: balance the last part and do not leave levels without risk.
8. Each upgrade changes behavior, not just a number, and the simulation is seen (Gnorp).
9. Observation: none of the five pages lists a demo. This does not prove the demo is unnecessary (see Zukowski in point 8), only that it is not a condition of good reviews.

---------------------------------------------------------------
## 6. First minutes and teaching without a tutorial
- George Fan (PvZ, GDC 2012): https://www.gamedeveloper.com/design/gdc-2012-10-tutorial-tips-from-i-plants-vs-zombies-i-creator-george-fan  [READ in full] (coverage of the talk with the 10 tips; it is not the transcript; video/GDC Vault [NOT OPENED])
- Asher Vollmer (GDC 2014): https://gamedeveloper.com/design/video-i-threes-i-creator-shares-tips-on-making-great-game-tutorials  [SUMMARY ONLY]: it only says it covers "priming", internalization of mechanics and iteration, without rules. Video [NOT OPENED]. No rule is drawn from Vollmer.
Rules (Fan):
1. Blend the tutorial into the game: nothing is called "tutorial".
2. Let the player do, not read: the first level teaches the direction of plants and zombies without explaining it.
3. Spread out secondary mechanics: money does not appear until after 10 levels and the Zen Garden arrives almost at the end.
4. One action once is enough to teach (coin with a big arrow; blinking icons).
5. Few words: no more than about eight on screen at once; short sentences.
6. Messages that neither interrupt nor pause.
7. Adaptive messages: tips only for whoever gets it wrong (plants on the wrong side).
8. No noise: every text informs or entertains.
9. The object's look communicates its function (the peashooter and its big mouth).
10. Lean on genre conventions and prior knowledge (coins instead of brains as currency).
Complements: Swink, the player's first success in 2 minutes or less (point 3). Schell (point 10): write what the player needs to know to start.

---------------------------------------------------------------
## 7. Art direction in small teams
- Lonely Mountains: Downhill (80.lv): https://80.lv/articles/level-game-production-lonely-mountains-downhill  [READ in full]
- Firewatch, Jane Ng (PCGamesN): https://www.pcgamesn.com/firewatch/there-was-a-lot-of-copy-pasting-jane-ng-talks-creating-firewatchs-wyoming-wilderness  [READ in part] (interview; does not include palette, light or concept paintings)
- GDC 2015 talk "The Art of Firewatch": https://www.gamedeveloper.com/art/video-inside-the-art-design-of-i-firewatch-i-  [SUMMARY ONLY] (2 lines, no rules); video [NOT OPENED]
- Deep Rock Galactic (Unreal interview): https://www.unrealengine.com/en-US/developer-interviews/guns-gold-and-glory-in-the-caverns-of-deep-rock-galactic  [NOT OPENED] (403; I only saw a search-engine snippet saying light cannot be baked for procedural levels). No rule is drawn.
- Game Developer "Who needs an art bible": https://www.gamedeveloper.com/design/who-needs-an-art-bible-game-art-direction-from-indie-to-aaa  [READ in full] (short 2019 interview)
- Godot Fest 2025, Simone Mandl "Art Direction Crash Course (for non-artists)": https://media.ccc.de/v/godotfest2025-art-direction-crash-course-for-non-artists  [SUMMARY ONLY] (only the page: light, color, shape, moodboard versus reference board; no transcript). No rule is drawn.
- GAP: I did not find an open source with "visual target / beauty corner / target render" nor a talk on light as a guide (the KILL KNIGHT one was already read by the owner).
Rules:
1. Legibility ahead of detail: Lonely Mountains chose a simple look to read the route at a glance and remember landmarks (a realistic look would be noisy).
2. A single palette in a lookup texture: the base color of the whole environment is changed in one place; add small color variation per object, fine noise, fast ambient occlusion painted on vertices and a blend of smooth and flat normals to give shape. (adaptation: a shared palette resource in Godot.)
3. Basic light already in the blockout; the final polish changes light and color grading and adds fog and particles; the game's postprocessing uses depth of field, SSAO, TAA, color correction and fog.
4. Blockout order: route, terrain around it, basic texture pass (path versus outside), cubes and capsules as rocks and trees, start/finish/checkpoints, playtest and tuning; decorate only a few sections first to fix vegetation zones; review legibility after decorating; sound at the end.
5. Modularity: "better ten very well made models that you duplicate 20 times" and "think modular: it is not just for dungeons" (Ng); Firewatch made 23 trees by hand and repeated about 4,600.
6. Greybox does not always work: in Firewatch a gray walkthrough would be "the two most boring minutes"; they made a vertical slice of the first day (15 months, note: cost of that approach). (adaptation: validate the look early with a zone with real light and art.)
7. An art bible is needed above all when scaling or outsourcing, to keep the style coherent (Game Developer, 2019). (adaptation: with agents producing in parallel it is the equivalent.)
8. Increasing stylization with distance (Moss's request in Firewatch, via PCGamesN).
9. Reference cost: Lonely Mountains takes 3-4 months or more per mountain, with a few hundred thousand hand-placed assets; it is not the scale of a 2-6 h incremental. (adaptation: scale down.)

---------------------------------------------------------------
## 8. Release quality, demo, wishlists and Next Fest
Quality:
- Zero Bug Bounce (Microsoft, 2005): https://learn.microsoft.com/en-us/archive/blogs/victor.pearson/zbb-zero-bug-bounce  [READ in full] (210 words; it does not define the "bounce" or the count, only the milestone-close process)
- Severity versus priority (secondary, a vendor's blog): https://saucelabs.com/resources/blog/bug-severity-vs-priority  [READ in full]
- Release candidate criteria in games (bugnet.io) and Vice glossary "zero bug release": [NOT OPENED] (only search-engine snippets). No rule is drawn. There is no primary game source for RC.
Rules:
1. Before the milestone, define the exit criteria; without them it is impossible to reach the close because bugs keep coming in (ZBB).
2. Near the close raise the bug bar: only those that affect the milestone's critical criteria are fixed, and new ones are questioned against those criteria; those that do not meet them move to the next milestone.
3. Lockdown period before ZBB: each fix needs permission to get in (adaptation: only blocking bug fixes on the release branch).
4. Severity measures the impact on the product; priority is the order in which it is fixed (Sauce Labs). Four combinations with examples: severe and urgent is fixed now; severe and not very urgent is logged; minor and urgent is fixed quickly; minor and not very urgent at the end. (adaptation: a typo in the game's name on the Steam page is minor but urgent.)
Steamworks and demo:
- Release: https://partner.steamgames.com/doc/store/releasing  [READ in full]
- Next Fest: https://partner.steamgames.com/doc/marketing/upcoming_events/nextfest  [READ in full]
- Demos: https://partner.steamgames.com/doc/store/application/demos  [READ in full]
- Zukowski, benchmarks (archived, the author himself warns it is outdated): https://howtomarketagame.com/2025/03/26/archive-january-2026-benchmarks-how-many-wishlists-can-i-get-from-steam-next-fest/  [READ in full]
- Zukowski, Oct. 2025: https://howtomarketagame.com/2025/10/20/steam-next-fest-october-2025-checking-in-on-the-games-that-broke-through/  [READ in full]
- Zukowski, 2022: https://howtomarketagame.com/?p=2241  [READ in part] ("Inspiration Thursday" entry; the "how to make a good demo" clip is not on the page)
- Secondary guide: https://presskit.gg/field-guides/how-to-build-game-demo  [READ in part] (the text itself separates what is Zukowski's from what is "developer consensus")
Rules:
5. The "Coming soon" page must be up >= 2 weeks before launch; the store page review normally takes 3-5 business days; submit it >= 7 days before wanting to publish; the build must be nearly final and include everything the page says; the launch is not automatic (manual button).
6. Next Fest: the demo must be playable by the public at the start; the base page public with a trailer; you can only take part in one edition; the demo is sent to review >= 5 weeks before (if it goes out before the press preview) or >= 3 weeks before (if it goes out at the start); the press preview starts 11 days before; the festival lasts 7 days; publish the demo >= 30 min before; demo updates after approval are not reviewed.
7. Demo on Steam: its own App ID linked to the game; achievements disabled in the demo; shared cloud saves; wishlist notice only once in the 2 weeks after the demo's release; the demo's own page requires a trailer and >= 5 screenshots; the base page has to be republished.
8. Zukowski: launch the demo months before Next Fest, not during it (to detect problems and gain visibility); use small festivals to polish it; make Next Fest the last one before launching.
9. Zukowski (2025 data): 68-88 % of Next Fest wishlists come from people who did not play the demo, so capsule, screenshots and description matter as much as the demo; with fewer than 1,000 prior wishlists the median gained was 462 and there was no Diamond tier; aim for >= 2,000 before entering; the separate demo page does not change the median performance but lets you collect reviews.
10. Zukowski 2022 and the secondary guide: the demo needs a hook at the start and at the end, and a final screen with a call to action (in one of his examples almost 1,000 wishlists in a day from a CTA inside the demo); the secondary guide suggests 15-30 minutes and tutorials < 3 min, but that range is developer consensus, not his data.

---------------------------------------------------------------
## 9. "Now / Next / Later" roadmap
- Opened: https://www.prodpad.com/blog/invented-now-next-later/  [READ in full] (ProdPad, Janna Bastow's blog)
- Well-made public indie game roadmaps: [NOT OPENED] (only vendor guides and a couple of examples in search-engine snippets, not opened). Gap.
Rules:
1. No delivery dates: three horizons instead of deadlines; one possible exception is the item with a real date (e.g. Next Fest).
2. Now = in progress and concrete, split into work; Next = after Now, less detailed and dependent on its results; Later = broad problems without a chosen solution.
3. Items move closer to Now as they get clarified and are specified then, not before; do not commit Next or Later.
4. Prioritize problems first and hang ideas and experiments from each problem; order by urgency and certainty.
5. Define in writing what must be met to be in Now, what deserves Next and what keeps something in Later.
6. Link each item to a visible goal (color label); commitments go in OKRs, not in the roadmap.
7. (adaptation) Two studio roadmaps (features and visual improvements) can be two lanes of the same board with the same promotion rule.

---------------------------------------------------------------
## 10. Playtest with very few players
- Nielsen (NN/g, 2000): https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/  [READ in full]
- Schell, "Playtesting Games 101": https://stewart.sdsu.edu/cs583_spr2013/LearningXNA4_lects/JesseSchell_playtesting101.pdf  [READ in full] (PDF from an SDSU course that cites The Art of Game Design; it is not the book)
- Schell Games: https://schellgames.com/blog/the-definitive-guide-to-playtest-questions-for-video-game-playtesters  [READ in full]
- Lens of Playtesting (gitbook): [NOT OPENED] (401). Fullerton, Game Design Workshop: [NOT OPENED].
Rules:
1. With 5 users ~85 % of the usability problems are found (L = 31 % per user); finding almost all would take >= 15; better 3 rounds of 5 with redesign in between than one of 15 (in the 3rd ~2 % would remain).
2. If there are two distinct groups of players, 3-4 per group; with three or more groups, 3 per group.
3. Each session starts with the concrete questions it must answer (do they understand how to play?, are they bored?, are they confused?, is level 3 long?).
4. Who tests: developers and friends bias (friends try to like it); experts do not represent the public; one-time testers give fresh eyes but may hide games with a good start that get boring soon.
5. At the start: "I'm testing the game, not you", you can stop whenever you want, think aloud, and I will not give help; read everyone the same introduction and keep it (it is the seed of the tutorial).
6. Observe: take copious notes (in Half-Life, 2 h with 1 user gave about 100 problems, that is, ~1 per minute), watch the player's face and the screen only at times; interrupt only if the player will not remember afterwards why they did something.
7. Afterwards: short survey with a labeled 1-5 scale, keeping the questions few and taking it with caution; interview alone, scripted but flexible, about their experience (do not ask them to design) and without defending the game.
8. Open questions without an implicit "right" answer (Schell Games): most frustrating, favorite, what they wanted to do and could not, "if you had a magic wand", how they would describe it to a friend; do not confuse bug reports with design feedback. Schell Games says 5-10 testers detect most major problems; for balancing more are needed.
9. (own inference) An AI agent that "plays" does not replace an observed person; use bots for regression, not for feel or comprehension.

---------------------------------------------------------------
## The 10 rules with the most expected effect on quality and rework
1. Cerny: do not move to production without a publishable First Playable of 2 zones with final art, light and feel and 5 pages of macro design; if it is not achieved or will not improve, cancel.
2. Yu: cut down to the edge of the fun core, move on without polishing every sentence and reserve time for menus, save and the last 10 %.
3. Swink: prototype feel from preproduction on a test bench with the real device, and measure it by watching someone play, not with invented figures.
4. Zukowski and Steamworks: backward calendar from Next Fest (demo months before; demo review 3-5 weeks before; "Coming soon" >= 2 weeks), with capsule and screenshots treated as the main product.
5. ZBB: set the milestone's exit criteria before starting; near the close only fixes that meet those criteria get in; the rest, to the next milestone.
6. Nielsen and Schell: 3 rounds of 5 players with questions set in advance, without helping, noting ~1 problem per minute, and fixing between rounds.
7. Fan: teach with action and in the first minute, short and adaptive messages, secondary mechanics spread out.
8. Short incrementals: 2-3 h, clear ending, matching price, "short" visible in the capsule, visible feedback on every upgrade, QoL (skipping results) from day 1.
9. Lonely Mountains: palette in a single resource, light from the blockout and a legibility review after decorating; better a few good modules duplicated (Firewatch).
10. Now/Next/Later: no dates, items as problems, define in writing what it takes to move up a horizon; commitments outside the roadmap.
