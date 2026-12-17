تعريب BioShock Remastered - الإصدار 1.0.0

التثبيت (ويندوز): انقر بالزر الأيمن على install.ps1 > Run with PowerShell،
أو: powershell -ExecutionPolicy Bypass -File install.ps1 "مسار اللعبة"
بايثون: python install.py "مسار اللعبة"

الباتش يتحقق من نسخة اللعبة، ويأخذ نسخة احتياطية في _arabic_patch_backup داخل مجلد اللعبة.
الإزالة: uninstall.ps1 أو uninstall.py بنفس الطريقة، أو "التحقق من سلامة الملفات" في Steam.
تحديث اللعبة قد يمسح التعريب: أعد التثبيت، وإذا رفض بسبب اختلاف النسخة انتظر تحديث الباتش.

لينكس (Steam/Proton): أغلق اللعبة ثم:
  python3 install.py "$HOME/.local/share/Steam/steamapps/common/BioShock Remastered"
  python3 uninstall.py "$HOME/.local/share/Steam/steamapps/common/BioShock Remastered"

الترقية من إصدار تعريب أقدم: شغّل الإزالة أولاً ثم ثبّت الإصدار الجديد.
نسخة اللعبة المدعومة: Steam 409710، بناء 27327739. للعب الفردي فقط.

تنبيه: مجلد files يحوي ملفات كاملة معدّلة من اللعبة (نصوص وخط و17 فيلماً)، فهو لاستعمالك الشخصي مع نسختك. لا تنشره كما هو.

الخطوط: Alexandria وFirjar (رخصة SIL OFL 1.1) وDroid Kufi (رخصة Apache 2.0). نصوص الرخص في مجلد licenses.
