#!/bin/bash
# img-gen.sh — generate one image with FLUX through the NVIDIA API (build.nvidia.com).
# Secrets: the key is read from the environment variable NVIDIA_API_KEY (optionally loaded
# by reference from ~/.claude/.env) and is NEVER printed; error output is sanitised.
#
# Usage:
#   img-gen.sh "prompt" [out.png] [--model schnell|dev] [--seed N] [--size WxH] [--steps N] [--fallback-dev]
#   printf '%s' "$LONG_PROMPT" | img-gen.sh - [out.png]
#   img-gen.sh --check <image>     offline check: rc 0 = image has content, 1 = black image, 2 = usage
#
# Models:
#   schnell (DEFAULT) — FLUX.1-schnell, Apache-2.0 licence (commercial use OK).
#                       steps 1-4 (capped), cfg_scale 0. The free endpoint is sometimes saturated
#                       (HTTP 000 timeouts): retry later, it is not a configuration error.
#   dev               — FLUX.1-dev, more detail, NON-COMMERCIAL licence only.
#   --fallback-dev    — if schnell runs out of retries, fall back to dev BUT rename the output with
#                       the suffix -DEV-NONCOMMERCIAL so it never slips into commercial assets.
#                       There is never a silent fallback.
set -u

# Detects the black image the API sometimes returns without an error (model filter or seed).
# 0 = valid image (or cannot be measured), 1 = black (mean grey < 0.02).
is_black() { # $1=png
  local m
  command -v magick >/dev/null 2>&1 || { echo "img-gen: warning: ImageMagick (magick) missing, black-image check skipped" >&2; return 0; }
  m=$(magick "$1" -colorspace Gray -format '%[fx:mean]' info: 2>/dev/null) || return 0
  [ -n "$m" ] || return 0
  awk -v m="$m" 'BEGIN{exit !(m < 0.02)}' && return 1
  return 0
}
msg_black() { echo "img-gen: black image (model filter or seed): change the seed or the prompt" >&2; }

if [ "${1:-}" = "--check" ]; then
  [ -f "${2:-}" ] || { echo "usage: img-gen.sh --check <image>" >&2; exit 2; }
  if is_black "$2"; then echo "OK: image has content"; exit 0; else msg_black; exit 1; fi
fi

PROMPT="${1:?usage: img-gen.sh \"prompt\" [out.png] [--model schnell|dev] [--seed N] [--size WxH] [--steps N] [--fallback-dev]}"
[ "$PROMPT" = "-" ] && PROMPT="$(cat)"
shift || true

OUT=""; SEED=""; W=1024; H=1024; STEPS=""; VARIANT="schnell"; FALLBACK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --seed) SEED="$2"; shift 2;;
    --size) W="${2%x*}"; H="${2#*x}"; shift 2;;
    --steps) STEPS="$2"; shift 2;;
    --model) VARIANT="$2"; shift 2;;
    --fallback-dev) FALLBACK=1; shift;;
    *) OUT="$1"; shift;;
  esac
done
[ -z "$OUT" ] && OUT="img-gen-$(date +%s).png"

if [ -z "${NVIDIA_API_KEY:-}" ] && [ -f "$HOME/.claude/.env" ]; then set -a; . "$HOME/.claude/.env"; set +a; fi
if [ -z "${NVIDIA_API_KEY:-}" ]; then
  echo "img-gen: set NVIDIA_API_KEY in your environment (or in ~/.claude/.env)" >&2; exit 2
fi

TMP="$(mktemp -t imggen)"
trap 'rm -f "$TMP"' EXIT

build_body() { # $1=variant — prints the JSON body
  local v="$1" steps="$STEPS" cfg
  if [ "$v" = "dev" ]; then cfg="3.5"; [ -z "$steps" ] && steps=25
  else cfg="0"; [ -z "$steps" ] && steps=4
    if [ "$steps" -gt 4 ] 2>/dev/null; then echo "img-gen: schnell accepts steps 1-4; capped to 4" >&2; steps=4; fi
  fi
  V_CFG="$cfg" V_STEPS="$steps" V_SEED="$SEED" V_W="$W" V_H="$H" python3 - "$PROMPT" <<'PY'
import json, os, sys
ALLOWED = [768, 832, 896, 960, 1024, 1088, 1152, 1216, 1280, 1344]
snap = lambda v: min(ALLOWED, key=lambda a: abs(a - int(v)))
w, h = snap(os.environ["V_W"]), snap(os.environ["V_H"])
if (w, h) != (int(os.environ["V_W"]), int(os.environ["V_H"])):
    sys.stderr.write(f"img-gen: size adjusted to {w}x{h} (valid FLUX set)\n")
b = {"prompt": sys.argv[1], "mode": "base", "cfg_scale": float(os.environ["V_CFG"]),
     "width": w, "height": h, "steps": int(os.environ["V_STEPS"])}
if os.environ.get("V_SEED"): b["seed"] = int(os.environ["V_SEED"])
print(json.dumps(b))
PY
}

call_api() { # $1=variant -> 0 if TMP holds a 200 response
  local v="$1"
  local url="https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-$v"
  local body code attempt
  body=$(build_body "$v") || return 1
  for attempt in 1 2 3; do
    code=$(curl -s --connect-timeout 15 --max-time 90 -o "$TMP" -w "%{http_code}" "$url" \
      -H "Authorization: Bearer $NVIDIA_API_KEY" -H "Content-Type: application/json" \
      -d "$body" 2>/dev/null)
    [ "$code" = "200" ] && return 0
    sleep $((attempt * 5))
  done
  if [ "$code" = "000" ]; then
    echo "img-gen: $v does not answer (HTTP 000 = saturated free endpoint). Retry later." >&2
  else
    echo "img-gen: $v failed with HTTP $code" >&2
    [ -s "$TMP" ] && { head -c 200 "$TMP" | sed -E 's/[A-Za-z0-9._-]{20,}/<redacted>/g' >&2; echo >&2; }
  fi
  return 1
}

if ! call_api "$VARIANT"; then
  if [ "$VARIANT" = "schnell" ] && [ "$FALLBACK" = "1" ]; then
    echo "img-gen: WARNING: falling back to dev (NON-COMMERCIAL licence only); output gets the suffix -DEV-NONCOMMERCIAL" >&2
    call_api dev || exit 1
    base="${OUT%.*}"; ext="${OUT##*.}"; [ "$base" = "$OUT" ] && ext="png"
    OUT="${base}-DEV-NONCOMMERCIAL.${ext}"
  else
    [ "$VARIANT" = "schnell" ] && echo "img-gen: deliberate alternative: --model dev (non-commercial only) or --fallback-dev" >&2
    exit 1
  fi
fi

# Decode and normalise to the extension's format (FLUX returns JPEG even when you ask for .png)
python3 - "$TMP" "$OUT" <<'PY'
import json, base64, sys, io, os
d = json.load(open(sys.argv[1]))
b64 = None
if d.get("artifacts"): b64 = d["artifacts"][0].get("base64")
elif d.get("image"): b64 = d["image"]
elif d.get("images"): b64 = d["images"][0]
if not b64:
    sys.stderr.write("img-gen: response without an image\n"); sys.exit(1)
if b64.startswith("data:"): b64 = b64.split(",", 1)[1]
raw = base64.b64decode(b64)
out = sys.argv[2]
ext = os.path.splitext(out)[1].lower()
fmt = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}.get(ext)
try:
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save(out, fmt or "PNG")
except Exception:
    open(out, "wb").write(raw)
PY
if ! is_black "$OUT"; then
  msg_black
  base="${OUT%.*}"; ext="${OUT##*.}"; [ "$base" = "$OUT" ] && ext="png"
  mv -f "$OUT" "${base}-BLACK.${ext}" 2>/dev/null
  exit 1
fi
echo "$OUT"
