# هوية التطبيق (الأيقونة)

أيقونة منارة ليلية: خلفية أزرق فحمي، ضوء المصباح الكهرماني هو النقطة الوحيدة الساطعة.

- `icon.svg` المصدر الأصلي (نسخة غنية للأحجام ≥ 64).
- `icon-small.svg` نسخة مبسّطة وأعرض للأحجام ≤ 48 (16 و24 و32 و48).

## التوليد

يلزم ImageMagick فقط (مع librsvg، وهو الافتراضي). من مجلد `app`:

```
bash branding/make_icons.sh
```

يولّد في `src-tauri/icons/`: `icon.ico` (16، 24، 32، 48، 64، 128، 256) و`icon.png` (1024) و`32x32.png` و`128x128.png` و`128x128@2x.png`، ويولّد `branding/bioshock-arabic-installer.png` (256).
للتحقق: `magick identify src-tauri/icons/icon.ico`

## التثبيت على لينكس

```
mkdir -p ~/.local/share/applications ~/.local/share/icons
cp branding/bioshock-arabic-installer.desktop ~/.local/share/applications/
cp branding/bioshock-arabic-installer.png ~/.local/share/icons/
update-desktop-database ~/.local/share/applications 2>/dev/null || true
```

يجب أن يكون الملف التنفيذي `bioshock-arabic-installer` في `PATH` (مثلاً `~/.local/bin`) ليعمل `Exec`.
