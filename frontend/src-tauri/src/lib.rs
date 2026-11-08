#[cfg(debug_assertions)]
use std::path::Path;
use std::sync::Mutex;
use tauri::{AppHandle, Manager};
use tauri_plugin_shell::process::CommandChild;
use tauri_plugin_shell::ShellExt;

/// Holds the FastAPI backend process so we can kill it on exit.
struct BackendProcess(Mutex<Option<CommandChild>>);

/// Check whether a development sidecar binary exists in src-tauri/bin.
#[cfg(debug_assertions)]
fn sidecar_exists() -> bool {
    std::fs::read_dir(Path::new(env!("CARGO_MANIFEST_DIR")).join("bin"))
        .map(|entries| {
            entries.flatten().any(|entry| {
                entry.path().is_file()
                    && entry
                        .file_name()
                        .to_string_lossy()
                        .starts_with("powersearch-server")
            })
        })
        .unwrap_or(false)
}

/// Start the backend sidecar, or the Python backend in development when the
/// sidecar binary has not been built.
fn spawn_backend(app: &AppHandle) -> Result<CommandChild, String> {
    #[cfg(debug_assertions)]
    {
        if !sidecar_exists() {
            let backend_dir = Path::new(env!("CARGO_MANIFEST_DIR"))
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
                "Development sidecar not found; starting Python backend with {} (cwd: {})",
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

            return Ok(child);
        }
    }

    let (_rx, child) = app
        .shell()
        .sidecar("powersearch-server")
        .map_err(|e| format!("failed to create sidecar command: {e}"))?
        .set_process_group(true)
        .kill_on_drop(true)
        .spawn()
        .map_err(|e| format!("failed to spawn sidecar: {e}"))?;

    Ok(child)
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
                    match child.kill() {
                        Ok(_) => log::info!("FastAPI backend terminated"),
                        Err(e) => log::error!("Failed to terminate FastAPI backend: {}", e),
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running PowerSearch");
}
