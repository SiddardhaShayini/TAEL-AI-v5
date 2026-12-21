//! Tauri IPC commands for chat sessions and application settings.

use std::time::Duration;

use serde_json::{json, Value};
use tauri::{AppHandle, State};

use crate::model_runtime::ModelRuntimeState;

#[tauri::command]
pub fn session_create(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    title: Option<String>,
    model_id: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "session_create",
        json!({
            "title": title.unwrap_or_else(|| "New Chat".to_string()),
            "model_id": model_id,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn session_list(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "session_list", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn session_messages(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    session_id: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "session_messages",
        json!({ "session_id": session_id }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn session_add_message(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    session_id: String,
    role: String,
    content: String,
    enhanced_prompt: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "session_add_message",
        json!({
            "session_id": session_id,
            "role": role,
            "content": content,
            "enhanced_prompt": enhanced_prompt,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn session_delete(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    session_id: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "session_delete",
        json!({ "session_id": session_id }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn settings_get_all(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "settings_get_all", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn settings_set(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    key: String,
    value: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "settings_set",
        json!({ "key": key, "value": value }),
        Duration::from_secs(5),
    )
}
