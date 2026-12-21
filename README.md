<p align="center">
  <img src="assets/logo/tael-logo-wordmark.svg" alt="TAEL AI Logo" width="320" />
</p>

# TAEL AI v5 (Task-Adaptive Efficient Language AI)

**TAEL AI v5** is a lightweight, local-first, privacy-first desktop AI assistant engineered to run reliably on ordinary consumer hardware (**Windows 11, Intel Core i5, 8 GB RAM, CPU-only**).

It operates 100% offline with **zero** cloud LLM APIs, **zero** background services, and **zero** heavy daemon dependencies.

## Key Features
- **Native Desktop Shell:** Tauri v2 + React + TypeScript + Tailwind CSS + `shadcn/ui` + Lucide Icons.
- **Local GGUF Inference:** `IModelProvider` abstraction backed by `llama.cpp` (`Ministral-3-3B-Instruct-2512-Q4_K_M.gguf` default; supports swapping any GGUF model).
- **Single-File Storage:** SQLite (`database/tael.db`) + `sqlite-vec` (`384`-dim vectors).
- **Local RAG Pipeline:** PyMuPDF + Tesseract OCR + `BAAI/bge-small-en-v1.5` (CPU ONNX Runtime, on-demand load/unload).
- **Human-Controlled AI:** Inline editable Prompt Enhancement preview (never auto-sent) and three independent Memory privacy switches (`Remember Chats`, `Remember Personal Information`, `Remember Long-Term Memories`).
- **Hardware-Aware Degradation:** Continuous `psutil` monitoring across Normal, Constrained, Critical, and Emergency tiers to prevent OS OOM crashes.

## Quick Start (Development)
1. **Prerequisites:** Rust (`stable-x86_64-pc-windows-msvc`), MSVC C++ Build Tools, Node.js LTS, Python 3.12+, and Tesseract OCR (`UB-Mannheim.TesseractOCR`).
2. **Install dependencies:**
   ```powershell
   python -m pip install -r requirements.txt
   cd frontend; npm install; cd ..
   ```
3. **Place local models:**
   - GGUF model in `ai/models/` (default: `Ministral-3-3B-Instruct-2512-Q4_K_M.gguf`)
   - `BAAI/bge-small-en-v1.5` ONNX files in `ai/embeddings/models/bge-small-en-v1.5/`
4. **Run desktop app:**
   ```powershell
   $env:CARGO_BUILD_JOBS = "2"
   .\frontend\node_modules\.bin\tauri.cmd dev --config .\backend\tauri.conf.json
   ```
   *(Or `npm --prefix frontend run tauri dev -- --config ../backend/tauri.conf.json`.)*
   > **Note on Installed Bundles:** The `.exe`/`.msi` installer bundles the Tauri app, Python AI scripts, and `config/default.toml` (~4 MB). Python 3.12+ (`pip install -r requirements.txt`), Tesseract OCR, and local model weights remain user-installed prerequisites on the target machine.

## Building the Windows Installer
```powershell
.\installer\build_windows.ps1
```
Installers are generated in `backend/target/release/bundle/`.

## Documentation
- [TAEL_Vision_Plan.md](TAEL_Vision_Plan.md) — Complete architecture & engineering blueprint
- [docs/LICENSE_AUDIT.md](docs/LICENSE_AUDIT.md) — Dependency license audit
- [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md) — Release & soak-test checklist
- [CONTRIBUTING.md](CONTRIBUTING.md) — Contribution guidelines
- [LICENSE](LICENSE) — Apache License 2.0
