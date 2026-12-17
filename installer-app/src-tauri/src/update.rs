//! تحديث الباتش: ينزّل الملفات المتغيرة فقط إلى مجلد التحديث ويتحقق منها بـsha256.
//! الملفات المنزَّلة بيانات للعبة فقط: لا يُنفَّذ منها شيء، والروابط خارج النطاق المسموح تُرفض.
use crate::patcher::{hex, rel_ok, safe_join, sha256_file, ver_gt, Entry, Manifest, Patch, PatchError, Progress};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::Path;
use std::time::Duration;

pub const DEFAULT_URL: &str = "https://github.com/exelight7/bioshock-arabic/releases/latest/download/manifest.json";
pub const RELEASE_PAGE: &str = "https://github.com/exelight7/bioshock-arabic/releases/latest";
const ALLOWED: &str = "https://github.com/exelight7/bioshock-arabic/releases/download/";
const UA: &str = "BioShockArabicInstaller";
const DATA_EXT: [&str; 5] = ["lbf", "swf", "bik", "ttf", "otf"]; // بيانات اللعبة فقط
type R<T> = Result<T, PatchError>;

/// رابط manifest البعيد: L10N_UPDATE_URL (للاختبار على خادم محلي فقط) أو الافتراضي.
pub fn manifest_url() -> String {
    std::env::var("L10N_UPDATE_URL").ok().filter(|u| !u.is_empty()).unwrap_or_else(|| DEFAULT_URL.into())
}
fn origin(url: &str) -> Option<&str> {
    let i = url.find("://")? + 3;
    Some(&url[..url[i..].find('/').map_or(url.len(), |x| i + x)])
}
/// رابط الملف مقبول إن كان تحت مستودع الإصدارات، أو (في الاختبار) تحت أصل رابط الـmanifest البديل.
pub fn url_allowed(url: &str, manifest_url: &str) -> bool {
    url.starts_with(ALLOWED) || (manifest_url != DEFAULT_URL && origin(manifest_url).map_or(false, |o| url.starts_with(&format!("{o}/"))))
}

fn net(e: ureq::Error) -> PatchError {
    let m = match &e {
        ureq::Error::Status(c, _) => format!("خادم التحديث رفض الطلب (رمز {c}). حاول لاحقاً."),
        _ => "تعذّر الاتصال بخادم التحديث. تحقق من الإنترنت ثم أعد المحاولة.".into(),
    };
    PatchError::new("net", m).with_fix("retry").with(vec![e.to_string()])
}
fn agent(manifest_url: &str) -> ureq::Agent {
    ureq::AgentBuilder::new()
        .user_agent(UA)
        .https_only(manifest_url == DEFAULT_URL) // يمنع أيضاً التحويل من https إلى http
        .timeout_connect(Duration::from_secs(6))
        .timeout_read(Duration::from_secs(20))
        .build()
}

/// يمنع manifest بعيداً من كتابة ما ليس بيانات لعبة: مسار آمن تحت ContentBaked وبامتداد بيانات وsha صالح.
fn validate(m: &Manifest) -> R<()> {
    let bad = |f: &str| PatchError::new("net", format!("ملف التحديث غير صالح ({f}). لم يُغيَّر شيء.")).with_fix("retry");
    if m.version.is_empty() {
        return Err(bad("version"));
    }
    for (rel, e) in &m.files {
        let ext = rel.rsplit('.').next().unwrap_or("").to_lowercase();
        let hexed = |s: &str| s.len() == 64 && s.bytes().all(|c| c.is_ascii_hexdigit());
        if !rel_ok(rel) || !rel.starts_with("ContentBaked/") || !DATA_EXT.contains(&ext.as_str()) || !hexed(&e.patched) {
            return Err(bad(rel));
        }
    }
    Ok(())
}

fn fetch_manifest(url: &str) -> R<(Vec<u8>, Manifest)> {
    let resp = agent(url).get(url).timeout(Duration::from_secs(6)).call().map_err(net)?;
    let mut buf = vec![];
    resp.into_reader().take(4 << 20).read_to_end(&mut buf).map_err(|e| PatchError::new("net", "انقطع الاتصال أثناء قراءة ملف التحديث.").with_fix("retry").with(vec![e.to_string()]))?;
    let m: Manifest = serde_json::from_slice(&buf).map_err(|e| PatchError::new("net", "ملف التحديث على الخادم تالف.").with_fix("retry").with(vec![e.to_string()]))?;
    validate(&m)?;
    Ok((buf, m))
}

/// الملفات التي sha المعتمد محلياً فيها يخالف البعيد (أو لا نسخة محلية لها).
fn changed<'a>(local: Option<&Patch>, remote: &'a Manifest) -> Vec<(&'a String, &'a Entry)> {
    remote.files.iter().filter(|(k, e)| local.and_then(|l| l.files.get(*k)).map_or(true, |l| l.patched != e.patched)).collect()
}

#[derive(Serialize, Default, Debug)]
pub struct InstallerOut {
    pub current: String,
    pub latest: Option<String>,
    pub newer: bool,
    pub page_url: String,
}
#[derive(Serialize, Default, Debug)]
pub struct PayloadOut {
    pub local: Option<String>,
    pub remote: Option<String>,
    pub newer: bool,
    pub files: usize,
    pub bytes: u64,
}
#[derive(Serialize, Default, Debug)]
pub struct CheckResult {
    pub checked: bool,
    pub error: Option<String>,
    pub installer: InstallerOut,
    pub payload: PayloadOut,
}

/// لا يرمي خطأً أبداً: أي فشل شبكة يرجع في error ولا يعطّل شيئاً.
pub fn check(url: &str, local: Option<&Patch>) -> CheckResult {
    let mut r = CheckResult::default();
    r.installer.current = env!("CARGO_PKG_VERSION").into();
    r.installer.page_url = RELEASE_PAGE.into();
    r.payload.local = local.map(|l| l.version.clone());
    let m = match fetch_manifest(url) {
        Ok((_, m)) => m,
        Err(e) => {
            r.error = Some(e.msg);
            return r;
        }
    };
    r.checked = true;
    if let Some(i) = &m.installer {
        r.installer.newer = ver_gt(&i.version, &r.installer.current);
        r.installer.latest = Some(i.version.clone());
        if let Some(p) = i.page.as_deref().filter(|p| p.starts_with("https://github.com/exelight7/bioshock-arabic/")) {
            r.installer.page_url = p.into();
        }
    }
    r.payload.remote = Some(m.version.clone());
    r.payload.newer = local.map_or(true, |l| ver_gt(&m.version, &l.version));
    if r.payload.newer {
        let c = changed(local, &m);
        (r.payload.files, r.payload.bytes) = (c.len(), c.iter().map(|(_, e)| e.size).sum());
    }
    r
}

fn download(ag: &ureq::Agent, url: &str, dst: &Path, e: &Entry, prog: &Progress) -> R<()> {
    if let Some(p) = dst.parent() {
        fs::create_dir_all(p)?;
    }
    let mut part = dst.as_os_str().to_owned();
    part.push(".part");
    let part = std::path::PathBuf::from(part);
    let r = (|| -> R<()> {
        let resp = ag.get(url).call().map_err(net)?;
        // سقف القراءة = الحجم المعلن: خادم يبثّ بلا نهاية لا يملأ القرص
        let mut rd = resp.into_reader().take(if e.size > 0 { e.size } else { 4 << 30 });
        let (mut f, mut h, mut buf) = (File::create(&part)?, Sha256::new(), vec![0u8; 256 << 10]);
        loop {
            let n = rd.read(&mut buf).map_err(|x| PatchError::new("net", "انقطع التنزيل.").with_fix("retry").with(vec![x.to_string()]))?;
            if n == 0 {
                break;
            }
            h.update(&buf[..n]);
            f.write_all(&buf[..n])?;
            prog.add(n as u64);
        }
        f.sync_all()?;
        drop(f);
        if hex(&h.finalize()) != e.patched {
            return Err(PatchError::new("update_verify", "الملف المنزَّل لا يطابق بصمته (انقطاع أو تلف). لم يُستعمل.").with_fix("retry"));
        }
        fs::rename(&part, dst)?; // ذري: لا يظهر نصف ملف
        Ok(())
    })();
    if r.is_err() {
        let _ = fs::remove_file(&part);
    }
    r
}

/// ينزّل المتغيّر فقط إلى dir/files/، ثم يتحقق، ثم يحفظ manifest الجديد. التقدم: download 0-95 ثم verify 95-100.
/// shortcut: بلا استئناف جزئي للملف المقطوع (يُعاد من أوله)، وبلا تحديث ذاتي للـexe (صفحة تنزيل).
pub fn apply(url: &str, local: Option<&Patch>, dir: &Path, prog: &Progress) -> R<()> {
    let (raw, m) = fetch_manifest(url)?;
    if !local.map_or(true, |l| ver_gt(&m.version, &l.version)) {
        prog.finish();
        return Ok(()); // لا جديد
    }
    let todo = changed(local, &m);
    for (rel, e) in &todo {
        if !e.url.as_deref().map_or(false, |u| url_allowed(u, url)) {
            return Err(PatchError::new("net", "رابط التنزيل في ملف التحديث خارج المصدر الرسمي، فلم يُنزَّل شيء.").with(vec![(*rel).clone()]));
        }
    }
    prog.set_total(todo.len());
    let ag = agent(url);
    let files = dir.join("files");
    prog.phase("download", 0, 95, todo.iter().map(|(_, e)| e.size).sum());
    for (i, (rel, e)) in todo.iter().enumerate() {
        prog.file(rel, i + 1);
        let dst = safe_join(&files, rel)?;
        if dst.is_file() && sha256_file(&dst, &mut |_| {}).map_or(false, |h| h == e.patched) {
            prog.add(e.size); // موجود وسليم: تخطٍّ
            continue;
        }
        let mut r = Err(PatchError::new("net", ""));
        for attempt in 0..3 {
            r = download(&ag, e.url.as_deref().unwrap_or_default(), &dst, e, prog);
            match &r {
                Err(x) if attempt < 2 && matches!(x.code, "net" | "update_verify") => std::thread::sleep(Duration::from_millis(600)),
                _ => break,
            }
        }
        r?;
    }
    prog.phase("verify", 95, 100, todo.iter().map(|(_, e)| e.size).sum());
    for (i, (rel, e)) in todo.iter().enumerate() {
        prog.file(rel, i + 1);
        let dst = safe_join(&files, rel)?;
        if sha256_file(&dst, &mut |n| prog.add(n))? != e.patched {
            let _ = fs::remove_file(&dst);
            return Err(PatchError::new("update_verify", format!("فشل التحقق من الملف المنزَّل: {rel}")).with_fix("retry"));
        }
    }
    // يُحفظ آخراً: وجوده يعني أن كل ملفات هذا الإصدار سليمة هنا
    fs::create_dir_all(dir)?;
    let tmp = dir.join("manifest.json.part");
    fs::write(&tmp, raw)?;
    fs::rename(&tmp, dir.join("manifest.json"))?;
    prog.finish();
    Ok(())
}

#[cfg(test)]
mod tests;
