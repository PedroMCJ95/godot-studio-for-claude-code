#!/bin/bash
# Tiered quality gates: one command per confidence level, one final line, stops at the first failing step.
# Full log in builds/gate/<date>_L<n>.log (builds/ is ignored).
#   GATE L<n>: OK|FAIL (<step>) in <s> s
# Usage: tools/gate.sh <0|1|2|3>
#   L0 (seconds, on every edit): every .gd loads, quick selftest stopping at the first failure (no sim, no touch).
#   L1 (~minutes, before every commit): full selftest except sim, touch separately, quick windowless audit,
#      persistence, long session 0.5+0.5 h windowless.
#   L2 (end of a block of work): L1 + sim_cases, FULL windowless audit, two long sessions 2+1 h at once
#      (es / en large), 2 h harness per profile with cache, iOS export.
#   L3 (overnight or while the project owner is away from the machine: opens windows): per-day sweeps (30 d, 3 profiles),
#      long sessions 6+4 h, matrix WITH a window (equivalence canary against the windowless one), --fps and store screenshots.
# Nothing in L0-L2 opens a Godot window. Windowless sim quota: 4.
# Example from a mobile incremental: tools/persistence.sh, tools/export_ios.sh and tools/store_screenshots.sh are
# game-specific; write your own or drop those steps.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G=/opt/homebrew/bin/godot
N="${1:?level 0|1|2|3}"
mkdir -p "$ROOT/builds/gate"
LOG="$ROOT/builds/gate/$(date +%Y%m%d_%H%M%S)_L$N.log"
T0=$(date +%s)
step() {   # name, command...; the command must succeed and its last line is kept
	local name="$1"; shift
	local t=$(date +%s)
	echo "=== $name: $*" >>"$LOG"
	if "$@" >>"$LOG" 2>&1; then
		echo "  ok   $name ($(( $(date +%s) - t )) s): $(tail -1 "$LOG" | cut -c1-120)"
	else
		echo "  FAIL $name ($(( $(date +%s) - t )) s): $(tail -1 "$LOG" | cut -c1-160)"
		echo "GATE L$N: FAIL ($name) in $(( $(date +%s) - T0 )) s   (log: $LOG)"
		exit 1
	fi
}
cd "$ROOT" || exit 1
case "$N" in
	0)
		step "quick selftest" tools/check.sh --fast --stop
		;;
	1)
		step "selftest without sim" tools/check.sh --fast --stop
		step "touch" tools/check.sh --only=ui_touch
		step "quick audit" env ENGINE=headless tools/ui_audit.sh quick
		step "persistence" tools/persistence.sh
		# ads profile: without helpers wave 40 arrives at 40-60 min and in 1 h there is no prestige (the gate needs one)
		step "short long session" env H1=0.5 H2=0.5 CAP=600 CAP_REAL=900 PROFILE=ads tools/long_session.sh
		;;
	2)
		step "full selftest" tools/check.sh
		step "full audit" env ENGINE=headless tools/ui_audit.sh full
		step "persistence" tools/persistence.sh
		# both at once; waits for BOTH and fails if either fails (a `wait a && wait b` would leave the second alive when the first fails)
		step "two long sessions" bash -c 'env H1=2 H2=1 CAP=3000 CAP_REAL=2400 PROFILE=no_helpers tools/long_session.sh & a=$!; env H1=2 H2=1 CAP=3000 CAP_REAL=2400 PROFILE=ads EXTRA="--lang=en --large" tools/long_session.sh & b=$!; wait $a; ra=$?; wait $b; rb=$?; echo "sessions: rc $ra and $rb"; [ $ra = 0 ] && [ $rb = 0 ]'
		for p in no_helpers ads paying; do
			step "harness $p" tools/balance_pair.sh --full --hours=2 --seed-n=1,2 --dt=0.25 --profile=$p
		done
		step "ios export" tools/export_ios.sh
		;;
	3)
		for p in no_helpers ads paying; do
			step "month $p" tools/balance_pair.sh --days=30 --seed-n=1,2 --profile=$p --cap=20000 --verbose
		done
		step "long session 6+4 no helpers" env H1=6 H2=4 CAP=3000 CAP_REAL=5400 tools/long_session.sh
		step "long session 6+4 paying, large text" env H1=6 H2=4 CAP=3000 CAP_REAL=5400 PROFILE=paying EXTRA="--lang=en --large" tools/long_session.sh
		step "matrix with window (canary)" env ENGINE=window PARALLEL=3 tools/ui_audit.sh full
		# with a window and a wall-clock cut (10 min): a hung Godot cannot block the gate; requires the FPS line
		step "fps" bash -c "$G --rendering-driver opengl3 --position 4000,2400 --resolution 390x844 --path '$ROOT' -- --fps=14 > /tmp/game_fps.\$\$ 2>&1 & p=\$!; t=0; while kill -0 \$p 2>/dev/null; do sleep 5; t=\$((t+5)); [ \$t -ge 600 ] && { kill \$p; echo 'fps: not finished in 600 s'; exit 1; }; done; grep -E '^FPS' /tmp/game_fps.\$\$ | tail -2; grep -q '^FPS: mean' /tmp/game_fps.\$\$; rc=\$?; rm -f /tmp/game_fps.\$\$; exit \$rc"
		step "store screenshots" tools/store_screenshots.sh
		;;
	*) echo "unknown level: $N"; exit 2 ;;
esac
echo "GATE L$N: OK in $(( $(date +%s) - T0 )) s   (log: $LOG)"
