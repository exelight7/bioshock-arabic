# تعريب BioShock Remastered (Steam 409710)

مشروع تعريب عربي للعبة BioShock Remastered: جداول الترجمة، المسرد، أدوات الاستخراج والبناء، الخطوط المفتوحة الرخصة، ومثبّت الباتش. منظَّم حسب معيار L10N-STD 1.0.

## الحالة

- الإصدار: **v1.0.0**
- نسبة الترجمة: **98.1%** (10392 من 10591 صفاً؛ `int_strings.csv` 97.6% و`world_strings.csv` 100%)
- اللعبة المدعومة: **Steam 409710، build 27327739**، للعب الفردي فقط
- المثبّت على لينكس (Steam/Proton) مجرَّب؛ **مثبّت PowerShell (`install.ps1`) لم يُجرَّب بعد**
- ما زال مفتوحاً: تأكيد نصوص T16 ومشهد الطائرة وأفلام البلازميد داخل اللعبة (انظر `STATUS.md`)

## التنزيل والتثبيت

الباتش الكامل (النصوص والخط و17 فيلماً مترجماً، نحو 858MB) في صفحة الإصدارات: **[v1.0.0](https://github.com/exelight7/bioshock-arabic/releases/tag/v1.0.0)**، ملف `BioShock_Arabic_v1.0.0.zip`.

1. أغلق اللعبة وفك الضغط.
2. على ويندوز: `install.ps1` بزر الفأرة الأيمن ثم Run with PowerShell (لم يُجرَّب بعد). وعلى أي نظام فيه بايثون: `python install.py "مسار اللعبة"`.
3. يتحقق المثبّت من نسخة اللعبة، ويحفظ نسخة احتياطية في `_arabic_patch_backup` داخل مجلد اللعبة. الإزالة: `uninstall.py` أو `uninstall.ps1`.

الباتش يعمل **فقط** مع Steam 409710، build 27327739. اللعبة غير مرفقة ويلزمك امتلاكها.

## ما يحويه المستودع من اللعبة

- ملفات معدّلة من اللعبة: `release/v1.0.0/` فيه `Localizedint.lbf` المعدّل و`fonts.swf` المعدّل، والأفلام المعدّلة في ملف الإصدار فقط (حجمها يتجاوز حد git).
- جداول الترجمة تحوي النص الإنجليزي الأصلي (عمود `source`) بجانب العربي (عمود `target`)، وهو نص اللعبة.
- BioShock وحقوقها لأصحابها، ونشر ملفات معدّلة منها قرار المالك وعلى مسؤوليته. إن طلب أصحاب الحقوق إزالتها فستُزال.
- إعادة البناء من المصدر تتطلب نسختك الأصلية من اللعبة (تُوضع في `01_original/` محلياً، وهو خارج git).

## برنامج التثبيت (قيد التطوير)

`installer-app/` تطبيق Tauri (Rust) بواجهة منارة ثلاثية الأبعاد: يكتشف مجلد Steam ويثبّت التعريب ويزيله بالتحقق نفسه. ملف ويندوز الجاهز `BioShock_Arabic_Installer_win64.exe` في صفحة الإصدار، وتُبنى نسخته من الكود بمسار [Build Windows exe](.github/workflows/build-windows.yml). ضعه داخل مجلد `BioShock_Arabic_v1.0.0` بعد فك الـzip ثم شغّله. **غير موقّع** (ستظهر SmartScreen: More info ثم Run anyway)، **ولم تُجرَّب واجهته على ويندوز بعد**: المحرك اجتاز اختباراته على ويندوز في GitHub Actions، والواجهة جُرّبت على لينكس وعلى لعبة وهمية فقط. التفاصيل في `installer-app/README.md`.

## محتويات المجلدات

| المسار | المحتوى |
|---|---|
| `STATUS.md` | الحالة الحالية والحقائق التقنية الموثقة والمفتوح |
| `project.json` | وصف المشروع (اللعبة، اللغات، قرار العرض، الجداول) |
| `00_admin/` | القرارات (`DECISIONS.md`)، السجل، يوميات العمل، ملفات الجلسات والتعليمات |
| `03_translation/` | `tables/` جداول الترجمة، `glossary.csv` المسرد (121 مصطلحاً)، `puns.csv` التلاعب اللفظي، `batches/` دفعات الترجمة، `review/` المراجعة (المصطلحات والحوار)، `tm/` ذاكرة الترجمة |
| `04_fonts/` | `src/` الخطوط المصدرية مع ترخيص كل خط (الخطوط المرشّحة في `src/candidates/`) |
| `licenses/` | تراخيص خطوط الإصدار: Alexandria وFirjar (SIL OFL 1.1) وDroid Kufi (Apache 2.0) |
| `tools/` | أدوات المشروع: `lbf_tool.py` (استخراج/استيراد النصوص)، `build_text.py` (بناء النص)، `swf_font_inject.py` (إلحاق الحروف العربية بخطوط SWF)، `l10n_ws.py` (إدارة المشروع)، `bink_frames/` (سكربتات أفلام Bink والترجمة المحروقة)، `vendor/` (نسخة مثبتة من سكربتات skill التعريب) |
| `installer/` | سكربتات التثبيت والإزالة (`install.py/.ps1` و`uninstall.py/.ps1`) و`manifest.json` (بصمات SHA-256) و`README_AR.txt`؛ وتحتاج مجلد `files/` الموجود في ملف الإصدار |
| `release/v1.0.0/` | الملفان الصغيران المعدّلان (`Localizedint.lbf` و`fonts.swf`) و`manifest.json` |
| `installer-app/` | تطبيق التثبيت Tauri (مصدر Rust وواجهة HTML/WebGL) ومسودة مسار بناء ويندوز في `ci/` |

بعض سكربتات `tools/bink_frames/` فيها مسارات مطلقة من جهاز المطوّر، وهي سجل عمل لا أدوات جاهزة للتشغيل.

## خريطة النصوص

- المحرك: Unreal 2.5 معدّل (`BioshockHD.exe`)، والواجهة Scaleform Flash (`FlashMovies/*.swf`)
- مكان النص: `ContentBaked/pc/Localizedint.lbf` (35 ملف `.int`)
- قرار العرض: `visual` (تشكيل مسبق + قلب، واللف قبل القلب)، والخط يُلحق بـ`Fonts.swf`

## أوامر المشروع

(من المشروع الأصلي؛ بعضها يحتاج المجلدات المستبعدة من هذا المستودع.)

ابدأ بقراءة: `STATUS.md` ← `00_admin/DECISIONS.md` ← `03_translation/glossary.csv` ← ملف جلستك في `00_admin/sessions/`.

| أبي... | الأمر |
|---|---|
| أشوف التقدم | `python tools/l10n_ws.py status` |
| أفحص التنظيم | `python tools/l10n_ws.py check` |
| أبني كل شيء من الأصل | `python tools/l10n_ws.py build` |
| أعرف هل المسار لي | `python tools/l10n_ws.py owner <path> --role <role>` |
| آخذ نسخة أصلية من اللعبة | `python tools/l10n_ws.py snapshot --from "<game>" --version <ver> <files>` |
| نسخة أمان قبل تعديل | `python tools/l10n_ws.py backup <files> --step <name>` |
| أسجل قرارا | `python tools/l10n_ws.py decision "..." --why "..."` |
| أسلم المشروع لجهاز/جلسة | `python tools/l10n_ws.py pack` |
| أتأكد إن الأدوات والـskills متزامنة | `python tools/l10n_ws.py sync` |

## التراخيص

- الخطوط: Alexandria وFirjar تحت SIL OFL 1.1، وDroid Kufi تحت Apache 2.0 (النصوص في `licenses/` وبجانب كل خط في `04_fonts/src/`)
- لم يُحدَّد ترخيص لشيفرة المشروع ولا للترجمة بعد
- BioShock علامة وملكية أصحابها؛ المشروع غير رسمي ولا يرتبط بهم
