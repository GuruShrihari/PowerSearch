use std::sync::Mutex;
use tauri::Manager;
use tauri_plugin_shell::process::CommandChild;
use tauri_plugin_shell::ShellExt;

/// Holds the FastAPI backend sidecar process so we can kill it on exit.
struct BackendProcess(Mutex<Option<CommandChild>>);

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

            // Spawn the FastAPI backend sidecar
            let sidecar_command = app.handle().shell().sidecar("powersearch-server")
                .expect("Failed to create sidecar command. Ensure the executable exists in src-tauri/bin/");

            match sidecar_command.spawn() {
                Ok((_rx, child)) => {
                    log::info!("FastAPI backend sidecar started (pid: {})", child.pid());
                    app.manage(BackendProcess(Mutex::new(Some(child))));
                }
                Err(e) => {
                    log::error!("Failed to spawn backend sidecar: {}", e);
                    app.manage(BackendProcess(Mutex::new(None)));
                }
            }

            Ok(())
        })
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                // Kill the backend sidecar when the window closes
                let state = window.state::<BackendProcess>();
                let mut child_lock = state.0.lock().unwrap();
                if let Some(ref mut child) = *child_lock {
                    log::info!("Shutting down FastAPI backend sidecar (pid: {})", child.pid());
                    let _ = child.kill();
                    log::info!("Backend sidecar terminated");
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running PowerSearch");
}
