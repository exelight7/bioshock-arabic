# CI: بناء مثبّت Windows لتعريب BioShock Remastered

**الحالة: مسودة غير مُفعّلة.** لم يُشغَّل المسار على GitHub، ولم يُدفع شيء، ولم يُبنَ شيء على ويندوز لأن الجهاز فيدورا لينكس. تم التحقق من صلاحية ملف YAML بتحليله بـPyYAML فقط.

الملفات في هذا المجلد:
- `build-windows.yml`: المسار نفسه.
- `windows-notes.md`: ما قد يختلف على ويندوز في الكود.
- `README_CI.md`: هذا الملف.

## ما يفعله المسار

يعمل على `windows-latest` عند أحد الحدثين:
- تشغيل يدوي (`workflow_dispatch`).
- دفع وسم يبدأ بالحرف `v`، مثل `v1.0.0`.

فيه وظيفتان:

1. **`build`** (على ويندوز):
   - يثبّت Rust stable، ويخزّن Cargo في cache عبر `Swatinem/rust-cache`.
   - يثبّت `tauri-cli` بالأمر `cargo install tauri-cli --version "^2" --locked`، ويخزّن الملف الناتج في cache.
   - يبني `cargo tauri build --bundles nsis`. يفعّل الحزم عبر `--config` لأن `bundle.active` مضبوط على `false` الآن.
   - يجمع ملفين في مجلد `dist/`:
     - `BioShock-Arabic-Installer-<الإصدار>-x64-setup.exe`: مثبّت NSIS.
     - `BioShock-Arabic-Installer-<الإصدار>-portable.zip`: مجلد يحوي `BioShock-Arabic-Installer.exe` ومجلد `patch/` بجانبه. الـexe وحده لا يعمل، لأن ملفات التعريب تُقرأ من `patch/` بجانبه.
   - يرفع `dist/` كـartifact باسم `BioShock-Arabic-Installer-windows`.
2. **`release`** (للوسوم فقط، وتعمل على `ubuntu-latest` لأنها ترفع فقط):
   - تنشئ Release **مسودة** باسم الوسم وترفع الملفين. إن كانت موجودة تُحدَّث.
   - صلاحية `contents: write` محصورة فيها. وظيفة البناء تعمل بـ`contents: read`.

## عوائق قبل أول تشغيل

1. **موقع الملف.** GitHub يقرأ الـworkflows من `.github/workflows/` في جذر المستودع فقط. عند التفعيل انقل الملف إلى هناك. المسودة تفترض أن جذر المستودع هو `BioShock_Installer/`، أي أن `app/` في الجذر. المجلد الحالي ليس مستودع git بعد.
2. **ملفات التعريب (الباتش).** المسار يتوقع `app/patch/manifest.json` و`app/patch/files/`، وهي ليست داخل المستودع الآن. المجلد المرجعي `BioShock_AR/09_release/v1.0.0/BioShock_Arabic_v1.0.0/` خارج `BioShock_Installer/` وحجمه حوالي **858 ميغابايت**. GitHub يرفض أي ملف أكبر من 100 ميغابايت عند الدفع العادي. الخيارات:
   - ملف Release مضغوط يُنزَّل في خطوة قبل البناء. هذا الخيار موصى به، ولم يُضَف بعد.
   - Git LFS. حصته المجانية محدودة (TODO-verify).
   - تخزين خارجي يصل إليه المسار بأسرار.

   القرار لصاحب المشروع. خطوة `Check required inputs` تفشل بوضوح إن غاب الباتش.
3. **تفعيل الحزم في الإعداد.** `app/src-tauri/tauri.conf.json` فيه `bundle.active: false`، والمسار يتجاوزه عبر `--config`. الأفضل ضبطه في الملف نفسه، مع إضافة `bundle.resources` لتضمين مجلد `patch/` داخل المثبّت. بدون ذلك يُثبَّت الـexe وحده، ولن يجد `main.rs` ملفات التعريب لأنه يبحث عن `patch/` بجانب الـexe. هذا تعديل على `app/` لم أنفّذه. (TODO-verify: صيغة `resources` في Tauri v2.)
4. **الواجهة.** `app/ui/index.html` موجود الآن. لا يوجد `package.json`، فلا حاجة لـNode. إن أُضيف بناء للواجهة (npm مثلاً) فأضف خطوة `actions/setup-node` وأمر البناء قبل `cargo tauri build`.
5. **الملفات المؤقتة في git.** تأكد أن `.gitignore` يستثني `app/src-tauri/target/` لأنه موجود الآن بعد البناءات المحلية.

## التشغيل اليدوي

GitHub، ثم تبويب **Actions**، ثم **Build Windows**، ثم **Run workflow**، واختر الفرع، ثم **Run workflow**.

زر التشغيل اليدوي لا يظهر إلا إذا كان الملف على الفرع الافتراضي.

## أين تظهر المخرجات

- **كل تشغيل:** صفحة التشغيل، قسم **Artifacts**، الاسم `BioShock-Arabic-Installer-windows`. يُنزَّل كملف zip يحوي الملفين. مدة الاحتفاظ 7 أيام.
- **عند وسم:** تبويب **Releases** فيه مسودة باسم الوسم. المسودة لا تظهر إلا لمن له صلاحية الكتابة في المستودع. تُنشر يدوياً بعد الفحص.
- لإصدار وسم لاحقاً (لا تُنفَّذ الآن): `git tag v1.0.0` ثم `git push origin v1.0.0`.

## الأسرار اللازمة لاحقاً للتوقيع (خارج النطاق الآن)

لا توجد أسرار في المسودة إلا `github.token` المدمج. عند إضافة التوقيع تُضاف الأسرار في إعدادات المستودع. الأسماء المقترحة فقط، دون قيم:
- `WINDOWS_CERT_PFX_BASE64`: شهادة Authenticode مشفّرة بـbase64.
- `WINDOWS_CERT_PASSWORD`: كلمة سر الشهادة.

إن أُضيف محدّث Tauri (updater) فتُضاف `TAURI_SIGNING_PRIVATE_KEY` و`TAURI_SIGNING_PRIVATE_KEY_PASSWORD` (TODO-verify).

بدون توقيع قد يعرض Windows SmartScreen تحذيراً عند تشغيل المثبّت.

## WebView2

- Windows 11 يأتي عادة ومعه WebView2 Runtime، كما ذُكر في الطلب.
- Windows 10 قد لا يحويه. المثبّت يحتاج أن يحمّله إن كان ناقصاً.
- الخيار المعني بتضمين مثبّت WebView2 bootstrapper في إعداد Tauri v2: `bundle.windows.webviewInstallMode` في `tauri.conf.json`، بالنوع `embedBootstrapper` (TODO-verify الاسم والمسار). لم يُضَف إلى الإعداد.
- النسخة المحمولة (zip) لا تثبّت شيئاً. إن لم يكن WebView2 موجوداً على الجهاز فلن يعمل الـexe.

## ما لم يُتحقق منه

- لم يُشغَّل المسار. `actionlint` غير مثبت، ولم أثبّته.
- أسماء ملفات NSIS (`*-setup.exe`) ومسار `target/release/bundle/nsis/` وصيغة `--bundles` و`--config` في tauri-cli: من المعرفة العامة، وتحتاج تأكيداً عند أول تشغيل.
- تمدد `~` في مسار cache على ويندوز.
- الوسوم الرئيسية للـactions (`@v4` و`@v2`) والفرع `stable` لـdtolnay: اخترتها لأني لا أستطيع التحقق من SHA الكامل بلا شبكة.
- `windows-latest` يتغير مع الوقت. لإعادة إنتاج أدق يمكن استعمال `windows-2022` (TODO-verify توفّره).
- حدود التخزين المجانية لـActions في المستودعات الخاصة (TODO-verify). المخرجات كبيرة بسبب الباتش.
