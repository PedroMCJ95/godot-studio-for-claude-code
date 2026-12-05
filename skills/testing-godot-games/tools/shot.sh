#!/bin/bash
# Usage: [EXTRA="--t=20 --tab=core"] [WIDTH=390 HEIGHT=844 SCALE=1] [ENGINE=window|headless] tools/shot.sh <name> <out.png>
#   (names: see the cases of _prepare in tools/shot.gd; e.g. main game map shop achievements settings missions
#   menu hud shop pause … — each game defines its own list)
# ENGINE=window (default): off-screen render and PNG (steals focus for ~1 s; not while the project owner is using the machine).
# ENGINE=headless: no window, only with EXTRA="--audit": same state and same audit, no PNG; the logical canvas
#   is set by ui/main.gd with --res=WIDTHxHEIGHT (e.g. 375x667 -> 474x844, like the window except 1 px).
set -u
SCALE_F="${SCALE:-1}"   # SCALE=2 gives a 780x1688 PNG (same layout, sharper)
W="${WIDTH:-390}"   # WIDTH=320 HEIGHT=568 (small screen) / WIDTH=430 HEIGHT=932 (large)
H="${HEIGHT:-844}"
ENGINE="${ENGINE:-window}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NAME="${1:?screen name}"
OUT="${2:?output .png path}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
# The PNG is deleted above: if it exists and is not empty at the end, it is new. Its date is also compared with a marker
# taken 2 s BEFORE launch (file dates have 1 s resolution: with the exact marker it failed within the same second).
START_MARK="$(mktemp)"
touch -t "$(date -v-2S +%Y%m%d%H%M.%S)" "$START_MARK"
LOG="$(mktemp)"
if [ "$ENGINE" = "headless" ]; then
	nice -n 15 /opt/homebrew/bin/godot --headless --fixed-fps 60 --path "$ROOT" -- --shot="$NAME" --out="$OUT" --res="${W}x${H}" --no-png ${EXTRA:-} >"$LOG" 2>&1 &
	LIMIT=120   # steps of 0.5 s = 60 s (without a window and with a busy machine it takes longer than with a window)
else
	/opt/homebrew/bin/godot --rendering-driver opengl3 --position 4000,2400 --resolution "$((W*SCALE_F))x$((H*SCALE_F))" \
		--path "$ROOT" -- --shot="$NAME" --out="$OUT" ${EXTRA:-} >"$LOG" 2>&1 &
	LIMIT=50
fi
PID=$!
for _ in $(seq 1 $LIMIT); do
	if ! kill -0 "$PID" 2>/dev/null; then break; fi
	sleep 0.5
done
if kill -0 "$PID" 2>/dev/null; then
	kill "$PID" 2>/dev/null
	echo "SHOT FAIL: Godot did not finish in $((LIMIT/2)) s (PID $PID killed)"
	tail -5 "$LOG"; rm -f "$START_MARK" "$LOG"; exit 1
fi
if [ "$ENGINE" = "headless" ]; then
	if ! grep -q "^SHOT: " "$LOG"; then
		echo "SHOT FAIL: no SHOT line (headless)"; tail -5 "$LOG"; rm -f "$START_MARK" "$LOG"; exit 1
	fi
elif [ ! -s "$OUT" ] || [ "$START_MARK" -nt "$OUT" ]; then
	echo "SHOT FAIL: PNG missing or older than the launch"
	tail -5 "$LOG"; rm -f "$START_MARK" "$LOG"; exit 1
fi
grep -o "field=[0-9x]*\( scroll=-\?[0-9]*\)\?" "$LOG" | head -1
grep "^AUDIT" "$LOG"   # with EXTRA="--audit" (tools/ui_audit.gd)
# A SCRIPT ERROR during the capture is a failure even if the PNG comes out (a view with more items than its arrays
# went out of bounds and the captures hid it)
if grep -q "SCRIPT ERROR" "$LOG"; then
	grep -m3 -A1 "SCRIPT ERROR" "$LOG" | sed 's/^/SCRIPT_ERROR: /'
	rm -f "$START_MARK" "$LOG"; echo "SHOT FAIL: SCRIPT ERROR ($OUT)"; exit 1
fi
rm -f "$START_MARK" "$LOG"
if [ "$ENGINE" = "headless" ]; then echo "SHOT OK: $NAME (no png)"; else echo "SHOT OK: $OUT"; fi
