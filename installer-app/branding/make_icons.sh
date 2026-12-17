#!/usr/bin/env bash
# يعيد توليد كل الأيقونات من icon.svg و icon-small.svg. المتطلب: ImageMagick (magick) مع librsvg.
# الاستعمال:  bash branding/make_icons.sh
set -euo pipefail
cd "$(dirname "$0")"
OUT=../src-tauri/icons
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$OUT"
# $1=مصدر svg  $2=الحجم المطلوب. يُرسم بأربعة أضعاف ثم يُصغَّر لنعومة الحواف.
r() { magick -background none -density 384 "$1" -resize "$(( $2 * 4 ))x$(( $2 * 4 ))" \
        -filter Lanczos -resize "${2}x${2}" -strip "PNG32:$3"; }

for s in 16 24 32 48; do r icon-small.svg $s "$T/$s.png"; done   # الأحجام الصغيرة: نسخة مبسّطة
for s in 64 128 256 512 1024; do r icon.svg $s "$T/$s.png"; done  # الكبيرة: النسخة الغنية

cp "$T/1024.png" "$OUT/icon.png"
cp "$T/32.png"   "$OUT/32x32.png"
cp "$T/128.png"  "$OUT/128x128.png"
cp "$T/256.png"  "$OUT/128x128@2x.png"
cp "$T/256.png"  bioshock-arabic-installer.png
magick "$T/16.png" "$T/24.png" "$T/32.png" "$T/48.png" "$T/64.png" "$T/128.png" "$T/256.png" "$OUT/icon.ico"
echo "تم: $OUT/{icon.ico,icon.png,32x32.png,128x128.png,128x128@2x.png} + bioshock-arabic-installer.png"
