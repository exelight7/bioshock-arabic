# عقد الإصدار 1.0.2 بين المحرك (Rust) والواجهة (JS)

مرجع مشترك بين وكيل المحرك ووكيل الواجهة. من يحتاج تغيير العقد يخبر المنسّق ولا يغيّره منفرداً.

## الأهداف
1. اكتشاف ذكي لمكان اللعبة تلقائياً.
2. تثبيت مرن: لا رفض بلا سبب. كل رفض له سبب بالعربية وحل بزر واحد.
3. نظام تحديث سريع: يحمّل الملفات المتغيرة فقط ويتحقق منها بـsha256.
4. أيقونة منارة (وكيل مستقل، لا يمسّ هذا العقد).

نسخة التطبيق 1.0.2 (`CARGO_PKG_VERSION`). محتوى الباتش نفسه محتوى 1.0.1.

## الأوامر (Tauri commands)
الموجودة وتبقى: `get_state`, `detect`, `set_dir(path)`, `install(force?)`, `uninstall`, `get_progress`, `launch_game`.

الجديدة:
- `validate_steam()` يفتح `steam://validate/409710` (ويندوز: explorer، لينكس: xdg-open).
- `check_update()` غير متزامن، مهلة 6 ثوانٍ، **لا يرمي خطأ أبداً** (الخطأ داخل النتيجة):
  `{checked: bool, error: string|null, installer: {current, latest, newer: bool, page_url}, payload: {local, remote, newer: bool, files: number, bytes: number}}`
- `apply_update()` يبدأ تنزيل الملفات المتغيرة في خيط خلفي، والتقدم عبر `get_progress` بـ`op:"update"` ومراحله `download` (0-95) ثم `verify` (95-100). عند النجاح `get_state` يعيد الباتش الجديد.
- `open_release_page()` يفتح صفحة الإصدار الأخير في المتصفح (للمثبّت الجديد).

## Snapshot (يعيده get_state وdetect وset_dir)
الحقول الحالية تبقى، مع:
- `app_version: string`
- `candidates: [{path, label}]` (بدل مصفوفة نصوص). `label` مثل «Steam — D:\SteamLibrary» أو «Epic Games» أو «مسح الأقراص».
- `scanning: false` (الاكتشاف متزامن وسريع، أقل من ثانيتين، فلا حالة مسح طويلة)
- `mismatches: [{file, reason: "missing"|"different", explain}]` و`explain` جملة عربية مفهومة (مثلاً: «هذا الملف تغيّر عن الأصل: ربما تحديث للعبة أو تعريب سابق»).
- `can_force: bool` صحيح حين الحالة `incompatible` ويمكن المتابعة على مسؤولية المستخدم (يُنسخ الموجود نسخة احتياطية أولاً).
- `status`: `ready | installed | upgrade | partial | incompatible | not_found | no_patch`.

## PatchError
`{code, msg, detail: string[], fix: null | "validate_steam" | "force" | "close_game" | "run_admin" | "free_space" | "retry"}`
الرموز: `incompatible` (fix: validate_steam)، `no_backup` (validate_steam)، `locked` (close_game)، `game_running` (close_game)، `permission` (run_admin)، `no_space` (free_space)، `verify` (retry)، `io`، `no_patch`، `not_game`، `bad_path`، `bad_backup`، `net`، `update_verify`.
القاعدة: الواجهة تعرض `msg` كما هي، وتعرض زر الحل المقابل لـ`fix` (والمحرك مسؤول عن أن تكون `msg` عربية واضحة).

## manifest.json (متوافق مع القديم؛ الحقول الجديدة اختيارية)
- أعلى المستوى: `version`, `installer: {version, page}` اختياري.
- لكل ملف: `original`, `patched`, `previous[]` كما هي، مع `size` (بايت الملف المعدّل) و`url` (رابط https مباشر للملف المعدّل).
- رابط الـmanifest البعيد: `https://github.com/exelight7/bioshock-arabic/releases/latest/download/manifest.json`، ويُتجاوز بمتغير بيئة `L10N_UPDATE_URL` (للاختبار على خادم محلي فقط).
- روابط الملفات المقبولة: تبدأ بـ`https://github.com/exelight7/bioshock-arabic/releases/download/` (أو أصل `L10N_UPDATE_URL` في الاختبار). غير ذلك يُرفض.

## مصادر الباتش محلياً
ترتيب البحث عن ملف التعريب: مجلد التحديث `{LOCALAPPDATA|XDG_DATA_HOME|~/.local/share}/BioShockArabic/payload/files/` أولاً، ثم `patch/` بجانب الـexe أو الـexe داخل مجلد الباتش، ثم `L10N_PATCH_DIR`. الـmanifest المعتمد هو الأحدث إصداراً بين ما في مجلد التحديث وما هو مجمَّع. كل ما يُنسخ للعبة يُتحقق منه بـsha256 كما الآن.

## قواعد المنع (لا تُضعَف)
sha256 بعد كل نسخ، نسخة احتياطية قبل أي تعديل، `safe_join` لكل مسار، رفض أي رابط خارج النطاق المسموح، ولا تنفيذ لأي ملف منزَّل (الملفات بيانات للعبة فقط).
