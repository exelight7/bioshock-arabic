# برومت المشروع (brief) — BioShock Remastered عربي

**الحالة: بانتظار اعتماد المستخدم** (لا يبدأ أي استخراج أو ترجمة قبل ذلك)

## المعطيات (من إجابات المستخدم)
- اللعبة: BioShock Remastered (Steam appid 409710، build 27327739)، نسخة المستخدم الشخصية، لعب فردي فقط.
- المجلد: `~/.local/share/Steam/steamapps/common/BioShock Remastered` (لا يُعدَّل أبداً؛ البناء في `06_build`/`07_patch`).
- لغة المصدر: الإنجليزية (`Localizedint.lbf`). الهدف: عربية فصحى مبسّطة.
- النطاق: كل شيء: واجهة وقوائم ومهام وعناصر، حوار وترجمة نصية للصوت، صور وكتسينات.
- الأسماء والمصطلحات: تُعرَّب كلها بحروف عربية (Rapture ← رابتشر، Plasmids ← بلازميدات، ADAM ← آدم، EVE ← إيف ... تُثبَّت في `03_translation/glossary.csv` قبل الترجمة).

## ما اكتُشف (بدليل)
- `ContentBaked/pc/Localized{int,fra,deu,esp,ita,jpn,kor,chn,cht}.lbf`: حاوية غير مشفرة: `[u8 طول الاسم][اسم UTF-16][u32 حجم][نص INI]`. تحليلها يغطي الملف بالكامل وإعادة التجميع مطابقة بايت ببايت (int، fra، jpn).
- الإنجليزي فيه 35 مدخلاً (Gui.int، ShockGame.int، ShockDesignerClasses.int، Manual.int، Engine.int، أسماء المراحل ...)؛ الفرنسي والياباني 108، فقد يكون جزء من النص (ترجمة صوتية؟) في ملفات أخرى: **مفتوح، يحتاج فحصاً**.
- الواجهة Scaleform Flash: `ContentBaked/pc/FlashMovies/*.swf(.gsc)` وفيها `fonts_CHN/CHT/JPN/KOR.swf` ← الخط العربي سيدخل عبر swf الخطوط.
- أخرى: `ConfigINI.IBF`، `BulkContent/*.blk`، `Maps/*.bsm`، `BinkMovies/*.bik`.

## المخاطر المتوقعة
1. المحرك Unreal 2.5 معدَّل بلا تشكيل عربي ولا RTL على الأرجح ← وضع `visual` + خط فيه presentation forms (يُحسم بـT01 من داخل اللعبة).
2. الخط داخل swf (Scaleform) ← قد يحتاج أداة swf، وهذا قد يستدعي Opus 5.5 (T1) إن ظهر تشفير/ضغط `.gsc` غير معروف.
3. الكتسينات `.bik` وصور swf ← مرحلة لاحقة.
4. التشغيل عبر Proton: أي اختبار داخل اللعبة يتم من جهازك، وأنت من يرسل اللقطات.

## الخطوات التالية بعد الاعتماد
1. استخراج كل نصوص `Localizedint.lbf` إلى `03_translation/` وroundtrip.
2. فحص مصدر بقية النصوص (حوار/ترجمة صوتية) في `.bsm` و`.blk` و`ConfigINI.IBF`.
3. T01 اختبار عرض سطر واحد داخل اللعبة ← قرار العرض.
4. المسرد ← T2 تحويل الترجمة إلى Haiku 5.5.
