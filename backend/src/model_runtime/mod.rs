//! Managed child worker bridge to `ai.providers.worker` (llama.cpp).
//!
//! Spawns at most ONE Python worker process (`python -u -m ai.providers.worker`)
//! and guarantees clean termination on window close (`shutdown_runtime`).

use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::{
    atomic::{AtomicU64, Ordering},
    mpsc::{self, Sender},
    Arc, Mutex,
};
use std::time::Duration;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

use serde_json::{json, Value};
use tauri::{AppHandle, Emitter};

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

type PendingMap = Arc<Mutex<HashMap<String, Sender<Value>>>>;

struct WorkerHandle {
    child: Child,
    stdin: ChildStdin,
    pending: PendingMap,
}

/// Managed Tauri state for the local LLM worker process.
pub struct ModelRuntimeState {
    worker: Mutex<Option<WorkerHandle>>,
    next_id: AtomicU64,
}

impl Default for ModelRuntimeState {
    fn default() -> Self {
        Self {
            worker: Mutex::new(None),
            next_id: AtomicU64::new(1),
        }
    }
}

/// Resolve workspace root containing `ai/` regardless of whether CWD is root or `backend/`.
pub fn resolve_project_root() -> PathBuf {
    if PathBuf::from("ai").is_dir() {
        return PathBuf::from(".");
    }
    if PathBuf::from("../ai").is_dir() {
        return PathBuf::from("..");
    }
    PathBuf::from(".")
}

fn spawn_worker(app_handle: Option<AppHandle>) -> Result<WorkerHandle, String> {
    let root = resolve_project_root();
    let mut cmd = Command::new("python");
    cmd.args(["-u", "-m", "ai.providers.worker"])
        .current_dir(&root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null());

    #[cfg(target_os = "windows")]
    cmd.creation_flags(CREATE_NO_WINDOW);

    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Failed to start llama.cpp worker: {e}"))?;

    let stdin = child
        .stdin
        .take()
        .ok_or_else(|| "Worker stdin unavailable".to_string())?;
    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| "Worker stdout unavailable".to_string())?;

    let pending: PendingMap = Arc::new(Mutex::new(HashMap::new()));
    let pending_reader = Arc::clone(&pending);

    std::thread::spawn(move || {
        let reader = BufReader::new(stdout);
        for line_res in reader.lines() {
            let Ok(line) = line_res else {
                break;
            };
            let Ok(msg) = serde_json::from_str::<Value>(&line) else {
                continue;
            };
            let msg_type = msg.get("type").and_then(|v| v.as_str()).unwrap_or("");
            match msg_type {
                "token" => {
                    if let Some(app) = &app_handle {
                        let _ = app.emit("llm://token", &msg);
                    }
                }
                "done" => {
                    if let Some(app) = &app_handle {
                        let _ = app.emit("llm://done", &msg);
                    }
                }
                "hardware" => {
                    if let Some(app) = &app_handle {
                        let _ = app.emit("hardware://telemetry", &msg);
                    }
                }
                "hardware_warning" => {
                    if let Some(app) = &app_handle {
                        let _ = app.emit("hardware://warning", &msg);
                    }
                }
                "error" => {
                    let req_id = msg.get("id").and_then(|v| v.as_str()).map(str::to_string);
                    let mut routed = false;
                    if let Some(id) = req_id {
                        if let Ok(mut map) = pending_reader.lock() {
                            if let Some(tx) = map.remove(&id) {
                                let _ = tx.send(msg.clone());
                                routed = true;
                            }
                        }
                    }
                    if !routed {
                        if let Some(app) = &app_handle {
                            let _ = app.emit("llm://error", &msg);
                        }
                    }
                }
                "ok" => {
                    if let Some(id) = msg.get("id").and_then(|v| v.as_str()) {
                        if let Ok(mut map) = pending_reader.lock() {
                            if let Some(tx) = map.remove(id) {
                                let _ = tx.send(msg);
                            }
                        }
                    }
                }
                _ => {}
            }
        }
    });

    Ok(WorkerHandle {
        child,
        stdin,
        pending,
    })
}

impl ModelRuntimeState {
    fn next_req_id(&self) -> String {
        let n = self.next_id.fetch_add(1, Ordering::Relaxed);
        format!("req-{n}")
    }

    fn ensure_worker<'a>(
        guard: &'a mut Option<WorkerHandle>,
        app_handle: Option<AppHandle>,
    ) -> Result<&'a mut WorkerHandle, String> {
        let needs_spawn = match guard.as_mut() {
            Some(handle) => matches!(handle.child.try_wait(), Ok(Some(_)) | Err(_)),
            None => true,
        };
        if needs_spawn {
            *guard = Some(spawn_worker(app_handle)?);
        }
        guard
            .as_mut()
            .ok_or_else(|| "Worker handle missing after spawn".to_string())
    }

    /// Send a synchronous JSON command to the worker and wait for its `"ok"` / `"error"` reply.
    pub fn request(
        &self,
        app_handle: Option<AppHandle>,
        cmd: &str,
        payload: Value,
        timeout: Duration,
    ) -> Result<Value, String> {
        let id = self.next_req_id();
        let (tx, rx) = mpsc::channel::<Value>();

        {
            let mut guard = self
                .worker
                .lock()
                .map_err(|_| "Model runtime lock poisoned".to_string())?;
            let handle = Self::ensure_worker(&mut guard, app_handle)?;
            if let Ok(mut map) = handle.pending.lock() {
                map.insert(id.clone(), tx);
            }

            let mut obj = match payload {
                Value::Object(m) => m,
                _ => serde_json::Map::new(),
            };
            obj.insert("cmd".to_string(), json!(cmd));
            obj.insert("id".to_string(), json!(id));

            let line = serde_json::to_string(&Value::Object(obj)).map_err(|e| e.to_string())?;
            if let Err(e) = writeln!(handle.stdin, "{line}").and_then(|_| handle.stdin.flush()) {
                if let Ok(mut map) = handle.pending.lock() {
                    map.remove(&id);
                }
                return Err(format!("Failed to write to worker: {e}"));
            }
        }

        let resp = rx
            .recv_timeout(timeout)
            .map_err(|_| format!("Timed out waiting for worker response to '{cmd}'"))?;
        if resp.get("type").and_then(|v| v.as_str()) == Some("error") {
            let err_msg = resp
                .get("error")
                .and_then(|v| v.as_str())
                .unwrap_or("Unknown worker error");
            return Err(err_msg.to_string());
        }
        Ok(resp)
    }

    /// Send a fire-and-forget streaming request (tokens arrive as `llm://token` events).
    pub fn start_stream(&self, app_handle: AppHandle, payload: Value) -> Result<String, String> {
        let id = self.next_req_id();
        let mut guard = self
            .worker
            .lock()
            .map_err(|_| "Model runtime lock poisoned".to_string())?;
        let handle = Self::ensure_worker(&mut guard, Some(app_handle))?;

        let mut obj = match payload {
            Value::Object(m) => m,
            _ => serde_json::Map::new(),
        };
        obj.insert("cmd".to_string(), json!("stream"));
        obj.insert("id".to_string(), json!(id));

        let line = serde_json::to_string(&Value::Object(obj)).map_err(|e| e.to_string())?;
        writeln!(handle.stdin, "{line}")
            .and_then(|_| handle.stdin.flush())
            .map_err(|e| format!("Failed to start stream: {e}"))?;

        Ok(id)
    }

    /// Return health immediately without spawning a worker if none is running yet.
    pub fn quick_health(&self, app_handle: Option<AppHandle>) -> Result<Value, String> {
        let has_active = {
            let mut guard = self
                .worker
                .lock()
                .map_err(|_| "Model runtime lock poisoned".to_string())?;
            match guard.as_mut() {
                Some(h) => matches!(h.child.try_wait(), Ok(None)),
                None => false,
            }
        };
        if !has_active {
            return Ok(json!({
                "type": "ok",
                "health": {
                    "loaded": false,
                    "generating": false,
                    "model_path": null,
                    "model_name": null
                }
            }));
        }
        self.request(app_handle, "health", json!({}), Duration::from_secs(5))
    }
}

/// Terminate the worker process cleanly on application shutdown.
pub fn shutdown_runtime(state: &ModelRuntimeState) {
    if let Ok(mut guard) = state.worker.lock() {
        if let Some(mut handle) = guard.take() {
            let _ = writeln!(handle.stdin, "{{\"cmd\":\"cancel\",\"id\":\"shutdown-cancel\"}}");
            let _ = writeln!(handle.stdin, "{{\"cmd\":\"shutdown\",\"id\":\"shutdown\"}}");
            let _ = handle.stdin.flush();

            for _ in 0..10 {
                if let Ok(Some(_)) = handle.child.try_wait() {
                    return;
                }
                std::thread::sleep(Duration::from_millis(30));
            }
            let _ = handle.child.kill();
            let _ = handle.child.wait();
        }
    }
}
