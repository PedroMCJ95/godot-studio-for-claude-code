# Rubric, ceilings and report template

## How each score is obtained
`section score = minimum( score by anchors, ceiling by findings, ceiling by NO-DATA )`, in steps of 0.5. Final score = exact mean of the four sections (two decimals). **MVP seal: final >= 3.00.** Without T1 there is no score and no seal: NOT-REVIEWABLE.

### Ceiling by NO-DATA (mechanical, comes from the table of tests)
Each test marked NO-DATA subtracts 0.5 from its section's ceiling, each PARTIAL subtracts 0.25; the ceiling starts at 5 and never drops below 2. In addition:

| Case | Ceiling |
|---|---|
| T1 not done (main loop not seen) | all sections <= 2 and NOT-REVIEWABLE |
| T1 PARTIAL (collecting and spending demonstrated; carrying to the destination or its counter rising is missing) | Technical and Design <= 3; with a seal only if T1 is completed |
| T3 endurance not done | Technical <= 3 |
| T3 only with process counters (memory and CPU per minute, no wall fps) | Technical <= 3.5 |
| T12 without benchmark machine or proxy | Technical <= 3 |
| T2 with less than 120 min of play time | Design <= 3 |
| D1 last third not seen | Design <= 3 |
| C1 without a reference with source and date | Commercial <= 3 |
| Any section with evidence only from an environment of another platform | written ONLY-<platform>; ceiling <= 3.5 in that section |
| A test done only on `OTHER-COMMIT` (game code different from the build's) | counts as NO-DATA for the build |
| A test with "action executed: no" | counts as NO-DATA even if the instrument gave OK |

Tests per section: **Technical** T3-T13 · **Visual** V1-V5 · **Design** T2, D1-D6 · **Commercial** C1-C5. T1 does not count as a deduction: it is the gate.

### Ceiling by findings
If any of those in the column appears, that is the section's maximum score even if everything else is excellent.

## Anchors per section

### Technical (does it work, and does it keep working?)
| Score | It is this |
|---|---|
| 1 | It does not start, it habitually crashes or it habitually loses the save. |
| 2 | A reproducible unexpected crash; or a failure that forces a new game or a forced quit of the game; or loss of progress on reopening; or mean fps < 30 on the benchmark in the main loop. **Ceiling 2.** |
| 2.5 | Performance degradation over time that does not recover until restart; or a player block that is only solved by restarting the game (not the game save). **Ceiling 2.5.** |
| 3 | No crashes or state loss, but measurable fps drops per event on the benchmark (low peaks < 30 in the loop), or repeatable moderate failures that do not force a restart. |
| 3.5 | fps >= 45 sustained on the benchmark, occasional quantified stutters per event, minor bugs. |
| 4 | Stable 60 fps on the benchmark, flat 60 min endurance, edges and thresholds closed except for details. |
| 5 | No reproducible findings in T3-T13 with complete evidence. |

### Visual (does it look good, read well, is it coherent?)
| Score | It is this |
|---|---|
| 1-2 | Unusable or illegible interface, or flashes that exceed the photosensitive threshold over a large area constantly and with no option to disable them. |
| 2.5 | Serious artifacts that cover game information, or UI cut off in a habitual mode. |
| 3 | Coherent and charming style, but repeatable artifacts (popping, textures, geometry that clips through), intrusive or cut-off UI in some mode, small playable space, animations that get lost in certain states. |
| 3.5 | Few artifacts, correct UI in all modes, enough space. |
| 4 | No artifacts that affect play; clear visual identity and varied details. |
| 5 | No reproducible visual finding; solid identity against the reference. |

### Design (do the loop and the progression deserve to keep playing?)
| Score | It is this |
|---|---|
| 1 | The main loop does not hook or the progression is broken. |
| 2 | A bottleneck that stops advancing in a meaningful way, or a central tool that frustrates so much that the player avoids it and the design depends on it. |
| 2.5 | Several of these at once: an interconnected tree without logic, redundancy between tools, almost all upgrades numeric and no longer felt at the midpoint, a stagnant last third, systems that the space makes unnecessary; the player leaves the game alone. |
| 3 | Clear loop with 1-2 curve or identity problems that do not block. |
| 3.5-4 | Curve without long stagnations, real decisions, tools with their own identity. |
| 5 | Clear own identity, every upgrade is felt, the player does not want to leave the game alone. |

### Commercial (what market awaits with this quality and this price?)
| Score | It is this |
|---|---|
| 1-2 | No identifiable audience, or a price and plan that are unviable with no visible remedy. |
| 2.5-3 | Clear audience but serious risks without a plan (performance that generates negative reviews, a reference far superior in price and quality, an unverified store page). |
| 3.5 | Audience identified, risks known and fixable with polish and a price adjustment, figures with a source. |
| 4-5 | Clear differentiation, reasoned price, verified compliant store page, reachable sales goal with the arithmetic in view. |

Calibration (without a specific game): a player block that is only solved by restarting the game → Technical 2.5. Correct UI in all modes with few artifacts → Visual 3.5. A clear loop with a curve problem that does not block → Design 3. A clear audience with a serious risk without a plan → Commercial 2.5. Those four scores give 2.88 and no seal: a high score does not compensate for a low one.

## Exact report template
Title and order of blocks as is; no `#` headings outside this structure.

```
Release review

- Project name - <name>
- Project type - <type>
- Relevant tags - <tags>
- Build: <version-number-hash> read from the package's seal (dirty yes/no), date, origin (export or source), platform; injector in the build: yes/no
- Tools: commit <hash> (and whether it contains the build); play time <min> · wall time <min>, from <time> to <time>
- Devices used: <machine, CPU/GPU, RAM, OS, power mode> (benchmark | PROXY-CPU factor X | powerful)
- Gate 0 verdict: <play route used and acceptance test> | NOT-REVIEWABLE (tool request attached)

- Tests performed (all, also the NO-DATA ones)
Id · Test · DONE/PARTIAL/NO-DATA · instrument and origin (build/SOURCE/OTHER-COMMIT) · action executed (yes/variant/no) · duration or N · evidence · reason
...
Ceilings applied: Technical <n> (by ...) · Visual <n> · Design <n> · Commercial <n>

- Sections reviewed

	- Technical (Index of incidents and frequencies: Low - Moderate - High - Constant)
1. <what happens> | repro: <steps> | frequency: <label, k/N> | measurement: <fps before→after, low peaks, per event> | severity | who it goes to | evidence
2. ...
Conclusion: <2-4 sentences, bad news first>
Technical section score: x/5

	- Visual
1. ...
Conclusion: ...
Visual section score: x/5

	- Design
1. ...
Conclusion: ...
Design section score: x/5

	- Commercial
1. ...
Commercial section conclusion: ...
Commercial section score: x/5

FINAL PROJECT SCORE on <date> version <v-build>: x.xx/5 MVP REACHED | MVP NOT REACHED | NOT-REVIEWABLE

*Seal: >= 3/5 final score. Where to start: <1-3 sentences: what to fix first and with what benchmark to check it>

Tool requests: <to whom · what input, counter or format · which test it unblocks> (or "none")
Self-check: seal read · T1 with a test that can fail · play >= 120 min or ceiling · T3 60 min with table · closed and reopened · fps exclusive and in wall time · no score above its ceiling · cited captures looked at (yes/no for each)
```

Form rules:
- Findings numbered within their section, the most serious first; the good, one line and only if true (a concrete "the map details are nice").
- Each finding with its seven fields from the SKILL; several findings with the same cause are grouped and counted once.
- Frequency always as a label and k/N.
- One column per machine in the measurements; the technical score rests on the benchmark.
- Commercial section: each figure with origin and date; legal, tax or platform matters without an official source, "unverified".
- A piece of bad news goes in the first sentence of the conclusion, not the last.

## Invented example (another genre, to see the format)
Fictional game "Orbital Laundry", a management sim on a space station; benchmark: an old mid-range laptop, power-saving mode.

```
- Tests performed
T1 · Main loop (load and empty washing machines) · DONE · entry script, build · yes · 2 rounds + red · ev/t1/ · —
T3 · Endurance 60 min active and passive · DONE · per-second dump, build · yes · 2 × 60 min · ev/t3.csv · —
T6 · Purchases in each menu · PARTIAL · script, build · variant (2 of 4 menus) · 8 purchases · ev/t6/ · bulk-buy button missing in the script
T7 · fps per event · PARTIAL · fps probe, SOURCE · yes · 6 of 9 events · ev/t7.csv · no measurement when opening the inventory
T12 · Benchmark machine · DONE · laptop in power-saving · yes · 3 scenes · ev/machine.txt · —
(the rest of the tests, DONE, are omitted here for brevity; in the real report all of them go in)
Ceilings applied: Technical 4.5 (T6 and T7 PARTIAL) · Visual 4.5 · Design 4 · Commercial 5

	- Technical
1. When opening the airlock with more than 12 baskets waiting, the game drops from 58 to 31 fps for 4 s. | repro: save "full-airlock", open airlock | frequency: Constant (10/10) | measurement: 58→31 fps, low peak 17, benchmark laptop; 60→52 on the powerful machine | severity: moderate | who it goes to: performance engineering | evidence: ev/airlock.csv
2. After 45 min in passive the memory rises 3 MB/min without a cap and the mean fps fall from 57 to 41; closing the menu does not recover it. | repro: T3 passive | frequency: Constant (3/3) | measurement: 57→41 fps, memory 1.1→3.9 GB | severity: serious | who it goes to: engineering | evidence: ev/t3.csv
Conclusion: Progressive degradation without recovery (ceiling 2.5): the game is solid in the first half hour and falls afterwards; the genre is one you leave open.
Technical section score: 2.5/5
```
The example ends at 2.5 because finding 2 sets the ceiling, even if the NO-DATA ceiling were 4.5.
