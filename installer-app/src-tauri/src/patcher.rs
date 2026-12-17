//! منطق التثبيت والإزالة. نفس خوارزمية install.py وuninstall.py في إصدار 1.0.0 دون إضعاف أي تحقق:
//! sha256 للأصل والمعدّل، رفض النسخة المختلفة إلا بـforce صريح، نسخة احتياطية في
//! _arabic_patch_backup، وتحقق بعد كل نسخ. لا يُقرأ أي ملف كاملاً في الذاكرة.
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, HashMap};
use std::fs::{self, File};
use std::io::{self, BufReader, BufWriter, Read, Write};
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, UNIX_EPOCH};

pub const APP_ID: &str = "409710";
pub const SUPPORTED_BUILD: &str = "27327739";
pub const BACKUP: &str = "_arabic_patch_backup";
const TMP: &str = ".arabic_tmp";
const CHUNK: usize = 1 << 20;

#[derive(Debug, Clone, Serialize)]
pub struct PatchError {
    pub code: &'static str,
    pub msg: String,
    pub detail: Vec<String>,
    /// الحل بزر واحد تعرضه الواجهة: validate_steam | force | close_game | run_admin | free_space | retry
    pub fix: Option<&'static str>,
}
impl PatchError {
    pub fn new(code: &'static str, msg: impl Into<String>) -> Self {
        PatchError { code, msg: msg.into(), detail: vec![], fix: None }
    }
    pub fn with(mut self, d: Vec<String>) -> Self {
        self.detail = d;
        self
    }
    pub fn with_fix(mut self, f: &'static str) -> Self {
        self.fix = Some(f);
        self
    }
}
/// رمز نظام التشغيل (ويندوز أو يونكس) إلى رمز العقد: locked | permission | no_space | io.
fn classify(raw: Option<i32>) -> &'static str {
    match (cfg!(windows), raw) {
        (true, Some(32 | 33)) | (false, Some(26)) => "locked", // مشاركة/قفل، وETXTBSY
        (true, Some(5)) | (false, Some(1 | 13 | 30)) => "permission", // EPERM/EACCES/EROFS
        (true, Some(112 | 39)) | (false, Some(28)) => "no_space",
        _ => "io",
    }
}
impl From<io::Error> for PatchError {
    fn from(e: io::Error) -> Self {
        let d = vec![e.to_string()];
        match classify(e.raw_os_error()) {
            "locked" => PatchError::new("locked", "ملف تستخدمه الآن اللعبة أو برنامج الحماية أو Steam. أغلق اللعبة وانتظر لحظات ثم أعد المحاولة.").with_fix("close_game"),
            "permission" => PatchError::new("permission", "لا نملك صلاحية الكتابة في مجلد اللعبة (غالباً مجلد محمي). شغّل المثبّت كمسؤول ثم أعد المحاولة.").with_fix("run_admin"),
            "no_space" => PatchError::new("no_space", "لا توجد مساحة كافية على القرص. حرّر مساحة ثم أعد المحاولة.").with_fix("free_space"),
            _ => PatchError::new("io", "تعذّرت القراءة أو الكتابة. تأكد من أن اللعبة مغلقة ومن المساحة والصلاحيات ثم أعد المحاولة.").with_fix("retry"),
        }
        .with(d)
    }
}
type R<T> = Result<T, PatchError>;

// ---------- مسارات آمنة ----------
pub fn marker(game: &Path) -> PathBuf {
    game.join("ContentBaked").join("pc").join("Localizedint.lbf")
}
pub fn is_game_dir(p: &Path) -> bool {
    marker(p).is_file()
}

/// مسار rel النسبي داخل root حصراً: يمنع .. والمطلق والروابط التي تخرج من الجذر.
pub fn rel_ok(rel: &str) -> bool {
    !(rel.is_empty() || rel.contains('\\') || rel.starts_with('/')
        || rel.split('/').any(|c| c.is_empty() || c == "." || c == ".." || c.contains(':')))
}
pub fn safe_join(root: &Path, rel: &str) -> R<PathBuf> {
    let bad = || PatchError::new("bad_path", format!("مسار غير مسموح: {rel}"));
    if !rel_ok(rel) {
        return Err(bad());
    }
    let mut p = root.to_path_buf();
    rel.split('/').for_each(|c| p.push(c));
    // جذر غير موجود بعد (مجلد النسخ الاحتياطي): لا رابط رمزي بداخله، ويكفي الفحص النصي أعلاه
    let Ok(r) = fs::canonicalize(root) else { return Ok(p) };
    let mut a = p.as_path();
    while !a.exists() {
        a = a.parent().ok_or_else(bad)?;
    }
    if !fs::canonicalize(a).map_err(|_| bad())?.starts_with(&r) {
        return Err(bad());
    }
    Ok(p)
}

// ---------- sha256 بمقاطع ----------
pub(crate) fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}
pub fn sha256_file(path: &Path, cb: &mut dyn FnMut(u64)) -> io::Result<String> {
    let mut f = File::open(path)?;
    let (mut h, mut buf) = (Sha256::new(), vec![0u8; CHUNK]);
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        h.update(&buf[..n]);
        cb(n as u64);
    }
    Ok(hex(&h.finalize()))
}
type CacheKey = (PathBuf, u64, u128);
static CACHE: OnceLock<Mutex<HashMap<CacheKey, String>>> = OnceLock::new();
/// للفحص السريع فقط: يُعاد حساب sha إذا تغيّر الحجم أو وقت التعديل. التحقق النهائي لا يستعمله.
fn sha_cached(path: &Path) -> io::Result<String> {
    let m = fs::metadata(path)?;
    let t = m.modified()?.duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    let key = (fs::canonicalize(path)?, m.len(), t);
    let cache = CACHE.get_or_init(Default::default);
    if let Some(h) = cache.lock().unwrap().get(&key) {
        return Ok(h.clone());
    }
    let h = sha256_file(path, &mut |_| {})?;
    cache.lock().unwrap().insert(key, h.clone());
    Ok(h)
}

const LOCK_DELAY: Duration = Duration::from_millis(400);
/// القفل المؤقت شائع (برنامج الحماية وSteam يقفلان الملف لحظة): 3 إعادات بينها فاصل قبل الإبلاغ.
fn retry<T>(delay: Duration, mut f: impl FnMut() -> R<T>) -> R<T> {
    let mut r = f();
    for _ in 0..3 {
        match &r {
            Err(e) if e.code == "locked" => {
                std::thread::sleep(delay);
                r = f();
            }
            _ => break,
        }
    }
    r
}

/// ينسخ إلى ملف مؤقت، يقرأه ويقارنه بـwant، ثم يستبدل الهدف ذرّياً. لا يترك نصف ملف.
fn copy_verified(src: &Path, dst: &Path, want: &str, cb: &mut dyn FnMut(u64)) -> R<()> {
    retry(LOCK_DELAY, || copy_once(src, dst, want, cb))
}
fn copy_once(src: &Path, dst: &Path, want: &str, cb: &mut dyn FnMut(u64)) -> R<()> {
    if let Some(p) = dst.parent() {
        fs::create_dir_all(p)?;
    }
    let mut tmp = dst.as_os_str().to_owned();
    tmp.push(TMP);
    let tmp = PathBuf::from(tmp);
    let r = (|| -> R<()> {
        let mut a = BufReader::with_capacity(CHUNK, File::open(src)?);
        let mut b = BufWriter::with_capacity(CHUNK, File::create(&tmp)?);
        let mut buf = vec![0u8; CHUNK];
        loop {
            let n = a.read(&mut buf)?;
            if n == 0 {
                break;
            }
            b.write_all(&buf[..n])?;
            cb(n as u64);
        }
        b.flush()?;
        b.get_ref().sync_all()?;
        drop(b);
        if let Ok(m) = fs::metadata(src) {
            let _ = fs::set_permissions(&tmp, m.permissions());
        }
        if sha256_file(&tmp, cb)? != want {
            let n = dst.file_name().map(|s| s.to_string_lossy().into_owned()).unwrap_or_default();
            return Err(PatchError::new("verify", format!("فشل التحقق بعد النسخ: {n}")).with_fix("retry"));
        }
        fs::rename(&tmp, dst)?;
        Ok(())
    })();
    if r.is_err() {
        let _ = fs::remove_file(&tmp);
    }
    r
}

// ---------- التقدم المشترك ----------
#[derive(Clone, Serialize, Default, Debug)]
pub struct ProgressData {
    pub op: Option<String>,
    pub running: bool,
    pub phase: String,
    pub current_file: String,
    pub done: usize,
    pub total: usize,
    pub percent: u32,
    pub error: Option<PatchError>,
}
#[derive(Default)]
struct Inner {
    d: ProgressData,
    lo: u32,
    hi: u32,
    units: u64,
    total_units: u64,
}
#[derive(Default)]
pub struct Progress(Mutex<Inner>);

impl Progress {
    pub fn snapshot(&self) -> ProgressData {
        self.0.lock().unwrap().d.clone()
    }
    /// يحجز العملية؛ false إن كانت هناك عملية جارية.
    pub fn try_start(&self, op: &str, total: usize) -> bool {
        let mut g = self.0.lock().unwrap();
        if g.d.running {
            return false;
        }
        *g = Inner::default();
        g.d = ProgressData { op: Some(op.into()), running: true, phase: "check".into(), total, ..Default::default() };
        true
    }
    pub fn phase(&self, name: &str, lo: u32, hi: u32, units: u64) {
        let mut g = self.0.lock().unwrap();
        g.d.phase = name.into();
        g.lo = lo;
        g.hi = hi;
        g.units = 0;
        g.total_units = units.max(1);
        g.d.percent = g.d.percent.max(if units == 0 { hi } else { lo });
    }
    pub fn file(&self, rel: &str, n: usize) {
        let mut g = self.0.lock().unwrap();
        g.d.current_file = rel.rsplit('/').next().unwrap_or(rel).into();
        g.d.done = n;
    }
    pub fn add(&self, n: u64) {
        let mut g = self.0.lock().unwrap();
        g.units += n;
        let f = (g.units as f64 / g.total_units as f64).min(1.0);
        let p = g.lo + ((g.hi - g.lo) as f64 * f) as u32;
        g.d.percent = g.d.percent.max(p);
    }
    pub fn set_total(&self, n: usize) {
        self.0.lock().unwrap().d.total = n;
    }
    pub fn finish(&self) {
        let mut g = self.0.lock().unwrap();
        g.d.phase = "done".into();
        g.d.percent = 100;
        g.d.running = false;
        g.d.done = g.d.total;
    }
    pub fn fail(&self, e: PatchError) {
        let mut g = self.0.lock().unwrap();
        g.d.phase = "error".into();
        g.d.running = false;
        g.d.error = Some(e);
    }
}

// ---------- الباتش ----------
#[derive(Deserialize, Clone, Debug)]
pub struct Entry {
    pub original: String, // فارغ إن كان الملف جديداً (لا أصل له)
    pub patched: String,
    /// sha الملف في إصدارات تعريب سابقة: يُحدَّث مباشرة، وأصله في النسخة الاحتياطية
    #[serde(default)]
    pub previous: Vec<String>,
    /// حجم الملف المعدّل ورابطه المباشر: للتحديث عبر الشبكة فقط
    #[serde(default)]
    pub size: u64,
    #[serde(default)]
    pub url: Option<String>,
}
#[derive(Deserialize, Clone, Debug)]
pub struct InstallerInfo {
    pub version: String,
    #[serde(default)]
    pub page: Option<String>,
}
#[derive(Deserialize, Debug)]
pub struct Manifest {
    pub version: String,
    pub files: BTreeMap<String, Entry>,
    #[serde(default)]
    pub installer: Option<InstallerInfo>,
}
/// «1.0.10» > «1.0.9». مقارنة أرقام فقط، وما بعد - أو + يُهمل.
pub fn ver_gt(a: &str, b: &str) -> bool {
    let key = |v: &str| -> Vec<u64> {
        v.trim_start_matches('v').split(['-', '+']).next().unwrap_or("").split('.').map(|p| p.parse().unwrap_or(0)).collect()
    };
    let (mut x, mut y) = (key(a), key(b));
    let n = x.len().max(y.len());
    x.resize(n, 0);
    y.resize(n, 0);
    x > y
}

/// مجلد التحديث: يُكتب فيه manifest.json وfiles/ المنزَّلة. L10N_UPDATE_DIR للاختبار فقط.
pub fn payload_dir() -> PathBuf {
    if let Some(p) = std::env::var_os("L10N_UPDATE_DIR") {
        return PathBuf::from(p);
    }
    let base = if cfg!(windows) {
        std::env::var_os("LOCALAPPDATA").map(PathBuf::from)
    } else {
        std::env::var_os("XDG_DATA_HOME").map(PathBuf::from).or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".local/share")))
    };
    base.unwrap_or_default().join("BioShockArabic").join("payload")
}
/// مصادر ملفات الباتش بالترتيب: مجلد التحديث، ثم patch/ بجوار البرنامج أو البرنامج داخل مجلد الباتش، ثم L10N_PATCH_DIR.
pub fn sources() -> Vec<PathBuf> {
    let exe_dir = std::env::current_exe().ok().and_then(|e| e.parent().map(PathBuf::from)).unwrap_or_default();
    let mut v = vec![payload_dir(), exe_dir.join("patch"), exe_dir];
    let env = std::env::var_os("L10N_PATCH_DIR");
    v.extend(env.clone().map(PathBuf::from));
    // مسار التطوير: لا يُضمَّن في نسخة release حتى لا يتسرب مسار جهاز المطوّر
    #[cfg(debug_assertions)]
    if env.is_none() {
        v.push(PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/../../../BioShock_AR/09_release/v1.0.1/BioShock_Arabic_v1.0.1")));
    }
    v.retain(|d| d.join("manifest.json").is_file() || d.join("files").is_dir());
    v
}

pub struct Patch {
    /// مصادر الملفات بالترتيب: كل ملف يؤخذ من أول مصدر يحويه
    pub dirs: Vec<PathBuf>,
    pub version: String,
    pub files: BTreeMap<String, Entry>,
    pub installer: Option<InstallerInfo>,
}
#[derive(Serialize, Debug)]
pub struct Mismatch {
    pub file: String,
    pub reason: &'static str,
    /// جملة بشرية غير تقنية تعرضها الواجهة
    pub explain: &'static str,
}
#[derive(Serialize, Debug)]
pub struct Inspect {
    pub status: &'static str,
    pub mismatches: Vec<Mismatch>,
    pub patched: usize,
    pub backup_exists: bool,
}
const FORCED: &str = "forced.json"; // sha الملفات الغريبة التي حُفظت نسخةً احتياطية بـforce: كي تُستعاد كما كانت
fn forced_map(bk: &Path) -> BTreeMap<String, String> {
    fs::read(bk.join(FORCED)).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
}

impl Patch {
    pub fn load(dir: &Path) -> R<Patch> {
        Self::load_all(&[dir.to_path_buf()])
    }
    /// يعتمد manifest الأحدث إصداراً بين المصادر (عند التساوي الأسبق في القائمة). التالف يُتخطّى ما دام غيره سليماً.
    pub fn load_all(dirs: &[PathBuf]) -> R<Patch> {
        let (mut best, mut first_err): (Option<(Manifest, usize)>, Option<PatchError>) = (None, None);
        for (i, dir) in dirs.iter().enumerate() {
            let r = fs::read(dir.join("manifest.json"))
                .map_err(|e| e.to_string())
                .and_then(|b| serde_json::from_slice::<Manifest>(&b).map_err(|e| e.to_string()))
                .map_err(|e| PatchError::new("no_patch", format!("ملفات التعريب غير موجودة أو تالفة ({e}). إن ظهر تحديث فاضغط «حدّث الآن» لتنزيلها، أو نزّل البرنامج من جديد.")))
                .and_then(|m| m.files.keys().try_for_each(|rel| safe_join(dir, &format!("files/{rel}")).map(|_| ())).map(|_| m));
            match r {
                Ok(m) if best.as_ref().map_or(true, |(b, _)| ver_gt(&m.version, &b.version)) => best = Some((m, i)),
                Ok(_) => {}
                Err(e) => first_err = first_err.or(Some(e)),
            }
        }
        let Some((m, _)) = best else {
            return Err(first_err.unwrap_or_else(|| PatchError::new("no_patch", "لم نجد ملفات التعريب بجانب البرنامج. إن ظهر تحديث فاضغط «حدّث الآن» لتنزيلها، أو ضع مجلد patch بجانب البرنامج.")));
        };
        Ok(Patch { dirs: dirs.to_vec(), version: m.version, files: m.files, installer: m.installer })
    }
    /// ملف التعريب rel من أول مصدر يحويه؛ إن وُجد في أكثر من مصدر فالذي يطابق sha (ملف قديم متبقٍّ لا يعطّل شيئاً).
    fn source(&self, rel: &str) -> R<PathBuf> {
        let mut found = vec![];
        for d in &self.dirs {
            let p = safe_join(d, &format!("files/{rel}"))?;
            if p.is_file() {
                found.push(p);
            }
        }
        let want = &self.files[rel].patched;
        match found.len() {
            0 => Err(PatchError::new("no_patch", format!("ملف التعريب ناقص: {rel}"))),
            1 => Ok(found.remove(0)),
            _ => Ok(found.iter().find(|p| sha_cached(p).ok().as_ref() == Some(want)).unwrap_or(&found[0]).clone()),
        }
    }
    fn is_film(rel: &str) -> bool {
        rel.to_lowercase().ends_with(".bik")
    }
    /// النصوص والخط أولاً ثم الأفلام.
    pub fn ordered(&self) -> Vec<String> {
        let mut v: Vec<String> = self.files.keys().cloned().collect();
        v.sort_by_key(|r| (Self::is_film(r), r.clone()));
        v
    }

    /// يصنّف مجلد اللعبة من sha لكل ملف: ready, installed, upgrade, partial, incompatible.
    /// رقم بناء Steam لا يدخل هنا أبداً: الحكم للملفات وحدها.
    pub fn inspect(&self, game: &Path) -> R<Inspect> {
        let (mut mism, mut n_orig, mut n_patch, mut n_old) = (vec![], 0, 0, 0);
        for (rel, e) in &self.files {
            let p = safe_join(game, rel)?;
            if !p.is_file() {
                if !e.original.is_empty() {
                    mism.push(Mismatch { file: rel.clone(), reason: "missing",
                        explain: "هذا الملف غير موجود في مجلد اللعبة: ربما حُذف أو لم يكتمل تنزيل اللعبة" });
                }
                continue;
            }
            let h = sha_cached(&p)?;
            if h == e.patched {
                n_patch += 1;
            } else if h == e.original {
                n_orig += 1;
            } else if e.previous.contains(&h) {
                n_old += 1;
            } else if !e.original.is_empty() {
                mism.push(Mismatch { file: rel.clone(), reason: "different",
                    explain: "هذا الملف تغيّر عن الأصل: ربما تحديث للعبة أو تعريب سابق" });
            }
        }
        let n = self.files.len();
        let status = if !mism.is_empty() { "incompatible" } else if n_patch == n { "installed" }
            else if n_orig == n { "ready" } else if n_old > 0 { "upgrade" } else { "partial" };
        Ok(Inspect { status, mismatches: mism, patched: n_patch, backup_exists: game.join(BACKUP).is_dir() })
    }

    pub fn install(&self, game: &Path, prog: &Progress, force: bool) -> R<()> {
        if !is_game_dir(game) {
            return Err(PatchError::new("not_game", "المجلد ليس مجلد BioShock Remastered"));
        }
        let info = self.inspect(game)?;
        if !info.mismatches.is_empty() && !force {
            return Err(PatchError::new("incompatible", format!(
                "{} من ملفات اللعبة تختلف عن التي بُني عليها التعريب. الأسهل: «التحقق من سلامة الملفات» في Steam. أو تابع على مسؤوليتك وسنحفظ ملفاتك الحالية نسخةً احتياطية أولاً.",
                info.mismatches.len()))
                .with_fix("validate_steam")
                .with(info.mismatches.iter().map(|m| m.file.clone()).collect()));
        }
        let order = self.ordered();
        let bk = game.join(BACKUP);
        let mut jobs = vec![]; // (rel, src, dst, sha المتوقع)
        for r in &order {
            jobs.push((r.clone(), self.source(r)?, safe_join(game, r)?, self.files[r].patched.clone()));
        }
        // ما يحتاج نسخة احتياطية: الأصل الحالي، أو ملف غريب (force) لا نسخة له بعد
        let mut todo = vec![];
        for (r, _, d, _) in &jobs {
            let e = &self.files[r];
            if e.original.is_empty() || !d.is_file() {
                continue;
            }
            let h = sha_cached(d)?;
            if h == e.patched {
                continue;
            }
            let b = safe_join(&bk, r)?;
            // ملف إصدار سابق: أصله يجب أن يكون في النسخة الاحتياطية، وإلا لا نحدّث كي لا يضيع الأصل
            if e.previous.contains(&h) {
                if !(b.is_file() && sha256_file(&b, &mut |_| {})? == e.original) {
                    return Err(PatchError::new("no_backup",
                        "النسخة الاحتياطية للإصدار السابق ناقصة، فلا يمكن التحديث دون أن يضيع الأصل. استعمل «التحقق من سلامة الملفات» في Steam ثم ثبّت من جديد.")
                        .with_fix("validate_steam").with(vec![r.clone()]));
                }
                continue;
            }
            let b_ok = b.is_file() && sha256_file(&b, &mut |_| {})? == h;
            if (h == e.original && !b_ok) || (h != e.original && !b.is_file()) {
                todo.push((r.clone(), d.clone(), b, h));
            }
        }
        // الملفات الغريبة تُسجَّل sha كل منها قبل الكتابة، فتعيدها الإزالة كما كانت
        let foreign: Vec<_> = todo.iter().filter(|t| t.3 != self.files[&t.0].original).collect();
        if !foreign.is_empty() {
            let mut m = forced_map(&bk);
            m.extend(foreign.iter().map(|t| (t.0.clone(), t.3.clone())));
            fs::create_dir_all(&bk)?;
            fs::write(bk.join(FORCED), serde_json::to_vec(&m).unwrap_or_default())?;
        }
        // 1) كل النسخ الاحتياطية قبل كتابة أي تعريب
        let size = |p: &Path| fs::metadata(p).map(|m| m.len()).unwrap_or(0);
        prog.phase("backup", 0, 18, 2 * todo.iter().map(|t| size(&t.1)).sum::<u64>());
        for (i, (r, d, b, h)) in todo.iter().enumerate() {
            prog.file(r, i + 1);
            copy_verified(d, b, h, &mut |n| prog.add(n))?;
        }
        // 2) النصوص والخط ثم الأفلام، وكل ملف يُتحقق منه بعد نسخه
        for (g, lo, hi, film) in [("texts", 18, 32, false), ("films", 32, 90, true)] {
            let part: Vec<_> = jobs.iter().enumerate().filter(|(_, j)| Self::is_film(&j.0) == film).collect();
            prog.phase(g, lo, hi, 2 * part.iter().map(|(_, j)| size(&j.1)).sum::<u64>());
            for (i, (r, s, d, h)) in part {
                prog.file(r, i + 1);
                copy_verified(s, d, h, &mut |n| prog.add(n))?;
            }
        }
        // 3) تحقق نهائي من كل الملفات
        prog.phase("verify", 90, 100, jobs.iter().map(|j| size(&j.2)).sum());
        for (i, (r, _, d, h)) in jobs.iter().enumerate() {
            prog.file(r, i + 1);
            if sha256_file(d, &mut |n| prog.add(n))? != *h {
                return Err(PatchError::new("verify", format!("فشل التحقق النهائي: {r}")).with_fix("retry").with(vec![r.clone()]));
            }
        }
        prog.finish();
        Ok(())
    }

    pub fn uninstall(&self, game: &Path, prog: &Progress) -> R<()> {
        if !is_game_dir(game) {
            return Err(PatchError::new("not_game", "المجلد ليس مجلد BioShock Remastered"));
        }
        let bk = game.join(BACKUP);
        let forced = forced_map(&bk);
        let want = |r: &str| forced.get(r).cloned().unwrap_or_else(|| self.files[r].original.clone()); // ما يجب أن تحويه النسخة الاحتياطية
        let (mut plan, mut missing) = (vec![], vec![]); // plan: (rel، الملف، النسخة الاحتياطية أو None)
        for r in self.ordered() {
            let e = &self.files[&r];
            let (d, b) = (safe_join(game, &r)?, safe_join(&bk, &r)?);
            let cur = if d.is_file() { Some(sha_cached(&d)?) } else { None };
            if !e.original.is_empty() && cur.as_deref() == Some(e.original.as_str()) {
                continue; // أصلي أصلاً
            }
            if b.is_file() {
                plan.push((r, d, Some(b)));
            } else if !e.original.is_empty() {
                missing.push(r);
            } else if d.is_file() {
                plan.push((r, d, None)); // ملف أضافه التعريب فقط
            }
        }
        if !missing.is_empty() {
            return Err(PatchError::new("no_backup",
                "النسخة الاحتياطية ناقصة، فلا يمكن استعادة الأصل. استعمل «التحقق من سلامة الملفات» في Steam.")
                .with_fix("validate_steam").with(missing));
        }
        let size = |p: &Path| fs::metadata(p).map(|m| m.len()).unwrap_or(0);
        let bsum: u64 = plan.iter().filter_map(|p| p.2.as_ref()).map(|b| size(b)).sum();
        // نتحقق من كل نسخة احتياطية قبل المساس بأي ملف
        prog.phase("verify", 0, 30, bsum);
        for (r, _, b) in &plan {
            prog.file(r, 0);
            if let Some(b) = b {
                if sha256_file(b, &mut |n| prog.add(n))? != want(r) {
                    return Err(PatchError::new("bad_backup", format!("النسخة الاحتياطية تالفة: {r}. لم يُغيَّر شيء."))
                        .with_fix("validate_steam").with(vec![r.clone()]));
                }
            }
        }
        prog.phase("films", 30, 100, 2 * bsum);
        for (i, (r, d, b)) in plan.iter().enumerate() {
            prog.file(r, i + 1);
            match b {
                Some(b) => copy_verified(b, d, &want(r), &mut |n| prog.add(n))?,
                None => retry(LOCK_DELAY, || fs::remove_file(d).map_err(Into::into))?,
            }
        }
        // الاستعادة تحققت، فنحذف النسخة الاحتياطية كي لا تُستعاد أصول قديمة فوق تحديث لاحق
        for (_, _, b) in &plan {
            if let Some(b) = b {
                let _ = fs::remove_file(b);
            }
        }
        let _ = fs::remove_file(bk.join(FORCED));
        remove_empty_dirs(&bk);
        prog.finish();
        Ok(())
    }
}

fn remove_empty_dirs(dir: &Path) {
    if let Ok(rd) = fs::read_dir(dir) {
        for e in rd.flatten() {
            if e.path().is_dir() {
                remove_empty_dirs(&e.path());
            }
        }
    }
    let _ = fs::remove_dir(dir); // يفشل إن لم يكن فارغاً، وهذا المطلوب
}

#[cfg(test)]
mod tests;
