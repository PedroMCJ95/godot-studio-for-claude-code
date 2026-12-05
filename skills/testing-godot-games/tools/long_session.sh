#!/bin/bash
# Long session through the UI in two phases: plays H1 in-game hours, saves and quits; reopens the game from that save
# and plays H2 more hours. Fails if any phase fails, if there is any SCRIPT ERROR, or if no prestige reset happened.
# Runs WITHOUT a window (--headless --fixed-fps 60), several at once: each instance uses its own folder
# user://long_saves_<TAG>/ (random TAG if none is given). The in-game "real" time (CAP) is virtual with --fixed-fps;
# the wall-clock cut is CAP_REAL (seconds), enforced here, because a hung windowless Godot never ends. Deletes its
# folder at the end.
# Usage: [H1=6] [H2=4] [PROFILE=no_helpers] [SEED=1] [EXTRA="--lang=en --large"] [CAP=900] [CAP_REAL=1800] [TAG=x]
#        [GAME_USERDIR_NAME=MyGame] tools/long_session.sh
# The game's tools must print `LONG_SESSION: OK|FAIL …` and a counter `prestiges_ui=N` per phase.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
H1="${H1:-6}"; H2="${H2:-4}"; PROFILE="${PROFILE:-no_helpers}"; SEED="${SEED:-1}"; CAP="${CAP:-900}"
CAP_REAL="${CAP_REAL:-1800}"
TAG="${TAG:-$$$RANDOM}"
USERDIR="$HOME/Library/Application Support/Godot/app_userdata/${GAME_USERDIR_NAME:-ExampleGame}/long_saves_$TAG"
LOG="$(mktemp)"
cleanup() { rm -f "$LOG"; rm -rf "$USERDIR"; }
trap cleanup EXIT
phase() {
	nice -n 15 /opt/homebrew/bin/godot --headless --fixed-fps 60 --path "$ROOT" -- \
		--long-session="$1" --phase="$2" --profile="$PROFILE" --seed-n="$SEED" --cap="$CAP" --tag="$TAG" ${EXTRA:-} >"$LOG" 2>&1 &
	local pid=$!
	local t=0
	while kill -0 "$pid" 2>/dev/null; do
		sleep 2; t=$((t + 2))
		if [ "$t" -ge "$CAP_REAL" ]; then
			kill "$pid" 2>/dev/null
			echo "LONG_SESSION: FAIL (phase $2 did not finish in $CAP_REAL s of wall time; process killed)"
			return 1
		fi
	done
	wait "$pid"; local rc=$?
	grep -E "^LONG_SESSION" "$LOG" | cut -c1-400
	local se
	se=$(grep -c "SCRIPT ERROR" "$LOG")
	if [ "$se" -gt 0 ]; then
		echo "SCRIPT ERROR x$se:"; grep -A2 "SCRIPT ERROR" "$LOG" | head -12
		return 1
	fi
	grep -q "^LONG_SESSION: OK" "$LOG" || { echo "(rc=$rc)"; tail -5 "$LOG"; return 1; }
	return 0
}
ok=1
phase "$H1" 1 || ok=0
c1=$(grep -o "prestiges_ui=[0-9]*" "$LOG" | cut -d= -f2)
if [ "$ok" = 1 ]; then phase "$H2" 2 || ok=0; fi
c2=$(grep -o "prestiges_ui=[0-9]*" "$LOG" | cut -d= -f2)
tot=$(( ${c1:-0} + ${c2:-0} ))
if [ "$ok" = 1 ] && [ "$tot" -ge 1 ]; then
	echo "LONG_SESSION_TOTAL: OK prestiges_through_ui=$tot tag=$TAG"
	exit 0
fi
echo "LONG_SESSION_TOTAL: FAIL (prestiges_through_ui=$tot tag=$TAG)"
exit 1
