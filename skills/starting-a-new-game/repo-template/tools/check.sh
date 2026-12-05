#!/bin/bash
# Imports the project (looks for parse errors) and runs the selftest. One final line: “CHECK: OK|FAIL ...”.
# Usage: tools/check.sh --self-test                  (own logic, no Godot)
#        tools/check.sh [--only=a,b] [--stop] [--fast] [--import-data]   (arguments go to tests/selftest.gd)
# “SELFTEST: 0 failure(s)” is NOT enough: the selftest does not count SCRIPT ERRORs inside a case; only “CHECK: OK” counts.
# Always with a temporary HOME: the owner's real save is never touched. The import only reruns if something changed (stamp .godot/check.stamp).
set -u
count_errors() { grep -cE "SCRIPT ERROR|Parse Error"; true; }
if [ "${1:-}" = "--self-test" ]; then
	c1="$(printf 'ok\nSCRIPT ERROR: Invalid assignment\nSELFTEST: 0 failure(s)\n' | count_errors)"
	c2="$(printf 'ok\nERROR: Node not inside tree\nSELFTEST: 0 failure(s)\n' | count_errors)"
	c3="$(printf 'Parse Error: x\nSCRIPT ERROR: y\n' | count_errors)"
	if [ "$c1" = 1 ] && [ "$c2" = 0 ] && [ "$c3" = 2 ]; then echo "CHECK SELF-TEST: OK"; exit 0; fi
	echo "CHECK SELF-TEST: FAIL (count_errors gave $c1/$c2/$c3, expected 1/0/2)"; exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G="${GODOT:-/opt/homebrew/bin/godot}"
STAMP="$ROOT/.godot/check.stamp"
TMPHOME="$(mktemp -d -t check-home)"; trap 'rm -rf "$TMPHOME"' EXIT
ARGS=(); FORCE=0
for a in "$@"; do case "$a" in --import-data) FORCE=1 ;; *) ARGS+=("$a") ;; esac; done
fingerprint() {
	(
		cd "$ROOT" || exit 1
		cat project.godot
		find core scenes tools tests -name '*.gd' -o -name '*.gd.uid' 2>/dev/null | LC_ALL=C sort
		grep -rh "^class_name " core scenes tools tests 2>/dev/null | LC_ALL=C sort
		find assets addons scenes -type f \( -name '*.tscn' -o -name '*.tres' -o -name '*.png' -o -name '*.jpg' -o -name '*.wav' -o -name '*.svg' -o -name '*.glb' -o -name '*.import' -o -name '*.cfg' \) -exec stat -f '%N %z %m' {} + 2>/dev/null | LC_ALL=C sort
	) | shasum -a 256 | cut -d' ' -f1
}
run_import() {
	local LOG; LOG="$(mktemp)"
	HOME="$TMPHOME" "$G" --headless --path "$ROOT" --import >"$LOG" 2>&1
	if grep -E "Parse Error|SCRIPT ERROR|hides a native class" "$LOG" >/dev/null; then
		grep -E "Parse Error|SCRIPT ERROR|hides a native class" "$LOG" | head -5
		rm -f "$LOG"; echo "CHECK: FAIL in import"; exit 1
	fi
	rm -f "$LOG"; mkdir -p "$ROOT/.godot"; fingerprint > "$STAMP"
}
H="$(fingerprint)"; IMPORTED=0
if [ "$FORCE" = 1 ] || [ ! -f "$STAMP" ] || [ "$(cat "$STAMP" 2>/dev/null)" != "$H" ]; then run_import; IMPORTED=1; fi
selftest() {
	OUT="$(mktemp)"
	HOME="$TMPHOME" "$G" --headless --path "$ROOT" --script res://tests/selftest.gd -- "${ARGS[@]+"${ARGS[@]}"}" >"$OUT" 2>&1
	RC=$?
}
selftest
if [ "$IMPORTED" = 0 ] && grep -qE "not declared in the current scope|Could not find type|Could not resolve|Identifier not found" "$OUT"; then
	rm -f "$OUT"; run_import; IMPORTED=1; selftest
fi
grep -E "^FAIL|SCRIPT ERROR|Parse Error|^slowest|skipped" "$OUT" | head -12
LAST="$(grep -E '^SELFTEST:' "$OUT" | tail -1)"
ERRS="$(count_errors < "$OUT")"
rm -f "$OUT"
IMP="$([ "$IMPORTED" = 1 ] && echo "with import" || echo "no import, stamp unchanged")"
if [ $RC -ne 0 ] || [ -z "$LAST" ]; then echo "CHECK: FAIL (${LAST:-no SELFTEST line}; $IMP)"; exit 1; fi
if [ "$ERRS" -gt 0 ]; then echo "CHECK: FAIL ($ERRS script error(s) in the tests; $LAST; $IMP)"; exit 1; fi
echo "CHECK: OK ($LAST; $IMP)"
