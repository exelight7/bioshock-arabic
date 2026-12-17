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
use std::time::UNIX_EPOCH;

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
}
impl PatchError {
    pub fn new(code: &'static str, msg: impl Into<String>) -> Self {
        PatchError { code, msg: msg.into(), detail: vec![] }
    }
    fn with(mut self, d: Vec<String>) -> Self {
        self.detail = d;
        self
    }
}
impl From<io::Error> for PatchError {
    fn from(e: io::Error) -> Self {
        PatchError::new("io", format!("تعذّرت القراءة أو الكتابة (أغلق اللعبة وتأكد من المساحة والصلاحيات): {e}"))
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
pub fn safe_join(root: &Path, rel: &str) -> R<PathBuf> {
    let bad = || PatchError::new("bad_path", format!("مسار غير مسموح: {rel}"));
    if rel.is_empty() || rel.contains('\\') || rel.starts_with('/')
        || rel.split('/').any(|c| c.is_empty() || c == "." || c == ".." || c.contains(':'))
    {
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
fn hex(b: &[u8]) -> String {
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

/// ينسخ إلى ملف مؤقت، يقرأه ويقارنه بـwant، ثم يستبدل الهدف ذرّياً. لا يترك نصف ملف.
fn copy_verified(src: &Path, dst: &Path, want: &str, cb: &mut dyn FnMut(u64)) -> R<()> {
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
            return Err(PatchError::new("verify", format!("فشل التحقق بعد النسخ: {n}")));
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
    fn phase(&self, name: &str, lo: u32, hi: u32, units: u64) {
        let mut g = self.0.lock().unwrap();
        g.d.phase = name.into();
        g.lo = lo;
        g.hi = hi;
        g.units = 0;
        g.total_units = units.max(1);
        g.d.percent = g.d.percent.max(if units == 0 { hi } else { lo });
    }
    fn file(&self, rel: &str, n: usize) {
        let mut g = self.0.lock().unwrap();
        g.d.current_file = rel.rsplit('/').next().unwrap_or(rel).into();
        g.d.done = n;
    }
    fn add(&self, n: u64) {
        let mut g = self.0.lock().unwrap();
        g.units += n;
        let f = (g.units as f64 / g.total_units as f64).min(1.0);
        let p = g.lo + ((g.hi - g.lo) as f64 * f) as u32;
        g.d.percent = g.d.percent.max(p);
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
}
#[derive(Deserialize)]
struct Manifest {
    version: String,
    files: BTreeMap<String, Entry>,
}
pub struct Patch {
    pub dir: PathBuf,
    pub version: String,
    pub files: BTreeMap<String, Entry>,
}
#[derive(Serialize, Debug)]
pub struct Mismatch {
    pub file: String,
    pub reason: &'static str,
}
#[derive(Serialize, Debug)]
pub struct Inspect {
    pub status: &'static str,
    pub mismatches: Vec<Mismatch>,
    pub patched: usize,
    pub backup_exists: bool,
}

impl Patch {
    pub fn load(dir: &Path) -> R<Patch> {
        let m: Manifest = fs::read(dir.join("manifest.json"))
            .map_err(|e| e.to_string())
            .and_then(|b| serde_json::from_slice(&b).map_err(|e| e.to_string()))
            .map_err(|e| PatchError::new("no_patch", format!("ملفات التعريب غير موجودة أو تالفة ({e}). اضبط L10N_PATCH_DIR.")))?;
        for rel in m.files.keys() {
            safe_join(dir, &format!("files/{rel}"))?;
        }
        Ok(Patch { dir: dir.to_path_buf(), version: m.version, files: m.files })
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
    pub fn inspect(&self, game: &Path) -> R<Inspect> {
        let (mut mism, mut n_orig, mut n_patch, mut n_old) = (vec![], 0, 0, 0);
        for (rel, e) in &self.files {
            let p = safe_join(game, rel)?;
            if !p.is_file() {
                if !e.original.is_empty() {
                    mism.push(Mismatch { file: rel.clone(), reason: "missing" });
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
                mism.push(Mismatch { file: rel.clone(), reason: "different" });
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
            return Err(PatchError::new("incompatible",
                "نسخة اللعبة تختلف عن التي بُني عليها التعريب. حدّث اللعبة من Steam (التحقق من سلامة الملفات) ثم أعد الفحص.")
                .with(info.mismatches.iter().map(|m| m.file.clone()).collect()));
        }
        let order = self.ordered();
        let bk = game.join(BACKUP);
        let mut jobs = vec![]; // (rel, src, dst, sha المتوقع)
        for r in &order {
            let src = safe_join(&self.dir, &format!("files/{r}"))?;
            if !src.is_file() {
                return Err(PatchError::new("no_patch", format!("ملف التعريب ناقص: {r}")));
            }
            jobs.push((r.clone(), src, safe_join(game, r)?, self.files[r].patched.clone()));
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
                        .with(vec![r.clone()]));
                }
                continue;
            }
            let b_ok = b.is_file() && sha256_file(&b, &mut |_| {})? == h;
            if (h == e.original && !b_ok) || (h != e.original && !b.is_file()) {
                todo.push((r.clone(), d.clone(), b, h));
            }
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
                return Err(PatchError::new("verify", format!("فشل التحقق النهائي: {r}")).with(vec![r.clone()]));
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
        let (mut plan, mut missing) = (vec![], vec![]); // plan: (rel, الملف، النسخة الاحتياطية أو None)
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
                "النسخة الاحتياطية ناقصة، فلا يمكن استعادة الأصل. استعمل «التحقق من سلامة الملفات» في Steam.").with(missing));
        }
        let size = |p: &Path| fs::metadata(p).map(|m| m.len()).unwrap_or(0);
        let bsum: u64 = plan.iter().filter_map(|p| p.2.as_ref()).map(|b| size(b)).sum();
        // نتحقق من كل نسخة احتياطية قبل المساس بأي ملف
        prog.phase("verify", 0, 30, bsum);
        for (r, _, b) in &plan {
            prog.file(r, 0);
            if let Some(b) = b {
                if sha256_file(b, &mut |n| prog.add(n))? != self.files[r].original {
                    return Err(PatchError::new("bad_backup", format!("النسخة الاحتياطية تالفة: {r}. لم يُغيَّر شيء.")).with(vec![r.clone()]));
                }
            }
        }
        prog.phase("films", 30, 100, 2 * bsum);
        for (i, (r, d, b)) in plan.iter().enumerate() {
            prog.file(r, i + 1);
            match b {
                Some(b) => copy_verified(b, d, &self.files[r].original, &mut |n| prog.add(n))?,
                None => fs::remove_file(d)?,
            }
        }
        // الاستعادة تحققت، فنحذف النسخة الاحتياطية كي لا تُستعاد أصول قديمة فوق تحديث لاحق
        for (_, _, b) in &plan {
            if let Some(b) = b {
                let _ = fs::remove_file(b);
            }
        }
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
