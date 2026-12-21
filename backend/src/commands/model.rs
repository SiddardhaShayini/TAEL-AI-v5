//! Tauri IPC commands for local GGUF model management and streaming inference.

use std::path::PathBuf;
use std::time::Duration;

use serde::Serialize;
use serde_json::{json, Value};
use tauri::{AppHandle, State};

use crate::model_runtime::{resolve_project_root, ModelRuntimeState};

#[derive(Debug, Serialize)]
pub struct LocalModelInfo {
    pub id: String,
    pub name: String,
    pub file_path: String,
    pub size_mb: u64,
}

#[tauri::command]
pub fn model_list() -> Result<Vec<LocalModelInfo>, String> {
    let root = resolve_project_root();
    let models_dir = root.join("ai").join("models");
    let mut models = Vec::new();
    if let Ok(entries) = std::fs::read_dir(&models_dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().and_then(|e| e.to_str()) == Some("gguf") {
                let name = path
                    .file_stem()
                    .and_then(|s| s.to_str())
                    .unwrap_or("model")
                    .to_string();
                let size_mb = entry.metadata().map(|m| m.len() / (1024 * 1024)).unwrap_or(0);
                let rel_path = PathBuf::from("ai/models")
                    .join(path.file_name().unwrap_or_default())
                    .to_string_lossy()
                    .replace('\\', "/");
                models.push(LocalModelInfo {
                    id: name.to_lowercase(),
                    name,
                    file_path: rel_path,
                    size_mb,
                });
            }
        }
    }
    models.sort_by(|a, b| a.name.cmp(&b.name));
    Ok(models)
}

#[tauri::command]
pub fn model_load(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    model_path: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "load",
        json!({ "model_path": model_path }),
        Duration::from_secs(60),
    )
}

#[tauri::command]
#[allow(clippy::too_many_arguments)]
pub fn model_stream(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    prompt: String,
    temperature: Option<f64>,
    top_p: Option<f64>,
    max_tokens: Option<u32>,
    session_id: Option<String>,
    use_context_builder: Option<bool>,
    use_rag: Option<bool>,
    adaptive_enabled: Option<bool>,
) -> Result<String, String> {
    let mut params = serde_json::Map::new();
    if let Some(t) = temperature {
        params.insert("temperature".to_string(), json!(t));
    }
    if let Some(p) = top_p {
        params.insert("top_p".to_string(), json!(p));
    }
    if let Some(m) = max_tokens {
        params.insert("max_tokens".to_string(), json!(m));
    }
    if let Some(sid) = session_id {
        params.insert("session_id".to_string(), json!(sid));
    }
    if let Some(ucb) = use_context_builder {
        params.insert("use_context_builder".to_string(), json!(ucb));
    }
    if let Some(rag) = use_rag {
        params.insert("use_rag".to_string(), json!(rag));
    }
    if let Some(adp) = adaptive_enabled {
        params.insert("adaptive_enabled".to_string(), json!(adp));
    }
    runtime.start_stream(
        app,
        json!({
            "prompt": prompt,
            "params": Value::Object(params),
        }),
    )
}

#[tauri::command]
pub fn model_cancel(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "cancel", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn model_unload(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "unload", json!({}), Duration::from_secs(10))
}

#[tauri::command]
pub fn model_health(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.quick_health(Some(app))
}

#[tauri::command]
pub fn model_statistics(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "statistics", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn ai_enhance_prompt(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    prompt: String,
    use_model: Option<bool>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "enhance_prompt",
        json!({
            "prompt": prompt,
            "use_model": use_model.unwrap_or(false),
        }),
        Duration::from_secs(15),
    )
}

#[tauri::command]
pub fn ai_resolve_prompt(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    draft_id: String,
    action: String,
    edited_prompt: Option<String>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "resolve_prompt",
        json!({
            "draft_id": draft_id,
            "action": action,
            "edited_prompt": edited_prompt,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn ai_detect_params(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    prompt: String,
    has_rag_context: Option<bool>,
    adaptive_enabled: Option<bool>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "detect_params",
        json!({
            "prompt": prompt,
            "has_rag_context": has_rag_context.unwrap_or(false),
            "adaptive_enabled": adaptive_enabled,
        }),
        Duration::from_secs(5),
    )
}

#[tauri::command]
pub fn hardware_status(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "hardware_status", json!({}), Duration::from_secs(5))
}
