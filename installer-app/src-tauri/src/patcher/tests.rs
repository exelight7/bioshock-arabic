//! اختبارات على مجلد لعبة وهمي مؤقت في temp. لا تلمس أي لعبة حقيقية أبداً.
use super::*;
use std::sync::atomic::{AtomicU32, Ordering};

static N: AtomicU32 = AtomicU32::new(0);
fn h(b: &[u8]) -> String {
    hex(&Sha256::digest(b))
}
const TEXT: &str = "ContentBaked/pc/Localizedint.lbf";
const FONT: &str = "ContentBaked/pc/FlashMovies/fonts.swf";
const FILM: &str = "ContentBaked/pc/BinkMovies/A.bik";

struct Fx {
    root: PathBuf,
    game: PathBuf,
    patch: PathBuf,
}
impl Drop for Fx {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}
fn put(root: &Path, rel: &str, data: &[u8]) {
    let p = root.join(rel);
    fs::create_dir_all(p.parent().unwrap()).unwrap();
    fs::write(p, data).unwrap();
}
fn orig(rel: &str) -> Vec<u8> {
    format!("original:{rel}").repeat(50).into_bytes()
}
fn newb(rel: &str) -> Vec<u8> {
    format!("arabic:{rel}").repeat(70).into_bytes()
}
/// لعبة وهمية بثلاثة ملفات أصلية + حزمة تعريب مصغّرة بمانيفست حقيقي.
fn fixture() -> Fx {
    let root = std::env::temp_dir().join(format!("bs_test_{}_{}", std::process::id(), N.fetch_add(1, Ordering::SeqCst)));
    let (game, patch) = (root.join("game"), root.join("patch"));
    let mut files = vec![];
    for rel in [TEXT, FONT, FILM] {
        put(&game, rel, &orig(rel));
        put(&patch, &format!("files/{rel}"), &newb(rel));
        files.push(format!("\"{rel}\":{{\"original\":\"{}\",\"patched\":\"{}\",\"size\":1}}", h(&orig(rel)), h(&newb(rel))));
    }
    fs::write(patch.join("manifest.json"), format!("{{\"name\":\"t\",\"version\":\"9.9.9\",\"files\":{{{}}}}}", files.join(","))).unwrap();
    Fx { root, game, patch }
}
fn read(g: &Path, rel: &str) -> Vec<u8> {
    fs::read(g.join(rel)).unwrap()
}

#[test]
fn install_ok_with_backup_and_verify() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    assert_eq!(p.inspect(&f.game).unwrap().status, "ready");
    let prog = Progress::default();
    assert!(prog.try_start("install", 3));
    p.install(&f.game, &prog, false).unwrap();
    for rel in [TEXT, FONT, FILM] {
        assert_eq!(read(&f.game, rel), newb(rel));
        assert_eq!(fs::read(f.game.join(BACKUP).join(rel)).unwrap(), orig(rel)); // النسخة الاحتياطية = الأصل
    }
    let s = prog.snapshot();
    assert_eq!((s.phase.as_str(), s.percent, s.running, s.done), ("done", 100, false, 3));
    let i = p.inspect(&f.game).unwrap();
    assert_eq!((i.status, i.backup_exists), ("installed", true));
    assert!(!f.game.join(format!("{FILM}{TMP}")).exists()); // لا ملفات مؤقتة
}

#[test]
fn rejects_other_version_unless_forced() {
    let f = fixture();
    put(&f.game, FILM, b"a different game build");
    let p = Patch::load(&f.patch).unwrap();
    let i = p.inspect(&f.game).unwrap();
    assert_eq!((i.status, i.mismatches.len()), ("incompatible", 1));
    let e = p.install(&f.game, &Progress::default(), false).unwrap_err();
    assert_eq!(e.code, "incompatible");
    assert_eq!(e.detail, vec![FILM.to_string()]);
    assert_eq!(read(&f.game, TEXT), orig(TEXT)); // لم يُكتب شيء
    assert!(!f.game.join(BACKUP).exists());
    // مع force صريح: تُحفظ النسخة الغريبة ثم يُكتب التعريب
    p.install(&f.game, &Progress::default(), true).unwrap();
    assert_eq!(read(&f.game, FILM), newb(FILM));
    assert_eq!(fs::read(f.game.join(BACKUP).join(FILM)).unwrap(), b"a different game build");
}

#[test]
fn missing_original_file_is_incompatible() {
    let f = fixture();
    fs::remove_file(f.game.join(FONT)).unwrap();
    let i = Patch::load(&f.patch).unwrap().inspect(&f.game).unwrap();
    assert_eq!((i.status, i.mismatches[0].reason), ("incompatible", "missing"));
}

#[test]
fn uninstall_restores_original_by_sha() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    p.install(&f.game, &Progress::default(), false).unwrap();
    let prog = Progress::default();
    prog.try_start("uninstall", 3);
    p.uninstall(&f.game, &prog).unwrap();
    for rel in [TEXT, FONT, FILM] {
        assert_eq!(h(&read(&f.game, rel)), p.files[rel].original);
    }
    assert_eq!(p.inspect(&f.game).unwrap().status, "ready");
    assert!(!f.game.join(BACKUP).exists()); // نُظّفت بعد التحقق
    assert_eq!(prog.snapshot().percent, 100);
}

#[test]
fn reinstall_keeps_true_originals() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    p.install(&f.game, &Progress::default(), false).unwrap();
    p.install(&f.game, &Progress::default(), false).unwrap(); // إعادة التثبيت
    assert_eq!(p.inspect(&f.game).unwrap().status, "installed");
    assert_eq!(fs::read(f.game.join(BACKUP).join(TEXT)).unwrap(), orig(TEXT)); // لم تُستبدل بالمعدّل
    p.uninstall(&f.game, &Progress::default()).unwrap();
    assert_eq!(read(&f.game, TEXT), orig(TEXT));
}

#[test]
fn partial_state_is_detected_and_completed() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    put(&f.game, FONT, &newb(FONT)); // ملف واحد معدّل فقط (تثبيت منقطع)
    assert_eq!(p.inspect(&f.game).unwrap().status, "partial");
    p.install(&f.game, &Progress::default(), false).unwrap();
    assert_eq!(p.inspect(&f.game).unwrap().status, "installed");
    // ملف مُعدَّل بلا نسخة احتياطية لا يُستعاد بصمت
    fs::remove_dir_all(f.game.join(BACKUP)).unwrap();
    assert_eq!(p.uninstall(&f.game, &Progress::default()).unwrap_err().code, "no_backup");
    assert_eq!(read(&f.game, TEXT), newb(TEXT)); // لم يُمسّ
}

#[test]
fn corrupt_backup_aborts_uninstall_untouched() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    p.install(&f.game, &Progress::default(), false).unwrap();
    put(&f.game.join(BACKUP), FILM, b"corrupt");
    assert_eq!(p.uninstall(&f.game, &Progress::default()).unwrap_err().code, "bad_backup");
    assert_eq!(p.inspect(&f.game).unwrap().status, "installed");
}

#[test]
fn rejects_paths_outside_game_dir() {
    let f = fixture();
    for bad in ["../x", "a/../../x", "/etc/passwd", "a\\b", "", "a//b", "C:/x"] {
        assert_eq!(safe_join(&f.game, bad).unwrap_err().code, "bad_path", "{bad}");
    }
    assert!(safe_join(&f.game, TEXT).is_ok());
    // مانيفست خبيث لا يُقبل
    let mut m = fs::read_to_string(f.patch.join("manifest.json")).unwrap();
    m = m.replace(TEXT, "../../evil");
    fs::write(f.patch.join("manifest.json"), m).unwrap();
    assert_eq!(Patch::load(&f.patch).err().unwrap().code, "bad_path");
    // رابط رمزي يخرج من المجلد
    #[cfg(unix)]
    {
        let out = f.root.join("outside");
        fs::create_dir_all(&out).unwrap();
        std::os::unix::fs::symlink(&out, f.game.join("link")).unwrap();
        assert_eq!(safe_join(&f.game, "link/file").unwrap_err().code, "bad_path");
    }
}

#[test]
fn refuses_non_game_dir_and_parallel_jobs() {
    let f = fixture();
    let p = Patch::load(&f.patch).unwrap();
    let empty = f.root.join("empty");
    fs::create_dir_all(&empty).unwrap();
    assert_eq!(p.install(&empty, &Progress::default(), false).unwrap_err().code, "not_game");
    assert_eq!(p.uninstall(&empty, &Progress::default()).unwrap_err().code, "not_game");
    let prog = Progress::default();
    assert!(prog.try_start("install", 3));
    assert!(!prog.try_start("uninstall", 3)); // عملية واحدة في آن واحد
}

#[test]
fn bad_patch_payload_is_caught_by_verify() {
    let f = fixture();
    put(&f.patch, &format!("files/{FILM}"), b"tampered payload"); // ملف تعريب لا يطابق sha المانيفست
    let p = Patch::load(&f.patch).unwrap();
    assert_eq!(p.install(&f.game, &Progress::default(), false).unwrap_err().code, "verify");
    assert_eq!(read(&f.game, FILM), orig(FILM)); // الأصل سليم، ولا ملف مؤقت
    assert!(!f.game.join(format!("{FILM}{TMP}")).exists());
}

/// إصدار تعريب أحدث يغيّر FONT وحده، ويذكر sha إصداره السابق في previous.
fn next_version(f: &Fx) -> Patch {
    let v2 = f.root.join("patch2");
    let mut files = vec![];
    for rel in [TEXT, FONT, FILM] {
        let (data, prev) = if rel == FONT { (b"arabic v2 font".to_vec(), format!("[\"{}\"]", h(&newb(rel)))) } else { (newb(rel), "[]".into()) };
        put(&v2, &format!("files/{rel}"), &data);
        files.push(format!("\"{rel}\":{{\"original\":\"{}\",\"patched\":\"{}\",\"previous\":{prev},\"size\":1}}", h(&orig(rel)), h(&data)));
    }
    fs::write(v2.join("manifest.json"), format!("{{\"name\":\"t\",\"version\":\"9.9.10\",\"files\":{{{}}}}}", files.join(","))).unwrap();
    Patch::load(&v2).unwrap()
}

#[test]
fn upgrade_from_previous_version_keeps_originals() {
    let f = fixture();
    Patch::load(&f.patch).unwrap().install(&f.game, &Progress::default(), false).unwrap();
    let p2 = next_version(&f);
    let i = p2.inspect(&f.game).unwrap();
    assert_eq!((i.status, i.mismatches.len()), ("upgrade", 0));
    p2.install(&f.game, &Progress::default(), false).unwrap();
    assert_eq!(read(&f.game, FONT), b"arabic v2 font");
    assert_eq!(fs::read(f.game.join(BACKUP).join(FONT)).unwrap(), orig(FONT)); // الأصل لا الإصدار السابق
    assert_eq!(p2.inspect(&f.game).unwrap().status, "installed");
    p2.uninstall(&f.game, &Progress::default()).unwrap();
    for rel in [TEXT, FONT, FILM] {
        assert_eq!(read(&f.game, rel), orig(rel));
    }
}

#[test]
fn upgrade_without_backup_is_refused_untouched() {
    let f = fixture();
    Patch::load(&f.patch).unwrap().install(&f.game, &Progress::default(), false).unwrap();
    fs::remove_dir_all(f.game.join(BACKUP)).unwrap();
    let p2 = next_version(&f);
    assert_eq!(p2.install(&f.game, &Progress::default(), false).unwrap_err().code, "no_backup");
    assert_eq!(read(&f.game, FONT), newb(FONT)); // لم يُمسّ
}
