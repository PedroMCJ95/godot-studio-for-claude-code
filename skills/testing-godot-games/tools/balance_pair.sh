#!/bin/bash
# Balance harness with the seeds IN PARALLEL and cached results.
# Usage: tools/balance_pair.sh [--no-cache] <arguments of tests/balance.gd>   e.g.:
#   tools/balance_pair.sh --full --hours=7 --seed-n=1,2,3,4 --dt=0.25 --profile=ads
#   tools/balance_pair.sh --days=40 --seed-n=1,2,3,4 --profile=paying --cap=16000 --verbose
# Each seed runs in its own windowless Godot (nice 15), at most QUOTA at a time (4 by default, counting the
# balance.gd runs already going). Outputs are concatenated in seed order and the "off target" counts are summed:
#   BALANCE_PAR: <off> off target (<n> seeds, <s> s wall time, cached|computed)
# Cache: ~/.cache/game-balance/<sha256 of core/*.gd + tests/balance.gd + arguments>.txt. Not stored if any seed was
# cut by the "real cap" (that result depends on the clock). --no-cache recomputes.
# Arrival of any wave W from the per-day table (--days): tools/arrival.py <output> W...
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G=/opt/homebrew/bin/godot
QUOTA="${QUOTA:-4}"
CACHE_DIR="$HOME/.cache/game-balance"
mkdir -p "$CACHE_DIR"
USE_CACHE=1
ARGS=()
SEEDS="1"
for a in "$@"; do
	case "$a" in
		--no-cache) USE_CACHE=0 ;;
		--seed-n=*) SEEDS="${a#--seed-n=}" ;;
		*) ARGS+=("$a") ;;
	esac
done
ARGS_TXT="$(printf '%s\n' "${ARGS[@]+"${ARGS[@]}"}" | LC_ALL=C sort | tr '\n' ' ')"
HASH="$( (cat "$ROOT"/core/*.gd "$ROOT"/tests/balance.gd; echo "$ARGS_TXT seeds=$SEEDS") | shasum -a 256 | cut -d' ' -f1)"
CACHE="$CACHE_DIR/$HASH.txt"
T0=$(date +%s)
if [ "$USE_CACHE" = 1 ] && [ -f "$CACHE" ]; then
	cat "$CACHE"
	echo "BALANCE_PAR: $(grep -o 'off_total=[0-9]*' "$CACHE" | tail -1 | cut -d= -f2) off target ($(tr ',' '\n' <<<"$SEEDS" | wc -l | tr -d ' ') seeds, 0 s wall time, cached $HASH)"
	exit "$(grep -o 'rc_total=[0-9]*' "$CACHE" | tail -1 | cut -d= -f2)"
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PIDS=()
for s in $(tr ',' ' ' <<<"$SEEDS"); do
	# quota: no more than QUOTA balance.gd at once on the whole machine (keep windowless sims <= 4)
	# (ignoring the zsh/bash processes that carry the command text: only godot processes)
	while [ "$(pgrep -fl 'tests/balance.gd' | grep -c godot)" -ge "$QUOTA" ]; do sleep 5; done
	nice -n 15 "$G" --headless --path "$ROOT" --script res://tests/balance.gd -- --seed-n="$s" "${ARGS[@]+"${ARGS[@]}"}" >"$TMP/s$s.txt" 2>&1 &
	PIDS+=($!)
	sleep 1
done
RC_TOTAL=0
for p in "${PIDS[@]}"; do wait "$p" || RC_TOTAL=1; done
OFF=0
CAP=0
NO_LINE=0
OUT="$TMP/all.txt"
: >"$OUT"
for s in $(tr ',' ' ' <<<"$SEEDS"); do
	f="$TMP/s$s.txt"
	echo "===== seed $s =====" >>"$OUT"
	grep -v "^BALANCE: " "$f" >>"$OUT"
	n=$(grep -o "^BALANCE: [0-9]*" "$f" | tail -1 | grep -o "[0-9]*$")
	[ -z "$n" ] && { n=1; NO_LINE=1; echo "(seed $s: no BALANCE line; last lines:)" >>"$OUT"; tail -3 "$f" >>"$OUT"; }
	OFF=$((OFF + n))
	grep -q "real cap" "$f" && CAP=1
done
T=$(( $(date +%s) - T0 ))
echo "off_total=$OFF rc_total=$RC_TOTAL real_cap=$CAP wall=${T}s" >>"$OUT"
cat "$OUT"
# not stored if any seed was cut by the real cap (depends on the clock) or if any died without a BALANCE line (a broken
# result in the cache would repeat forever)
if [ "$CAP" = 0 ] && [ "$NO_LINE" = 0 ]; then cp "$OUT" "$CACHE"; fi
echo "BALANCE_PAR: $OFF off target ($(tr ',' '\n' <<<"$SEEDS" | wc -l | tr -d ' ') seeds, $T s wall time, $([ "$CAP" = 1 ] && echo 'real cap: not cached' || { [ "$NO_LINE" = 1 ] && echo 'seed without result: not cached' || echo "computed and stored $HASH"; }))"
exit $RC_TOTAL
