# تسليم إلى Opus 5.5 (T1): إدخال خط عربي في أفلام Flash للعبة (gameswf)

**السبب:** صيغة `.gsc` غير موثّقة، وآلية اختيار الخطوط غامضة (خطوط مدمجة في كل swf + أفلام خطوط احتياطية). ليس فشل محاولات، بل صيغة مجهولة وفق T1.
**بعد الحل:** يسجّل Opus القرار (`l10n_ws.py decision`) ويقترح الرجوع إلى Sonnet 5.5.

## المطلوب بالضبط
1. فهم كيف يختار المشغّل الخط لكل حقل نص، وهل يكفي إضافة حروف عربية لخطوط `DefineFont2` داخل الـswf، وأين.
2. تحديد وظيفة `*.swf.gsc` وهل يمكن تجاوزها (حذف/إعادة تسمية) فيُعاد توليد الحروف وقت التشغيل، أم يجب إعادة بنائها. إن لزم فك الصيغة فليُوثَّق.
3. كتابة أداة `tools/swf_font_inject.py`: تضيف حروف عربية (الأشكال FE70–FEFF + الترقيم + الأرقام عند الحاجة) من TTF مرخّص إلى خطوط swf، تحفظ كل بايت آخر دون تغيير، وتتحقق بـroundtrip (قبل الإضافة: نفس الملف بلا تعديل = مطابق).
4. إثبات النتيجة داخل اللعبة بلقطة على قائمة اللعبة الرئيسية (T01 مثبّتة حالياً).

## الحقائق المثبتة (بأدلة)
- المشغّل: **gameswf** (لا Scaleform). دليل: السلسلة `gameswf::fontlib::save_cached_font_data(): problem writing to output stream!` داخل `Build/Final/BioshockHD.exe`.
- اللعبة (Steam 409710، build 27327739، إصدار 1.0.29852 في القائمة)، المسار: `~/.local/share/Steam/steamapps/common/BioShock Remastered`، تعمل عبر Proton.
- أفلام الواجهة: `ContentBaked/pc/FlashMovies/*.swf` (48 ملفاً، أغلبها FWS غير مضغوط، بعضها ضخم مثل `pausePC.swf` 38 ميجا و`sharedlibrary.swf` 76 ميجا).
- كل `.swf` له `.swf.gsc` بالاسم نفسه. الرأس: `67 73 63 04 | 07 00 00 02 | 00 02 00 00 | ...` أي `"gsc"` ثم `0x04`، ومعظمه أصفار. حجمه يتناسب مع الخطوط: `fonts.swf` 221 كيلو ← gsc 1.9 ميجا، و`fonts_CHN.swf` 3.4 ميجا ← 30.8 ميجا. الأفلام بلا خطوط (CreditsContainer مثلاً) gsc صغير جداً (10 بايت).
- `Gui.ini` (داخل `ConfigINI.IBF`، أعلى الملف) يسرد `MovieName=Fonts` ثم `Fonts_JPN` و`Fonts_CHN` و`Fonts_CHT` و`Fonts_KOR`، بتعليق «Add the Fonts swf after pause to be read». وأقسام `[Fonts]`… تحدد `Filename=..\FlashMovies\Fonts.swf` وغيره. اختيار الملف حسب اللغة داخل الكود، ولم يُفحص.
- الخطوط مدمجة بنفس الأسماء في ملفات متعددة وبأجزاء من الحروف:
  - `fonts.swf`: LHF Bell Boy (625 glyph)، Century Gothic ×2 (624)، Anastasia ×2 (225)، BSG_Gothic (624).
  - `pausePC.swf`: BSG_Gothic_bold (520)، Century Gothic (238)، LHF Bell Boy (372)، Anastasia (220)، وحقول النص تشير إليها بالمعرّف مباشرة (Anastasia ×413، LHF Bell Boy ×353، Century Gothic ×207).
  - `sharedlibrary.swf`: Century Gothic (624)، BSG_Gothic_bold (51).
  - `fonts_JPN/KOR/CHN.swf`: خطوط CJK كبيرة (7611–14152 glyph) مع BSG_Gothic وCentury Gothic بـ115–373 glyph.
- ترميز الخطوط: `DefineFont2` بـ`flags=0x8c` (layout + wide offsets + wide codes). **كل الخطوط: صفر حروف عربية** (فحص بجدول الرموز الصحيح، الأداة `tools/swf_fonts.py`).
- ملاحظة: إزاحة جدول الرموز في DefineFont2 تُحسب من بداية جدول الإزاحات (وقعت في خطأ عند أول تحليل وأُصلح).

## نتيجة الاختبار T01 (لقطة `08_qa/shots/t01_v2_mainmenu_boxes.webp`)
- ثبّتُّ `Localizedint.lbf` معدّلاً (14 نصاً، الجداول في `08_qa/render_tests/t01_keys.csv`)، فظهرت عناصر القائمة الرئيسية: `[T01] ▯▯ ▯▯▯▯ ▯▯▯▯▯ 123 (TEST)` إلخ.
- عدد المربعات = عدد الحروف العربية (الملف يُقرأ UTF-16 سليماً)، لكن بلا حروف في الخط.
- النص يُرسم يساراً ليميناً بترتيب منطقي بلا bidi (الوسم `[T01]` في أول السطر). الأحرف اللاتينية تظهر كبيرة (`test`→`TEST`).
- التشكيل: غير مؤكد بعد (المربعات تخفيه). الوضع المؤقت `visual` (تشكيل مسبق + قلب).
- النصوص المحقونة تظهر في الخط الذي تستخدمه عناصر القائمة (يبدو LHF Bell Boy أو Anastasia: غير مثبت أيهما).

## أدوات وأماكن في المشروع
- `tools/lbf_tool.py` (lbf: export/import/roundtrip، يعمل)، `tools/swf_fonts.py` (قائمة خطوط swf)، `tools/vendor/game-arabization/` (ar_shape، font_check، font_add_presforms، font_merge، charset_remap).
- تثبيت/استعادة الاختبار: `08_qa/render_tests/t01_install.sh` / `t01_restore.sh` (يتحقق من SHA256).
- لا تلمس مجلد اللعبة إلا بعد نسخ احتياطي بـ`l10n_ws.py snapshot` واختبار الاستعادة. الاختبار داخل اللعبة يتم عند المستخدم (لقطة منه).

## قرارات المستخدم
- فصحى مبسّطة، نطاق كامل (واجهة، حوار، صور، كتسينات)، الأسماء بحروف عربية، لا لعب أونلاين ولا كسر حماية.
- لا توزيع لملفات اللعبة: الباتش ملفات فروقات فقط.

## أفكار للتجربة (غير مجرّبة)
- إعادة تسمية `fonts.swf.gsc` (أو gsc الملف المعدّل) ومراقبة هل يولّد المشغّل الحروف وقت التشغيل أم يتعطل النص.
- تجربة أصغر ما يمكن أولاً: خط واحد في `fonts.swf` بحروف عربية قليلة، ثم اختبار ظهورها في القائمة.
- فحص الكود (`BioshockHD.exe`) عن اختيار `Fonts_*.swf` حسب اللغة، وهل يمكن الاعتماد على `Fonts.swf` الإنجليزي فقط.
