#!/bin/bash
# Layout audit of ALL screens (tools/ui_audit.gd): elements stuck together or overlapping as measured on screen
# (with their halo), missing margins, stuck to the edge, inside the safe margins, drawn areas covering buttons, or text
# that does not fit. Device matrix:
#   profiles: se 375x667 (25/0) · notch 390x844 (47/34) · pro 402x874 (60/34) · promax 440x956 (68/34, worst case)
#   x language es/en x text normal/large
# Usage: [ENGINE=headless|window] [PROFILES="se notch pro promax"] [LANGUAGES="es en"] [TEXTS="normal large"] [PARALLEL=N]
#        [SCREENS="main settings shop …"] tools/ui_audit.sh [quick|full] ["screen1 screen2 ..."]
#   quick (default): notch ES normal + promax EN large. full: the 16 cases (closing gate).
# ENGINE=headless (default): no window, same geometric audit, does not steal focus and can run while the project owner
#   uses the machine. ENGINE=window: the classic matrix with PNGs (equivalence canary).
# PARALLEL=N captures at once (default 4 headless, 3 with a window). Last line:
#   UI_AUDIT: <findings> finding(s) in <captures> captures (<mode>, <engine>)
# The screen list is game-specific: set SCREENS (or pass it as the 2nd argument) with the names your tools/shot.gd knows.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODE="${1:-quick}"
export ENGINE="${ENGINE:-headless}"
PARALLEL="${PARALLEL:-$([ "$ENGINE" = headless ] && echo 4 || echo 3)}"
ALL_SCREENS="${SCREENS:-main settings shop}"
TARGETS="${2:-$ALL_SCREENS}"
if [ "$MODE" = "full" ]; then
	CASES=()
	for p in ${PROFILES:-se notch pro promax}; do for l in ${LANGUAGES:-es en}; do for g in ${TEXTS:-normal large}; do
		CASES+=("$p|--lang=$l $([ "$g" = large ] && echo --large)")
	done; done; done
else
	CASES=("notch|--lang=es" "promax|--lang=en --large")
fi
TMP="$(mktemp -d)"
LIST="$TMP/list"
: > "$LIST"
for c in "${CASES[@]}"; do
	p="${c%%|*}"; x="${c#*|}"
	for n in $TARGETS; do echo "$p|$x|$n" >> "$LIST"; done
done
profile() {   # width height top bottom
	case "$1" in se) echo "375 667 25 0" ;; pro) echo "402 874 60 34" ;; promax) echo "440 956 68 34" ;; *) echo "390 844 47 34" ;; esac
}
one() {
	local p="${1%%|*}"; local rest="${1#*|}"; local x="${rest%%|*}"; local n="${rest#*|}"
	local w h top bottom out
	read -r w h top bottom <<<"$(profile "$p")"
	out="$(WIDTH=$w HEIGHT=$h EXTRA="--audit --insets=$top,$bottom $x" "$AUD_ROOT/tools/shot.sh" "$n" "$AUD_TMP/$p-$n-$$-$RANDOM.png" 2>&1)"
	if ! grep -q "^AUDIT_END" <<<"$out"; then echo "CAPTURE FAIL: [$p $x] $n"; return; fi
	echo "OKCAP"
	grep "^AUDIT:" <<<"$out" | sed "s/^/[$p $x] /"
	if grep -q "^SCRIPT_ERROR" <<<"$out"; then echo "[$p $x] SCRIPT ERROR in $n: $(grep -m1 '^SCRIPT_ERROR' <<<"$out" | cut -c1-160)"; fi
}
export -f profile one
export AUD_ROOT="$ROOT" AUD_TMP="$TMP"
RES="$TMP/res"
tr '\n' '\0' < "$LIST" | xargs -0 -P "$PARALLEL" -n 1 bash -c 'one "$0"' > "$RES"
N=$(grep -vc "^OKCAP$" "$RES" || true)
P=$(grep -c "^OKCAP$" "$RES" || true)
grep -v "^OKCAP$" "$RES" | sort
rm -rf "$TMP"
echo "UI_AUDIT: $N finding(s) in $P captures ($MODE, $ENGINE)"
