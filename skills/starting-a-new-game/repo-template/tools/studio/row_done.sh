#!/bin/bash
# Minimum evidence before closing a backlog row: “done” by type.
# Usage: tools/studio/row_done.sh <row> <type>      type = logic | visual | data | feel
#        tools/studio/row_done.sh --self-test       (fake repo: each type in red and in green, no Godot)
# Root: the repo of this script; ROW_ROOT=<dir> changes it (the self-test uses it).
# Rules (all require a report docs/reports/*<row>*.md):
#   logic   the report contains “CHECK: OK” or “GATE <level>: OK”
#   visual  >= 1 png in docs/evidence/<row>/
#   data    the report quotes the output of tools/curve.sh or of the bot (tests/balance.gd)
#   feel    >= 1 frame-strip png (name that STARTS with “strip”, e.g. strip-hit.png) in docs/evidence/<row>/
# Exact id: the row is delimited in the report name (no letter or digit attached before or after: B-1 does not match B-10,
#   B-06 does not match B-064) and the evidence folder is exactly docs/evidence/<row>/. Valid row: letters, digits, dot, dash, underscore.
# Output: last line “ROW <row>: DONE” (exit 0) or “ROW <row>: MISSING <what>” (exit 1); wrong usage exit 2.
# Adapted from donchitos/claude-code-game-studios (MIT), idea of its “done by type with evidence”. Copyright (c) 2026 Donchitos

verify() {   # root row type  -> prints the final line; 0 = done
	local root="$1" row="$2" type="$3" reports="" f missing="" n
	case "$row" in ""|*/*|*..*|*[!A-Za-z0-9._-]*) echo "ROW $row: MISSING a valid row name"; return 1 ;; esac
	local re="(^|[^[:alnum:]])${row//./\\.}([^[:alnum:]]|\$)"
	for f in "$root"/docs/reports/*"$row"*.md; do
		[ -f "$f" ] || continue
		printf '%s\n' "$(basename "$f")" | grep -Eiq "$re" || continue
		reports="$reports$f
"; done
	if [ -z "$reports" ]; then echo "ROW $row: MISSING report docs/reports/*${row}*.md"; return 1; fi
	local text
	text="$(printf '%s' "$reports" | while IFS= read -r f; do [ -n "$f" ] && cat "$f"; done)"
	case "$type" in
	logic)
		if ! printf '%s\n' "$text" | grep -Eq 'CHECK: OK|GATE [a-z-]*: OK'; then missing="“CHECK: OK” or “GATE <level>: OK” in the report"; fi ;;
	visual)
		n="$(ls "$root/docs/evidence/$row"/*.png 2>/dev/null | wc -l | tr -d ' ')"
		[ "${n:-0}" -ge 1 ] || missing="at least one png in docs/evidence/$row/" ;;
	data)
		if ! printf '%s\n' "$text" | grep -Eiq 'curve\.sh|balance\.gd|(^|[^[:alnum:]])bot([^[:alnum:]]|$)'; then missing="the output of tools/curve.sh or of the bot in the report"; fi ;;
	feel)
		n="$(ls "$root/docs/evidence/$row"/strip*.png 2>/dev/null | wc -l | tr -d ' ')"
		[ "${n:-0}" -ge 1 ] || missing="at least one strip png (name starting with “strip”) in docs/evidence/$row/" ;;
	*) echo "ROW $row: MISSING a valid type (logic|visual|data|feel)"; return 2 ;;
	esac
	if [ -n "$missing" ]; then echo "ROW $row: MISSING $missing"; return 1; fi
	echo "ROW $row: DONE"; return 0
}

self_test() {
	local d failures=0 out
	d="$(mktemp -d -t row-self)"
	mkdir -p "$d/docs/reports" "$d/docs/evidence/b-2" "$d/docs/evidence/b-3"
	chk() {   # name, expected (DONE|MISSING), output
		case "$3" in *"DONE") [ "$2" = DONE ] && return 0 ;; *"MISSING "*) [ "$2" = MISSING ] && return 0 ;; esac
		echo "  SELF-TEST failure in “$1”: expected $2, got “$3”"; failures=$((failures + 1))
	}
	out="$(verify "$d" b-1 logic)"; chk "no report" MISSING "$out"
	echo "report without evidence" >"$d/docs/reports/2025-11-07-b-1-x.md"
	out="$(verify "$d" b-1 logic)"; chk "logic without check" MISSING "$out"
	echo "SELFTEST: 0 failure(s)" >>"$d/docs/reports/2025-11-07-b-1-x.md"
	out="$(verify "$d" b-1 logic)"; chk "logic with bare SELFTEST" MISSING "$out"
	echo "CHECK: OK" >>"$d/docs/reports/2025-11-07-b-1-x.md"
	out="$(verify "$d" b-1 logic)"; chk "logic with CHECK: OK" DONE "$out"
	echo "report" >"$d/docs/reports/b-4.md"; echo "GATE quick: OK" >>"$d/docs/reports/b-4.md"
	out="$(verify "$d" b-4 logic)"; chk "logic with GATE OK" DONE "$out"
	echo "report" >"$d/docs/reports/b-5.md"; echo "GATE quick: FAIL (check)" >>"$d/docs/reports/b-5.md"
	out="$(verify "$d" b-5 logic)"; chk "logic with GATE FAIL" MISSING "$out"
	# visual
	echo "i" >"$d/docs/reports/b-2.md"
	out="$(verify "$d" b-2 visual)"; chk "visual without png" MISSING "$out"
	: >"$d/docs/evidence/b-2/capture.png"
	out="$(verify "$d" b-2 visual)"; chk "visual with png" DONE "$out"
	# feel: a png that is not a strip does not count
	out="$(verify "$d" b-2 feel)"; chk "feel with non-strip png" MISSING "$out"
	: >"$d/docs/evidence/b-2/strip-hit.png"
	out="$(verify "$d" b-2 feel)"; chk "feel with strip" DONE "$out"
	# data
	echo "i" >"$d/docs/reports/b-3.md"
	out="$(verify "$d" b-3 data)"; chk "data without curve or bot" MISSING "$out"
	echo "both sides ok" >>"$d/docs/reports/b-3.md"
	out="$(verify "$d" b-3 data)"; chk "data: “both” is not bot" MISSING "$out"
	echo "curve.sh: h10 27.3 h25 48.2" >>"$d/docs/reports/b-3.md"
	out="$(verify "$d" b-3 data)"; chk "data with curve.sh" DONE "$out"
	# exact id: B-1 with only the B-10 report (and B-06 with the B-064 one) => MISSING; its own report counts
	echo "CHECK: OK" >"$d/docs/reports/2025-11-07-B-10-x.md"; echo "CHECK: OK" >"$d/docs/reports/B-064.md"
	out="$(verify "$d" B-1 logic)"; chk "B-1 with only the B-10 report" MISSING "$out"
	out="$(verify "$d" B-06 logic)"; chk "B-06 with only the B-064 report" MISSING "$out"
	out="$(verify "$d" B-10 logic)"; chk "B-10 with its report" DONE "$out"
	echo "CHECK: OK" >"$d/docs/reports/2025-11-08-B-1.md"
	out="$(verify "$d" B-1 logic)"; chk "B-1 with its report" DONE "$out"
	# exact evidence: a B-20 png does not count for B-2
	mkdir -p "$d/docs/evidence/B-20"; : >"$d/docs/evidence/B-20/capture.png"; echo i >"$d/docs/reports/B-2.md"
	out="$(verify "$d" B-2 visual)"; chk "B-2 with png only in B-20" MISSING "$out"
	# strip: must START with strip
	: >"$d/docs/evidence/b-2/hit-strip.png"; rm -f "$d/docs/evidence/b-2/strip-hit.png"
	out="$(verify "$d" b-2 feel)"; chk "feel with strip not at the start" MISSING "$out"
	# invalid type and dangerous row
	out="$(verify "$d" b-3 other)"; chk "invalid type" MISSING "$out"
	out="$(verify "$d" "../x" logic)"; chk "row with .." MISSING "$out"
	rm -rf "$d"
	if [ "$failures" = 0 ]; then echo "SELF-TEST row_done: OK"; return 0; fi
	echo "SELF-TEST row_done: FAIL ($failures)"; return 1
}

if [ "${1:-}" = "--self-test" ]; then self_test; exit $?; fi
if [ $# -ne 2 ]; then echo "usage: tools/studio/row_done.sh <row> <logic|visual|data|feel> | --self-test"; exit 2; fi
ROOT="${ROW_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
verify "$ROOT" "$1" "$2"
exit $?
