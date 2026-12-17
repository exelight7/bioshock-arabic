//! اكتشاف مجلد BioShock Remastered. قراءة فقط، ولا يثق بأي مسار من الواجهة.
//! الصلاحية دائماً بوجود ContentBaked/pc/Localizedint.lbf. المسح مقيَّد العمق ومهلته نحو ثانيتين.
use crate::patcher::{is_game_dir, PatchError, APP_ID};
use serde::Serialize;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

const NAMES: [&str; 2] = ["BioShock Remastered", "BioShock Remastered Collection"];
/// مجلدات معروفة تحت جذر القرص (أو نقطة التركيب) تُفحص بعمق واحد.
const KNOWN: [&str; 11] = [
    "", "SteamLibrary", "Steam", "Games/Steam", "Games/SteamLibrary", "Program Files (x86)/Steam", "Program Files/Steam",
    "Games", "Epic Games", "GOG Games", "Program Files/Epic Games",
];
const SCAN_BUDGET: Duration = Duration::from_secs(2);

#[derive(Serialize, Clone, Debug)]
pub struct Found {
    pub path: String,
    /// وصف عربي لمصدره: Steam، Epic Games، GOG، مسح الأقراص، يدوي
    pub label: String,
}

/// قيمة المفتاح key في ملف vdf/acf: أسطر على شكل "key"  "value".
fn vdf_values(text: &str, key: &str) -> Vec<String> {
    text.lines()
        .filter_map(|l| {
            let t: Vec<&str> = l.split('"').collect();
            (t.len() >= 4 && t[1] == key).then(|| t[3].replace("\\\\", "\\"))
        })
        .collect()
}

fn libraries(steam: &Path) -> Vec<PathBuf> {
    ["steamapps", "config"]
        .iter()
        .filter_map(|d| fs::read_to_string(steam.join(d).join("libraryfolders.vdf")).ok())
        .flat_map(|t| vdf_values(&t, "path"))
        .map(PathBuf::from)
        .collect()
}

/// installdir من appmanifest_409710.acf في مكتبة Steam، أو None.
fn install_dir(lib: &Path) -> Option<String> {
    let t = fs::read_to_string(lib.join("steamapps").join(format!("appmanifest_{APP_ID}.acf"))).ok()?;
    vdf_values(&t, "installdir").into_iter().next().filter(|d| !d.is_empty() && !d.contains(['/', '\\']))
}

#[cfg(windows)]
fn registry_steam() -> Vec<PathBuf> {
    use std::os::windows::process::CommandExt;
    [(r"HKCU\Software\Valve\Steam", "SteamPath"), (r"HKLM\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"), (r"HKLM\SOFTWARE\Valve\Steam", "InstallPath")]
        .iter()
        .filter_map(|(k, v)| {
            let out = std::process::Command::new("reg").args(["query", k, "/v", v]).creation_flags(0x0800_0000).output().ok()?; // بلا نافذة
            let s = String::from_utf8_lossy(&out.stdout).into_owned();
            let l = s.lines().find(|l| l.contains("REG_SZ"))?;
            Some(PathBuf::from(l.split("REG_SZ").nth(1)?.trim()))
        })
        .collect()
}
#[cfg(not(windows))]
fn registry_steam() -> Vec<PathBuf> {
    vec![]
}

fn steam_roots() -> Vec<PathBuf> {
    let mut v = vec![];
    if cfg!(windows) {
        for k in ["ProgramFiles(x86)", "ProgramFiles"] {
            v.extend(std::env::var_os(k).map(|p| PathBuf::from(p).join("Steam")));
        }
        v.extend(registry_steam());
    } else if let Some(h) = std::env::var_os("HOME") {
        let h = PathBuf::from(h);
        v.extend([h.join(".local/share/Steam"), h.join(".steam/steam"), h.join(".var/app/com.valvesoftware.Steam/.local/share/Steam")]);
    }
    v
}

/// جذور المسح: كل قرص ثابت (ويندوز)، أو نقاط التركيب وGames (لينكس)، وL10N_SCAN_ROOTS للاختبار.
fn scan_roots() -> Vec<PathBuf> {
    let mut v: Vec<PathBuf> = vec![];
    #[cfg(windows)]
    {
        extern "system" {
            fn GetLogicalDrives() -> u32;
            fn GetDriveTypeW(root: *const u16) -> u32;
        }
        // shortcut: A: وB: (أقراص مرنة قديمة) تُتخطّى كي لا يتعلّق المسح
        let mask = unsafe { GetLogicalDrives() };
        for i in 2..26u8 {
            if mask & (1 << i) != 0 {
                let root = format!("{}:\\", (b'A' + i) as char);
                let w: Vec<u16> = root.encode_utf16().chain([0]).collect();
                if matches!(unsafe { GetDriveTypeW(w.as_ptr()) }, 2 | 3) {
                    v.push(PathBuf::from(root));
                }
            }
        }
    }
    #[cfg(not(windows))]
    {
        let user = std::env::var("USER").unwrap_or_default();
        let subs = |d: PathBuf| fs::read_dir(d).into_iter().flatten().flatten().map(|e| e.path()).filter(|p| p.is_dir()).collect::<Vec<_>>();
        v.extend(subs(PathBuf::from("/run/media").join(&user)));
        v.extend(subs(PathBuf::from("/media").join(&user)));
        v.extend(subs(PathBuf::from("/mnt")));
        v.extend(std::env::var_os("HOME").map(|h| PathBuf::from(h).join("Games")));
    }
    if let Some(e) = std::env::var_os("L10N_SCAN_ROOTS") {
        v.extend(std::env::split_paths(&e));
    }
    v
}

#[derive(Default)]
struct Finder {
    out: Vec<Found>,
    seen: HashSet<PathBuf>,
}
impl Finder {
    fn add(&mut self, game: PathBuf, label: String) {
        let real = fs::canonicalize(&game).unwrap_or_else(|_| game.clone());
        if is_game_dir(&game) && self.seen.insert(real) {
            self.out.push(Found { path: game.to_string_lossy().into_owned(), label });
        }
    }
    /// يفحص base كمكتبة Steam (steamapps/common/<الاسم>) وكمجلد ألعاب (<الاسم> مباشرة)، ومكتباته الإضافية من libraryfolders.vdf.
    fn probe(&mut self, base: &Path, steam: bool) {
        let mut libs = vec![base.to_path_buf()];
        libs.extend(libraries(base));
        for lib in libs {
            let mut names: Vec<String> = install_dir(&lib).into_iter().collect(); // اسم المجلد الفعلي أولاً
            names.extend(NAMES.iter().map(|n| n.to_string()));
            for n in names {
                self.add(lib.join("steamapps").join("common").join(&n), format!("Steam — {}", lib.display()));
                let direct = lib.join(&n);
                let low = direct.to_string_lossy().to_lowercase();
                let label = if low.contains("epic games") { "Epic Games".to_string() }
                    else if low.contains("gog") { "GOG".to_string() }
                    else if steam { format!("Steam — {}", lib.display()) }
                    else { format!("مسح الأقراص — {}", lib.display()) };
                self.add(direct, label);
            }
        }
    }
}

/// مجلدات اللعبة الصالحة: Steam (السجل والمكتبات) ثم مسح الأقراص المعروفة، دون تكرار.
pub fn find_games() -> Vec<Found> {
    let deadline = Instant::now() + SCAN_BUDGET;
    let mut f = Finder::default();
    for root in steam_roots() {
        f.probe(&root, true);
    }
    for root in scan_roots() {
        for k in KNOWN {
            if Instant::now() > deadline {
                return f.out;
            }
            f.probe(&root.join(k), false);
        }
    }
    f.out
}

/// يحلّ أي مسار يعطيه المستخدم إلى مجلد اللعبة: اللعبة نفسها، أو ملف/مجلد داخلها (يُصعَد)، أو أب لها (يُنزَل حتى 3 مستويات).
pub fn resolve_game_dir(input: &str) -> Result<PathBuf, PatchError> {
    let raw = input.trim().trim_matches('"');
    let p = fs::canonicalize(raw).map_err(|_| PatchError::new("bad_path", format!("المسار غير موجود: {raw}")))?;
    let start = if p.is_file() { p.parent().map(Path::to_path_buf).unwrap_or_else(|| p.clone()) } else { p.clone() };
    if let Some(g) = start.ancestors().take(6).find(|a| is_game_dir(a)) {
        return Ok(g.to_path_buf()); // exe أو Builds أو أي مجلد داخل اللعبة
    }
    let mut f = Finder::default();
    for k in KNOWN {
        f.probe(&start.join(k), false); // جذر قرص أو مكتبة Steam أو مجلد ألعاب
    }
    if let Some(g) = f.out.first() {
        return Ok(PathBuf::from(&g.path));
    }
    // نزول بعرض أولاً حتى 3 مستويات، بسقف للمجلدات والوقت
    let (deadline, mut level, mut seen) = (Instant::now() + SCAN_BUDGET, vec![start], 0);
    for _ in 0..3 {
        let mut next = vec![];
        for d in &level {
            let mut subs: Vec<PathBuf> = fs::read_dir(d).into_iter().flatten().flatten()
                .filter(|e| e.file_type().map_or(false, |t| t.is_dir())).map(|e| e.path()).collect(); // الروابط الرمزية لا تُتبع
            subs.sort();
            for s in subs {
                seen += 1;
                if is_game_dir(&s) {
                    return Ok(s);
                }
                if seen > 5000 || Instant::now() > deadline {
                    return Err(not_found());
                }
                next.push(s);
            }
        }
        level = next;
    }
    Err(not_found())
}
fn not_found() -> PatchError {
    PatchError::new("not_game", "لم نجد BioShock Remastered في هذا المسار. اختر مجلد اللعبة نفسه (الذي بداخله ContentBaked) أو مجلد Steam الذي ثبّتّها فيه.")
}

/// رقم بناء Steam من appmanifest بجوار steamapps/common، أو None. معلومة للعرض فقط ولا يُرفض به شيء.
pub fn game_build(game: &Path) -> Option<String> {
    let acf = game.parent()?.parent()?.join(format!("appmanifest_{APP_ID}.acf"));
    vdf_values(&fs::read_to_string(acf).ok()?, "buildid").into_iter().next()
}

fn is_game_cmdline(b: &[u8]) -> bool {
    String::from_utf8_lossy(b).to_lowercase().contains("bioshockhd.exe")
}
fn scan_proc(proc_root: &Path) -> bool {
    fs::read_dir(proc_root).into_iter().flatten().flatten().any(|e| fs::read(e.path().join("cmdline")).map_or(false, |b| is_game_cmdline(&b)))
}
/// هل اللعبة تعمل الآن؟ ويندوز: tasklist بلا نافذة. لينكس: /proc/*/cmdline (يشمل Proton).
pub fn game_running() -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        return std::process::Command::new("tasklist")
            .args(["/FI", "IMAGENAME eq BioshockHD.exe", "/NH"])
            .creation_flags(0x0800_0000)
            .output()
            .map_or(false, |o| is_game_cmdline(&o.stdout));
    }
    #[cfg(not(windows))]
    scan_proc(Path::new("/proc"))
}

#[cfg(test)]
mod tests;
