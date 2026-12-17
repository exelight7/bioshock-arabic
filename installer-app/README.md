# مثبّت تعريب BioShock Remastered (Tauri)

نافذة سطح مكتب حقيقية (Tauri 2 + Rust). الواجهة في `ui/` (HTML + WebGL + Web Audio بلا أي مكتبة خارجية)، والتثبيت والتحقق والإزالة في Rust (`src-tauri/src/patcher.rs`)، واكتشاف Steam في `detect.rs`.

## التشغيل (تطوير)
    cd src-tauri
    CARGO_BUILD_JOBS=2 nice -n 19 cargo build        # debug
    ./target/debug/bioshock-arabic-installer

ملفات التعريب تُقرأ من `L10N_PATCH_DIR`، وإلا من مجلد `patch/` بجوار البرنامج، وإلا من
`BioShock_AR/09_release/v1.0.1/BioShock_Arabic_v1.0.1`.
متغير اختياري `L10N_GAME_DIR` يحدّد مجلد اللعبة يدوياً (يُتحقق منه، للاختبار على لعبة وهمية).

## الاختبارات
    cd src-tauri && cargo test --lib

كلها على مجلد لعبة وهمي مؤقت في temp، ولا تلمس لعبتك الحقيقية.

## ما يفعله
- التثبيت: يفحص sha256 لكل ملف (أصلي أو معدّل)، يرفض نسخة مختلفة (إلا بـforce صريح من الأمر نفسه، والواجهة لا ترسله)،
  ينسخ الأصول كلها إلى `_arabic_patch_backup` أولاً، ثم يكتب كل ملف مؤقتاً ويتحقق منه ويستبدل ذرّياً، ثم تحقق نهائي.
- الإزالة: تتحقق من سلامة النسخة الاحتياطية بالـsha قبل أي تغيير، تعيد الأصل وتتحقق، ثم تحذف النسخة الاحتياطية.
- الأمان: لا خادم HTTP؛ CSP صارم (`default-src 'self'`)؛ بلا صلاحيات إضافية (لا fs/shell/http)؛ مسار اللعبة يُتحقق منه في Rust دائماً
  (وجود `ContentBaked/pc/Localizedint.lbf`)، وكل مسار في المانيفست يمرّ بـsafe_join (يمنع `..` والروابط الخارجة).

## اختبار الواجهة في المتصفح
`dev/mock.js` بديل يعمل بـ`?mock` فقط (أو `?mock=bad|installed|upgrade|none|fail`) ولا يُحمَّل داخل التطبيق ولا يلمس القرص:

    python3 -m http.server 8000 --bind 127.0.0.1     # من مجلد app
    # ثم افتح http://127.0.0.1:8000/ui/index.html?mock

## legacy_python/
نموذج Python مرجعي للخوارزمية (لا يُشحن).

## الخطوات التالية
- بناء ويندوز (exe/NSIS): يحتاج جهاز ويندوز أو GitHub Actions على windows-latest، ثم توقيع الملف.
- التوزيع: توليد فروقات (deltas) بدل شحن ملفات اللعبة المعدّلة كاملة (نحو 858MB).
