#!/usr/bin/env bash
# Rebuild every Arabic font candidate, inject into copies of the original fonts.swf, draw previews.
# Run from the project root:  bash 04_fonts/build/candidates/build.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
S=04_fonts/src/candidates B=04_fonts/build/candidates V=04_fonts/research/previews
ORIG=01_original/steam-27327739/ContentBaked/pc/FlashMovies/fonts.swf REF=06_build/t03/fonts.swf
CODES=060C,061B,061F,0621-0652,FB56,FB6A,FB7A,FB8A,FB8E,FB92,FBFC,FE70-FEFC
PF=tools/vendor/game-arabization/font_add_presforms.py INJ=tools/swf_font_inject.py
# _shim/uharfbuzz.py: stand-in over the system libharfbuzz (no pip install); only for font_add_presforms
# (fontTools would otherwise try to use it as its GSUB repacker and fail)
mkdir -p $B/static $B/swf $V

# 1) static instances of the variable fonts
inst() { python3 -P -m fontTools.varLib.instancer "$1" "${@:3}" -o "$2" -q; }
inst "$S/Kufam[wght].ttf"            $B/static/Kufam-900.ttf      wght=900
inst "$S/Alexandria[wght].ttf"       $B/static/Alexandria-400.ttf wght=400
inst "$S/Alexandria[wght].ttf"       $B/static/Alexandria-700.ttf wght=700
inst "$S/ReadexPro[HEXP,wght].ttf"   $B/static/ReadexPro-400.ttf  wght=400 HEXP=0
inst "$S/ReadexPro[HEXP,wght].ttf"   $B/static/ReadexPro-700.ttf  wght=700 HEXP=0

# 2) presentation forms (FE70-FEFC...) from each font's own GSUB + -BSAR family name
pf() { PYTHONPATH=$B/_shim python3 -P $PF "$1" "$2" --rename "$3"; }
pf $S/FirjarCondensed-ExtraBold.ttf $B/FirjarCondensed-ExtraBold-BSAR.ttf FirjarCondensed-BSAR
pf $S/Lalezar-Regular.ttf           $B/Lalezar-BSAR.ttf                   Lalezar-BSAR
pf $B/static/Kufam-900.ttf          $B/Kufam-900-BSAR.ttf                 Kufam-BSAR
pf $S/FirjarExpanded-ExtraBold.ttf  $B/FirjarExpanded-ExtraBold-BSAR.ttf  FirjarExpanded-BSAR
pf $B/static/Alexandria-400.ttf     $B/Alexandria-400-BSAR.ttf            Alexandria-BSAR
pf $B/static/Alexandria-700.ttf     $B/Alexandria-700-BSAR.ttf            Alexandria-BSAR
pf $B/static/ReadexPro-400.ttf      $B/ReadexPro-400-BSAR.ttf             ReadexPro-BSAR
pf $B/static/ReadexPro-700.ttf      $B/ReadexPro-700-BSAR.ttf             ReadexPro-BSAR

# 3) inject into copies of the ORIGINAL fonts.swf, only the fonts of the target style
inj() { out=$1; shift; python3 -P $INJ inject $ORIG $B/swf/$out --codes $CODES --merge-overlaps "$@"; }
inj Anastasia_FirjarCondensed.swf --ttf $B/FirjarCondensed-ExtraBold-BSAR.ttf --font Anastasia
inj Anastasia_Lalezar.swf         --ttf $B/Lalezar-BSAR.ttf                   --font Anastasia
inj LHFBellBoy_Kufam900.swf       --ttf $B/Kufam-900-BSAR.ttf                 --font 'LHF Bell Boy'
inj LHFBellBoy_FirjarExpanded.swf --ttf $B/FirjarExpanded-ExtraBold-BSAR.ttf  --font 'LHF Bell Boy'
inj CenturyGothic_Alexandria.swf  --ttf $B/Alexandria-400-BSAR.ttf --ttf-bold $B/Alexandria-700-BSAR.ttf \
    --font 'Century Gothic' --font BSG_Gothic
inj CenturyGothic_ReadexPro.swf   --ttf $B/ReadexPro-400-BSAR.ttf  --ttf-bold $B/ReadexPro-700-BSAR.ttf \
    --font 'Century Gothic' --font BSG_Gothic

# 4) previews from the SWF glyphs themselves
vis() { python3 -P tools/vendor/game-arabization/ar_shape.py --mode visual "$1"; }
col() { python3 -P -c "import csv,sys;print(next(r['visual'] for r in csv.DictReader(open('08_qa/render_tests/pack.csv',encoding='utf-8-sig')) if r['id']==sys.argv[1]))" "$1"; }
MENU="$(vis 'لعبة جديدة')   $(vis 'تحميل لعبة')   $(vis 'الإعدادات')"
MENU2="$(vis 'المتحف')   $(vis 'محتوى إضافي')   $(vis 'خروج')"
SENT="$(vis 'هل لك أن تتفضّل؟ رابتشر 1959')" T01="$(col T01)" T05="$(col T05)"
prev() {  # swf font out [size]
  python3 -P $INJ preview "$1" --font "$2" --size "${4:-56}" "${@:5}" -o "$3" \
    --text 'NEW GAME  LOAD GAME  OPTIONS  EXIT' --text "$MENU" --text "$MENU2" \
    --text "$SENT" --text "$T01" --text "$T05"
}
prev $B/swf/Anastasia_FirjarCondensed.swf  Anastasia        $V/Anastasia_FirjarCondensed.png
prev $B/swf/Anastasia_Lalezar.swf          Anastasia        $V/Anastasia_Lalezar.png
prev $REF                                  Anastasia        $V/Anastasia_DroidKufi.png
prev $B/swf/LHFBellBoy_Kufam900.swf        'LHF Bell Boy'   $V/LHFBellBoy_Kufam900.png
prev $B/swf/LHFBellBoy_FirjarExpanded.swf  'LHF Bell Boy'   $V/LHFBellBoy_FirjarExpanded.png
prev $REF                                  'LHF Bell Boy'   $V/LHFBellBoy_DroidKufi.png
for f in Alexandria ReadexPro; do
  prev $B/swf/CenturyGothic_$f.swf 'Century Gothic' $V/CenturyGothic_$f.png
  prev $B/swf/CenturyGothic_$f.swf 'Century Gothic' $V/CenturyGothic_${f}_19px.png 19 --ss 4
  prev $B/swf/CenturyGothic_$f.swf BSG_Gothic       $V/BSGGothic_$f.png
  prev $B/swf/CenturyGothic_$f.swf BSG_Gothic       $V/BSGGothic_${f}_19px.png 19 --ss 4
done
prev $REF 'Century Gothic' $V/CenturyGothic_DroidKufi.png
prev $REF 'Century Gothic' $V/CenturyGothic_DroidKufi_19px.png 19 --ss 4
prev $REF BSG_Gothic       $V/BSGGothic_DroidKufi.png
prev $REF BSG_Gothic       $V/BSGGothic_DroidKufi_19px.png 19 --ss 4
