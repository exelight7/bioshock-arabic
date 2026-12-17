# حلول الخطوط المرشحة: البناء والحقن والمعاينات

**الكاتب:** وكيل الحلول · **التاريخ:** 2026-12-12 · **النطاق:** هندسي فقط. لا حكم هنا على الجمال.

إعادة بناء كل شيء بأمر واحد من جذر المشروع (مدته نحو 20 ثانية):

```bash
bash 04_fonts/build/candidates/build.sh
```

السكربت `04_fonts/build/candidates/build.sh` هو المصدر الدقيق لكل الأوامر، ونسختها المفصّلة في القسم 5.

## 1. الخلاصة

| النمط (الاسم في fonts.swf) | المرشح | الحالة التقنية | swf الناتج |
|---|---|---|---|
| Anastasia (id 7 عادي، id 11 عريض) | Firjar Condensed ExtraBold | جاهز | `04_fonts/build/candidates/swf/Anastasia_FirjarCondensed.swf` |
| Anastasia | Lalezar | جاهز، مع ملاحظتين (عمق النزول، موضع الحركات) | `04_fonts/build/candidates/swf/Anastasia_Lalezar.swf` |
| LHF Bell Boy (id 1) | Kufam 900 | جاهز بعد إصلاح التداخل (`--merge-overlaps`) | `04_fonts/build/candidates/swf/LHFBellBoy_Kufam900.swf` |
| LHF Bell Boy | Firjar Expanded ExtraBold | جاهز | `04_fonts/build/candidates/swf/LHFBellBoy_FirjarExpanded.swf` |
| Century Gothic (id 3 عريض، id 5 عادي) + BSG_Gothic (id 9) | Alexandria 400/700 | جاهز بعد إصلاح التداخل | `04_fonts/build/candidates/swf/CenturyGothic_Alexandria.swf` |
| Century Gothic + BSG_Gothic | Readex Pro 400/700 | جاهز بعد إصلاح التداخل، وفيه نقص في الحروف الفارسية (غير مستعملة) | `04_fonts/build/candidates/swf/CenturyGothic_ReadexPro.swf` |

حُقن كل مرشح في نسخة مستقلة من الأصل `01_original/.../FlashMovies/fonts.swf`، ولم يمسّ إلا خطوط نمطه (`--font`). أما الخطوط الأخرى في الملف نفسه فبقيت بلا أي حرف عربي (`arabic=0` في `inspect`).

## 2. جدول المرشحين

الرموز المطلوبة: `060C,061B,061F,0621-0652,FB56,FB6A,FB7A,FB8A,FB8E,FB92,FBFC,FE70-FEFC`، وفيها 200 رمز معرَّف في يونيكود. أما FE75 فداخل المدى لكنه غير معرَّف، ولهذا تعدّه الأداة في «not in TTF» زيادةً بواحد.

| المرشح | الملف المبني (TTF) | الوزن | أشكال العرض FE70–FEFC | الناقص من الرموز الـ200 | القياس (auto) | التداخل المدموج | المعاينات |
|---|---|---|---|---|---|---|---|
| Firjar Condensed | `04_fonts/build/candidates/FirjarCondensed-ExtraBold-BSAR.ttf` | ExtraBold ‏(800، ملف ثابت) | **أضيفت**: لم يكن فيه منها شيء، وأضيف 187 (منها 70 مركّبة) | 20: ‏063B–063F، وFE70–FE74، وFE76–FE7F | 1.1953 (عادي)، 1.2031 (عريض) | 0 | `previews/Anastasia_FirjarCondensed.png` |
| Lalezar | `04_fonts/build/candidates/Lalezar-BSAR.ttf` | Regular ‏(400) | **جزئية**: كان فيه 124 وأضيف 55 (منها 2 مركّبة). الأشكال المنفردة كانت ناقصة | 20 (كما سبق) | 1.3516 / 1.3604 | 0 | `previews/Anastasia_Lalezar.png` |
| Kufam | `04_fonts/build/candidates/Kufam-900-BSAR.ttf` (من `static/Kufam-900.ttf`) | wght=900 | **جزئية**: كان فيه 46 وأضيف 204 (منها 68 مركّبة) | 8: ‏FE70 FE72 FE74 FE76 FE78 FE7A FE7C FE7E | 0.7882 | 179 من 192 حرفاً | `previews/LHFBellBoy_Kufam900.png` |
| Firjar Expanded | `04_fonts/build/candidates/FirjarExpanded-ExtraBold-BSAR.ttf` | ExtraBold ‏(800) | **أضيفت**: 187 (منها 70 مركّبة) | 20 | 0.9359 | 0 | `previews/LHFBellBoy_FirjarExpanded.png` |
| Alexandria | `04_fonts/build/candidates/Alexandria-400-BSAR.ttf` + `Alexandria-700-BSAR.ttf` | wght=400 / 700 | **جزئية**: كان فيه 123 وأضيف 54 (منها 2 مركّبة) في كل وزن | 20 | 0.8963 (عادي وBSG)، 0.8487 (عريض) | 144 في كل خط من الثلاثة | `previews/CenturyGothic_Alexandria.png` (العريض)، `previews/BSGGothic_Alexandria.png` (العادي)، `previews/CenturyGothic_Alexandria_19px.png`، `previews/BSGGothic_Alexandria_19px.png` |
| Readex Pro | `04_fonts/build/candidates/ReadexPro-400-BSAR.ttf` + `ReadexPro-700-BSAR.ttf` | wght=400 / 700، ‏HEXP=0 | **أضيفت**: لم يكن فيه منها شيء، وأضيف 135 (منها 50 مركّبة) | 26: الـ20 السابقة، و**FB56 FB7A FB8A FB8E FB92 FBFC**، لأن الخط بلا حروف فارسية أصلاً (067E 0686 0698 06A9 06AF 06CC) | 0.9932 للجميع | 116 (عادي وBSG)، 121 (عريض) | `previews/CenturyGothic_ReadexPro.png`، `previews/BSGGothic_ReadexPro.png`، `previews/CenturyGothic_ReadexPro_19px.png`، `previews/BSGGothic_ReadexPro_19px.png` |
| المرجع Droid Kufi (للمقارنة) | `06_build/t03/fonts.swf` | — | — | 12: ‏063B–063F، وFE71 FE73 FE77 FE79 FE7B FE7D FE7F | — | — | `previews/*_DroidKufi.png` و`*_DroidKufi_19px.png` |

المسارات `previews/...` نسبية إلى `04_fonts/research/`.

**هل يضر الناقص؟** لا، لثلاثة أسباب:
- الرموز 063B–063F حروف موسّعة نادرة، وهي ناقصة في المرجع المقبول أيضاً.
- الرموز FE70–FE7F هي الأشكال المستقلة للحركات. `ar_shape.py` لا يولّدها، بل يُبقي الحركات 064B–0652 كما هي، وهذه موجودة في كل المرشحين بعرض تقدّم 0.
- الحروف الفارسية الناقصة في Readex لا تظهر في `03_translation`. فحصتُ ذلك بـ`grep -rlP '[\x{067E}\x{0686}\x{0698}\x{06AF}\x{06A9}\x{06CC}\x{063B}-\x{063F}\x{FE70}-\x{FE7F}]' 03_translation` فلم يرجع أي ملف.

**الترخيص والأسماء:** فحصتُ OFL.txt لكل خط. وحده `ReadexPro_OFL.txt` يعلن اسماً محجوزاً هو “RevReading Lexend”، وهذا الاسم غير موجود في الملفات المبنية. مع ذلك أُعيدت تسمية كل الخطوط المعدّلة بلاحقة `-BSAR` احتياطاً، وهي: `FirjarCondensed-BSAR` و`Lalezar-BSAR` و`Kufam-BSAR` و`FirjarExpanded-BSAR` و`Alexandria-BSAR` و`ReadexPro-BSAR` في nameID 1/4/6/16. وتعمل هذه التسمية عبر خيار `--rename` في `font_add_presforms.py`.

## 3. المشكلات التقنية وحلولها

### 3.1 ‏`uharfbuzz` غير مثبّت، وعليه يعتمد `font_add_presforms.py`
- **الحقيقة:** `python3 -P -c "import uharfbuzz"` يرجع `ModuleNotFoundError`. والتنزيل ممنوع.
- **الحل:** كتبتُ `04_fonts/build/candidates/_shim/uharfbuzz.py` (نحو 80 سطراً). يستعمل ctypes فوق مكتبة النظام `/usr/lib64/libharfbuzz.so.0` (HarfBuzz 14.1). لا يغطي إلا ما يستعمله السكربت: `Blob.from_file_path` و`Face` و`Font` و`Buffer` و`shape`.
- **الفحص الذاتي:** `python3 -P 04_fonts/build/candidates/_shim/uharfbuzz.py 04_fonts/build/candidates/static/Kufam-900.ttf` يعطي `[(1568, 0)]`، أي أن لام+ألف صارت ربطة واحدة.
- **تحذير:** يُضبط `PYTHONPATH` على الـshim في خطوة `font_add_presforms` وحدها. لو بقي في بيئة `instancer` لاكتشفه fontTools وحاول استعماله في إعادة حزم GSUB، فيفشل بخطأ `AttributeError: ... serialize_with_tag` (حدث هذا فعلاً في التشغيل الأول).
- **تحقق إضافي من الربطات الموجودة مسبقاً:** في Alexandria وLalezar وKufam قارنتُ ما كان في cmap بما يولّده HarfBuzz (`--force`). لم يختلف حرف واحد في Kufam وAlexandria. في Lalezar اختلف FBA5 وحده (حرف فارسي غير مستعمل). أما الأشكال الوسطى والابتدائية التي يبنيها HarfBuzz كمركّبة، فرسمتُها بجانب الربطة الأصلية فكانت مطابقة بصرياً، فأبقيتُ الربطات الأصلية.

### 3.2 تداخل الكنتورات، وهو أهم مشكلة
- **الحقيقة:** الخطوط المتغيرة (Kufam وAlexandria وReadex Pro) ترسم الحرف من كنتورات متراكبة. المحرك gameswf يملأ الحرف بقاعدة even-odd: نمط تعبئة واحد على جانب واحد، والحواف تُزاوَج لكل سطر مسح. وأداة `preview` تفعل الشيء نفسه بـXOR. فكل منطقة متراكبة تظهر **ثقباً أبيض**.
- **حجم المشكلة قبل الإصلاح:** عدد الحروف التي فيها ثقوب تزيد على 1% من مساحتها: Kufam ‏92، وAlexandria ‏135 (عريض) و133 (عادي)، وReadex ‏104 و98. أما Firjar وLalezar فلا شيء.
- **الحل في الأداة:** أضفتُ خيار `--merge-overlaps` إلى `tools/swf_font_inject.py` مع الدالة `merge_overlaps()`. تعمل الدالة هكذا:
  1. تسطّح منحنيات الحرف المتداخل وحده إلى خطوط، بخطأ ≤ EM/2048.
  2. تقسم الحواف عند تقاطعاتها، وعند تراكبها على خط واحد.
  3. تُبقي الحافة التي يكون على أحد جانبيها winding≠0 وعلى الآخر 0، وتوجّهها اتجاهاً موحّداً.
  4. تعيد تجميع الحواف كنتورات مغلقة. ويتأكد `assert` من أن كل كنتور مغلق.
  
  الحرف الذي لا تداخل فيه يبقى بمنحنياته الأصلية دون تغيير. والخيار اختياري، فلا يغيّر سلوك بناء الإنتاج t03.
- **التحقق:**
  - `python3 -P 04_fonts/build/candidates/_tests/test_merge_overlaps.py` ← `merge_overlaps self-check OK`. يختبر خمس حالات: تراكب، وثقب، وانفصال، وضلع مشترك، واحتواء.
  - `04_fonts/build/candidates/_tests/verify_merge.py` يقارن كل حرف عربي محقون، مملوءاً بـeven-odd كما في المحرك، بالحرف الأصلي من TTF مملوءاً بـnonzero (الحقيقة)، عبر pycairo بدقة 200px/EM. أسوأ فرق بعد الإصلاح: Kufam ‏1.09% (13 بكسلاً في الضمة 064F)، وAlexandria ≤0.68%، وReadex ≤0.75%. والفرق في Firjar وLalezar صفر. الفرق المتبقي كله من التسطيح وتقريب الإحداثيات إلى أعداد صحيحة.
- **الأثر الجانبي:** حجم swf يكبر قليلاً بسبب التسطيح. مثلاً CenturyGothic_Alexandria.swf حجمه 353,765 بايت، والمرجع t03 حجمه 361,270.

### 3.3 معاينة 19px كانت أبيض وأسود دون تنعيم
- **الحقيقة:** `preview` يرسم صورة 1-بت، فلا يصلح الحكم منها على القراءة بحجم 19px.
- **الحل في الأداة:** أضفتُ `--ss N` إلى `preview`. يرسم الصورة بحجم N أضعاف ثم يصغّرها بمرشّح BOX. استُعمل `--ss 4` في كل معاينات 19px. وتبقى معاينات 56px دون تنعيم كما طُلب (`--ss 1` هو الافتراضي).

### 3.4 حقائق مسجّلة دون تغيير، لمن يقيّم بعدي
- **أي خط تعرضه المعاينة:** `preview --font NAME` يأخذ أول خط بهذا الاسم. فمعاينة `Century Gothic` تعرض **العريض** (id 3)، ومعاينة `Anastasia` تعرض **العادي** (id 7). لهذا أُضيفت معاينات `BSGGothic_*` لترى الوزن العادي للمرشح نفسه، فهو مطابق لـCentury Gothic العادي (id 5).
- **موضع الحركات:** كل الحركات المحقونة عرض تقدّمها 0، فلا توجد فراغات زائدة. لكن موضعها الأفقي يختلف بين الخطوط:
  - Firjar وAlexandria وReadex وKufam ترسم الحركة على يمين نقطة القلم (xmin≥0)، وهذا ما يفترضه `ar_shape --marks before` (الافتراضي).
  - Lalezar، ومثله المرجع Droid Kufi، يرسم الحركة متمركزة على نقطة القلم (مثلاً الشدة في −153..151). فتنزاح الحركة نصف عرضها نحو الحرف السابق.
- **الامتداد الرأسي** (وحدات EM 1024، مقارنة بـascent/descent الخط الأصلي):

| swf | الخط | ascent/descent | أعلى العربي / أسفله | المرجع Droid Kufi |
|---|---|---|---|---|
| Anastasia_FirjarCondensed | Anastasia ع | 938/194 | 985 / 445 | 1038 / 443 |
| Anastasia_Lalezar | Anastasia ع | 938/194 | **1087 / 637** | 1038 / 443 |
| LHFBellBoy_Kufam900 | LHF Bell Boy | 833/207 | 804 / 293 | 813 / 347 |
| LHFBellBoy_FirjarExpanded | LHF Bell Boy | 833/207 | 786 / 356 | 813 / 347 |
| CenturyGothic_Alexandria | Century Gothic عادي | 995/226 | 901 / 507 | 997 / 426 |
| CenturyGothic_ReadexPro | Century Gothic عادي | 995/226 | 993 / 470 | 997 / 426 |

  كل الخطوط، ومنها المرجع المقبول، تنزل تحت descent. أعمقها Lalezar.
- **متوسط عرض التقدّم** للأشكال FE8D–FEF4: ‏Firjar Condensed ‏574، وLalezar ‏768، والمرجع على Anastasia ‏688. Kufam ‏669، وFirjar Expanded ‏870، والمرجع على Bell Boy ‏539. Alexandria ‏665، وReadex ‏717، والمرجع على Century Gothic العادي 661.
- **اسم الوزن:** الملفات الثابتة المبنية تحمل nameID 2 = "Regular" حتى في وزني 700 و800، لكن usWeightClass فيها صحيح (700/800/900). لا أثر لذلك على الحقن، فالأداة تختار الخط العريض بملف `--ttf-bold` لا بالاسم.

## 4. التحقق من ملفات swf
- `inject` يعيد تحليل الملف الناتج تلقائياً، ويتأكد أن كل وسم لم يُمسّ مطابق بايتاً ببايت وأن كل حرف قابل للفك. النتيجة: `reparse OK` في الستة.
- `roundtrip` على الستة: `fonts rebuilt identical: True | swf body identical: True`.
- `inspect` على الستة: `fill=f0 outer_area_positive=False`، وهي مطابقة للأصل. والعدد العربي 180 لكل خط مستهدف (192 لـKufam، و174 لـReadex)، و0 لما سواه.

## 5. الأوامر الدقيقة (من جذر المشروع)

```bash
S=04_fonts/src/candidates B=04_fonts/build/candidates V=04_fonts/research/previews
ORIG=01_original/steam-27327739/ContentBaked/pc/FlashMovies/fonts.swf REF=06_build/t03/fonts.swf
CODES=060C,061B,061F,0621-0652,FB56,FB6A,FB7A,FB8A,FB8E,FB92,FBFC,FE70-FEFC

# 1) تثبيت الأوزان
python3 -P -m fontTools.varLib.instancer "$S/Kufam[wght].ttf" wght=900 -o $B/static/Kufam-900.ttf
python3 -P -m fontTools.varLib.instancer "$S/Alexandria[wght].ttf" wght=400 -o $B/static/Alexandria-400.ttf
python3 -P -m fontTools.varLib.instancer "$S/Alexandria[wght].ttf" wght=700 -o $B/static/Alexandria-700.ttf
python3 -P -m fontTools.varLib.instancer "$S/ReadexPro[HEXP,wght].ttf" wght=400 HEXP=0 -o $B/static/ReadexPro-400.ttf
python3 -P -m fontTools.varLib.instancer "$S/ReadexPro[HEXP,wght].ttf" wght=700 HEXP=0 -o $B/static/ReadexPro-700.ttf

# 2) أشكال العرض + الاسم ‎-BSAR‎ (الـshim في هذه الخطوة وحدها)
PF="env PYTHONPATH=$B/_shim python3 -P tools/vendor/game-arabization/font_add_presforms.py"
$PF $S/FirjarCondensed-ExtraBold.ttf $B/FirjarCondensed-ExtraBold-BSAR.ttf --rename FirjarCondensed-BSAR
$PF $S/Lalezar-Regular.ttf           $B/Lalezar-BSAR.ttf                   --rename Lalezar-BSAR
$PF $B/static/Kufam-900.ttf          $B/Kufam-900-BSAR.ttf                 --rename Kufam-BSAR
$PF $S/FirjarExpanded-ExtraBold.ttf  $B/FirjarExpanded-ExtraBold-BSAR.ttf  --rename FirjarExpanded-BSAR
$PF $B/static/Alexandria-400.ttf     $B/Alexandria-400-BSAR.ttf            --rename Alexandria-BSAR
$PF $B/static/Alexandria-700.ttf     $B/Alexandria-700-BSAR.ttf            --rename Alexandria-BSAR
$PF $B/static/ReadexPro-400.ttf      $B/ReadexPro-400-BSAR.ttf             --rename ReadexPro-BSAR
$PF $B/static/ReadexPro-700.ttf      $B/ReadexPro-700-BSAR.ttf             --rename ReadexPro-BSAR

# 3) الحقن (نسخة مستقلة لكل مرشح؛ --merge-overlaps لا يغير شيئاً في خط بلا تداخل)
I="python3 -P tools/swf_font_inject.py inject $ORIG"
$I $B/swf/Anastasia_FirjarCondensed.swf --codes $CODES --merge-overlaps --ttf $B/FirjarCondensed-ExtraBold-BSAR.ttf --font Anastasia
$I $B/swf/Anastasia_Lalezar.swf         --codes $CODES --merge-overlaps --ttf $B/Lalezar-BSAR.ttf --font Anastasia
$I $B/swf/LHFBellBoy_Kufam900.swf       --codes $CODES --merge-overlaps --ttf $B/Kufam-900-BSAR.ttf --font 'LHF Bell Boy'
$I $B/swf/LHFBellBoy_FirjarExpanded.swf --codes $CODES --merge-overlaps --ttf $B/FirjarExpanded-ExtraBold-BSAR.ttf --font 'LHF Bell Boy'
$I $B/swf/CenturyGothic_Alexandria.swf  --codes $CODES --merge-overlaps --ttf $B/Alexandria-400-BSAR.ttf --ttf-bold $B/Alexandria-700-BSAR.ttf --font 'Century Gothic' --font BSG_Gothic
$I $B/swf/CenturyGothic_ReadexPro.swf   --codes $CODES --merge-overlaps --ttf $B/ReadexPro-400-BSAR.ttf --ttf-bold $B/ReadexPro-700-BSAR.ttf --font 'Century Gothic' --font BSG_Gothic

# 4) المعاينات: انظر الدالة prev في build.sh. مثال:
python3 -P tools/swf_font_inject.py preview $B/swf/CenturyGothic_Alexandria.swf --font BSG_Gothic --size 19 --ss 4 \
  -o $V/BSGGothic_Alexandria_19px.png --text 'NEW GAME  LOAD GAME  OPTIONS  EXIT' --text "$(python3 -P tools/vendor/game-arabization/ar_shape.py --mode visual 'لعبة جديدة')" ...

# التحقق
for f in $B/swf/*.swf; do python3 -P tools/swf_font_inject.py roundtrip $f; python3 -P tools/swf_font_inject.py inspect $f; done
python3 -P $B/_tests/test_merge_overlaps.py
python3 -P $B/_tests/verify_merge.py $B/swf/LHFBellBoy_Kufam900.swf $B/Kufam-900-BSAR.ttf - 'LHF Bell Boy'
python3 -P $B/_tests/verify_merge.py $B/swf/CenturyGothic_Alexandria.swf $B/Alexandria-400-BSAR.ttf $B/Alexandria-700-BSAR.ttf 'Century Gothic|BSG_Gothic'
```

كل معاينة (56px) فيها هذه الأسطر بالترتيب:
1. السطر اللاتيني الأصلي.
2. لعبة جديدة / تحميل لعبة / الإعدادات.
3. المتحف / محتوى إضافي / خروج.
4. «هل لك أن تتفضّل؟ رابتشر 1959».
5. T01 من عمود `visual` في `08_qa/render_tests/pack.csv`.
6. T05 من العمود نفسه.

النص العربي كله مولَّد بـ`ar_shape.py --mode visual`.

## 6. الملفات التي غيّرتُها أو أنشأتُها
- `tools/swf_font_inject.py` (خارج مجلدات الكتابة، وفق بند «أصلحه في الأداة»): أضفتُ خيار `inject --merge-overlaps` والدالة `merge_overlaps()`، وخيار `preview --ss`، وأضفتُ `math` إلى الاستيرادات. السلوك الافتراضي لم يتغير.
- `04_fonts/build/candidates/`: ‏`build.sh` و`_shim/uharfbuzz.py` و`_tests/test_merge_overlaps.py` و`_tests/verify_merge.py` و`static/*.ttf` و`*-BSAR.ttf` و`swf/*.swf`.
- `04_fonts/research/previews/`: ‏18 صورة.
