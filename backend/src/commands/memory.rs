//! Tauri IPC commands for user-controlled memory privacy switches and CRUD.

use std::time::Duration;

use serde_json::{json, Value};
use tauri::{AppHandle, State};

use crate::model_runtime::ModelRuntimeState;

#[tauri::command]
pub fn memory_get_settings(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "memory_get_settings", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn memory_set_settings(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    remember_chats: Option<bool>,
    remember_personal_info: Option<bool>,
    remember_long_term: Option<bool>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "memory_set_settings",
        json!({
            "remember_chats": remember_chats,
            "remember_personal_info": remember_personal_info,
            "remember_long_term": remember_long_term,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn memory_list(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    category: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "memory_list",
        json!({ "category": category }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn memory_add(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    category: String,
    content: String,
    session_id: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "memory_add",
        json!({
            "category": category,
            "content": content,
            "session_id": session_id,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn memory_update(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    memory_id: String,
    content: String,
    category: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "memory_update",
        json!({
            "memory_id": memory_id,
            "content": content,
            "category": category,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn memory_delete(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    memory_id: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "memory_delete",
        json!({ "memory_id": memory_id }),
        Duration::from_secs(5),
    )
}
