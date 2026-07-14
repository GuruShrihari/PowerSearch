use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::Manager;

/// Holds the FastAPI backend child process so we can kill it on exit.
struct BackendProcess(Mutex<Option<Child>>);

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

            // Spawn the FastAPI backend as a child process
            let backend_child = spawn_backend();
            app.manage(BackendProcess(Mutex::new(backend_child)));

            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                // Kill the backend when the window closes
                let state = window.state::<BackendProcess>();
                let mut child_lock = state.0.lock().unwrap();
                if let Some(ref mut child) = *child_lock {
                    log::info!("Shutting down FastAPI backend (pid: {})", child.id());
                    let _ = child.kill();
                    let _ = child.wait();
                    log::info!("Backend process terminated");
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running PowerSearch");
}

/// Spawn the FastAPI backend server as a child process.
///
/// In development, this runs `python -m powersearch.server` from the
/// backend directory. In production, this would run a bundled sidecar.
fn spawn_backend() -> Option<Child> {
    let backend_dir = get_backend_dir();
    log::info!("Starting FastAPI backend from: {:?}", backend_dir);

    // Try to find the Python executable
    let python = find_python();
    log::info!("Using Python: {}", python);

    match Command::new(&python)
        .args(["-m", "powersearch.server"])
        .current_dir(&backend_dir)
        .spawn()
    {
        Ok(child) => {
            log::info!("FastAPI backend started (pid: {})", child.id());
            Some(child)
        }
        Err(e) => {
            log::error!("Failed to start backend: {}", e);
            None
        }
    }
}

/// Resolve the path to the backend directory.
fn get_backend_dir() -> String {
    // In development, the backend is at ../../backend relative to src-tauri
    // We use an env var or fall back to a relative path
    if let Ok(dir) = std::env::var("POWERSEARCH_BACKEND_DIR") {
        return dir;
    }

    // During `cargo tauri dev`, CWD is usually the `src-tauri` dir, but sometimes `frontend`
    let cwd = std::env::current_dir().unwrap_or_default();
    
    // Check if we are in frontend (up 1 level)
    let backend1 = cwd.parent().unwrap_or(&cwd).join("backend");
    if backend1.exists() {
        return backend1.to_string_lossy().to_string();
    }

    // Check if we are in frontend/src-tauri (up 2 levels)
    let backend2 = cwd.parent().unwrap_or(&cwd).parent().unwrap_or(&cwd).join("backend");
    if backend2.exists() {
        return backend2.to_string_lossy().to_string();
    }

    // Fallback: look relative to the executable
    if let Ok(exe_path) = std::env::current_exe() {
        let exe_dir = exe_path.parent().unwrap_or(&exe_path);
        let backend = exe_dir.join("backend");
        if backend.exists() {
            return backend.to_string_lossy().to_string();
        }
    }

    // Last resort
    "backend".to_string()
}

/// Find the Python executable, checking common locations.
fn find_python() -> String {
    // Check for a venv in the backend directory
    let backend_dir = get_backend_dir();
    let venv_python = format!("{}\\venv\\Scripts\\python.exe", backend_dir);
    if std::path::Path::new(&venv_python).exists() {
        return venv_python;
    }

    // Check for .venv
    let venv_python = format!("{}\\.venv\\Scripts\\python.exe", backend_dir);
    if std::path::Path::new(&venv_python).exists() {
        return venv_python;
    }

    // Fall back to system Python
    "python".to_string()
}
