#!/bin/zsh
# keyart.sh — key art measurements and composition (skill composing-steam-key-art). ImageMagick 7 (magick) only.
#   keyart.sh resource BEFORE.png NEW.png GEOM   A/B of the resource material's blow-out (GEOM = box of the main resource in the image at 960 width)
#   keyart.sh flat IMG                            neither black nor flat: stddev > 0.05 = OK
#   keyart.sh logo-bg IMG GEOM [LMIN]           area under the logo (GEOM in pixels of IMG): % of pixels lighter than the threshold
#                                                  LMIN = luminance of the logo's darkest color-stop (default 0.378 is a placeholder)
#   keyart.sh crop IMG GEOM OUTPUT              crop at 100 % (GEOM from framing.py: face_crop=... or box=...)
#   keyart.sh background SOURCE WxH OUTPUT [CROP]       background of a format, cropped without stretching (CROP = piece of the source)
#   keyart.sh map SOURCE WxH GEOM [CROP]        render box -> format coordinates (for AVOID)
#   [AVOID="box ..."] keyart.sh put BACKGROUND LOGO SIZE X Y OUTPUT [LEVEL] [SCRIM] [LMIN]   pastes the logo measuring contrast and that it does not cover faces
#   keyart.sh formats DIR                         checks the exact Steam sizes of each deliverable file
#   keyart.sh sheet OUTPUT IMG...                   contact sheet with the name of each file
set -u; export LC_ALL=C
cmd=${1:-}; (( $# )) && shift
case $cmd in
resource)
  for f in $1 $2; do
    s=$(magick "$f" -resize 960x -crop $3 +repage -colorspace HSL -channel G -separate -format "%[fx:round(100*mean)]" info:)
    c=$(magick "$f" -resize 960x -crop $3 +repage -colorspace HSL -channel B -separate -format "%[fx:round(1000*mean)/10]" -fx "u>0.70?1:0" info:)
    print "RESOURCE ${f:t} saturation=$s light=$c%"
  done ;;
flat)
  magick "$1" -resize 960x -format "FLAT ${1:t} mean=%[fx:mean] stddev=%[fx:standard_deviation] " info:
  d=$(magick "$1" -resize 960x -format "%[fx:standard_deviation]" info:)
  (( d > 0.05 )) && print "OK" || print "FAILS" ;;
logo-bg)
  lmin=${3:-0.378}
  t3=$(( (lmin + 0.05) / 3.0 - 0.05 )); t45=$(( (lmin + 0.05) / 4.5 - 0.05 ))
  base=(magick "$1" -crop $2 +repage -colorspace RGB -fx "0.2126*r+0.7152*g+0.0722*b")
  p3=$($base -fx "u>$t3?1:0" -format "%[fx:round(1000*mean)/10]" info:)
  p45=$($base -fx "u>$t45?1:0" -format "%[fx:round(1000*mean)/10]" info:)
  printf "LOGO_BG %s threshold_3:1=%.3f light=%s%% threshold_4.5:1=%.3f light=%s%%\n" ${1:t} $t3 $p3 $t45 $p45 ;;
crop)
  magick "$1" -crop $2 +repage "$3" && print "CROP $3" ;;
background)
  # background SOURCE WxH OUTPUT [CROP]: fills WxH without stretching (crops the excess); CROP = piece of the source to use first
  pre=(); [[ -n ${4:-} ]] && pre=(-crop $4 +repage)
  magick "$1" $pre -resize $2^ -gravity center -extent $2 "$3" && print "BACKGROUND $3 $2" ;;
map)
  # map SOURCE WxH GEOM [CROP]: turns a render box (e.g. box= or face_crop= from framing.py) into coordinates of the format made with "fondo"
  read Sw Sh <<< "$(magick identify -format '%w %h' "$1")"; cx=0; cy=0
  if [[ -n ${4:-} ]]; then Sw=${${4%%x*}}; Sh=${${4#*x}%%+*}; cx=${${4#*+}%%+*}; cy=${4##*+}; fi
  W=${2%x*}; H=${2#*x}; gw=${3%%x*}; gh=${${3#*x}%%+*}; gx=${${3#*+}%%+*}; gy=${3##*+}
  sc=$(( W / (Sw * 1.0) )); (( H / (Sh * 1.0) > sc )) && sc=$(( H / (Sh * 1.0) ))
  ox=$(( (Sw * sc - W) / 2 )); oy=$(( (Sh * sc - H) / 2 ))
  printf "%dx%d+%d+%d\n" $(( gw * sc )) $(( gh * sc )) $(( (gx - cx) * sc - ox )) $(( (gy - cy) * sc - oy )) ;;
put)
  # put BACKGROUND LOGO SIZE X Y OUTPUT [LEVEL] [SCRIM] [LMIN]: SIZE = 380x or x150; X/Y in px or c (centered)
  # measures the background under the logo box BEFORE pasting it; LEVEL 3 (large text) or 4.5 (letters < 24 px: small, 120x45)
  F=$1; L=$2; TAM=$3; X=$4; Y=$5; OUT=$6; NIV=${7:-3}; SCR=${8:-0}; LMIN=${9:-0.378}
  tmp=${OUT:r}_logo_tmp.png; magick "$L" -resize $TAM $tmp
  lw=$(magick identify -format %w $tmp); lh=$(magick identify -format %h $tmp)
  fw=$(magick identify -format %w "$F"); fh=$(magick identify -format %h "$F")
  [[ $X == c ]] && X=$(( (fw - lw) / 2 )); [[ $Y == c ]] && Y=$(( (fh - lh) / 2 ))
  base=$F
  if (( SCR > 0 )); then
    # scrim: blurred dark veil only behind the logo (box + 12 %); SCR = % of darkening (0-85), integer
    mx=$(( lw * 12 / 100 )); my=$(( lh * 12 / 100 )); bl=$(( (lw + lh) / 12 ))
    magick "$F" \( -size ${fw}x${fh} xc:white -fill "gray$(( 100 - SCR ))" -draw "rectangle $((X-mx)),$((Y-my)) $((X+lw+mx)),$((Y+lh+my))" -blur 0x$bl \) \
      -compose multiply -composite ${OUT:r}_scrim_tmp.png
    base=${OUT:r}_scrim_tmp.png
  fi
  # % of the LOGO AREA (alpha > 50 %) that falls on a background lighter than the threshold of the requested level
  t=$(( (LMIN + 0.05) / NIV - 0.05 ))
  num=$(magick \( $base -crop ${lw}x${lh}+$X+$Y +repage -colorspace RGB -fx "(0.2126*r+0.7152*g+0.0722*b)>$t?1:0" \) \
        \( $tmp -alpha extract -threshold 50% \) -compose multiply -composite -format "%[fx:mean]" info:)
  den=$(magick $tmp -alpha extract -threshold 50% -format "%[fx:mean]" info:)
  cl=$(( 100.0 * num / den )); cl=$(printf "%.1f" $cl)
  magick $base $tmp -geometry +$X+$Y -compose over -composite "$OUT"
  rm -f $tmp ${OUT:r}_scrim_tmp.png
  (( cl <= 10 )) && v=OK || v="FAILS:contrast (move the logo, darken that area in the scene or raise SCRIM)"
  # AVOID="WxH+X+Y ..." (lead face boxes in format coordinates, from "map"): the logo must not cover them
  for g in ${=AVOID:-}; do
    ew=${g%%x*}; eh=${${g#*x}%%+*}; ex=${${g#*+}%%+*}; ey=${g##*+}
    if (( X < ex + ew && ex < X + lw && Y < ey + eh && ey < Y + lh )); then v="$v FAILS:logo_covers_face($g)"; fi
  done
  print "PUT ${OUT:t} logo=${lw}x${lh}+$X+$Y level=$NIV:1 light=$cl% $v" ;;
formats)
  typeset -A T=(header 920x430 small 462x174 main 1232x706 vertical 748x896 library-600 600x900 hero 3840x1240 keyart 3840x2160)
  failures=0
  for k v in ${(kv)T}; do
    f=($1/$k-*.png(N))
    if (( ${#f} == 0 )); then print "FORMAT $k MISSING"; failures=$((failures+1)); continue; fi
    r=$(magick identify -format "%wx%h" $f[1])
    [[ $r == $v ]] && print "FORMAT $k $r OK" || { print "FORMAT $k $r FAILS (must be $v)"; failures=$((failures+1)); }
  done
  l=($1/library-logo*.png(N))
  if (( ${#l} )); then
    read op lw lh <<< "$(magick identify -format '%[opaque] %w %h' $l[1])"
    if [[ $op == False ]] && (( lw == 1280 || lh == 720 )); then print "FORMAT library-logo ${lw}x${lh} transparent OK"
    else print "FORMAT library-logo ${lw}x${lh} opaque=$op FAILS (with transparency and 1280 wide or 720 high)"; failures=$((failures+1)); fi
  else print "FORMAT library-logo MISSING"; failures=$((failures+1)); fi
  fp=($1/page-background-*.png(N))
  if (( ${#fp} )); then r=$(magick identify -format "%wx%h" $fp[1]); [[ $r == 1438x810 ]] && print "FORMAT page-background $r OK" || { print "FORMAT page-background $r FAILS (must be 1438x810)"; failures=$((failures+1)); }
  else print "FORMAT page-background optional, not present"; fi
  print "FORMATS_END failures=$failures" ;;
sheet)
  O=$1; shift
  magick montage -label '%f' "$@" -tile 3x -geometry '600x600>+12+12' -background '#222' -fill '#eee' miff:- | magick - -alpha off -depth 8 $O && print "SHEET $O" ;;
*)
  sed -n '2,12p' $0 ;;
esac
