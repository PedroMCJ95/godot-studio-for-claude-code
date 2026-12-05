#!/bin/bash
# Smoke test: starts the main scene without a window for a few frames, with a temporary HOME, and counts engine errors.
# When the game has rendering worth testing (Metal), replace it with a script that uses an off-screen window.
# Usage: tools/smoke.sh [--self-test]        SMOKE_FRAMES=N (120 by default)
# Output: “SMOKE: OK|FAIL ...”; exit code 0 only with 0 SCRIPT ERROR, 0 Parse Error, 0 ERROR (the resources-at-exit warning is ignored).
set -u
classify() {   # <log> <rc> -> prints “OK” or “FAIL reason”
	local se pe er
	se="$(grep -c 'SCRIPT ERROR' "$1")"; pe="$(grep -c 'Parse Error' "$1")"
	er="$(grep -E '^ *ERROR:' "$1" | grep -vc 'resources still in use at exit')"
	if [ "$2" = 0 ] && [ "$se" = 0 ] && [ "$pe" = 0 ] && [ "$er" = 0 ]; then echo OK; else echo "FAIL rc $2, SCRIPT ERROR $se, Parse Error $pe, ERROR $er"; fi
}
if [ "${1:-}" = "--self-test" ]; then
	T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; bad=0
	printf 'Godot\nGAME: start\n' >"$T/a"; [ "$(classify "$T/a" 0)" = OK ] || { echo "BAD clean log"; bad=1; }
	printf 'SCRIPT ERROR: x\n' >"$T/b"; [ "$(classify "$T/b" 0 | cut -d" " -f1)" = FAIL ] || { echo "BAD misses SCRIPT ERROR"; bad=1; }
	printf 'ERROR: Parameter x is null\n' >"$T/c"; [ "$(classify "$T/c" 0 | cut -d" " -f1)" = FAIL ] || { echo "BAD misses ERROR"; bad=1; }
	printf 'ERROR: 3 resources still in use at exit\n' >"$T/d"; [ "$(classify "$T/d" 0)" = OK ] || { echo "BAD resources at exit not ignored"; bad=1; }
	[ "$(classify "$T/a" 1 | cut -d" " -f1)" = FAIL ] || { echo "BAD rc 1"; bad=1; }
	if [ "$bad" = 0 ]; then echo "SMOKE SELF-TEST: OK"; exit 0; fi; echo "SMOKE SELF-TEST: FAIL"; exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G="${GODOT:-/opt/homebrew/bin/godot}"
LOG="$(mktemp -t smoke)"; TMPHOME="$(mktemp -d -t smoke-home)"; trap 'rm -rf "$TMPHOME"' EXIT
HOME="$TMPHOME" "$G" --headless --path "$ROOT" --quit-after "${SMOKE_FRAMES:-120}" >"$LOG" 2>&1 &
PID=$!
for _ in $(seq 1 120); do kill -0 "$PID" 2>/dev/null || break; sleep 0.5; done
if kill -0 "$PID" 2>/dev/null; then kill "$PID" 2>/dev/null; echo "SMOKE: FAIL, did not finish in 60 s"; tail -5 "$LOG"; exit 1; fi
wait "$PID"; RC=$?
R="$(classify "$LOG" "$RC")"
if [ "$R" = OK ]; then echo "SMOKE: OK"; rm -f "$LOG"; exit 0; fi
grep -E "SCRIPT ERROR|Parse Error|^ *ERROR:" "$LOG" | sort | uniq -c | sort -rn | head -8
echo "SMOKE: $R (log $LOG)"; exit 1
