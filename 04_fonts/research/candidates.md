# مرشحو الخط العربي لتعريب BioShock Remastered

تاريخ البحث: 2026-12-12. لم يُنزَّل أي ملف خط. الأحجام مأخوذة من GitHub API أو من طلب HEAD.

## المنهج
- راجعتُ صور المراجع الأصلية: Anastasia وLHF Bell Boy وCentury Gothic وBSG Gothic، ولقطتَي القائمة الإنجليزية والعربية الحالية بخط Droid Arabic Kufi.
- استخرجتُ من بيانات Google Fonts كل العائلات التي تدعم العربية، وعددها 60 عائلة تقريباً، وكلها برخصة OFL. ثم بحثتُ خارج Google Fonts عن خطوط عربية بطابع Art Deco ورخصة مفتوحة، فلم أجد أي خط عربي مفتوح الرخصة بهذا الطابع صراحةً. الخط الوحيد الذي يحمل الاسم هو "Art Deco Arabic" لنجي نقاشيان، وهو تجاري ومرفوض.
- عرضتُ المرشحين بنصوص القائمة ("لعبة جديدة، خروج، تتكرّم") وبجملة مشكولة ("إِنَّ الرَّجُلَ يَخْتَارُ، وَالْعَبْدُ يُطِيعُ"). استعملتُ خطوط الويب من Google Fonts داخل المتصفح، بأحجام 44–62px للعناوين و19px للنص.
- **التغطية:** كل الخطوط أدناه ضمن مجموعة `arabic` في Google Fonts، وهي تشترط الحروف من 0621 إلى 064A والحركات. في المعاينة اتصلت الحروف في كل الخطوط، أي أن GSUB موجود (init/medi/fina/rlig)، ووُضعت الحركات في مواضعها، أي أن GPOS mark موجود. استثناء: في Changa ظهرت الشدة منفصلة في «إِنَّ». فحص الجداول بـ fontTools يجري بعد التنزيل.
- **تنبيه تقني:** الخطوط المتغيرة (variable) يجب تثبيتها على نسخة ثابتة بـ `fontTools varLib.instancer` قبل توليد صفحات الخط للعبة. في Firjar تتوفر نسخ ثابتة جاهزة في مستودع المصمم.
- **الرخصة:** كل المرشحين برخصة SIL OFL 1.1، وهي تسمح بالتعديل والتضمين وإعادة التوزيع داخل ملف اللعبة، بشرط إرفاق OFL.txt وعدم بيع الخط منفرداً. لا يحمل أي منهم اسم خط محجوزاً (Reserved Font Name) يمنعنا من الاحتفاظ باسمه بعد التعديل، باستثناء Readex Pro، واسمه المحجوز "RevReading Lexend" لا يمسّ اسم "Readex Pro". مع ذلك يُستحسن إضافة لاحقة للاسم الداخلي بعد التعديل، مثل `Firjar-BSAR`.

---

## النمط 1: Anastasia (القائمة الرئيسية والعناوين؛ طويل، مضغوط جداً، تباين عالٍ، Art Deco)

ملاحظة صريحة: لا يوجد خط عربي مفتوح الرخصة يجمع **الضغط الشديد والتباين العالي وطابع Deco** معاً. أقرب حل بنيوي خطٌّ هندسي مضغوط ذو ألِفات طويلة. التباين يمكن تقريبه لاحقاً بتعديل الحدود، إن احتجنا.

| # | الخط | المصمم | الأوزان / متغير؟ | الحجم | رابط التنزيل المباشر |
|---|---|---|---|---|---|
| 1 | **Firjar** (عرض Condensed، وزن ExtraBold 800) | Yazeed Omar / Mestara Type | 100–800، ومحور عرض 75–125 / نعم، ومعه نسخ ثابتة | ثابت Condensed-ExtraBold: 87,124 B؛ المتغير: 143,588 B | ثابت: https://raw.githubusercontent.com/Mestaratype/Firjar/main/fonts/ttf/FirjarCondensed-ExtraBold.ttf ؛ متغير: https://raw.githubusercontent.com/google/fonts/main/ofl/firjar/Firjar%5Bwdth%2Cwght%5D.ttf |
| 2 | **Lalezar** | Borna Izadpanah | 400 فقط / لا | 290,016 B | https://raw.githubusercontent.com/google/fonts/main/ofl/lalezar/Lalezar-Regular.ttf |
| 3 | **Noto Sans Arabic** (عرض 62.5، وزن 700–800) | Google / Noto | 100–900، ومحور عرض 62.5–100 / نعم | 844,676 B، ويصغر كثيراً بعد التثبيت | https://raw.githubusercontent.com/google/fonts/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf |
| 4 | **Jomhuria** | KB Studio (Kourosh Beigpour)، والجزء اللاتيني لـ Eben Sorkin | 400 / لا | 172,276 B | https://raw.githubusercontent.com/google/fonts/main/ofl/jomhuria/Jomhuria-Regular.ttf |

الرخص (OFL 1.1):
[Firjar](https://github.com/google/fonts/blob/main/ofl/firjar/OFL.txt) ·
[Lalezar](https://github.com/google/fonts/blob/main/ofl/lalezar/OFL.txt) ·
[Noto Sans Arabic](https://github.com/google/fonts/blob/main/ofl/notosansarabic/OFL.txt) ·
[Jomhuria](https://github.com/google/fonts/blob/main/ofl/jomhuria/OFL.txt)

المعاينة:
https://fonts.google.com/specimen/Firjar ·
https://fonts.google.com/specimen/Lalezar ·
https://fonts.google.com/specimen/Noto+Sans+Arabic ·
https://fonts.google.com/specimen/Jomhuria

**1. Firjar Condensed (التوصية الأولى)**
- **وجه الشبه:** أقرب المرشحين إلى Anastasia في البنية. ألِفاته ولاماته طويلة وأجسامه ضيقة، ومحور العرض يصل إلى 75، فنضبط درجة الضغط بدقة. هندسته مبنية على أرباع دوائر وخطوط مستقيمة («firjar» تعني الفرجار)، وهذه روح Art Deco الهندسية بالضبط. الوزن 800 يعطي ثقل القائمة. وجود نسخة Expanded من العائلة نفسها يسمح بتوحيد الهوية مع نمط Bell Boy.
- **نقاط الضعف:** تباينه منخفض، وعرض خطوطه شبه موحّد، أما Anastasia فعموديّاته سميكة وأفقيّاته رفيعة. الخط حديث جداً (أُضيف إلى Google Fonts في 2026-10-15)، فقد تظهر فيه أخطاء لم تُكتشف بعد.
- **التغطية:** الحروف العربية والحركات والفارسية. الاتصال والتشكيل سليمان في المعاينة.

**2. Lalezar**
- **وجه الشبه:** إحياء لخط ملصقات أفلام «فيلم فارسي» في الستينيات والسبعينيات، وهي أقرب حقبة متاحة إلى 1959. ثقيل وشبه مضغوط، وفيه تفاوت واضح بين السميك والرفيع، وطابعه «ريترو».
- **نقاط الضعف:** أعرض وأثقل من Anastasia وأقل طولاً. وزن واحد فقط. طابعه شعبي سينمائي أكثر منه Deco.

**3. Noto Sans Arabic (wdth 62.5)**
- **وجه الشبه:** أشد المرشحين ضغطاً، وتغطيته وموثوقيته من الأعلى.
- **نقاط الضعف:** شكله محايد إنساني (humanist) بلا أي طابع Deco، وملفه كبير قبل التثبيت.

**4. Jomhuria**
- **وجه الشبه:** خط عرض داكن ومضغوط ومشتق من ستنسل «Shablon»، وروحه قديمة.
- **نقاط الضعف:** مقياسه داخل الـ em صغير، فيحتاج تكبيراً بنحو 1.6 ضعف. ألِفاته قصيرة نسبياً وكتلته ثقيلة، فينقصه «الطول» الذي يميز Anastasia.

مرفوضون بعد المعاينة: Reem Kufi وQahiri (كوفي مصحفي زخرفي بعيد عن الطابع)، وRakkas وBlaka (رقعة وطابع قوطي)، وHandjet (نقطي معياري).

**التوصية الأولى: Firjar Condensed ExtraBold.** البديل الأقرب في روح الحقبة هو Lalezar.

---

## النمط 2: LHF Bell Boy (Art Deco عريض وثقيل هندسي؛ عناوين وأزرار)

| # | الخط | المصمم | الأوزان / متغير؟ | الحجم | رابط التنزيل المباشر |
|---|---|---|---|---|---|
| 1 | **Kufam** (800–900) | Wael Morcos (العربي)، Artur Schmal (اللاتيني) / Original Type | 400–900 مع مائل / نعم | 428,544 B | https://raw.githubusercontent.com/google/fonts/main/ofl/kufam/Kufam%5Bwght%5D.ttf |
| 2 | **Firjar Expanded** (ExtraBold) | Yazeed Omar / Mestara Type | كما في النمط 1 | ثابت: 92,296 B | https://raw.githubusercontent.com/Mestaratype/Firjar/main/fonts/ttf/FirjarExpanded-ExtraBold.ttf |
| 3 | **Oi** | Kostas Bartsokas | 400 / لا | 554,780 B | https://raw.githubusercontent.com/google/fonts/main/ofl/oi/Oi-Regular.ttf |
| 4 | **Badeen Display** | Hani Alasadi | 400 / لا | 78,908 B | https://raw.githubusercontent.com/google/fonts/main/ofl/badeendisplay/BadeenDisplay-Regular.ttf |
| 5 | **Alexandria** (900) | Mohamed Gaber، Julieta Ulanovsky | 100–900 / نعم | 332,488 B | https://raw.githubusercontent.com/google/fonts/main/ofl/alexandria/Alexandria%5Bwght%5D.ttf |

الرخص (OFL 1.1):
[Kufam](https://github.com/google/fonts/blob/main/ofl/kufam/OFL.txt) ·
[Firjar](https://github.com/Mestaratype/Firjar/blob/main/OFL.txt) ·
[Oi](https://github.com/google/fonts/blob/main/ofl/oi/OFL.txt) ·
[Badeen Display](https://github.com/google/fonts/blob/main/ofl/badeendisplay/OFL.txt) ·
[Alexandria](https://github.com/google/fonts/blob/main/ofl/alexandria/OFL.txt)

المعاينة:
https://fonts.google.com/specimen/Kufam ·
https://fonts.google.com/specimen/Firjar ·
https://fonts.google.com/specimen/Oi ·
https://fonts.google.com/specimen/Badeen+Display ·
https://fonts.google.com/specimen/Alexandria

**1. Kufam 900 (التوصية الأولى)**
- **وجه الشبه:** كوفي داكن عريض بكتل هندسية مسطحة، وهو أقرب «كتلة» عربية إلى Bell Boy. أحرفه الكبيرة اللاتينية مستوحاة من لافتات محلات أمستردام في أوائل القرن العشرين، وهي حقبة Art Deco ومدرسة أمستردام. الخط متغير من 400 إلى 900.
- **نقاط الضعف:** تباينه منخفض. ملفه كبير نسبياً (يصغر بعد التثبيت). بعض الأشكال المركبة، مثل «يخـ»، تختلف عن الشائع.

**2. Firjar Expanded ExtraBold**
- **وجه الشبه:** عريض وهندسي من العائلة نفسها التي اقترحناها لـ Anastasia، فيتّسق مظهر القائمة والعناوين. هذا تماماً ما يجمع Anastasia وBell Boy في اللعبة: هوية Deco واحدة.
- **نقاط الضعف:** أخف كتلةً من Bell Boy، فأقصى وزن له 800، وتباعده كبير.

**3. Oi**
- **وجه الشبه:** فائق السماكة والعرض، ويطابق «وزن» Bell Boy.
- **نقاط الضعف:** أشكاله منتفخة مرحة كرتونية، وجذوره في خطوط Clarendon، لا Deco. الملف كبير.

**4. Badeen Display**
- **وجه الشبه:** ثقيل جداً وبه تباين حقيقي بين السميك والرفيع، وحوافه حادة.
- **نقاط الضعف:** تتزاحم الحركات فيه، ويضعف وضوحه في الأحجام الصغيرة، وروحه «بوب» معاصرة.

**5. Alexandria 900**
- خيار آمن: ثقيل وهندسي، لكنه بلا طابع Deco.

**التوصية الأولى: Kufam 900.** البديل هو Firjar Expanded إن أردنا عائلة واحدة للنمطين.

---

## النمط 3: Century Gothic / BSG Gothic (هندسي بلا زوائد؛ نصوص طويلة وترجمة الحوار بحجم 19px)

| # | الخط | المصمم | الأوزان / متغير؟ | الحجم | رابط التنزيل المباشر |
|---|---|---|---|---|---|
| 1 | **Alexandria** (400–500) | Mohamed Gaber، Julieta Ulanovsky | 100–900 / نعم | 332,488 B | https://raw.githubusercontent.com/google/fonts/main/ofl/alexandria/Alexandria%5Bwght%5D.ttf |
| 2 | **Readex Pro** (400) | Nadine Chahine، Thomas Jockin وآخرون | 160–700، ومحور HEXP 0–100 / نعم | 278,544 B | https://raw.githubusercontent.com/google/fonts/main/ofl/readexpro/ReadexPro%5BHEXP%2Cwght%5D.ttf |
| 3 | **Noto Kufi Arabic** (400) | Google / Noto | 100–900 / نعم | 434,204 B | https://raw.githubusercontent.com/google/fonts/main/ofl/notokufiarabic/NotoKufiArabic%5Bwght%5D.ttf |
| 4 | **Almarai** | Boutros Fonts / Mourad Boutros | 300، 400، 700، 800 / لا | Regular: 152,824 B | https://raw.githubusercontent.com/google/fonts/main/ofl/almarai/Almarai-Regular.ttf |
| 5 | **Tajawal** | Boutros Fonts | 200–900، سبعة أوزان ثابتة / لا | Regular: 60,364 B | https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/Tajawal-Regular.ttf |

الرخص (OFL 1.1):
[Alexandria](https://github.com/google/fonts/blob/main/ofl/alexandria/OFL.txt) ·
[Readex Pro](https://github.com/google/fonts/blob/main/ofl/readexpro/OFL.txt) ·
[Noto Kufi Arabic](https://github.com/google/fonts/blob/main/ofl/notokufiarabic/OFL.txt) ·
[Almarai](https://github.com/google/fonts/blob/main/ofl/almarai/OFL.txt) ·
[Tajawal](https://github.com/google/fonts/blob/main/ofl/tajawal/OFL.txt)

المعاينة:
https://fonts.google.com/specimen/Alexandria ·
https://fonts.google.com/specimen/Readex+Pro ·
https://fonts.google.com/specimen/Noto+Kufi+Arabic ·
https://fonts.google.com/specimen/Almarai ·
https://fonts.google.com/specimen/Tajawal

**1. Alexandria (التوصية الأولى)**
- **وجه الشبه:** صُمّم ليكون الرفيق العربي لـ Montserrat، وهو خط هندسي من عائلة Century Gothic وAvant Garde نفسها: دوائر شبه كاملة، وسماكة موحّدة، وفتحات واسعة. تشكيله واضح ومقروء في 19px، وعنده 9 أوزان.
- **نقاط الضعف:** أعرض قليلاً من Century Gothic، فيأخذ سطر الترجمة مساحة أكبر.

**2. Readex Pro**
- **وجه الشبه:** صُمّم خصيصاً لسهولة القراءة، وجزؤه اللاتيني Lexend هندسي. أوضح المرشحين في 19px، ومحور HEXP يوسّع المسافات عند الحاجة.
- **نقاط الضعف:** شخصيته الهندسية أضعف من Alexandria، وهو عريض.

**3. Noto Kufi Arabic**
- **وجه الشبه:** الخليفة المباشر لـ Droid Arabic Kufi، الخط المؤقت الحالي. هو أقل المرشحين مخاطرة، فقد جُرِّب فعلاً في محرك اللعبة، وشكله كوفي هندسي.
- **نقاط الضعف:** مظهره «نظامي» مألوف لا يضيف طابعاً.

**4. Almarai**
- **وجه الشبه:** نظيف وهندسي المظهر وواضح.
- **نقاط الضعف:** أوزانه ثابتة، وتحتاج 4 ملفات إن احتجنا عدة أوزان.

**5. Tajawal**
- **وجه الشبه:** هندسي منخفض التباين وملفه صغير جداً.
- **نقاط الضعف:** ارتفاع جسم الحروف صغير، فيحتاج تكبيراً بنحو 15% ليكون مقروءاً في 19px.

مرفوضون للنص: Changa (الشدة تنفصل عن «إِنَّ» في المعاينة)، وBeiruti وFustat (صغيران ومزدحمان في 19px).

**التوصية الأولى: Alexandria 400.** البديل الأول Readex Pro، والبديل الآمن Noto Kufi Arabic.

---

## قائمة الملفات المقترح تنزيلها (بعد موافقة المستخدم)

| الملف | الغرض | المصدر | الحجم |
|---|---|---|---|
| FirjarCondensed-ExtraBold.ttf | Anastasia (الأول) | https://raw.githubusercontent.com/Mestaratype/Firjar/main/fonts/ttf/FirjarCondensed-ExtraBold.ttf | 87,124 B |
| FirjarCondensed-Bold.ttf | Anastasia (وزن بديل) | https://raw.githubusercontent.com/Mestaratype/Firjar/main/fonts/ttf/FirjarCondensed-Bold.ttf | 90,692 B |
| FirjarExpanded-ExtraBold.ttf | Bell Boy (الثاني) | https://raw.githubusercontent.com/Mestaratype/Firjar/main/fonts/ttf/FirjarExpanded-ExtraBold.ttf | 92,296 B |
| Firjar OFL.txt | الرخصة | https://raw.githubusercontent.com/Mestaratype/Firjar/main/OFL.txt | صغير |
| Lalezar-Regular.ttf | Anastasia (الثاني) | https://raw.githubusercontent.com/google/fonts/main/ofl/lalezar/Lalezar-Regular.ttf | 290,016 B |
| Kufam[wght].ttf | Bell Boy (الأول) | https://raw.githubusercontent.com/google/fonts/main/ofl/kufam/Kufam%5Bwght%5D.ttf | 428,544 B |
| Alexandria[wght].ttf | Century Gothic (الأول) | https://raw.githubusercontent.com/google/fonts/main/ofl/alexandria/Alexandria%5Bwght%5D.ttf | 332,488 B |
| ReadexPro[HEXP,wght].ttf | Century Gothic (الثاني) | https://raw.githubusercontent.com/google/fonts/main/ofl/readexpro/ReadexPro%5BHEXP%2Cwght%5D.ttf | 278,544 B |
| OFL.txt لكل خط من Google Fonts | الرخصة | `https://raw.githubusercontent.com/google/fonts/main/ofl/<dir>/OFL.txt` (lalezar, kufam, alexandria, readexpro) | صغير |

المجموع نحو 1.6 MB. اختياري: Noto Sans Arabic (844,676 B) وNoto Kufi Arabic (434,204 B) احتياطاً.

## الخطوات التالية بعد التنزيل
1. فحص كل خط بـ fontTools: cmap للحروف من 0621 إلى 064A ومن 064B إلى 0652، وجداول GSUB/GPOS.
2. تثبيت الخطوط المتغيرة على أوزان ثابتة.
3. توليد صفحات الخط وتجربتها داخل القائمة الرئيسية مقارنةً بلقطة `t01_v1_mainmenu_original.webp`.
