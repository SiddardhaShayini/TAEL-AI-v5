"""JSON-lines worker process bridging Rust Tauri IPC to LlamaCppProvider.

Runs as a single child process managed by Tauri's lifecycle hooks and exits
immediately on `shutdown` or EOF so zero residual processes remain.
"""

from __future__ import annotations

import json
import sys
import threading
from typing import Any, Dict

from ai.logging_config import setup_logging
from ai.providers.base import GenerationConfig
from ai.providers.llama_cpp_provider import LlamaCppProvider
from config import load_config


def _emit(payload: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    cfg = load_config()
    setup_logging(cfg)
    provider = LlamaCppProvider()
    gen_thread: threading.Thread | None = None

    def _run_stream(req_id: str, prompt: str, params_dict: Dict[str, Any]) -> None:
        params = GenerationConfig(
            temperature=float(params_dict.get("temperature", cfg["model"]["temperature"])),
            top_p=float(params_dict.get("top_p", cfg["model"]["top_p"])),
            max_tokens=int(params_dict.get("max_tokens", cfg["model"]["max_tokens"])),
            context_length=int(params_dict.get("context_length", cfg["model"]["context_length"])),
            threads=int(params_dict.get("threads", cfg["model"]["threads"])),
            batch_size=int(params_dict.get("batch_size", cfg["model"]["batch_size"])),
            stop_sequences=params_dict.get("stop_sequences"),
        )
        try:
            for token in provider.iter_tokens(prompt, params):
                _emit({"type": "token", "id": req_id, "token": token})
            _emit({"type": "done", "id": req_id, "statistics": provider.statistics()})
        except Exception as exc:
            _emit({"type": "error", "id": req_id, "error": str(exc)})

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _emit({"type": "error", "id": None, "error": f"Invalid JSON: {exc}"})
            continue

        cmd = req.get("cmd")
        req_id = req.get("id")

        try:
            if cmd == "load":
                model_path = str(req.get("model_path") or cfg["model"]["default_file"])
                provider.load(model_path, cfg)
                _emit({"type": "ok", "id": req_id, "health": provider.health(), "statistics": provider.statistics()})
            elif cmd == "stream":
                if gen_thread is not None and gen_thread.is_alive():
                    _emit({"type": "error", "id": req_id, "error": "Generation already in progress"})
                    continue
                prompt = str(req.get("prompt", ""))
                params_dict = req.get("params") or {}
                gen_thread = threading.Thread(
                    target=_run_stream,
                    args=(str(req_id), prompt, params_dict),
                    daemon=True,
                )
                gen_thread.start()
            elif cmd == "cancel":
                provider.cancel()
                _emit({"type": "ok", "id": req_id, "cancelled": True})
            elif cmd == "unload":
                provider.unload()
                _emit({"type": "ok", "id": req_id, "health": provider.health()})
            elif cmd == "health":
                _emit({"type": "ok", "id": req_id, "health": provider.health()})
            elif cmd == "statistics":
                _emit({"type": "ok", "id": req_id, "statistics": provider.statistics()})
            elif cmd == "shutdown":
                provider.unload()
                _emit({"type": "ok", "id": req_id, "shutdown": True})
                break
            else:
                _emit({"type": "error", "id": req_id, "error": f"Unknown command: {cmd}"})
        except Exception as exc:
            _emit({"type": "error", "id": req_id, "error": str(exc)})

    provider.unload()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
