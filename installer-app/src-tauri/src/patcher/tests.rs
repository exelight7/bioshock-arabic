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

#[test]
fn force_install_over_foreign_file_and_uninstall_restores_it() {
    let f = fixture();
    put(&f.game, FILM, b"a different game build");
    put(&f.game, FONT, b"another foreign font");
    let p = Patch::load(&f.patch).unwrap();
    let i = p.inspect(&f.game).unwrap();
    assert_eq!((i.status, i.mismatches.len()), ("incompatible", 2));
    assert!(i.mismatches.iter().all(|m| m.reason == "different" && !m.explain.is_empty()));
    let e = p.install(&f.game, &Progress::default(), false).unwrap_err();
    assert_eq!((e.code, e.fix), ("incompatible", Some("validate_steam")));
    p.install(&f.game, &Progress::default(), true).unwrap();
    assert_eq!(p.inspect(&f.game).unwrap().status, "installed");
    assert_eq!(read(&f.game, FILM), newb(FILM));
    // الإزالة تعيد ما كان بالضبط: الغريب غريباً والأصلي أصلياً، دون "نسخة احتياطية تالفة"
    p.uninstall(&f.game, &Progress::default()).unwrap();
    assert_eq!(read(&f.game, FILM), b"a different game build");
    assert_eq!(read(&f.game, FONT), b"another foreign font");
    assert_eq!(read(&f.game, TEXT), orig(TEXT));
    assert!(!f.game.join(BACKUP).exists());
}

#[test]
fn force_works_when_a_file_is_missing() {
    let f = fixture();
    fs::remove_file(f.game.join(FONT)).unwrap();
    let p = Patch::load(&f.patch).unwrap();
    assert_eq!(p.inspect(&f.game).unwrap().mismatches[0].reason, "missing");
    p.install(&f.game, &Progress::default(), true).unwrap();
    assert_eq!(p.inspect(&f.game).unwrap().status, "installed");
}

#[test]
fn steam_build_number_never_blocks() {
    let f = fixture();
    // تخطيط Steam حقيقي: appmanifest بجوار steamapps/common ورقم بناء غير المدعوم
    let g = f.root.join("steamapps/common/BioShock Remastered");
    fs::create_dir_all(g.parent().unwrap()).unwrap();
    fs::rename(&f.game, &g).unwrap();
    fs::write(f.root.join("steamapps/appmanifest_409710.acf"), "\"buildid\"\t\t\"1\"\n").unwrap();
    assert_eq!(crate::detect::game_build(&g).as_deref(), Some("1"));
    assert_ne!(SUPPORTED_BUILD, "1");
    let p = Patch::load(&f.patch).unwrap();
    assert_eq!(p.inspect(&g).unwrap().status, "ready");
    p.install(&g, &Progress::default(), false).unwrap();
    assert_eq!(p.inspect(&g).unwrap().status, "installed");
}

#[test]
fn locked_is_retried_three_times_then_reported() {
    let mut n = 0;
    let r: R<()> = retry(Duration::from_millis(1), || {
        n += 1;
        Err(PatchError::new("locked", "x"))
    });
    assert_eq!((r.unwrap_err().code, n), ("locked", 4)); // المحاولة الأولى + 3 إعادات
    let mut n = 0;
    let r = retry(Duration::from_millis(1), || {
        n += 1;
        if n < 3 { Err(PatchError::new("locked", "x")) } else { Ok(n) }
    });
    assert_eq!(r.unwrap(), 3); // القفل المؤقت يزول
    let mut n = 0;
    let _: R<()> = retry(Duration::from_millis(1), || {
        n += 1;
        Err(PatchError::new("verify", "x"))
    });
    assert_eq!(n, 1); // غير القفل لا يُعاد
}

#[test]
fn os_errors_map_to_contract_codes() {
    let code = |raw| PatchError::from(io::Error::from_raw_os_error(raw));
    #[cfg(unix)]
    for (raw, c, fix) in [(26, "locked", "close_game"), (13, "permission", "run_admin"), (1, "permission", "run_admin"), (28, "no_space", "free_space")] {
        let e = code(raw);
        assert_eq!((e.code, e.fix), (c, Some(fix)), "{raw}");
        assert!(!e.msg.is_empty() && !e.detail.is_empty());
    }
    #[cfg(windows)]
    for (raw, c, fix) in [(32, "locked", "close_game"), (33, "locked", "close_game"), (5, "permission", "run_admin"), (112, "no_space", "free_space")] {
        assert_eq!((code(raw).code, code(raw).fix), (c, Some(fix)), "{raw}");
    }
    assert_eq!(code(2).code, "io");
    assert_eq!(code(2).fix, Some("retry"));
}

#[test]
fn newest_manifest_wins_and_sources_are_ordered() {
    let f = fixture();
    // مجلد تحديث: إصدار أحدث لكن فيه ملف FONT المتغيّر وحده؛ الباقي يأتي من المجمَّع
    let up = f.root.join("up");
    let v2 = next_version(&f); // يكتب patch2 بإصدار 9.9.10 وملفاته الثلاثة
    let _ = v2;
    let src2 = f.root.join("patch2");
    put(&up, &format!("files/{FONT}"), &fs::read(src2.join(format!("files/{FONT}"))).unwrap());
    fs::copy(src2.join("manifest.json"), up.join("manifest.json")).unwrap();
    let p = Patch::load_all(&[up.clone(), f.patch.clone()]).unwrap();
    assert_eq!(p.version, "9.9.10");
    p.install(&f.game, &Progress::default(), false).unwrap();
    assert_eq!(read(&f.game, FONT), b"arabic v2 font"); // من مجلد التحديث
    assert_eq!(read(&f.game, TEXT), newb(TEXT)); // من المجمَّع
    // لو جاء المجمَّع أحدث، يُعتمد manifestه، وملف قديم متبقٍّ في مجلد التحديث لا يعطّل التثبيت
    let f2 = fixture();
    put(&f2.root.join("stale"), &format!("files/{TEXT}"), b"stale leftover");
    let mut m = fs::read_to_string(f2.patch.join("manifest.json")).unwrap();
    m = m.replace("9.9.9", "10.0.0");
    fs::write(f2.patch.join("manifest.json"), m).unwrap();
    fs::copy(src2.join("manifest.json"), f2.root.join("stale/manifest.json")).unwrap();
    let p = Patch::load_all(&[f2.root.join("stale"), f2.patch.clone()]).unwrap();
    assert_eq!(p.version, "10.0.0");
    p.install(&f2.game, &Progress::default(), false).unwrap();
    assert_eq!(read(&f2.game, TEXT), newb(TEXT));
    // مصدر تالف يُتخطّى ما دام غيره سليماً، وإن لم يوجد سليم يُبلَّغ الخطأ
    fs::write(f2.root.join("stale/manifest.json"), "{ not json").unwrap();
    assert!(Patch::load_all(&[f2.root.join("stale"), f2.patch.clone()]).is_ok());
    assert_eq!(Patch::load_all(&[f2.root.join("stale")]).err().unwrap().code, "no_patch");
}

#[test]
fn version_compare_is_numeric() {
    assert!(ver_gt("1.0.10", "1.0.9") && ver_gt("1.1", "1.0.9") && ver_gt("v2.0.0", "1.9.9") && ver_gt("1.0.2", "1.0.2-beta") == false);
    assert!(!ver_gt("1.0.1", "1.0.1") && !ver_gt("1.0.1", "1.0.2") && !ver_gt("", "1.0.0"));
}
