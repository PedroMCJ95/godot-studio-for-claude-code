#!/bin/bash
# study_web_demo.sh - PREPARES the study of a low poly web demo (three.js / Babylon) with rea: output folder and a
# findings JSON template. It does NOT run rea or open the browser: the flow with the mcp__rea__* tools is in
# study_web_demo.md and the agent does it step by step.
#   study_web_demo.sh <slug> <url> <SPDX licence> <licence url> [base_folder]
#   study_web_demo.sh --self-test          => "SELF-TEST web_demo: OK"
# Open licences only (list below). Anything else is rejected: a commercial game is never studied with rea.
set -euo pipefail
OPEN="MIT Apache-2.0 BSD-2-Clause BSD-3-Clause ISC CC0-1.0 CC-BY-4.0 CC-BY-SA-4.0 Unlicense Zlib"

prepare() {
	local slug="$1" url="$2" lic="$3" lic_url="$4" base="${5:-${TMPDIR:-/tmp}/web-studies}"
	case " $OPEN " in *" $lic "*) ;; *) echo "REJECTED: licence '$lic' is not open ($OPEN)" >&2; return 3;; esac
	case "$url" in http://*|https://*) ;; *) echo "REJECTED: url '$url'" >&2; return 4;; esac
	[ -n "$lic_url" ] || { echo "REJECTED: missing licence url (evidence)" >&2; return 5; }
	local d="$base/$slug-$(date +%Y%m%d)"
	mkdir -p "$d/captures"
	python3 -P - "$d/findings.json" "$slug" "$url" "$lic" "$lic_url" <<'PY'
import json, sys, datetime
path, slug, url, lic, lic_url = sys.argv[1:6]
json.dump({
    "slug": slug, "url": url, "date": datetime.date.today().isoformat(),
    "license": lic, "license_url": lic_url, "license_verified": False,
    "engine": "", "cdp_endpoint": "http://127.0.0.1:9222", "target_id": "",
    "numbers": {
        "fog": {"type": "", "color_srgb": [], "near": None, "far": None, "density": None},
        "lights": [], "tonemapping": "", "exposure": None,
        "materials": {"flatShading": None, "vertexColors": None, "type": ""},
        "capture_palette": [], "tris_approx": None
    },
    "evidence": [], "limitations": [], "example_take": [], "example_do_not_take": [],
    "rule": "numbers and evidence only; never code, models or textures from the demo"
}, open(path, "w"), indent=1, ensure_ascii=False)
PY
	echo "STUDIO $d"
	echo "1 list_browser_targets  2 inspect_web_page  3 observe_web_execution  4 analyze_web_bundle / export_web_scripts"
	echo "5 capture_web_screenshot  6 palette_from_captures.py  7 fill in $d/findings.json (see study_web_demo.md)"
}

if [ "${1:-}" = "--self-test" ]; then
	b="$(mktemp -d)"; ok=1
	prepare test https://threejs.org/examples/ MIT https://github.com/mrdoob/three.js/blob/dev/LICENSE "$b" >/dev/null || ok=0
	f="$(ls "$b"/test-*/findings.json 2>/dev/null | head -1)"
	[ -n "$f" ] && python3 -P -c "import json,sys; d=json.load(open(sys.argv[1])); assert d['license']=='MIT' and 'numbers' in d and d['license_verified'] is False" "$f" || ok=0
	prepare bad https://store.steampowered.com/app/548430/ Proprietary https://x "$b" 2>/dev/null && ok=0
	prepare bad2 https://x.org MIT "" "$b" 2>/dev/null && ok=0
	[ -d "$b"/bad-* ] 2>/dev/null && ok=0
	rm -rf "$b"
	[ "$ok" = 1 ] && { echo "SELF-TEST web_demo: OK"; exit 0; }
	echo "SELF-TEST web_demo: FAIL"; exit 1
fi
[ $# -ge 4 ] || { sed -n '2,8p' "$0"; exit 2; }
prepare "$@"
