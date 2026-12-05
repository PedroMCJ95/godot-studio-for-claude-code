#!/bin/bash
# Clean exit: starts the game N times without a window, lets it quit on its own (--quit-after) and requires exit code 0,
# no handle_crash, no SCRIPT ERROR and no “ERROR:” lines (a shutdown with signal 11 from pending threads only shows up this way).
# Each run with its own temporary HOME. Usage: tools/clean_exit.sh [--self-test]    OUTPUT_N=3 OUTPUT_FRAMES=60
# Output: “OUTPUT: n/m clean”; exit code 0 only if all are clean. Once there is a loadable save, add an “inside a session” mode.
set -u
classify() {   # <log> <rc>
	local e c s
	e="$(grep -E '^ERROR' "$1" | grep -vc 'resources still in use at exit')"; c="$(grep -c 'handle_crash' "$1")"; s="$(grep -c 'SCRIPT ERROR' "$1")"
	if [ "$2" = 0 ] && [ "$e" = 0 ] && [ "$c" = 0 ] && [ "$s" = 0 ]; then echo clean; else echo "FAIL rc $2, ERROR $e, handle_crash $c, SCRIPT ERROR $s"; fi
}
if [ "${1:-}" = "--self-test" ]; then
	T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; bad=0
	check_case() { printf '%s\n' "$4" >"$T/l"; r="$(classify "$T/l" "$2")"; [ "${r%% *}" = "$3" ] || { echo "  BAD $1 ($r)"; bad=$((bad+1)); }; }
	check_case "clean log" 0 clean "Godot Engine v4.7"
	check_case "one ERROR line" 0 FAIL "ERROR: Parameter uniform_set is null."
	check_case "non-zero rc" 1 FAIL "Godot Engine v4.7"
	check_case "handle_crash" 0 FAIL "handle_crash: Program crashed with signal 11"
	check_case "SCRIPT ERROR" 0 FAIL "SCRIPT ERROR: x"
	check_case "ERROR inside a line does not count" 0 clean "GAME: counted 0 ERROR"
	if [ "$bad" = 0 ]; then echo "OUTPUT SELF-TEST: OK"; exit 0; fi; echo "OUTPUT SELF-TEST: FAIL ($bad)"; exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G="${GODOT:-/opt/homebrew/bin/godot}"; N="${OUTPUT_N:-3}"; ok=0
for i in $(seq 1 "$N"); do
	LOG="$(mktemp -t exit)"; TMPHOME="$(mktemp -d -t exit-home)"
	HOME="$TMPHOME" "$G" --headless --path "$ROOT" --quit-after "${OUTPUT_FRAMES:-60}" >"$LOG" 2>&1 & PID=$!
	for _ in $(seq 1 120); do kill -0 "$PID" 2>/dev/null || break; sleep 0.5; done
	if kill -0 "$PID" 2>/dev/null; then kill "$PID" 2>/dev/null; RC=124; wait "$PID" 2>/dev/null; else wait "$PID"; RC=$?; fi
	R="$(classify "$LOG" "$RC")"; echo "run $i: $R"
	[ "$R" = clean ] && ok=$((ok+1)) || grep -E "^ERROR|SCRIPT ERROR|handle_crash" "$LOG" | head -3
	rm -rf "$TMPHOME" "$LOG"
done
echo "OUTPUT: $ok/$N clean"; [ "$ok" = "$N" ]
