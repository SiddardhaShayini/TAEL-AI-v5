//! TAEL AI v5 — Tauri v2 backend entry point.

pub mod commands;
pub mod database;
pub mod lifecycle;

use tauri::{Manager, WindowEvent};

use crate::database::DatabaseState;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let db_state = lifecycle::on_startup();

    tauri::Builder::default()
        .manage(db_state)
        .invoke_handler(tauri::generate_handler![
            commands::health::ping,
            commands::health::db_health
        ])
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { .. } = event {
                let db_state = window.state::<DatabaseState>();
                lifecycle::on_shutdown(&db_state);
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running TAEL AI v5");
}
