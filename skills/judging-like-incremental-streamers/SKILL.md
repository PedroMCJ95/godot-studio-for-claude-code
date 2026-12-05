---
name: judging-like-incremental-streamers
description: >-
  Use when an incremental / idle / clicker game (Godot, PC/Steam; e.g. the example game) must be judged as two archetype streamers would judge it on stream (the analyst and the veteran): "would the streamers like it?", "get it recorded", "judge it like a streamer", "critique the game until they like it", "is it ready to send to them?", "would it make a good stream?", "can the build ship?", "re-judge judge N". Use it before sending keys, before a demo or Next Fest, after a merged batch (delta judgment), or when deciding which backlog rows matter for getting the game played on YouTube/Twitch.
---

# Judging an incremental like two archetype streamers

## Principle
The judge does not opine: it **predicts the stream**. Each verdict rests on a rule of a heuristic profile (in the references, cited by profile and criterion) and on a measurement or capture of the judged game. Without both legs it is "no evidence" and does not count. The two profiles, Streamer A "the analyst" and Streamer B "the veteran", are invented archetypes, not modelled on any real person or channel. Every rule in them is a plain statement with an illustrative threshold, not evidence from a specific video.

References (read the relevant one, in sections):
- `references/streamer-the-analyst.md`, `references/streamer-the-veteran.md`: criteria, stream format, how each one picks a game, gaps.
- Your game's card (create it with your project's measurements and paths): tool and command per judge, exit gate and project decisions that replace thresholds from here.

## What a stream of theirs looks like (the format rules)
| | A: the analyst | B: the veteran |
|---|---|---|
| Format | one live session per game, played blind | live session with an audience that comments |
| Arrives at the game through | store page, demo, own discovery | demos, chat suggestions |
| Finishes the game | yes, if the end state is reachable and legible | yes, if the session stays entertaining |
| Value they look for | length and polish that fit the price | a fresh hook that fits one sentence |
| Highest praise | a clear, satisfying, honest game | a spectacle worth reacting to |
| Their content | reading numbers, reacting to bad design and to the absurd | trying builds, breaking systems, debating choices with chat |

Consequence: the game has to fill **a whole session (illustratively 2 h or more) without plateaus** and offer a reachable ending in that session or the next. A game that ends very early gives no session; one that asks for far more time than a session does not either.

## The 14 judges (each: question · how it is measured · who punishes it)
Mark each one **PASSES / BORDERLINE / FAILS / NO-DATA** with a measurement of the game + a profile rule. 1 to 12 are the game;
13 and 14 are what must exist before sending it.

| # | Judge | Passes if | Which archetype punishes it |
|---|---|---|---|
| 1 | Minute 1 | without reading, a touch gesture and a first purchase that doubles something visible before minute 2; skippable, short tutorial | both; B skips tutorials quickly |
| 2 | Every upgrade is understood | honest name, unit, "before → after", where the resource comes from; 0 predictable "I do not understand"; a locked item says why | both (A especially punishes locked items that do not say why) |
| 3 | Every purchase is felt | visible or measurable effect within <= 10 s; no new tool is "useless" | both |
| 4 | Novelty without plateaus | something new (verb, infrastructure, helper, zone) every 5-8 min; largest gap <= 10 min in the WHOLE game; no single resource that blocks | A chats about something else during plateaus; B (dead air) |
| 5 | No dead travel or waiting | no stretch where the optimal play is to stand still or walk doing nothing; the automation that removes trips arrives early | A: the stream highlight is the moment automation removes the trips |
| 6 | Automation multiplies, does not replace | with everything automated the player still has something better to do than watch; AFK does not win the game | B (an AFK win ends the session early) |
| 7 | Tree with decisions | distinct, legible branches (connections, caps, whether it completes), no trap branch, "new" marked and easy to find | both |
| 8 | Can be broken gracefully | there are strong combinations to discover and numbers that climb wildly at the end, without the game really breaking | B (his content); A laughs at late spectacle |
| 9 | Ending and post-game | clear ending within a session or two, no filler grind; it explains what is kept; prestige only if it gives new content; achievements make sense | both; A punishes padded grind; B punishes a prestige that repeats the same game |
| 10 | Looks and sounds good on stream | pretty art (rare in the genre), UI legible at compressed 1080p, moderate starting volume, a pickup sound that does not tire over a long session, music that accompanies | A (art, volume), B (tiny sounds, small interface) |
| 11 | Language | real native-language text, not machine translation; selector visible at launch | A (machine translation) |
| 12 | Gives a video | a premise with a hook that fits one sentence, moments for a clip (first jump, spectacle, breakage), an easy video title | both |
| 13 | Price and page | a price in line with the content (owner decides), genre named in title and tags, playable demo, store captures from the current build | both play demos or arrive through the store |
| 14 | 0 bugs the first hour | 0 dead-end states, 0 errors, a save that loads, in the exported build and on every platform that is sold | a stuck state live is the clip |

What only the game's owner decides (price, store declarations, their hands-on test) is marked "pending from <owner>", never PASSES.

## Thresholds (proposed; the project's decision log rules if it sets others)
This skill and the project's recorded decisions rule. A table of machine thresholds (the example game:
`tools/studio/judge_thresholds.tsv`, its header says so) only gives the cheap datum and is a bound: it never decides or approves
a judge. If a recorded decision sets another threshold, that decision wins and is cited; a clash is noted, not reopened.
- **Which player rules**: novelty and plateaus are judged with the player who follows the game's guide (the "card player": a conductor that follows a guide card), not with the optimal bot: the bot buys in bulk and hides the plateau (the gap the bot measures can be less than half of what the card player lives).
- Gap without novelty: 10 min is the judgment's yardstick (BORDERLINE between 10 and 12, FAILS above 12); if the project has its own gate (the example game: 12 min, card player with reserve, untruncated), the gate is the project's and the judgment keeps aiming at 10 (the 12 min is an example value: adjust yours).
- Bot minutes → stream minutes: apply a factor calibrated on your own sessions, plus an allowance for chatter (estimated).
- Judge 5: travel (walking + vehicles + stairs) <= 25 % of the time at mid-game and <= 15 % at the end; no cycle > 12 s without doing anything useful.
- Judge 6: a bot "passive player from minute X" (ask the tool owner for the flag in step 3 if it does not exist): AFK does not finish the game in less than 2× the normal run; the player contributes >= 30 % of the income in the last third.
- Judge 8: >= 1 power spike (>= 25 % in 5 min) in the last third; income does not fall below 85 % of the maximum before the last 5 %; last 10 % <= 5 min (a project can replace it with a shorter final tail, e.g. <= 90 s, if it records it). A temporary buff or a figure that crosses the threshold by arithmetic is not breakage: the breakage is seen in a strip of captures that has been looked at.
- Judge 9: all achievements verified by a multi-round bot within the session length the project has recorded, no achievement that contradicts the curve's goal.
- Judge 10: volume is judged by the measured OUTPUT (integrated LUFS at default sliders), not by the slider value: proposed menu −24 ± 1.5, game scenes −20 ± 1.5, peak <= −3 dBFS (no verified standard; too quiet and too loud both fail). The music must be heard over the ambience; the most repeated sound needs variants and something that rests it over a long session; legible with thousands of objects on screen (a player who cannot tell where they are is FAILS); stable fps at the object peak; an end screen that says what each thing contributed.

## Method (loop; it does not close with open FAILS)
1. **Fix the build and its baseline** with commands that were run, not with what a report says: build sha (from its
   folder; with git, that it exists and that the build number matches), previous judgment and its build, board. Two deltas with
   different questions (the example game: `tools/studio/judges_board.sh --delta A B`, output = list of judge ids):
   previous build → judged build = what is re-measured; judged build → HEAD = whether what was measured from source holds for the
   build ("none" ⇒ it holds; if it lists judges, those are measured on the exported build or the limit is declared). The plan carries
   the line that came out, never the one that is expected. The project's closing gate is cited with its sha and its proof that
   there is no code between that sha and the build; if there is, it is relaunched before the verdict.
2. **Rule before the data**: per cell to measure, PASSES/BORDERLINE/FAILS threshold, window, player (card or bot) and what is
   discounted, written BEFORE opening results. If you already saw them, declare it; an amendment goes as an amendment.
3. **Measure before opining**: a run with bot or conductor (minute of each novelty, largest gap, duration, % of time
   walking or waiting, AFK), captures of minute 1, tree, middle, end, and audio, with the repo's tools
   (`ls tools/`; your game's card). One run at a time, exclusive if it measures
   times; a measurement under foreign load or cut short gives no number. Without a measurement, the cell stays NO-DATA, never PASSES.
4. **Instrument or game** (before any FAILS that comes from a bot or conductor): search its log for the instrument's
   sticking points (a pause opened by accident, a `go_to` that does not arrive, a wall collision, a wrong staircase choice);
   reproduce each stretch with the player's real body from a save; discount only by substituting the measured
   human time, never by zero. Not separated: "FAILS (cause not separated)" + probe request + "Reopen if: ...".
5. **Simulate the two streams**: for each 10-minute stretch, what each one would say, citing the equivalent moment of the
   behavior profile. Mark where they would start chatting (plateau) and where there would be a clip. The sentence comes from the game,
   not from a tool failure.
6. **Table of N judges × 2 streamers** (14 × 2 by default) with verdict, measurement, profile rule and origin label per cell:
   [measured] today · [seen] image opened · [read] someone else's log · [carried over] another batch with intact fingerprint ·
   [reported] figure from a report · [derived] own arithmetic.
7. **Verdict per streamer**: would they finish it? probable score or phrase? video headline? the 3 things they would say badly live.
8. **Findings to the backlog**: each FAILS and BORDERLINE as a row: finding · datum · profile rule · measurable goal · cost · owner. Order: first what cuts the stream (judges 1, 4, 5, 9), then what removes content (2, 6, 8), then presentation.
9. **Repeat** until the project's gate is met (the project's: no FAILS and nothing NO-DATA or
   expired); without its own gate, 0 FAILS and <= 2 explained BORDERLINE. "They would like it" is said only then, with the full table.

## Cadence (the full judgment is expensive; the criterion enters earlier)
- **Per row**: whoever writes the card notes the affected judge, the judge's goal and the tool that measures it. Without that, the fix cannot be judged afterwards.
- **Per batch**: DELTA judgment. The judges the batch touches are re-measured (the example game: `tools/studio/judges_board.sh --delta <previous-sha> <sha>`, ids in "to re-measure: ...", cause in the `judge N` lines); ONLY a judge that does not appear in that list (fingerprint intact) is cited, with a measurement from <= 3 batches ago. A verdict with a measurement older than 3 batches is marked "expired", not PASSES. What another agent already measured is cited with its path and label, not repeated.
- **Cheap judge** before measuring: a script that reads the logs the gate already produced (`tools/studio/cheap_judge.sh <logs> --tsv`). It is a bound: it points where to look and never raises a cell.
- **Per milestone, and always before sending keys or a demo**: full 14 × 2 judgment with a new build, including the simulation of both streams. The project's exit gate rules.
- The board is written only with its tool and only with what was measured in the batch: re-registering a carried-over measurement rejuvenates it and cancels "expired".
- Delta judgment never raises a judge to PASSES with a bot measurement where the threshold asks for the card player (judges 4 and 5).

## Judgment by components (when the owner asks for "every element perfect")
1. **Inventory first**: a real capture (or audio sample, or literal text) of EACH screen and element, with an index `id · what it is · path · when the player sees it (minute)`. A piece not in the inventory gets no judgment.
2. **One judge per discipline that did not do the work**: interface and HUD · art, scenery, creatures and illustration (capsule, comics, icons) · texts and names in both languages · audio · feel and animation · first minutes and route.
3. **Row per component**: `id · judge(s) of the 14 it touches · PASSES/BORDERLINE/FAILS · what is seen or measured (capture path) · the archetype pattern that punishes or rewards it · proposed fix · cost · owner`. "Perfect" = PASSES; "it is fine" without a pattern or capture is not a verdict.
4. Fixed question per component: **what would they say live on seeing it for the first time, and at 2 hours?** (the pretty is rewarded once; the annoying repeats through the whole stream).
5. Fix order: what is seen at minute 1 and what is on screen the whole stream (HUD, pickup sound, hands) before what is seen once.
6. **Registry of approved elements (if the repo has it: `tools/studio/elements.sh`)**: each judged element is saved with each streamer's opinion in 1-2 sentences "as if playing", its verdict and the fingerprint of its files (`--approve <id> --analyst ... --veteran ... --source <doc> --sha <commit>`). An element APPROVED by both is NOT judged again until its fingerprint changes, an element enters or leaves, or an overall-feel change is marked (`--overall-feel "<reason>"` at each milestone or large batch). Judge only `--pending`; the saved opinions guide the rows. In an exit judgment, each pending one is judged and closed with `--approve` (with its real verdict); an unjudged pending one leaves its judge NO-DATA, and an element in FAILS leaves that judge in FAILS unless the document shows with data that it does not decide the cell.

## Judge rules
- What they ask for sometimes clashes (A tolerates length, B prefers lighter games; B likes breaking the game with AFK, A is bored by standing still): the clash is noted and the design that serves both is proposed; it is not averaged.
- A profile rule is a heuristic, not a measurement: cite its profile and criterion. The "loves / kills" lists are ordered by judgment, not by a count.
- Their tastes are predicted only where a profile rule applies. About game types the profiles do not cover, nothing is asserted.
- The judge does not replace the owner's test or the project's decisions: it proposes; the director decides what goes in.
- Refresh the profiles when the project's own evidence or recorded decisions change, and record the reason of each change in the profile.

## Common errors
| Error | Correction |
|---|---|
| "It is fun, they will like it" | without a pattern and without a measurement there is no verdict |
| Judging only the first 10 minutes | they play to the end: the judgment covers the whole stream and the ending |
| Taking the bot's curve as "no plateaus" | the plateau is of perceived novelty, not of income: measure gaps without a verb, infrastructure or helper |
| Approving a short game because B prefers light games | a short game still has to fill a session without plateaus |
| Fixing presentation before plateaus and ending | order of step 8 |
| FAILS that was the tool (the conductor opened the pause with Esc and it looked like dead travel) | step 4 before every bot or conductor FAILS |
| Pass rule set after seeing the datum | step 2; otherwise, declare it |
| Gap cut by the end of the window taken as a real gap | written "≥ N s, open" |
| Niche or advantage measured in a filtered situation (a fixture that picks the case) | measure in a game with free aim and duration per episode |
| Image cited by name without opening it | open each image before citing it; otherwise it is not [seen] |
| "Language" without capturing the second language | capture both languages in every judgment that touches texts |
| Elements judged without leaving them approved in the registry | `--approve` when closing the judgment: what is approved is not re-judged |
| Result of a tool written "as expected" without running it | run what does not launch the game and copy its final line |
| Table of machine thresholds treated as a judge | it is a bound on the cheap datum; the skill and the recorded decisions rule |
| Measurement with a number but without the exclusive queue or own HOME | `run ... --exclusive` and a temporary HOME in every step that launches the game; INVALID-MEASURE = NO-DATA |
