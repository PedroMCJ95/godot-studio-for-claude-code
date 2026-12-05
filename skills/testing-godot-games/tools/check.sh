#!/bin/bash
# Imports the project (looks for parse errors) and runs the selftest. One final line.
# Usage: tools/check.sh [--only=sim,ui_touch] [--stop] [--fast] [--import-data]   (arguments go to the selftest; see tests/selftest.gd)
# --import only runs when something that needs it changed (project.godot, the list of .gd/.uid files, a class_name
# line, assets, scenes, resources or addons): stamp .godot/check.stamp. A .gd edited without touching any of that is
# still checked because the selftest loads EVERY .gd (tests/cases/a_load_cases.gd). If the selftest complains about an
# undeclared class, it imports and retries once. --import-data forces the import.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
G=/opt/homebrew/bin/godot
STAMP="$ROOT/.godot/check.stamp"
ARGS=()
FORCE=0
for a in "$@"; do
	case "$a" in --import-data) FORCE=1 ;; *) ARGS+=("$a") ;; esac
done
fingerprint() {
	(
		cd "$ROOT" || exit 1
		cat project.godot
		find core view ui autoload tools tests -name '*.gd' -o -name '*.gd.uid' | LC_ALL=C sort
		grep -rh "^class_name " core view ui autoload tools tests 2>/dev/null | LC_ALL=C sort
		find assets addons ui -type f \( -name '*.tscn' -o -name '*.tres' -o -name '*.png' -o -name '*.jpg' -o -name '*.wav' -o -name '*.svg' -o -name '*.import' -o -name '*.cfg' -o -name '*.gdip' \) -exec stat -f '%N %z %m' {} + 2>/dev/null | LC_ALL=C sort
	) | shasum -a 256 | cut -d' ' -f1
}
run_import() {
	local LOG; LOG="$(mktemp)"
	$G --headless --path "$ROOT" --import >"$LOG" 2>&1
	if grep -E "Parse Error|SCRIPT ERROR|hides a native class" "$LOG" >/dev/null; then
		grep -E "Parse Error|SCRIPT ERROR|hides a native class" "$LOG" | head -5
		rm -f "$LOG"; echo "CHECK: FAIL in import"; exit 1
	fi
	rm -f "$LOG"
	fingerprint > "$STAMP"   # recomputed AFTER the import: the import touches .import and .uid files, the old fingerprint would be stale
}
H="$(fingerprint)"
IMPORTED=0
if [ "$FORCE" = 1 ] || [ ! -f "$STAMP" ] || [ "$(cat "$STAMP" 2>/dev/null)" != "$H" ]; then
	run_import; IMPORTED=1
fi
selftest() {
	OUT="$(mktemp)"
	$G --headless --path "$ROOT" --script res://tests/selftest.gd -- "${ARGS[@]+"${ARGS[@]}"}" >"$OUT" 2>&1
	RC=$?
}
selftest
if [ "$IMPORTED" = 0 ] && grep -qE "not declared in the current scope|Could not find type|Could not resolve|Identifier not found" "$OUT"; then
	# the stamp missed the change (a new class via another path): import and retry once
	rm -f "$OUT"; run_import; IMPORTED=1; selftest
fi
grep -E "^FAIL|SCRIPT ERROR|Parse Error|^slowest|skipped" "$OUT" | head -12
LAST="$(grep -E '^SELFTEST:' "$OUT" | tail -1)"
# a script error inside a case cuts that case without counting a failure: it is also a FAIL
ERRS="$(grep -cE "SCRIPT ERROR|Parse Error" "$OUT")"
rm -f "$OUT"
IMP="$([ "$IMPORTED" = 1 ] && echo "with import" || echo "no import, stamp unchanged")"
if [ $RC -ne 0 ] || [ -z "$LAST" ]; then echo "CHECK: FAIL (${LAST:-no SELFTEST line}; $IMP)"; exit 1; fi
if [ "$ERRS" -gt 0 ]; then echo "CHECK: FAIL ($ERRS script error(s) in the tests; $LAST; $IMP)"; exit 1; fi
echo "CHECK: OK ($LAST; $IMP)"
