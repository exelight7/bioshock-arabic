<div dir="rtl">

<p align="center">
  <img src="docs/banner.png" alt="BioShock Remastered بالعربية" width="100%">
</p>

<p align="center">
  <a href="https://github.com/exelight7/bioshock-arabic/releases/tag/v1.0.2"><img src="https://img.shields.io/badge/installer-v1.0.2-ffcf86?style=for-the-badge&labelColor=0b1520" alt="installer v1.0.2"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux-5b7c9a?style=for-the-badge&labelColor=0b1520" alt="Windows and Linux">
  <img src="https://img.shields.io/badge/text-98.1%25-5b7c9a?style=for-the-badge&labelColor=0b1520" alt="text 98.1%">
  <img src="https://img.shields.io/badge/films-17-5b7c9a?style=for-the-badge&labelColor=0b1520" alt="17 films">
</p>

<p align="center">
تعريب عربي غير رسمي للعبة BioShock Remastered، مع مثبّت يجد اللعبة وحده،<br>
ويثبّت التعريب ويزيله، ويحفظ نسخة من ملفات اللعبة الأصلية.
</p>

<p align="center">
  <a href="#التثبيت"><b>التثبيت</b></a> ·
  <a href="#الحالة"><b>الحالة</b></a> ·
  <a href="#لقطات-التطوير"><b>لقطات التطوير</b></a> ·
  <a href="#للمطوّرين"><b>للمطوّرين</b></a>
</p>

---

## التثبيت

<p align="center">
  <a href="https://github.com/exelight7/bioshock-arabic/releases/download/v1.0.2/BioShock_Arabic_Installer_win64.exe"><img src="https://img.shields.io/badge/Download-Windows%20.exe-ffcf86?style=for-the-badge&labelColor=0b1520" alt="تنزيل مثبّت ويندوز" height="40"></a>
  &nbsp;
  <a href="https://github.com/exelight7/bioshock-arabic/releases/download/v1.0.2/BioShock_Arabic_Installer_linux.tar.gz"><img src="https://img.shields.io/badge/Download-Linux%20.tar.gz-ffcf86?style=for-the-badge&labelColor=0b1520" alt="تنزيل مثبّت لينكس" height="40"></a>
</p>
<p align="center"><sub>ويندوز نحو 8 ميغابايت · لينكس نحو 3 ميغابايت</sub></p>

1. **شغّل المثبّت.** على لينكس فكّ الضغط أولاً، ثم شغّل `bioshock-arabic-installer`.
2. **تأكد من مجلد اللعبة.** يبحث المثبّت في Steam وEpic وGOG وعلى الأقراص، ويمكنك اختيار المجلد بنفسك.
3. **اضغط «ثبّت التعريب».** أول تثبيت ينزّل نحو 857 ميغابايت ويتحقق من كل ملف. التحديثات بعده تنزّل ما تغيّر فقط.

> ⚠️ **تنبيه:** ملف ويندوز غير موقّع، فيظهر تحذير SmartScreen: اضغط **More info** ثم **Run anyway**. يمكنك مطابقة بصمة الملف مع `SHA256SUMS.txt` في صفحة الإصدار.

<details>
<summary><b>التثبيت اليدوي بدون المثبّت</b></summary>

<br>

نزّل <span dir="ltr"><code>BioShock_Arabic_v1.0.1.zip</code></span> من [صفحة الإصدار v1.0.1](https://github.com/exelight7/bioshock-arabic/releases/tag/v1.0.1). فيه ملفات التعريب وسكربتا التثبيت `install.py` و`install.ps1`، والتعليمات في <span dir="ltr"><code>README_AR.txt</code></span>. سكربت `install.ps1` لم يُجرَّب بعد.

</details>

---

## الحالة

| البند | القيمة |
|---|---|
| اللعبة المدعومة | Steam 409710، build 27327739، للعب الفردي فقط |
| المثبّت | **v1.0.2** |
| محتوى التعريب | **v1.0.1**: النصوص والخط و17 فيلماً |
| نسبة الترجمة | **98.1%**: 10392 من 10591 صفاً |
| لينكس | ✅ مجرَّب |
| ويندوز | ⚠️ اختبارات المحرك (29) نجحت في GitHub Actions، والواجهة لم تُجرَّب على جهاز فعلي |
| مفتوح | 🔸 تأكيد نصوص T16 ومشهد الطائرة وأفلام البلازميد داخل اللعبة (انظر `STATUS.md`) |

---

## لقطات التطوير

المثبّت عبارة عن منارة: كلما تقدّم التثبيت صعدت الكاميرا، وسط المطر والبرق.

### النموذج الأولي

<table>
<tr>
<td width="50%"><img src="docs/progress/01-prototype-install.png" alt="النموذج الأولي أثناء التثبيت"><br><sub>تثبيت الأفلام</sub></td>
<td width="50%"><img src="docs/progress/02-prototype-lightning.png" alt="النموذج الأولي مع البرق"><br><sub>البرق والعاصفة</sub></td>
</tr>
</table>

### الإصدار 1.0.0

<table>
<tr>
<td width="50%"><img src="docs/progress/03-app-home.png" alt="الشاشة الرئيسية"><br><sub>الشاشة الرئيسية</sub></td>
<td width="50%"><img src="docs/progress/04-app-installing.png" alt="أثناء التثبيت"><br><sub>أثناء التثبيت</sub></td>
</tr>
</table>

### الإصدار 1.0.2

<table>
<tr>
<td width="50%"><img src="docs/progress/06-v102-not-found.jpg" alt="لم نجد اللعبة"><br><sub>لم نجد اللعبة: تختار المجلد بنفسك</sub></td>
<td width="50%"><img src="docs/progress/07-v102-incompatible.jpg" alt="ملفات تختلف"><br><sub>ملفات تختلف: السبب وطريقة الإصلاح</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/progress/08-v102-candidates.jpg" alt="أكثر من مجلد"><br><sub>أكثر من نسخة للعبة</sub></td>
<td width="50%"><img src="docs/progress/09-v102-update.jpg" alt="تحديث متاح"><br><sub>تحديث متاح</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/progress/10-v102-updated.jpg" alt="اكتمل التحديث"><br><sub>اكتمل التحديث</sub></td>
<td width="50%" align="center"><img src="installer-app/branding/bioshock-arabic-installer.png" alt="أيقونة المنارة" width="160"><br><sub>أيقونة التطبيق</sub></td>
</tr>
</table>

<sub>كل اللقطات ببيانات تجريبية، لا من لعبة مثبّتة.</sub>

---

## للمطوّرين

<details>
<summary><b>محتويات المستودع</b></summary>

<br>

| المجلد | المحتوى |
|---|---|
| <span dir="ltr"><code>installer-app</code></span> | المثبّت: Tauri (Rust) بواجهة HTML وWebGL، [تفاصيله هنا](installer-app/README.md) |
| <span dir="ltr"><code>03_translation</code></span> | جداول الترجمة (الإنجليزي `source` والعربي `target`)، والمسرد (121 مصطلحاً)، والمراجعات |
| <span dir="ltr"><code>04_fonts</code></span> | الخطوط المصدرية وتراخيصها، وأبحاث اختيار الخط |
| <span dir="ltr"><code>tools</code></span> | أدوات الاستخراج والبناء |
| <span dir="ltr"><code>00_admin</code></span> | القرارات والسجل ويوميات العمل |
| <span dir="ltr"><code>release/v1.0.0</code></span> | `Localizedint.lbf` و`fonts.swf` المعدّلان (الأفلام في صفحة الإصدار لأنها أكبر من حد git) |

ملف ويندوز يُبنى يدوياً بمسار [Build Windows exe](.github/workflows/build-windows.yml). وإعادة بناء الباتش من المصدر تحتاج نسختك الأصلية من اللعبة.

</details>

<details>
<summary><b>كيف تعمل النصوص داخل اللعبة</b></summary>

<br>

- **المحرك:** Unreal 2.5 معدّل (`BioshockHD.exe`)، والواجهة Scaleform Flash.
- **مكان النص:** <span dir="ltr"><code>ContentBaked/pc/Localizedint.lbf</code></span>، ويضم 35 ملف `int`.
- **العرض:** تشكيل مسبق للحروف وقلب ترتيبها، مع لفّ السطر قبل القلب. والخط يُلحق بـ`Fonts.swf`.

</details>

<details>
<summary><b>أوامر المشروع</b></summary>

<br>

أغلبها يحتاج النسخة الكاملة من المشروع، لأن مجلدات اللعبة خارج git.

<div dir="ltr">

```bash
python tools/l10n_ws.py status                 # عرض التقدم
python tools/l10n_ws.py check                  # فحص التنظيم
python tools/l10n_ws.py build                  # بناء كل شيء من الأصل
python tools/l10n_ws.py owner <path> --role <role>
python tools/l10n_ws.py snapshot --from "<game>" --version <ver> <files>
python tools/l10n_ws.py backup <files> --step <name>
python tools/l10n_ws.py decision "..." --why "..."
```

</div>

ابدأ بقراءة `STATUS.md`، ثم <span dir="ltr"><code>00_admin/DECISIONS.md</code></span>، ثم <span dir="ltr"><code>03_translation/glossary.csv</code></span>.

</details>

---

## التراخيص

- **الخطوط:** Alexandria وFirjar تحت SIL OFL 1.1، وDroid Kufi تحت Apache 2.0. النصوص في <span dir="ltr"><code>licenses</code></span> وبجانب كل خط.
- **الشيفرة والترجمة:** لم يُحدَّد ترخيص بعد.
- **اللعبة:** BioShock علامة وملكية لأصحابها، والمشروع غير رسمي ولا يرتبط بهم. نشر الملفات المعدّلة قرار المالك وعلى مسؤوليته، وتُزال إن طلب أصحاب الحقوق ذلك.

</div>
