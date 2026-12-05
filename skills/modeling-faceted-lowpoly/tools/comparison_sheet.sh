#!/bin/bash
# comparison_sheet.sh - joins “reference | preview | in-game capture” (or any set) in one row, each with its label and
# at the same height, to look at them together and show them. Needs ImageMagick (magick/montage).
#   comparison_sheet.sh out.png "Reference=ref.jpg" "Preview=preview.png" "In game=capture.png" [--height 360]
#   comparison_sheet.sh --self-test                => "SELF-TEST sheet: OK"
# Captures of other people's games are used ONLY to look and measure: the sheet goes to the scratchpad, never to the repo.
set -euo pipefail
MAGICK="$(command -v magick || echo /opt/homebrew/bin/magick)"
BG="#1b1f2a"; INK="#ece6da"   # token pair: contrast 13:1

make_sheet() {
	local out="$1"; shift
	local height=360 tmp pieces=() n=0 a prev=""
	for a in "$@"; do [ "$prev" = "--height" ] && height="$a"; prev="$a"; done   # --height works in any position
	tmp="$(mktemp -d)"
	while [ $# -gt 0 ]; do
		if [ "$1" = "--height" ]; then shift 2; continue; fi
		local label="${1%%=*}" path="${1#*=}"
		[ -f "$path" ] || { echo "missing $path" >&2; rm -rf "$tmp"; return 1; }
		n=$((n + 1))
		"$MAGICK" "$path" -resize "x${height}" -background "$BG" -fill "$INK" -pointsize 22 \
			-gravity center label:"$label" -append -bordercolor "$BG" -border 8 "$tmp/p$n.png"
		pieces+=("$tmp/p$n.png")
		shift
	done
	[ "$n" -ge 1 ] || { echo "usage: $0 out.png Label=image ..." >&2; rm -rf "$tmp"; return 2; }
	"$MAGICK" "${pieces[@]}" -background "$BG" -gravity center +append "$out"
	rm -rf "$tmp"
	echo "SHEET $out $("$MAGICK" identify -format '%wx%h' "$out")"
}

if [ "${1:-}" = "--self-test" ]; then
	d="$(mktemp -d)"
	"$MAGICK" -size 640x360 xc:"#d98a46" "$d/a.png"
	"$MAGICK" -size 300x300 xc:"#2a3550" "$d/b.png"
	"$MAGICK" -size 1920x1080 xc:"#7a8277" "$d/c.png"
	make_sheet "$d/sheet.png" "Ref=$d/a.png" "Preview=$d/b.png" "Game=$d/c.png" --height 200 >/dev/null
	wh="$("$MAGICK" identify -format '%w %h' "$d/sheet.png")"; w="${wh% *}"; h="${wh#* }"
	# expected widths: 356+200+356 (+16 of border each) = 960; height 200 + label + border
	if [ "$w" -ge 930 ] && [ "$w" -le 1000 ] && [ "$h" -ge 220 ] && [ "$h" -le 280 ] && ! make_sheet "$d/x.png" "None=$d/does_not_exist.png" 2>/dev/null; then
		echo "SELF-TEST sheet: OK (${w}x${h})"; rm -rf "$d"; exit 0
	fi
	echo "SELF-TEST sheet: FAIL (${w}x${h})"; exit 1
fi
make_sheet "$@"
