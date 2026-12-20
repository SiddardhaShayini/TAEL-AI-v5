//! Application startup and clean shutdown lifecycle hooks.
//!
//! TAEL enforces a zero-background-process policy: every resource opened in
//! `on_startup` must be cleanly released in `on_shutdown` (SQLite in Phase 2,
//! `llama.cpp` runtime termination in Phase 3).

use std::sync::Mutex;

use crate::database::{close_database, init_database, resolve_db_path, DatabaseState};
use crate::model_runtime::{shutdown_runtime, ModelRuntimeState};

/// Initialize startup resources and return managed `DatabaseState` and `ModelRuntimeState`.
pub fn on_startup() -> (DatabaseState, ModelRuntimeState) {
    let db_path = resolve_db_path();
    let conn = init_database(&db_path).expect("failed to initialize database/tael.db");
    let db_state = DatabaseState {
        conn: Mutex::new(Some(conn)),
        db_path,
    };
    let model_state = ModelRuntimeState::default();
    (db_state, model_state)
}

/// Runs when the main window receives `CloseRequested` so no child processes or DB locks remain.
pub fn on_shutdown(db_state: &DatabaseState, model_state: &ModelRuntimeState) {
    shutdown_runtime(model_state);
    close_database(db_state);
}
