//! منطق التحديث بلا شبكة + اختبار حي على خادم http.server محلي (python3) على منفذ حر، يُقتل بعد الاختبار.
use super::*;
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicU32, Ordering};

static N: AtomicU32 = AtomicU32::new(0);
fn tmp() -> PathBuf {
    let p = std::env::temp_dir().join(format!("bs_upd_{}_{}", std::process::id(), N.fetch_add(1, Ordering::SeqCst)));
    fs::create_dir_all(&p).unwrap();
    p
}
fn sha(b: &[u8]) -> String {
    hex(&Sha256::digest(b))
}
const A: &str = "ContentBaked/pc/Localizedint.lbf";
const B: &str = "ContentBaked/pc/BinkMovies/B.bik";

/// مانيفست بإصدار ver: A بمحتوى a، وB بمحتوى b. url = base/files/<rel> إن أُعطي base.
fn manifest(ver: &str, a: &[u8], b: &[u8], base: &str) -> String {
    let e = |rel: &str, d: &[u8]| format!("\"{rel}\":{{\"original\":\"{}\",\"patched\":\"{}\",\"size\":{},\"url\":\"{base}/files/{rel}\"}}", sha(b"o"), sha(d), d.len());
    format!("{{\"version\":\"{ver}\",\"installer\":{{\"version\":\"9.0.0\",\"page\":\"https://evil.example/x\"}},\"files\":{{{},{}}}}}", e(A, a), e(B, b))
}
/// باتش محلي (مجمَّع) بالإصدار 1.0.0 ومحتوى قديم
fn local(root: &Path) -> Patch {
    let d = root.join("bundled");
    for (rel, data) in [(A, b"old A".as_slice()), (B, b"old B".as_slice())] {
        fs::create_dir_all(d.join("files").join(rel).parent().unwrap()).unwrap();
        fs::write(d.join("files").join(rel), data).unwrap();
    }
    fs::write(d.join("manifest.json"), manifest("1.0.0", b"old A", b"old B", "https://x")).unwrap();
    Patch::load(&d).unwrap()
}

#[test]
fn url_scope_is_enforced() {
    let good = format!("{ALLOWED}v1/a.bik");
    assert!(url_allowed(&good, DEFAULT_URL));
    for bad in ["https://github.com/exelight7/bioshock-arabic/releases/latest/download/x", "https://evil.example/exelight7/bioshock-arabic/releases/download/x",
        "http://github.com/exelight7/bioshock-arabic/releases/download/x", "http://127.0.0.1:9/f", "https://github.com.evil.com/exelight7/bioshock-arabic/releases/download/x"] {
        assert!(!url_allowed(bad, DEFAULT_URL), "{bad}");
    }
    let test = "http://127.0.0.1:8123/manifest.json";
    assert!(url_allowed("http://127.0.0.1:8123/files/a", test));
    assert!(!url_allowed("http://127.0.0.1:81230/files/a", test) && !url_allowed("http://127.0.0.1:8123@evil.com/a", test));
    assert!(!url_allowed("http://127.0.0.1:8123/a", DEFAULT_URL)); // الاستثناء لا يعمل مع الرابط الرسمي
}

#[test]
fn remote_manifest_validation_blocks_non_data() {
    let ok = |rel: &str| {
        let m: Manifest = serde_json::from_value(serde_json::json!({"version": "1", "files": {rel: {"original": "", "patched": sha(b"x")}}})).unwrap();
        validate(&m).is_ok()
    };
    assert!(ok(A) && ok(B));
    for bad in ["Builds/Binaries/BioshockHD.exe", "ContentBaked/pc/x.exe", "ContentBaked/../x.lbf", "/etc/x.lbf", "ContentBaked/pc/run.bat", "ContentBaked\\pc\\x.lbf"] {
        assert!(!ok(bad), "{bad}");
    }
    let m: Manifest = serde_json::from_str("{\"version\":\"1\",\"files\":{\"ContentBaked/a.lbf\":{\"original\":\"\",\"patched\":\"zz\"}}}").unwrap();
    assert!(validate(&m).is_err()); // sha غير صالح
}

#[test]
fn changed_set_is_by_sha_only() {
    let t = tmp();
    let l = local(&t);
    let m: Manifest = serde_json::from_str(&manifest("1.0.1", b"old A", b"NEW B", "https://x")).unwrap();
    let c = changed(Some(&l), &m);
    assert_eq!(c.iter().map(|(k, _)| k.as_str()).collect::<Vec<_>>(), vec![B]);
    assert_eq!(changed(None, &m).len(), 2); // بلا نسخة محلية: كل شيء
    let _ = fs::remove_dir_all(t);
}

#[test]
fn network_failure_is_inside_the_result_never_thrown() {
    let port = TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap().port(); // منفذ أُغلق: لا أحد يستمع
    let r = check(&format!("http://127.0.0.1:{port}/manifest.json"), None);
    assert!(!r.checked && r.error.is_some() && r.installer.current == env!("CARGO_PKG_VERSION"));
}

struct Server(Child);
impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}
fn serve(dir: &Path) -> Option<(Server, String)> {
    let port = TcpListener::bind("127.0.0.1:0").ok()?.local_addr().ok()?.port();
    let child = Command::new("python3").args(["-I", "-m", "http.server", &port.to_string(), "--bind", "127.0.0.1", "--directory"]).arg(dir)
        .stdout(Stdio::null()).stderr(Stdio::null()).spawn().ok()?;
    let s = Server(child);
    for _ in 0..50 {
        if TcpStream::connect(("127.0.0.1", port)).is_ok() {
            return Some((s, format!("http://127.0.0.1:{port}")));
        }
        std::thread::sleep(Duration::from_millis(100));
    }
    None
}

#[test]
fn live_update_against_local_http_server() {
    let t = tmp();
    let site = t.join("site");
    let (a_new, b_new) = (b"brand new A".to_vec(), b"brand new B bytes".to_vec());
    for (rel, d) in [(A, &a_new), (B, &b_new)] {
        fs::create_dir_all(site.join("files").join(rel).parent().unwrap()).unwrap();
        fs::write(site.join("files").join(rel), d).unwrap();
    }
    let Some((_srv, base)) = serve(&site) else { eprintln!("python3 غير متاح: تخطّي"); return };
    let url = format!("{base}/manifest.json");
    let l = local(&t);
    // A يتغير وB يبقى: المتغير وحده يُنزَّل
    fs::write(site.join("manifest.json"), manifest("1.0.1", &a_new, b"old B", &base)).unwrap();
    let r = check(&url, Some(&l));
    assert!(r.checked, "{:?}", r.error);
    assert_eq!((r.payload.newer, r.payload.files, r.payload.bytes), (true, 1, a_new.len() as u64));
    assert_eq!((r.payload.local.as_deref(), r.payload.remote.as_deref()), (Some("1.0.0"), Some("1.0.1")));
    assert!(r.installer.newer && r.installer.latest.as_deref() == Some("9.0.0"));
    assert_eq!(r.installer.page_url, RELEASE_PAGE); // صفحة خارج المستودع تُتجاهل
    let up = t.join("payload");
    let prog = Progress::default();
    assert!(prog.try_start("update", 0));
    apply(&url, Some(&l), &up, &prog).unwrap();
    let s = prog.snapshot();
    assert_eq!((s.phase.as_str(), s.percent, s.running, s.total), ("done", 100, false, 1));
    assert_eq!(fs::read(up.join("files").join(A)).unwrap(), a_new);
    assert!(!up.join("files").join(B).exists()); // غير المتغير لم يُنزَّل
    assert!(up.join("manifest.json").is_file());
    let leftovers = |d: &Path| fs::read_dir(d.join("files/ContentBaked/pc")).unwrap().flatten().any(|e| e.path().to_string_lossy().ends_with(".part"));
    assert!(!leftovers(&up));
    // بعد التحديث: الباتش المحلي يعتمد الإصدار الجديد، والتثبيت يأخذ A من مجلد التحديث وB من المجمَّع
    let p = Patch::load_all(&[up.clone(), t.join("bundled")]).unwrap();
    assert_eq!(p.version, "1.0.1");
    assert_eq!(changed(Some(&p), &serde_json::from_str(&manifest("1.0.1", &a_new, b"old B", &base)).unwrap()).len(), 0);
    assert!(!check(&url, Some(&p)).payload.newer);
    // تشغيل ثانٍ بلا جديد: لا ينزّل شيئاً
    let prog = Progress::default();
    prog.try_start("update", 0);
    apply(&url, Some(&p), &up, &prog).unwrap();
    assert_eq!(prog.snapshot().percent, 100);

    // ملف يقدّمه الخادم لا يطابق sha: يُرفض بعد 3 محاولات، لا .part ولا manifest جديد
    let up2 = t.join("payload2");
    fs::write(site.join("manifest.json"), manifest("1.0.2", b"claimed A", b"old B", &base)).unwrap();
    let prog = Progress::default();
    prog.try_start("update", 0);
    let e = apply(&url, Some(&l), &up2, &prog).unwrap_err();
    assert_eq!((e.code, e.fix), ("update_verify", Some("retry")));
    assert!(!up2.join("manifest.json").exists() && !up2.join("files").join(A).exists() && !leftovers(&up2));

    // رابط خارج النطاق في manifest موثوق الأصل: يُرفض قبل أي تنزيل
    let evil = manifest("1.0.3", b"A3", b"old B", "https://evil.example");
    fs::write(site.join("manifest.json"), evil).unwrap();
    let e = apply(&url, Some(&l), &t.join("payload3"), &Progress::default()).unwrap_err();
    assert_eq!(e.code, "net");
    assert!(!t.join("payload3").exists());

    // ملف تنفيذي في manifest بعيد: يُرفض عند الفحص (check لا يرمي، يعيد الخطأ)
    fs::write(site.join("manifest.json"), format!("{{\"version\":\"2.0.0\",\"files\":{{\"Builds/Binaries/BioshockHD.exe\":{{\"original\":\"\",\"patched\":\"{}\"}}}}}}", sha(b"x"))).unwrap();
    let r = check(&url, Some(&l));
    assert!(!r.checked && r.error.is_some());
    let _ = fs::remove_dir_all(t);
}
