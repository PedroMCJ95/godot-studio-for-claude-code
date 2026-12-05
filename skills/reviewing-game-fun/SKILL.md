---
name: reviewing-game-fun
description: >-
  Use when checking whether a 3D game (Godot, PC/Steam) is fun moment to moment - "it's not fun", "it feels weird",
  "I want good feeling while playing", "it's a drag to go to...", long routes, narrow stairs, rides that feel
  like a teleport, "you can't see anything", dead time, lack of reward, boring first minutes - or before showing a build to
  players, or to re-measure a route after a change. For the feel of one specific action (hit, camera), use
  first-person-3d-game-feel; for economy numbers, designing-incrementals; for judging like streamers,
  judging-like-incremental-streamers.
---

# Reviewing fun by playing

## Principle
It is fun when the player **always wants something, can do something to get it, and has something to look at meanwhile**. You review it **by playing**: routes driven with the real inputs, recorded in first person, looked at and measured the way the player lives them. What only comes out of code or a log is marked "derived" and closes nothing.

Label of every datum (in tables and findings): **[M]** measured on screen or with the real route · **[D]** derived from code, log or arithmetic · **[?]** assumed.

Tools, fixtures, per-stretch recipes (cycle, call-and-wait, sound, first minutes) and traps already paid for: your game's card (create it with the measurements and paths of your project); read it before step 0. Shape of an assignment's plan: `references/example-plan.md`.

## Step 0 - Before measuring (reading, `grep`/`sed -n`)
1. **Closed decisions**: `grep -nE 'D-[0-9]+' docs/DECISIONS.md | grep -iE '<piece>|<route>'` (if the repo's copy lags behind, also the canonical log the project names). Table in the draft: decision · what it closed · reopening condition. A finding about something closed only enters if it brings the datum that meets its reopening condition.
2. **Open rows**: `grep -nE '<piece>|<route>' docs/BACKLOG.md`. If one exists, the finding extends that row (cite its id).
3. **Previous audit of the same route**: `ls -t docs/audit/ | grep -i fun`, and `grep` the route in the last 2-3. Their numbers are the "before" column.
4. **Validity of the fixtures**: `git log -1 --format=%ci -- <file>` (with time: the same day does not break a tie) **once per file** (fixture, economy, tree) and compare; with several paths in one call only the most recent date comes out. Fixture older than the last economy change ⇒ its times and speeds are "[D] expired fixture" and regenerating it is requested; its geometry still holds.
5. **Machine**: state of the repo's machine queue and the owner's app closed. If the owner is playing, you do not measure.

## Step 1 - Hypotheses and list of routes
1. **Hypotheses of the assignment**: 2-4 explanations of the complaint, one of them in another layer (conductor, fixture, tool, symptom mis-measured), each with the measurement that separates it from the others. Example for "the vehicle between zones feels like a teleport": (a) travel time with nothing to do; (b) the walk to the vehicle; (c) a real camera jump versus a feeling from seeing nothing; (d) a script jam counted as travel. The first measurement goes to the one that separates the most.
2. **List of routes** (verb × place): first minute, gather until full, go to deposit and come back, go down to the bottom, go up, **call the transport when it is at the other end** (pure waiting: counted in full as dead time), buy, restart. Per route: times per hour and **how it grows with the run**. The assignment's route is measured in depth, by stretches (on foot, call, travel, exit); of the rest, at least the first minute; what is not measured goes to "Not covered" with the reason.
3. **Three moments**: beginning, middle and end with valid fixtures, and every variant that changes the route (e.g. an alternative route). If the complaint may come from the first minutes and there is no fixture for that minute: "[D]" with the reason or a fixture request; it is never kept quiet. If the route does not exist yet at that moment (no vehicle yet), say so with the datum.

## Step 2 - Measure (windowless first, in series)
- **The repo's tool first.** If it does not exist, your own conductor in the scratchpad that only uses the **real input actions** on the game's scene, with a trace per physical step (camera position, active control, occlusion by ray grid). If permission to run it is denied, you do not work around it: "Not covered" + a request for the tool to the engineer.
- **One Godot run at a time**, each through the repo's machine queue. fps or clock measurements, with an exclusive queue; an "INVALID-MEASURE" output gives no number.
- **What does not count as play**:
  - seconds of script jam (the conductor's jam lines): subtracted and stated. A jam can hide a real finding: if the script fails in a stretch, that stretch stays "Not covered", not "fine";
  - state forced through the API (emptying the resource, jumping to the end): the drawn world does not match; finding "inconclusive";
  - quantities that depend on the conductor's policy (where it digs, what it buys, in what order): "[?]" and a closed question to the owner, not a finding;
  - a probe that measures on the plane (counts climbing or jumping as a "stop"): cross-check it against the strip before judging.
- **Per route**:
  - duration and **dead time** (no decision, no reward, nothing new to see) as a % of the **cycle** = the full main loop (e.g. fill the inventory + go + deposit + come back). Two sources, never mixed: fill time = inventory ÷ **gathering** rate (gathering only), plus the measured travel; or cycle = inventory ÷ the player's **flow** to the deposit (which already includes the travel), adding nothing. The rate or flow is **from the same moment** as the fixture, the player's part only (no helpers or automation), "[D]" with its bias stated. A rate from the beginning is not valid for the middle or the end (inventory and tool grow). With no datum for that moment, the % is "[?]" and it is requested;
  - **camera jumps**: teleport = a physical step of more than **0.5 m** (at 60 physics fps, running at 12 m/s gives 0.2 m per step: the fixed threshold is enough; an impulse or Booster is measured separately);
  - **what accompanies the travel**: is something heard (motor, chain, wind) and is something seen moving? A silent trip with no view feels like a teleport even if the camera does not jump. Sound measured on the video's audio track; if there is no track, "Not covered"; how it sounds is a closed question to the owner;
  - **control taken away**: seconds without being able to look or move;
  - **occlusion**: fraction of the screen within 1.5 m of a wall, averaged over the trip;
  - **space**: free width ÷ player diameter, also with a creature crossing;
  - **rewards per minute** and **inputs per action**;
  - **visible goal**: can you see where to go and what you gain?

## Step 3 - Record and look
- Only what is going to be cited. Movie Maker (`--write-movie`, temporary HOME, window out of view) at **15 fps and 960×540** (at 30 fps and 720p it is about 6 MB/s).
- Strip: `ffmpeg -i <video> -vf fps=1 <dir>/c_%03d.png`; rename each frame with its second: `n=0; for f in <dir>/c_*.png; do mv "$f" "<dir>/t$(printf '%03d' $n)s.png"; n=$((n+1)); done` (with `fps=2`, the second is n/2); and `montage -label '%t' -pointsize 13 -fill yellow -stroke black <dir>/*.png -tile 5x -geometry 320x180+0+0 strip-<route>-<fixture>.jpg`. (Homebrew's ffmpeg does not ship `drawtext`.) Without the second written on it you cannot cite the moment.
- **Open every strip with Read** before citing it or writing a caption for it. A black or flat capture does not count.
- **View from outside** of each new piece (walkway, ramp, vehicle): the repo's external camera tool or top-down map; if it does not exist, it is requested.
- Before deleting the video, the sound of the travel stretch against a still stretch: `ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 <video>` (empty = no track: "Not covered: sound") and `ffmpeg -ss <t_start> -to <t_end> -i <video> -vn -af volumedetect -f null - 2>&1 | grep -E 'mean_volume|max_volume'` (-91 dB = silence). The `t` values come from the script's marks.
- Delete the video after extracting the strip and the sound, and leave the command that regenerates it.

## Step 4 - Finding (fixed format)
```
H<n> · [M|D|?] <player's experience in one sentence: "I go up with a full inventory: 11 s staring at a wall and I appear on top">
- Measurement: <number> · <command> · <fixture> · <literal final line of the tool>
- Rule: <threshold it breaks>
- Proposal: <fix | polish | new content> · <what> · reference: <game that solves it; the principle, not the form>
- Clashes with: <D-x or "none"> · reopening: <condition and whether it is met>
- Touches capacity / economy / creature routes: <no | yes → measurement requested from <owner>>
- Cost S/M/L · Owner: <agent>
```
A finding without a measurement does not exist: it goes to "Not covered". If the project has its content frozen, a "new content" proposal is marked "not for release" unless it removes a failure of the release gate, and the director decides it.

## Step 5 - Audit report (fixed order)
Header: route, agent, date (from `date`, never estimated), base (SHA) and build; legend of labels; conductor used and its limits.
1. **Summary** in 3 lines, the worst first.
2. **Before / now** (if there was a previous audit): same measurement, same fixture, same command.
3. **Findings** (<= 20), by how much they spoil the feeling.
4. **What goes well** (do not touch).
5. **Not covered**: what, why and what unblocks it.
6. **Verdict per route**: NOTICED AND ANNOYING · NOTICED BUT NOT ANNOYING · NOT NOTICED.
7. **Closed questions** for the owner to answer by playing ("do you notice a jump on arriving at the bottom?", "do you look at anything during the ride up?").
8. **How to regenerate**: exact commands of every measurement and strip.

## Rules (starting thresholds)
- **Do not take the camera away** on routes: on a trip the player looks around freely; take it away only in a requested cutscene.
- **No teleports** on frequent routes: you enter and leave on foot. A long trip becomes a **moment** (a view of what has been achieved: the mountain going down, the helpers working) or is shortened with an upgrade; speeding it up is not enough.
- **Dead time of a frequent route <= 10-15 % of the cycle.** If it grows with the run, an upgrade must exist that shrinks it before it annoys (faster trip, shortcut, remote deposit).
- **Comfortable passage**: >= 2.5 × the player's diameter if creatures cross; a railing or visible edge beside a drop. Average trip **occlusion** <= 25 %.
- **What you want is seen**: a milestone visible from a distance; every deposit or purchase has a signal that is heard and read (number, sound, progress). More particles is not more reward: <= 3 flashes per second (WCAG 2.3.1) and, if the project decided on fewer effects when gathering, the reward goes to sound, number or progress.
- **First 10 min**: something new every 1-2 min (tool, helper, visible upgrade), with no waiting.
- The reviewer proposes; the verdict (enters / changes / cut) belongs to the director or the main thread. You do not wait for the verdict to measure.

## Verification of a change
Same route, same fixture and same command before and after; final line of the tool green; new strip looked at; before / now table in the report; and 2-3 closed questions for the owner's playtest note.

## Common mistakes
| Mistake | Fix |
|---|---|
| Reviewing by reading code | drive, record and look; the derived closes nothing |
| Measuring times with a fixture from an old economy | step 0.4: fixture date against the economy; expired ⇒ "[D]" and a request |
| End-game cycle % with the rate from the beginning | rate of the same moment or "[?]" |
| Jump threshold with a speed formula | 0.5 m per step; what is truly fast (impulse) separately |
| Forgetting the wait of calling the transport | its own stretch of the route, counted in full as dead |
| "Teleport" judged only by the camera | travel sound and view too; with no audio track, "Not covered" |
| Passing a tool a parameter outside its header | the documented one, or the datum goes "[?]" |
| Measuring only one variant of the route (one route of two) | every variant that changes the path |
| Counting a jam or the conductor's policy as a game failure | subtract the seconds and say so; policy ⇒ "[?]" + question |
| Accepting a stretch whose script failed | that stretch goes to "Not covered" |
| Proposing something a decision already closed | step 0.1: without the reopening datum it is not proposed |
| Working around a denied permission with another script | not worked around: "Not covered" + request |
| Several Godot runs at once to go faster | one by one, through the machine queue |
| Citing a strip without opening it | Read every image before the caption |
| Reviewing only what the owner complained about | walk the list; they saw what bothered them today |
| "Make it faster" | first, can it be a moment with something to look at? |
| Reward = more effects | legible signal; flash cap |
| Copying another game's solution | the principle, not the form |
