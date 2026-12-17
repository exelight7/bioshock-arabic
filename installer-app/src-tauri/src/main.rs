#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use bs_core::detect::{find_games, game_build};
use bs_core::patcher::{is_game_dir, Inspect, Patch, PatchError, Progress, ProgressData, APP_ID, SUPPORTED_BUILD};
use serde::Serialize;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use tauri::{Manager, State};

#[derive(Default)]
struct Sel {
    dir: Option<PathBuf>,
    manual: bool,
}
#[derive(Default)]
struct App {
    sel: Mutex<Sel>,
    prog: Arc<Progress>,
}

#[derive(Serialize)]
struct Snapshot {
    version: String,
    supported_build: &'static str,
    game_dir: Option<String>,
    manual: bool,
    status: &'static str,
    mismatches: Vec<bs_core::patcher::Mismatch>,
    backup_exists: bool,
    patched: usize,
    total: usize,
    build: Option<String>,
    candidates: Vec<String>,
    can_launch: bool,
    patch_error: Option<String>,
}

/// مصدر ملفات الباتش: L10N_PATCH_DIR، ثم مجلد patch بجوار البرنامج، ثم إصدار 1.0.0 في مشروع التعريب.
fn patch_dir() -> PathBuf {
    if let Some(p) = std::env::var_os("L10N_PATCH_DIR") {
        return PathBuf::from(p);
    }
    // بجانب الـexe: مجلد patch/، أو الـexe موضوع داخل مجلد الإصدار نفسه (فيه manifest.json وfiles/)
    let exe_dir = std::env::current_exe().ok().and_then(|e| e.parent().map(PathBuf::from)).unwrap_or_default();
    for c in [exe_dir.join("patch"), exe_dir.clone()] {
        if c.join("manifest.json").is_file() {
            return c;
        }
    }
    // مسار التطوير: لا يُضمَّن في نسخة release حتى لا يتسرب مسار جهاز المطوّر
    #[cfg(debug_assertions)]
    return PathBuf::from(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../../BioShock_AR/09_release/v1.0.0/BioShock_Arabic_v1.0.0"
    ));
    #[cfg(not(debug_assertions))]
    exe_dir.join("patch")
}

fn can_launch() -> bool {
    cfg!(windows) || std::env::var_os("PATH").map_or(false, |p| std::env::split_paths(&p).any(|d| d.join("xdg-open").is_file()))
}

/// المجلد الحالي: المختار يدوياً، أو أول لعبة مكتشفة. يُتحقق منه دائماً في Rust.
fn current(app: &App, redetect: bool) -> Option<PathBuf> {
    let mut s = app.sel.lock().unwrap();
    if s.dir.as_deref().map_or(false, |d| !is_game_dir(d)) || (redetect && !s.manual) {
        s.dir = None;
        s.manual = false;
    }
    if s.dir.is_none() {
        s.dir = find_games().into_iter().next();
    }
    s.dir.clone()
}

fn snapshot(app: &App, redetect: bool) -> Snapshot {
    let game = current(app, redetect);
    let manual = app.sel.lock().unwrap().manual;
    let mut s = Snapshot {
        version: String::new(), supported_build: SUPPORTED_BUILD, game_dir: None, manual, status: "not_found",
        mismatches: vec![], backup_exists: false, patched: 0, total: 0, build: None,
        candidates: find_games().iter().map(|p| p.to_string_lossy().into_owned()).collect(),
        can_launch: can_launch(), patch_error: None,
    };
    let patch = match Patch::load(&patch_dir()) {
        Ok(p) => p,
        Err(e) => {
            s.status = "no_patch";
            s.patch_error = Some(e.msg);
            return s;
        }
    };
    s.version = patch.version.clone();
    s.total = patch.files.len();
    let Some(game) = game else { return s };
    s.game_dir = Some(game.to_string_lossy().into_owned());
    s.build = game_build(&game);
    match patch.inspect(&game) {
        Ok(Inspect { status, mismatches, patched, backup_exists }) => {
            (s.status, s.mismatches, s.patched, s.backup_exists) = (status, mismatches, patched, backup_exists)
        }
        Err(e) => {
            s.status = "no_patch";
            s.patch_error = Some(e.msg);
        }
    }
    s
}

#[tauri::command(async)]
fn get_state(app: State<App>) -> Snapshot {
    snapshot(&app, false)
}

#[tauri::command(async)]
fn detect(app: State<App>) -> Snapshot {
    snapshot(&app, true)
}

#[tauri::command(async)]
fn set_dir(app: State<App>, path: String) -> Result<Snapshot, PatchError> {
    let p = std::fs::canonicalize(path.trim()).ok().filter(|p| p.is_dir() && is_game_dir(p));
    let Some(p) = p else {
        return Err(PatchError::new("not_game", "ليس مجلد BioShock Remastered: لا نجد فيه ContentBaked/pc/Localizedint.lbf"));
    };
    *app.sel.lock().unwrap() = Sel { dir: Some(p), manual: true };
    Ok(snapshot(&app, false))
}

/// يشغّل عملية طويلة في خيط خلفي. الواجهة تقرأ التقدم من get_progress.
fn spawn_job(app: &App, op: &str, force: bool) -> Result<(), PatchError> {
    let game = current(app, false).ok_or_else(|| PatchError::new("not_found", "لم نجد مجلد اللعبة"))?;
    let patch = Patch::load(&patch_dir())?;
    if !app.prog.try_start(op, patch.files.len()) {
        return Err(PatchError::new("busy", "هناك عملية جارية الآن"));
    }
    let (prog, install) = (app.prog.clone(), op == "install");
    std::thread::spawn(move || {
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            if install { patch.install(&game, &prog, force) } else { patch.uninstall(&game, &prog) }
        }));
        match r {
            Ok(Ok(())) => {}
            Ok(Err(e)) => prog.fail(e),
            Err(_) => prog.fail(PatchError::new("internal", "خطأ داخلي غير متوقع")),
        }
    });
    Ok(())
}

#[tauri::command(async)]
fn install(app: State<App>, force: Option<bool>) -> Result<(), PatchError> {
    spawn_job(&app, "install", force.unwrap_or(false))
}

#[tauri::command(async)]
fn uninstall(app: State<App>) -> Result<(), PatchError> {
    spawn_job(&app, "uninstall", false)
}

#[tauri::command]
fn get_progress(app: State<App>) -> ProgressData {
    app.prog.snapshot()
}

#[tauri::command(async)]
fn launch_game() -> Result<(), PatchError> {
    let url = format!("steam://run/{APP_ID}");
    let mut c = if cfg!(windows) {
        let mut c = std::process::Command::new("explorer");
        c.arg(&url);
        c
    } else {
        let mut c = std::process::Command::new("xdg-open");
        c.arg(&url);
        c
    };
    c.spawn().map(|_| ()).map_err(|e| PatchError::new("launch", format!("تعذّر فتح Steam: {e}")))
}

/// اختبار دخان للنافذة الحقيقية: يعمل فقط إن ضُبط BS_SMOKE_OUT، ويكتب النتيجة ثم يغلق التطبيق.
#[tauri::command]
fn smoke_report(app: tauri::AppHandle, json: String) {
    if let Some(out) = std::env::var_os("BS_SMOKE_OUT") {
        let _ = std::fs::write(out, json);
        app.exit(0);
    }
}

fn main() {
    let app = App::default();
    if let Some(d) = std::env::var_os("L10N_GAME_DIR").map(PathBuf::from).filter(|d| is_game_dir(d)) {
        *app.sel.lock().unwrap() = Sel { dir: Some(d), manual: true };
    }
    tauri::Builder::default()
        .manage(app)
        .setup(|app| {
            // اختبار دخان: يشغّل رحلة الواجهة الحقيقية داخل النافذة ثم يكتب النتيجة ويغلق (BS_SMOKE_OUT فقط)
            if let Ok(js) = std::env::var("BS_SMOKE_JS").and_then(|f| std::fs::read_to_string(f).map_err(|_| std::env::VarError::NotPresent)) {
                let w = app.get_webview_window("main").expect("main window");
                std::thread::spawn(move || {
                    std::thread::sleep(std::time::Duration::from_secs(4));
                    let _ = w.eval(&js);
                });
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![get_state, detect, set_dir, install, uninstall, get_progress, launch_game, smoke_report])
        .run(tauri::generate_context!())
        .expect("تعذّر تشغيل النافذة");
}
