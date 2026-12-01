use std::path::PathBuf;
use std::sync::Mutex;
use tauri::{AppHandle, Manager};
#[cfg(debug_assertions)]
use tauri_plugin_shell::process::CommandChild;
#[cfg(debug_assertions)]
use tauri_plugin_shell::ShellExt;

/// Holds the FastAPI backend process so we can kill it on exit.
struct BackendProcess(Mutex<Option<BackendChild>>);

/// A bundled onedir backend (spawned with std::process) or the Python
/// fallback used during development before the bundle is built.
enum BackendChild {
    Bundled(std::process::Child),
    #[cfg(debug_assertions)]
    Shell(CommandChild),
}

impl BackendChild {
    fn pid(&self) -> u32 {
        match self {
            BackendChild::Bundled(child) => child.id(),
            #[cfg(debug_assertions)]
            BackendChild::Shell(child) => child.pid(),
        }
    }
}

fn terminate_backend(child: BackendChild) -> Result<(), String> {
    match child {
        BackendChild::Bundled(mut child) => child.kill().map_err(|e| e.to_string()),
        #[cfg(debug_assertions)]
        BackendChild::Shell(child) => child.kill().map_err(|e| e.to_string()),
    }
}

/// Resolve the onedir backend executable packaged as a Tauri resource.
fn bundled_backend_path(app: &AppHandle) -> Option<PathBuf> {
    let resource_dir = app.path().resource_dir().ok()?;
    let executable = if cfg!(windows) {
        "powersearch-server.exe"
    } else {
        "powersearch-server"
    };

    let path = resource_dir
        .join("resources")
        .join("powersearch-server")
        .join(executable);

    path.is_file().then_some(path)
}

fn spawn_bundled_backend(backend_path: &PathBuf) -> Result<BackendChild, String> {
    log::info!("Starting bundled backend: {}", backend_path.display());

    let mut command = std::process::Command::new(backend_path);
    if let Some(parent) = backend_path.parent() {
        command.current_dir(parent);
    }

    // CREATE_NO_WINDOW (0x08000000): the backend is a console executable, so
    // Windows would otherwise flash a console window on every launch.
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x08000000);
    }

    let child = command
        .spawn()
        .map_err(|e| format!("failed to spawn bundled backend: {e}"))?;

    Ok(BackendChild::Bundled(child))
}

/// Start the Python backend from the repository virtualenv in development.
#[cfg(debug_assertions)]
fn spawn_python_fallback(app: &AppHandle) -> Result<BackendChild, String> {
    let backend_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("backend");
    let venv_python = if cfg!(windows) {
        backend_dir.join(".venv").join("Scripts").join("python.exe")
    } else {
        backend_dir.join(".venv").join("bin").join("python")
    };
    let python = if venv_python.is_file() {
        venv_python.to_string_lossy().into_owned()
    } else {
        "python".to_string()
    };

    log::info!(
        "Bundled backend not found; starting Python backend with {} (cwd: {})",
        python,
        backend_dir.display()
    );

    let (_rx, child) = app
        .shell()
        .command(python.as_str())
        .args(["-m", "powersearch.server"])
        .current_dir(backend_dir)
        .set_process_group(true)
        .kill_on_drop(true)
        .spawn()
        .map_err(|e| format!("failed to spawn Python backend: {e}"))?;

    Ok(BackendChild::Shell(child))
}

/// Start the bundled backend, or the Python backend in development when the
/// onedir bundle has not been built.
fn spawn_backend(app: &AppHandle) -> Result<BackendChild, String> {
    if let Some(backend_path) = bundled_backend_path(app) {
        return spawn_bundled_backend(&backend_path);
    }

    #[cfg(debug_assertions)]
    {
        spawn_python_fallback(app)
    }

    #[cfg(not(debug_assertions))]
    {
        Err(
            "Bundled PowerSearch backend not found. Build it with \
             `python backend/build_backend.py`."
                .to_string(),
        )
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            // Start the backend without panicking if it is unavailable. The
            // window must still open so the UI can show connection diagnostics.
            match spawn_backend(app.handle()) {
                Ok(child) => {
                    log::info!("FastAPI backend started (pid: {})", child.pid());
                    app.manage(BackendProcess(Mutex::new(Some(child))));
                }
                Err(e) => {
                    log::error!("Failed to start FastAPI backend: {}", e);
                    app.manage(BackendProcess(Mutex::new(None)));
                }
            }

            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                // Kill the backend child process when the window closes so it
                // does not keep port 44557 bound on Windows.
                let state = window.state::<BackendProcess>();
                let mut child_lock = state.0.lock().unwrap();
                if let Some(child) = child_lock.take() {
                    log::info!("Shutting down FastAPI backend (pid: {})", child.pid());
                    match terminate_backend(child) {
                        Ok(_) => log::info!("FastAPI backend terminated"),
                        Err(e) => log::error!("Failed to terminate FastAPI backend: {}", e),
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running PowerSearch");
}
