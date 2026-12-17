#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use bs_core::detect::{find_games, game_build, game_running, resolve_game_dir, Found};
use bs_core::patcher::{is_game_dir, payload_dir, sources, Inspect, Patch, PatchError, Progress, ProgressData, APP_ID, SUPPORTED_BUILD};
use bs_core::update;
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
    /// نتيجة آخر اكتشاف: المسح قد يستغرق ثانيتين فلا يُكرَّر مع كل get_state
    cands: Mutex<Option<Vec<Found>>>,
}

#[derive(Serialize)]
struct Snapshot {
    version: String,
    app_version: &'static str,
    supported_build: &'static str,
    game_dir: Option<String>,
    manual: bool,
    status: &'static str,
    mismatches: Vec<bs_core::patcher::Mismatch>,
    can_force: bool,
    backup_exists: bool,
    patched: usize,
    total: usize,
    build: Option<String>,
    candidates: Vec<Found>,
    scanning: bool,
    can_launch: bool,
    patch_error: Option<String>,
}

fn can_launch() -> bool {
    cfg!(windows) || std::env::var_os("PATH").map_or(false, |p| std::env::split_paths(&p).any(|d| d.join("xdg-open").is_file()))
}

fn candidates(app: &App, refresh: bool) -> Vec<Found> {
    if !refresh {
        if let Some(c) = app.cands.lock().unwrap().clone() {
            return c;
        }
    }
    let c = find_games();
    *app.cands.lock().unwrap() = Some(c.clone());
    c
}

/// المجلد الحالي: المختار يدوياً، أو أول لعبة مكتشفة. يُتحقق منه دائماً في Rust.
fn current(app: &App, redetect: bool) -> Option<PathBuf> {
    {
        let mut s = app.sel.lock().unwrap();
        if s.dir.as_deref().map_or(false, |d| !is_game_dir(d)) || (redetect && !s.manual) {
            s.dir = None;
            s.manual = false;
        }
        if s.dir.is_some() && !redetect {
            return s.dir.clone();
        }
    }
    let c = candidates(app, redetect);
    let mut s = app.sel.lock().unwrap();
    if s.dir.is_none() {
        s.dir = c.first().map(|f| PathBuf::from(&f.path));
    }
    s.dir.clone()
}

fn snapshot(app: &App, redetect: bool) -> Snapshot {
    let game = current(app, redetect);
    let manual = app.sel.lock().unwrap().manual;
    let mut cands = candidates(app, false);
    if let Some(g) = game.as_ref().filter(|_| manual) {
        let gs = g.to_string_lossy().into_owned();
        if !cands.iter().any(|c| c.path == gs) {
            cands.insert(0, Found { path: gs, label: "اختيار يدوي".into() });
        }
    }
    let mut s = Snapshot {
        version: String::new(), app_version: env!("CARGO_PKG_VERSION"), supported_build: SUPPORTED_BUILD, game_dir: None, manual,
        status: "not_found", mismatches: vec![], can_force: false, backup_exists: false, patched: 0, total: 0, build: None,
        candidates: cands, scanning: false, can_launch: can_launch(), patch_error: None,
    };
    let patch = match Patch::load_all(&sources()) {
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
            (s.status, s.mismatches, s.patched, s.backup_exists) = (status, mismatches, patched, backup_exists);
            s.can_force = status == "incompatible";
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
    let p = resolve_game_dir(&path)?;
    *app.sel.lock().unwrap() = Sel { dir: Some(p), manual: true };
    Ok(snapshot(&app, false))
}

/// يشغّل عملية طويلة في خيط خلفي. الواجهة تقرأ التقدم من get_progress.
fn spawn_job(app: &App, op: &str, force: bool) -> Result<(), PatchError> {
    let game = current(app, false).ok_or_else(|| PatchError::new("not_found", "لم نجد مجلد اللعبة"))?;
    let patch = Patch::load_all(&sources())?;
    // اللعبة تقفل ملفاتها وهي تعمل: لا يُمس شيء قبل إغلاقها
    if game_running() {
        return Err(PatchError::new("game_running", "اللعبة تعمل الآن. أغلقها تماماً ثم أعد المحاولة.").with_fix("close_game"));
    }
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

fn open_url(url: &str) -> Result<(), PatchError> {
    // الأمر الأول وحده يُمرَّر؛ الرابط ثابت من الكود لا من الواجهة
    let mut c = std::process::Command::new(if cfg!(windows) { "explorer" } else { "xdg-open" });
    c.arg(url);
    c.spawn().map(|_| ()).map_err(|e| PatchError::new("launch", format!("تعذّر فتح الرابط: {e}")))
}

#[tauri::command(async)]
fn launch_game() -> Result<(), PatchError> {
    open_url(&format!("steam://run/{APP_ID}"))
}

/// «التحقق من سلامة الملفات» في Steam: الحل لأغلب حالات عدم التوافق.
#[tauri::command(async)]
fn validate_steam() -> Result<(), PatchError> {
    open_url(&format!("steam://validate/{APP_ID}"))
}

#[tauri::command(async)]
fn open_release_page() -> Result<(), PatchError> {
    open_url(update::RELEASE_PAGE)
}

#[tauri::command(async)]
fn check_update() -> update::CheckResult {
    update::check(&update::manifest_url(), Patch::load_all(&sources()).ok().as_ref())
}

#[tauri::command(async)]
fn apply_update(app: State<App>) -> Result<(), PatchError> {
    if !app.prog.try_start("update", 0) {
        return Err(PatchError::new("busy", "هناك عملية جارية الآن"));
    }
    let prog = app.prog.clone();
    std::thread::spawn(move || {
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            update::apply(&update::manifest_url(), Patch::load_all(&sources()).ok().as_ref(), &payload_dir(), &prog)
        }));
        match r {
            Ok(Ok(())) => {}
            Ok(Err(e)) => prog.fail(e),
            Err(_) => prog.fail(PatchError::new("internal", "خطأ داخلي غير متوقع")),
        }
    });
    Ok(())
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
        .invoke_handler(tauri::generate_handler![get_state, detect, set_dir, install, uninstall, get_progress, launch_game, validate_steam, open_release_page, check_update, apply_update, smoke_report])
        .run(tauri::generate_context!())
        .expect("تعذّر تشغيل النافذة");
}
