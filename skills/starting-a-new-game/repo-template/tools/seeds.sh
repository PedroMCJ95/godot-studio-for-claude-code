#!/bin/bash
# Determinism per seed: same seed -> same fingerprint; different seeds -> different fingerprint (tests/seed.gd; replace it
# with the game's real bot/simulation). Usage: tools/seeds.sh [--self-test]
# Output: “SEEDS: OK|FAIL (n)”.
set -u
evaluate() {   # <same_seed_same yes/no> <different_seeds_different yes/no> -> number of failures
	local f=0
	[ "$1" = yes ] || { echo "the same seed gives DIFFERENT runs (unseeded randomness)"; f=$((f+1)); }
	[ "$2" = yes ] || { echo "different seeds give the SAME run (the seed does not reach the randomness)"; f=$((f+1)); }
	return $f
}
if [ "${1:-}" = "--self-test" ]; then
	bad=0
	evaluate yes yes >/dev/null; [ $? -eq 0 ] || { echo "BAD good case"; bad=1; }
	evaluate no yes >/dev/null; [ $? -eq 1 ] || { echo "BAD missed unseeded randomness"; bad=1; }
	evaluate yes no >/dev/null; [ $? -eq 1 ] || { echo "BAD missed ignored seed"; bad=1; }
	if [ "$bad" = 0 ]; then echo "SEEDS SELF-TEST: OK"; exit 0; fi; echo "SEEDS SELF-TEST: FAIL"; exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G="${GODOT:-/opt/homebrew/bin/godot}"; D="$(mktemp -d -t seeds)"; trap 'rm -rf "$D"' EXIT
run_seed() { HOME="$D/home-$1" "$G" --headless --path "$ROOT" --script res://tests/seed.gd -- --seed-n="$2" >"$D/$1.log" 2>&1; grep '^FINGERPRINT' "$D/$1.log" >"$D/$1.h"; }
run_seed a1 1 & run_seed a2 1 & run_seed b 2 & wait
for e in a1 a2 b; do [ -s "$D/$e.h" ] || { echo "$e: no FINGERPRINT line"; grep -E "SCRIPT ERROR|Parse Error" "$D/$e.log" | head -3; echo "SEEDS: FAIL (1)"; exit 1; }; done
cmp -s "$D/a1.h" "$D/a2.h" && x=yes || x=no
cmp -s "$D/a1.h" "$D/b.h" && y=no || y=yes
evaluate "$x" "$y"; n=$?
if [ "$n" = 0 ]; then echo "SEEDS: OK"; exit 0; fi; echo "SEEDS: FAIL ($n)"; exit 1
