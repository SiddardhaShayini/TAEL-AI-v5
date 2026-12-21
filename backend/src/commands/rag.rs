//! Tauri IPC commands for local document ingestion and sqlite-vec RAG search.

use std::time::Duration;

use serde_json::{json, Value};
use tauri::{AppHandle, State};

use crate::model_runtime::ModelRuntimeState;

#[tauri::command]
pub fn rag_ingest(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    file_path: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "rag_ingest",
        json!({ "file_path": file_path }),
        Duration::from_secs(120),
    )
}

#[tauri::command]
pub fn rag_search(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    query: String,
    top_k: Option<u32>,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "rag_search",
        json!({ "query": query, "top_k": top_k }),
        Duration::from_secs(30),
    )
}

#[tauri::command]
pub fn rag_list_documents(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
) -> Result<Value, String> {
    runtime.request(Some(app), "rag_list_documents", json!({}), Duration::from_secs(5))
}

#[tauri::command]
pub fn rag_delete_document(
    app: AppHandle,
    runtime: State<'_, ModelRuntimeState>,
    document_id: String,
) -> Result<Value, String> {
    runtime.request(
        Some(app),
        "rag_delete_document",
        json!({ "document_id": document_id }),
        Duration::from_secs(5),
    )
}
