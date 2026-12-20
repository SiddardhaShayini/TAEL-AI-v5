//! Application startup and clean shutdown lifecycle hooks.
//!
//! TAEL enforces a zero-background-process policy: every resource opened in
//! `on_startup` must be cleanly released in `on_shutdown` (SQLite in Phase 2,
//! `llama.cpp` runtime termination in Phase 3).

use std::sync::Mutex;

use crate::database::{close_database, init_database, resolve_db_path, DatabaseState};

/// Initialize startup resources and return managed `DatabaseState`.
pub fn on_startup() -> DatabaseState {
    let db_path = resolve_db_path();
    let conn = init_database(&db_path).expect("failed to initialize database/tael.db");
    DatabaseState {
        conn: Mutex::new(Some(conn)),
        db_path,
    }
}

/// Runs when the main window receives `CloseRequested` so no child processes or DB locks remain.
pub fn on_shutdown(db_state: &DatabaseState) {
    // Phase 3 will cancel active generation, unload the model, and terminate llama.cpp here.
    close_database(db_state);
}
