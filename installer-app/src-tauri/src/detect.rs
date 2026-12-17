//! اكتشاف مجلد BioShock Remastered. قراءة فقط، ولا يثق بأي مسار من الواجهة.
use crate::patcher::{is_game_dir, APP_ID};
use std::fs;
use std::path::{Path, PathBuf};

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

#[cfg(windows)]
fn registry_steam() -> Option<PathBuf> {
    use std::os::windows::process::CommandExt;
    let out = std::process::Command::new("reg")
        .args(["query", r"HKCU\Software\Valve\Steam", "/v", "SteamPath"])
        .creation_flags(0x0800_0000) // بلا نافذة
        .output()
        .ok()?;
    let s = String::from_utf8_lossy(&out.stdout).into_owned();
    let l = s.lines().find(|l| l.contains("REG_SZ"))?;
    Some(PathBuf::from(l.split("REG_SZ").nth(1)?.trim()))
}
#[cfg(not(windows))]
fn registry_steam() -> Option<PathBuf> {
    None
}

fn steam_roots() -> Vec<PathBuf> {
    let mut v = vec![];
    if cfg!(windows) {
        for k in ["ProgramFiles(x86)", "ProgramFiles"] {
            if let Some(p) = std::env::var_os(k) {
                v.push(PathBuf::from(p).join("Steam"));
            }
        }
        v.extend(registry_steam());
    } else if let Some(h) = std::env::var_os("HOME") {
        let h = PathBuf::from(h);
        v.push(h.join(".local/share/Steam"));
        v.push(h.join(".steam/steam"));
        v.push(h.join(".var/app/com.valvesoftware.Steam/.local/share/Steam"));
    }
    v
}

/// مجلدات اللعبة الصالحة في كل مكتبات Steam، دون تكرار.
pub fn find_games() -> Vec<PathBuf> {
    let mut out: Vec<PathBuf> = vec![];
    for root in steam_roots() {
        let mut libs = vec![root.clone()];
        libs.extend(libraries(&root));
        for lib in libs {
            let g = lib.join("steamapps").join("common").join("BioShock Remastered");
            let real = fs::canonicalize(&g).unwrap_or_else(|_| g.clone());
            if is_game_dir(&g) && !out.iter().any(|o| fs::canonicalize(o).ok().as_ref() == Some(&real)) {
                out.push(g);
            }
        }
    }
    out
}

/// رقم بناء Steam من appmanifest بجوار steamapps/common، أو None.
pub fn game_build(game: &Path) -> Option<String> {
    let acf = game.parent()?.parent()?.join(format!("appmanifest_{APP_ID}.acf"));
    vdf_values(&fs::read_to_string(acf).ok()?, "buildid").into_iter().next()
}

#[cfg(test)]
mod tests {
    use super::vdf_values;
    #[test]
    fn parses_vdf() {
        let t = "\"libraryfolders\"\n{\n\t\"0\"\n\t{\n\t\t\"path\"\t\t\"D:\\\\Games\\\\Steam\"\n\t\t\"label\"\t\t\"\"\n\t}\n}\n";
        assert_eq!(vdf_values(t, "path"), vec!["D:\\Games\\Steam".to_string()]);
        assert_eq!(vdf_values("\t\"buildid\"\t\t\"27327739\"", "buildid"), vec!["27327739".to_string()]);
    }
}
