//! اكتشاف على مجلدات وهمية في temp فقط. لا تلمس اللعبة الحقيقية.
use super::*;
use crate::patcher::marker;
use std::sync::atomic::{AtomicU32, Ordering};

static N: AtomicU32 = AtomicU32::new(0);
struct T(PathBuf);
impl T {
    fn new() -> T {
        let p = std::env::temp_dir().join(format!("bs_det_{}_{}", std::process::id(), N.fetch_add(1, Ordering::SeqCst)));
        fs::create_dir_all(&p).unwrap();
        T(fs::canonicalize(p).unwrap())
    }
    /// لعبة وهمية: يُنشأ الملف العلامة فقط
    fn game(&self, rel: &str) -> PathBuf {
        let g = self.0.join(rel);
        let m = marker(&g);
        fs::create_dir_all(m.parent().unwrap()).unwrap();
        fs::write(m, b"x").unwrap();
        g
    }
}
impl Drop for T {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

#[test]
fn parses_vdf() {
    let t = "\"libraryfolders\"\n{\n\t\"0\"\n\t{\n\t\t\"path\"\t\t\"D:\\\\Games\\\\Steam\"\n\t\t\"label\"\t\t\"\"\n\t}\n}\n";
    assert_eq!(vdf_values(t, "path"), vec!["D:\\Games\\Steam".to_string()]);
    assert_eq!(vdf_values("\t\"buildid\"\t\t\"27327739\"", "buildid"), vec!["27327739".to_string()]);
}

#[test]
fn probe_finds_steam_installdir_epic_and_dedups() {
    let t = T::new();
    // مكتبة Steam باسم مجلد غير افتراضي من appmanifest
    let g1 = t.game("SteamLibrary/steamapps/common/BS Custom");
    fs::write(t.0.join("SteamLibrary/steamapps/appmanifest_409710.acf"), "\"AppState\"\n{\n\t\"installdir\"\t\t\"BS Custom\"\n\t\"buildid\"\t\t\"1\"\n}\n").unwrap();
    let g2 = t.game("Epic Games/BioShock Remastered");
    let g3 = t.game("Games/BioShock Remastered Collection");
    let mut f = Finder::default();
    for k in KNOWN {
        f.probe(&t.0.join(k), false);
        f.probe(&t.0.join(k), false); // مرتان: بلا تكرار
    }
    let got: Vec<(&str, &str)> = f.out.iter().map(|x| (x.path.as_str(), x.label.as_str())).collect();
    assert_eq!(f.out.len(), 3, "{got:?}");
    let find = |g: &PathBuf| f.out.iter().find(|x| Path::new(&x.path) == g).unwrap().label.clone();
    assert!(find(&g1).starts_with("Steam — "));
    assert!(find(&g2).starts_with("Epic Games"));
    assert!(find(&g3).starts_with("مسح الأقراص"));
    assert_eq!(game_build(&g1).as_deref(), Some("1")); // رقم البناء من appmanifest للعرض فقط
}

#[test]
fn probe_follows_libraryfolders_vdf() {
    let t = T::new();
    let g = t.game("Other/steamapps/common/BioShock Remastered");
    fs::create_dir_all(t.0.join("St/steamapps")).unwrap();
    let vdf = format!("\"libraryfolders\"\n{{\n\"0\"\n{{\n\"path\"\t\"{}\"\n}}\n}}\n", t.0.join("Other").display().to_string().replace('\\', "\\\\")); // كما يكتبها Steam: الشرطة المائلة مضاعفة
    fs::write(t.0.join("St/steamapps/libraryfolders.vdf"), vdf).unwrap();
    let mut f = Finder::default();
    f.probe(&t.0.join("St"), true);
    assert_eq!(f.out.len(), 1);
    assert_eq!(Path::new(&f.out[0].path), g);
    assert!(f.out[0].label.starts_with("Steam — "));
}

#[test]
fn resolve_accepts_game_parent_exe_and_rejects_garbage() {
    let t = T::new();
    let g = t.game("D/Games/Steam/steamapps/common/BioShock Remastered");
    let bins = g.join("Builds/Binaries");
    fs::create_dir_all(&bins).unwrap();
    fs::write(bins.join("BioshockHD.exe"), b"MZ").unwrap();
    let cases = [
        g.clone(),                       // اللعبة نفسها
        bins.join("BioshockHD.exe"),     // ملف exe داخلها
        g.join("Builds"),                // مجلد داخلها
        t.0.join("D/Games/Steam"),       // مجلد Steam
        t.0.join("D"),                   // أب بعيد (مسح بعمق)
        t.0.join("D/Games"),
    ];
    for c in cases {
        assert_eq!(resolve_game_dir(&c.to_string_lossy()).unwrap(), g, "{}", c.display());
    }
    assert_eq!(resolve_game_dir(&format!("  \"{}\"  ", g.display())).unwrap(), g); // مسافات وعلامات اقتباس
    let empty = t.0.join("empty");
    fs::create_dir_all(&empty).unwrap();
    assert_eq!(resolve_game_dir(&empty.to_string_lossy()).unwrap_err().code, "not_game");
    assert_eq!(resolve_game_dir("/no/such/dir_xyz").unwrap_err().code, "bad_path");
}

#[test]
fn proc_scan_detects_running_game() {
    let t = T::new();
    fs::create_dir_all(t.0.join("1")).unwrap();
    fs::write(t.0.join("1/cmdline"), b"/usr/bin/foo\0--x").unwrap();
    assert!(!scan_proc(&t.0));
    fs::create_dir_all(t.0.join("2")).unwrap();
    fs::write(t.0.join("2/cmdline"), b"Z:\\steam\\BioShock Remastered\\Builds\\Binaries\\BioshockHD.exe\0").unwrap(); // Proton
    assert!(scan_proc(&t.0));
}

/// قراءة فقط على الجهاز الحقيقي: cargo test --lib real_machine -- --ignored --nocapture (L10N_SCAN_ROOTS اختياري)
#[test]
#[ignore]
fn real_machine_probe() {
    let t = Instant::now();
    let f = find_games();
    eprintln!("{} candidates in {:?}", f.len(), t.elapsed());
    for c in &f {
        eprintln!("  {} | {}", c.label, c.path);
    }
}
