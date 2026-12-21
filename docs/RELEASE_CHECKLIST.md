# TAEL AI v5 — Release & Soak-Test Checklist

**Target Baseline:** Windows 11, Intel Core i5, 8 GB RAM, CPU-only  

## Automated Verification Summary
- [x] **Unit & Integration Suite (`tests/test_phase1.py`–`test_phase9.py`):** 33/33 tests passing.
- [x] **Rust Backend Tests (`cargo test --offline -j 2`):** 2/2 passing (`database` + `lifecycle::first_run`).
- [x] **Frontend Production Build (`npm --prefix frontend run build`):** `tsc --noEmit && vite build` passing.
- [x] **First-Run Initialization:** Creates `database/tael.db`, `documents/`, `logs/`, `config/`, and `ai/models/`.
- [x] **Zero Residual Processes:** Verified `worker.py` exits cleanly (`pid_exists == False`) and Rust `on_shutdown` terminates runtime + checkpoints SQLite WAL.
- [x] **50-Page PDF Batch Indexing:** Verified batched RAG ingestion completes well below 1.5 GB RSS.

## Manual Target-Laptop Soak Test (User Verification)
1. Disable Wi-Fi / network adapter to verify 100% offline operation.
2. Run the generated NSIS (`.exe`) or MSI (`.msi`) installer from `backend/target/release/bundle/`.
3. Launch **TAEL AI**, verify cold UI startup (< 2.0s) and model load (`2–5s` from SSD).
4. Run a 30-minute chat + PDF RAG session while watching the footer Hardware Status Pill (target peak RSS <= 3.5 GB, CPU capped <= 85%).
5. Close the window and confirm `0` TAEL / `llama.cpp` / Python processes remain in Task Manager.
