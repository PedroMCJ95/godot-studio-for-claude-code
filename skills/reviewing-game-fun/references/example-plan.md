# Example plan (shape, not numbers)

Assignment: "the trip from the base to zone B takes too long and nothing happens on the way". It is the shape the agent's
contract asks for: <= 30 lines, <= 160 characters per line, <= 2,400 characters, and the essentials
first. Fixtures, scripts and D-x are checked in each assignment; they are not copied. Block below: 21 lines, 2150 characters.

```
1 Index: A outbound base→zone B · B return · C stairs on foot · D call-and-wait · E first min · F travel sound
2 Delivery: docs/audit/fun-route-<date>.md + report + strip-vehicle-*.jpg; done = A-F measured or Not covered
3 Queue: series, weight 1 (lib_queue weight); no --exclusive: walk --fixed-fps (game s); start_conductor is not used
4 Moments: start new game + start of round 2 · middle min25, min50 · end min100 (no vehicle fixture ⇒ [D] does not exist)
5 H: a vehicle with nothing to look at · b stretch on foot · c real camera jump · d silent trip · e script jam (other layer)
6 Separates: max_jump ≤0.5 ⇒ not c · stuck*/off_route ⇒ e · travel % of cycle ⇒ a/b · volumedetect ⇒ d
7 Decided: <D-x of each piece and route, with grep in the log; not copied here>
8 A: walk --script-file=vehicle, min25|50|100: max_jump, travel_s, travel_occl ≤25 %
9 B: walk --script-file=return, same: goes up→top→exit; stuck* ⇒ Not covered
10 C: walk --script-file=stairs, min25|100; depth step↔vehicle: depth probe + --script-file=depth min100
11 D: mark call→boards (vehicle) or →reaches the exit − pauses; no mark ⇒ Not covered
12 E: walk --script-file=start, new game and round 2; min 5-10 with no fixture ⇒ REQUEST
13 F: grep of the travel sound [D]; --record min100: ffprobe track + volumedetect travel vs still [M]
14 Cycle: inventory ÷ (Δdeposited/300 s × player share of the fixture's contributions) [D]; % dead = dead s ÷ cycle
15 Record vehicle min100, 15 fps 960x540 ⇒ strip-vehicle-min100.jpg, Read before the caption
16 Threshold: 0.5 m/step · 0 s without looking · occl ≤25 % · dead ≤10-15 % of cycle; the call counts in full
17 Expected Not covered: min 1-24 with no fixture · how it sounds (question) · future upgrades
18 REQUEST godot-engineer: min10 fixture (balance.gd --snap-fix-min=10)
19 REQUEST balance-analyst: trips to the destination/min of the player · sound designer: only if the trip is silent and the still one sounds
20 Questions to the owner: do you hear the vehicle? do you look at anything on the way? do you often wait for the vehicle?
21 Before: last audit of the route (ls -t docs/audit | grep fun) if its fixture is still valid
```
