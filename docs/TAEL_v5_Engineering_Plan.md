# TAEL AI v5 — Complete Engineering Development Plan (v5.0.0 → TAEL AI Stable)

**Document Type:** Internal Engineering Design & Stabilization Roadmap  
**Target Product:** TAEL AI v5 (Task-Adaptive Efficient Language AI)  
**Target Hardware Baseline:** Windows 11 · Intel Core i5 (CPU-only, no dGPU) · 8 GB RAM  
**Long-Term Target:** Shared Core (`tael-core/`, `tael-ai/`, `tael-agent/`, `shared/`, `docs/`)  

---

## 1. Executive Summary

TAEL AI v5 has reached a functional `v5.0.0` baseline: a working Tauri v2 desktop application with a React/TypeScript (`shadcn/ui`, Tailwind) frontend, a Rust IPC/lifecycle host (`backend/src/`), a Python JSON-lines AI worker (`ai/providers/worker.py`) running `llama.cpp` (`Ministral-3-3B-Instruct-2512-Q4_K_M.gguf`), local `SQLite + sqlite-vec` storage (`database/tael.db`), `BAAI/bge-small-en-v1.5` ONNX embeddings, PyMuPDF + Tesseract OCR ingestion, and `psutil`-based hardware degradation.

However, **functional is not stable**. Real-world usage and architectural review reveal critical gaps between a working prototype and a daily-driver, production-quality local AI assistant:
1. **Memory Storage Reliability Bug:** Turning on memory switches (`remember_personal_info`, `remember_long_term`) fails to store most real-world facts because `MemoryManager.extract_and_store_from_message()` relies on 8 rigid English regexes, `worker.py` does not return extracted memory events, and `App.tsx` does not refresh memory state after chat turns.
2. **Narrow Prompt Analyzer:** `PromptEnhancer` and `AdaptiveParameterEngine` use 5 coarse regexes and a hard 35-word bypass, missing intent nuance, complexity/ambiguity scoring, domain/language detection, constraint extraction, and structured prompt diagnostics.
3. **Architecture Coupling:** Domain logic is currently intertwined with the Python worker and flat `ai/`/`database/` folders rather than a clean, reusable `tael-core/` boundary that **TAEL Agent v6** can import without rewriting or duplicating code.
4. **Operational Hardening:** Missing automated in-app updater, crash recovery, structured telemetry diagnostics, full-text + vector hybrid search (BM25/FTS5 + `sqlite-vec`), multi-document RAG citations, keyboard-first UX, and end-to-end integration/soak tests on 8 GB CPU-only hardware.

This document defines the complete engineering roadmap from `v5.0.0` to **TAEL AI Stable**, organized into **9 logical engineering milestones**, while establishing the exact shared architecture required for **TAEL Agent v6**.

---

## 2. Current Project Assessment

### What Works Today (`v5.0.0`)
- **Desktop Shell & IPC:** Tauri v2 (`backend/src/lib.rs`) with `async fn` + `spawn_blocking` IPC commands across `health`, `model`, `memory`, `rag`, and `session` modules; native file pickers via `rfd`; NSIS (`.exe`) and WiX (`.msi`) Windows installers.
- **Model Runtime:** `LlamaCppProvider` (`ai/providers/llama_cpp_provider.py`) with token streaming (`llm://token`), cancellation, health checks, and statistics logging.
- **Database:** `database/schema.sql` (13 tables + `sqlite-vec` `vec0` virtual table) with WAL mode and explicit cascade cleanup for `embeddings`.
- **Hardware Monitoring:** `HardwareMonitor` (`ai/hardware/monitor.py`) with 4 degradation tiers (`Normal`, `Constrained`, `Critical`, `Emergency`) and < 1% idle CPU polling.
- **RAG Pipeline:** `ai/rag/pipeline.py` with `OnnxEmbedder` (`BAAI/bge-small-en-v1.5`), PyMuPDF + Tesseract OCR fallback, and focused-document filtering (`rag_document_id`).
- **UI:** ChatGPT-style workspace (`Sidebar.tsx`, `ChatView.tsx`, `DocumentsView.tsx`, `MemoryView.tsx`, `ModelsSettingsView.tsx`) with `markdown-it` + `Shiki` rendering and `requestAnimationFrame` streaming.

### Observed Weaknesses & Field Issues
| Area | Current Behavior | Impact on Users / Future Agent |
| :--- | :--- | :--- |
| **Memory Extraction & Sync** | 8 rigid regexes in `ai/memory/manager.py`; silent extraction in `worker.py`; no UI refresh in `App.tsx` | User enables memory, chats normally, and sees **0 memories stored** |
| **Memory Retrieval** | Substring/recency matching without semantic ranking or consolidation | Irrelevant or duplicate memories injected into limited 4K context |
| **Prompt Analyzer** | 5 regex buckets (`_BUG_FIX_RE`, etc.) + `word_count >= 35` bypass | Poor enhancement quality; coarse parameter selection; not reusable as Agent task router |
| **Search & RAG** | Vector-only `sqlite-vec` search; no FTS5 keyword hybrid; no page/line citations | Exact identifiers, error codes, and filenames miss in semantic-only search |
| **Worker Resilience** | Single Python child process; if worker crashes, manual app restart required | Poor stability during long sessions or OOM spikes |
| **Settings & Config** | Split between `config/default.toml` and SQLite `settings` without schema versioning | Risk of drift and silent invalid overrides |
| **Code Organization** | Flat `ai/`, `database/`, `backend/`, `frontend/` | Cannot cleanly mount `tael-agent/` without refactoring |
| **Testing** | 34 Python unit/phase tests + 2 Rust tests; no frontend tests, no E2E/soak tests | Regressions in UI state, IPC, and 8 GB RAM soak behavior go undetected |

---

## 3. Engineering Philosophy

1. **Local First & Offline First:** Zero network calls during normal operation. Every feature (inference, embeddings, OCR, memory, search) must work air-gapped.
2. **Privacy First & User Controlled:** No silent data collection. Memory tiers (`remember_chats`, `remember_personal_info`, `remember_long_term`) and future tool permissions default to least-privilege and enforce hard gates on both read and write paths.
3. **Hardware Aware (8 GB RAM / Intel i5 CPU-Only):** Every subsystem must respect strict memory budgets (~1.8–2.2 GB GGUF + ~150 MB ONNX embedder on-demand + < 350 MB OS/Tauri/React overhead) and thread caps (`<= 4` inference threads, `<= 2` background threads).
4. **Simplicity Over Cleverness:** Prefer deterministic, inspectable pipelines (SQLite, TOML, typed IPC, explicit state machines) over opaque abstractions.
5. **No Heavy Frameworks, No Background Daemons:** No LangChain, LangGraph, Electron, Docker, Redis, or persistent OS services. Everything starts with the app and exits cleanly on window close.
6. **Build Once for AI, Reuse for Agent:** Every core capability (Model Runtime, Prompt Analyzer, Memory, RAG, Search, Permissions, Telemetry, Error Handling) must live behind clean interfaces so **TAEL Agent v6** composes them directly.

---

## 4. Product Scope

### In Scope for TAEL AI v5 (Through Stable)
- Reliable, transparent, user-controlled 3-tier Memory (extraction, manual save, semantic + keyword retrieval, consolidation, export/wipe).
- Vast, multi-dimensional Prompt Analyzer + human-in-the-loop Prompt Enhancer + Task-Adaptive Parameter Engine.
- Hybrid Local RAG (FTS5 + `sqlite-vec` RRF fusion, page/section citations, multi-doc & folder/workspace indexing, OCR quality controls).
- Polished Conversation Management (search across chats, folders/pins, regenerate/branch/edit turn, export Markdown/JSON).
- Model Management (GGUF metadata inspection, SHA-256 verification, model presets, safe swap without UI freeze).
- Stability, Security & Operations (worker supervisor/auto-restart, permission engine foundation, structured diagnostics bundle, in-app local/offline-safe update check, Windows installer polish).

### Explicitly Out of Scope (Deferred to TAEL Agent v6)
- Autonomous multi-step planning loops, background task queues, or unattended tool execution.
- Shell command execution, arbitrary filesystem write agents, browser automation, or code-editing agent loops.
- Multi-agent orchestration or external MCP server hosting.

---

## 5. Current Architecture Review

```mermaid
flowchart LR
    UI["React + TypeScript (frontend/src)"] <-->|"Tauri IPC (async fn + spawn_blocking)"| Rust["Tauri v2 Host (backend/src)"]
    Rust <-->|"stdin/stdout JSON-lines"| Worker["Python Worker (ai/providers/worker.py)"]
    Worker --> Engine["AIEngine (ai/engine.py)"]
    Engine --> Enhancer["PromptEnhancer + AdaptiveParams"]
    Engine --> Memory["MemoryManager"]
    Engine --> RAG["RagPipeline + OnnxEmbedder"]
    Engine --> HW["HardwareMonitor (psutil)"]
    Worker --> LLM["LlamaCppProvider (llama.cpp)"]
    Memory --> DB["SQLite + sqlite-vec (tael.db)"]
    RAG --> DB
    Rust -->|"Direct health/WAL checkpoint"| DB
```

### Architectural Strengths to Preserve
- **Single-process Python worker** with JSON-lines IPC avoids HTTP port conflicts and firewall prompts on Windows.
- **On-demand ONNX embedder (`unload_embedder()`)** frees ~150 MB RAM immediately after indexing/retrieval.
- **Main-thread DB preparation** in `worker.py` avoids `sqlite3.ProgrammingError` across threads.
- **HardwareMonitor 4-tier policy** cleanly caps `context_length`, `max_tokens`, `threads`, and `batch_size`.

### Architectural Bottlenecks to Resolve
- `worker.py` acts as a 342-line monolith mixing command routing, thread management, stats recording, and business logic.
- `frontend/src/App.tsx` holds too much global state and lacks a structured state store / event reconciliation layer, causing stale UI state (e.g., `memories` not updating after chat turns).
- `database/repositories.py` lacks FTS5 virtual tables for hybrid keyword+vector search and lacks migration rollback/versioning checks.

---

## 6. Missing Components

1. **Reliable Hybrid Memory Pipeline:** Conversational fact extraction (regex + optional lightweight local LLM/NLP pass + explicit "Remember this" UI action), semantic deduplication, and vector+recency retrieval.
2. **Vast Prompt Analyzer & Intent Router:** Multi-label intent, complexity, ambiguity, domain, language, constraint, and context-need analyzer.
3. **Hybrid Search Engine (FTS5 + `sqlite-vec`):** Reciprocal Rank Fusion (RRF) across chat history, memories, and document chunks.
4. **Worker Supervisor & Crash Recovery:** Automatic worker respawn with state rehydration (`load_model`, `session_id`) if Python crashes or is OOM-killed.
5. **Typed IPC Contract & Schema Versioning:** Shared JSON schema/types between Rust, Python, and TypeScript (`shared/`).
6. **Permission & Audit Foundation:** Persistent `tools` & `permissions` enforcement layer (tables exist in `schema.sql`, runtime gate does not yet).
7. **Diagnostics & Observability:** Rolling log rotation, crash dumps, redacted support bundle export, and UI performance/RAM profiler.
8. **Automated E2E & Hardware Soak Suite:** Tests verifying 8 GB RAM ceilings, streaming stability, and UI-to-DB roundtrips.

---

## 7. Long-Term Architecture (Shared Core for TAEL AI v5 & TAEL Agent v6)

To guarantee **zero codebase duplication** when TAEL Agent v6 begins, the repository will be refactored incrementally during v5 stabilization into a clean monorepo boundary:

```mermaid
flowchart TB
    subgraph Apps
        AI["tael-ai/ (Desktop Assistant UI + Assistant Workflows)"]
        Agent["tael-agent/ (Future v6: Planner, Tool Runner, Coding/Research Loops)"]
    end
    subgraph Core["tael-core/ (Shared Runtime, Engine, Memory, RAG, Search, Security)"]
        Runtime["Model Runtime (IModelProvider, llama.cpp, GGUF Registry)"]
        Analyzer["Prompt & Task Analyzer + Adaptive Parameters"]
        Memory["3-Tier Memory Engine + Semantic Store"]
        RAG["Document Parsers, Chunker, ONNX Embedder, Hybrid Search"]
        HW["HardwareMonitor + Resource Budgeter"]
        Sec["Permission Gate + Audit Log"]
        DB["SQLite + sqlite-vec + FTS5 + Migrations"]
    end
    subgraph Shared["shared/ (Contracts, Schemas, Error Codes, Config Spec)"]
        Contracts["Typed IPC Schemas, Error Envelope, TOML Schema"]
    end
    AI --> Core
    Agent --> Core
    AI --> Shared
    Agent --> Shared
    Core --> Shared
```

---

## 8. Development Principles

1. **Branch-Based Workflow (Mandatory):** Never commit or push directly to `main`. Every milestone or fix uses a dedicated branch (`feat/...`, `fix/...`, `refactor/...`) merged via PR after all test gates pass.
2. **One Source of Truth for State:** SQLite (`tael.db`) is the canonical store for persisted state; UI state must reconcile from worker events/responses rather than optimistic guesswork.
3. **Graceful Degradation Over Failure:** If RAM drops below `constrained_free_ram_mb`, reduce context/batch/threads automatically and inform the user; never crash silently.
4. **Measure Before Optimizing:** Every performance or memory change must be benchmarked on 8 GB / CPU-only targets (startup ms, idle RAM, peak RAM, tokens/sec, TTFT).
5. **Backward-Compatible Migrations:** Every `tael.db` schema change must be an additive, idempotent SQL migration (`002_*.sql`, `003_*.sql`, ...) with automatic pre-migration backup.

---

## 9. Engineering Milestones

### Milestone 1: Memory System Fix & Hybrid Persistence Pipeline
**Objective:** Fix the reported memory storage failure completely and upgrade the 3-tier memory system into a reliable, user-transparent, semantically searchable memory engine.

**Root Cause Being Fixed:**
1. `ai/memory/manager.py`: `extract_and_store_from_message()` only matches 8 rigid regexes (`"my name is ..."`, `"call me ..."`, etc.), ignoring natural phrasing (`"I'm ..."`, `"Note that ..."`, `"I use ..."`, `"Keep it concise"`, etc.).
2. `ai/providers/worker.py`: `session_add_message` calls `extract_and_store_from_message()` but discards the return value instead of emitting `memories_stored` to the frontend.
3. `frontend/src/App.tsx`: Does not refresh `memories` after sending a message, so stored memories are invisible until restart.

**Features:**
- **Expanded Deterministic + Pattern Extractor:** 35+ structured patterns covering identity, role/skills, hardware/OS/tools, communication preferences, formatting rules, project context, and explicit memory triggers (`"remember..."`, `"note that..."`, `"save this..."`, `"don't forget..."`, `"always..."`, `"never..."`).
- **Optional Local LLM Fact Extractor (Background/Post-Turn):** When `remember_personal_info` or `remember_long_term` is ON and a model is loaded, run a fast, bounded (`max_tokens=96`, `temperature=0.0`) structured extraction pass on user turns (with strict JSON validation and hardware-tier gating: skipped in `Critical`/`Emergency` tiers).
- **Explicit "Save to Memory" Message Action:** One-click bookmark/brain icon on any chat message in `ChatView.tsx` to save/edit a fact directly into `personal`, `long_term`, or `preference`.
- **Real-Time UI Sync & Feedback:** `session_add_message` returns `extracted_memories[]`; `App.tsx` updates state immediately and shows a subtle dismissible pill (`"Saved 1 memory"` with Undo/Edit).
- **Semantic + Recency Retrieval:** Embed stored memories using `OnnxEmbedder` (stored in a `memory_embeddings` `vec0` table) and rank by cosine similarity + recency + category weight instead of naive substring matching.
- **Memory Deduplication & Conflict Resolution:** Detect near-duplicate facts (cosine similarity > 0.88) and update/merge rather than creating clutter.

**Implementation Tasks:**
1. Add `database/migrations/002_memory_vectors.sql` (`memory_embeddings` `vec0(384)`, `confidence`, `source_type` columns on `memories`).
2. Refactor `ai/memory/manager.py` into `extractor.py` (deterministic + LLM-assisted), `store.py` (CRUD + vector dedup), and `retriever.py` (hybrid scoring).
3. Update `ai/providers/worker.py` (`session_add_message` returns `extracted_memories`; add `memory_extract_preview` command).
4. Update `backend/src/commands/memory.rs` and `frontend/src/lib/ipc.ts` + `App.tsx` + `ChatView.tsx` + `MemoryView.tsx`.
5. Add unit & integration tests covering natural-language extraction, strict `OFF` gating, deduplication, and UI event sync.

**Architecture Changes:**
- `memories` gains vector indexing alongside `document_chunks`, establishing a unified embedding/retrieval pattern.

**Testing:**
- Unit tests with 30+ realistic conversational utterances (positive and negative cases, ensuring `OFF` switches block 100% of writes and reads).
- Integration test verifying `session_add_message` → SQLite `memories` + `memory_embeddings` → `retrieve_relevant_memories` → `App.tsx` state update.

**Risks:**
- LLM-assisted extraction adding latency on CPU-only i5. *Mitigation:* Run only after streaming finishes, cap at 96 tokens, skip when `HardwareMonitor` is in `Critical`/`Emergency`, and allow toggling "Auto-extract with AI" vs "Pattern + Manual only".

**Success Criteria:**
- 100% of explicit memory phrases and >90% of natural personal/preference statements are captured when switches are ON.
- Stored memories appear in `MemoryView` immediately without app restart.
- Zero writes/reads occur when switches are OFF.

**Benefits for TAEL Agent:**
- Provides **TAEL Agent v6** with a reliable, queryable, conflict-free user & project memory store (`memory_store` + semantic retrieval) that remembers user constraints, environment details, and preferences across autonomous tasks.

---

### Milestone 2: Vast Prompt Analyzer & Task-Adaptive Engine v2
**Objective:** Transform the narrow 5-regex `PromptEnhancer` and `AdaptiveParameterEngine` into a comprehensive, multi-dimensional **Prompt & Task Analyzer** that improves answer quality, parameter tuning, and future agent routing.

**Features:**
- **Multi-Dimensional Prompt Analysis (`PromptAnalysis`):**
  - **Primary & Secondary Intent** (16+ categories: `code_generation`, `debugging`, `refactoring`, `code_review`, `architecture_design`, `explanation`, `comparison`, `summarization`, `data_extraction`, `math_reasoning`, `writing_editing`, `brainstorming`, `qa_factual`, `document_query`, `translation`, `general_chat`).
  - **Complexity & Scope Score (`low | medium | high`):** Based on clause count, multi-step indicators, constraint density, and technical depth.
  - **Ambiguity Detection & Clarifying Hints:** Flags underspecified prompts (e.g., missing language, missing target format, vague pronouns) and suggests targeted clarifications in the Enhancement Review card.
  - **Domain & Language Detection:** Detects programming languages (Python, Rust, TS/JS, SQL, C++, PowerShell, etc.), frameworks, and domains (systems, web, data, academic, business).
  - **Context & Retrieval Needs:** `needs_rag`, `needs_memory`, `needs_step_by_step` signals.
  - **Constraint Extraction:** Detects explicit output format (JSON, table, bullet list, code-only), length limits, and tone.
- **Vaster Prompt Enhancement Pipeline:**
  - Removes the arbitrary `word_count >= 35` skip; instead uses `PromptAnalysis` to decide whether to *structure*, *clarify*, *add constraints*, or *leave untouched* (e.g., already well-structured prompts).
  - Preserves mandatory human verification (`Approve`, `Edit`, `Skip`) and records `analysis_metadata` in `prompt_history`.
- **Adaptive Parameter Engine v2:**
  - Maps the 16+ intents + complexity score + `has_rag_context` to calibrated `temperature`, `top_p`, `repeat_penalty`, and `max_tokens`, always bounded by `HardwareMonitor` caps.

**Implementation Tasks:**
1. Create `ai/analyzer/` (`schema.py`, `intent_classifier.py`, `complexity.py`, `constraints.py`, `analyzer.py`).
2. Upgrade `ai/enhancement/enhancer.py` to consume `PromptAnalysis` for tailored enhancement templates and optional local-LLM refinement.
3. Upgrade `ai/parameters/adaptive.py` to map `PromptAnalysis` → `GenerationConfig`.
4. Surface `PromptAnalysis` badges (e.g., detected intent, complexity, suggested format) in `ChatView.tsx` enhancement preview.

**Architecture Changes:**
- Decouples **Prompt Analysis** (`ai/analyzer/`) from **Prompt Rewriting** (`ai/enhancement/`) and **Parameter Selection** (`ai/parameters/`), creating a single reusable analysis pipeline.

**Testing:**
- Golden dataset of 100+ diverse prompts across all 16 intents, edge cases (code blocks, typos, multi-lingual, ambiguous 2-word prompts), asserting deterministic classification accuracy and latency < 5 ms.

**Risks:**
- Over-enhancing already clear prompts, annoying power users. *Mitigation:* Skip rewriting when `clarity_score` is high and show a concise "Already well-structured" indicator.

**Success Criteria:**
- Analyzer runs in < 5 ms on CPU, classifies 16+ intents accurately, and measurably improves prompt enhancement acceptance rate in `prompt_history`.

**Benefits for TAEL Agent:**
- The `PromptAnalysis` output becomes the **front-door task router** for TAEL Agent v6—determining whether a request is a simple chat turn, a RAG lookup, or a multi-step agentic task requiring planning and tools.

---

### Milestone 3: Core Monorepo Extraction (`tael-core/`, `shared/`, `tael-ai/`)
**Objective:** Refactor the flat `ai/` and `database/` layout into the target shared architecture (`tael-core/`, `tael-ai/`, `shared/`, `docs/`) without breaking any existing functionality.

**Features:**
- **`shared/`:** Canonical JSON schemas for IPC commands/events, error codes (`TAEL_ERR_*`), TOML config schema, and TypeScript/Rust/Python type definitions.
- **`tael-core/`:** Pure, UI-agnostic core libraries:
  - `tael_core/runtime/` (`IModelProvider`, `LlamaCppProvider`, `ModelRegistry`, `WorkerSupervisor`)
  - `tael_core/analyzer/` (`PromptAnalyzer`, `AdaptiveParameterEngine`)
  - `tael_core/memory/` (`MemoryManager`, `ShortTermBuffer`, `MemoryExtractor`)
  - `tael_core/rag/` (`DocumentParser`, `Chunker`, `OnnxEmbedder`, `HybridRetriever`)
  - `tael_core/hardware/` (`HardwareMonitor`, `DegradationPolicy`)
  - `tael_core/database/` (`DatabaseManager`, migrations, repositories)
  - `tael_core/security/` (`PermissionGate`, `AuditLogger`)
- **`tael-ai/`:** Desktop assistant application (`backend/` Tauri Rust host, `frontend/` React UI, `worker/` assistant-specific worker entrypoint).

**Implementation Tasks:**
1. Create `shared/ipc_contract.json` and `shared/error_codes.toml`.
2. Move and package `tael-core` with clean `pyproject.toml` / editable install so `tael-ai` (and future `tael-agent`) imports `tael_core.*`.
3. Update `backend/tauri.conf.json` resource bundling and `installer/build_windows.ps1` to package `tael-core` + `tael-ai`.
4. Maintain 100% pass rate on all existing Phase 1–9 tests during the move.

**Architecture Changes:**
- Enforces strict unidirectional dependencies: `tael-ai` → `tael-core` → `shared`. `tael-core` never imports from `tael-ai`.

**Testing:**
- Import-boundary lint check (CI script verifying `tael-core` has zero imports from `tael-ai` or `frontend`/`backend`).
- Full regression suite + Windows installer build verification.

**Risks:**
- Breaking PyInstaller/Tauri resource paths on Windows installed builds. *Mitigation:* Verify installed `.exe` launch and `TAEL_PROJECT_ROOT` / `PYTHONPATH` resolution immediately after refactor.

**Success Criteria:**
- Clean directory layout matching the long-term vision; `tael-agent/` can be added later as a sibling folder with zero core duplication.

**Benefits for TAEL Agent:**
- Directly creates the **shared core architecture** (`tael-core/` + `shared/`). TAEL Agent v6 will simply import `tael_core` and add `tael-agent/` without touching TAEL AI's codebase.

---

### Milestone 4: Hybrid Search & Document Understanding v2 (RAG + FTS5)
**Objective:** Upgrade RAG and chat/memory search from vector-only to hybrid keyword + semantic search with citations, better document parsing, and strict 8 GB RAM bounds.

**Features:**
- **SQLite FTS5 + `sqlite-vec` Hybrid Search:** Combine BM25 keyword scores (FTS5) with cosine vector similarity (`sqlite-vec`) using Reciprocal Rank Fusion (RRF), fixing exact-match failures on error codes, function names, and proper nouns.
- **Global Unified Search:** Search across conversations (`messages_fts`), memories (`memories_fts` + `memory_embeddings`), and documents (`chunks_fts` + `embeddings`) from a single `Ctrl+K` / Search modal.
- **Rich Document Understanding & Citations:**
  - Preserve page numbers, headings, and source file metadata on `document_chunks`.
  - Return structured citations (`[filename, p. 4]`) in RAG context and render clickable citation chips in `ChatView.tsx`.
  - Add `.docx`, `.csv`, `.json`, `.log`, and code-file parsers alongside PDF (PyMuPDF + Tesseract OCR).
- **Incremental Indexing & Deduplication:** Hash files (SHA-256) so re-uploading an unchanged file is instant and doesn't duplicate chunks.

**Implementation Tasks:**
1. Add `database/migrations/003_fts5_and_citations.sql` (`chunks_fts`, `messages_fts`, `file_hash`, `page_number`, `section_title`).
2. Implement `tael_core/rag/hybrid_search.py` (RRF fusion + configurable weights).
3. Upgrade `parsers.py` (page-aware PDF extraction, DOCX/CSV/code support, SHA-256 check).
4. Add `Ctrl+K` global search UI in `frontend/src/`.

**Architecture Changes:**
- Introduces a unified `SearchService` in `tael-core` supporting scoped queries (`chat`, `memory`, `documents`, `all`).

**Testing:**
- Precision/recall benchmark on 20-document test corpus (exact-match IDs + paraphrased semantic queries).
- Memory leak check: ingest a 100-page PDF on 8 GB RAM target and assert peak RSS stays within budget and embedder unloads cleanly.

**Risks:**
- FTS5 index bloat on large chat histories. *Mitigation:* Use `content=` external-content FTS5 tables synced via triggers.

**Success Criteria:**
- Exact keyword queries and semantic queries both surface top-3 relevant chunks; every RAG answer displays accurate source/page citations.

**Benefits for TAEL Agent:**
- Gives **TAEL Agent v6** a production-grade `SearchService` for codebase search, research document analysis, and past-task retrieval.

---

### Milestone 5: Worker Stability, Error Handling & Resource Budgeting
**Objective:** Make the desktop application resilient to worker crashes, model OOMs, corrupt inputs, and long-running sessions.

**Features:**
- **Worker Supervisor in Rust (`backend/src/model_runtime/supervisor.rs`):**
  - Monitors Python worker health via heartbeat/EOF detection.
  - Auto-restarts crashed worker (with exponential backoff, max 3 retries) and automatically reloads the previously active GGUF model if safe RAM is available.
- **Structured Error Envelope (`shared/error_codes.toml`):**
  - Replace raw string errors with typed `{ code, message, recoverable, user_action }` payloads across Python → Rust → React.
- **Thread-Safe & Bounded Queueing:**
  - Explicit request cancellation, generation timeouts, and clean abort on window close (< 2s shutdown).
- **Hardware Resource Budgeter:**
  - Pre-flight RAM check before `model_load` and `rag_ingest` (e.g., refuse to load a 6 GB GGUF on an 8 GB machine with a clear actionable warning instead of triggering Windows page-file thrashing or OOM).
- **Rolling Diagnostics & Support Bundle:**
  - `loguru` rotation (max 5 MB × 3 files) + Rust `tracing` logs + one-click "Export Diagnostics (Redacted)" button in Settings (excludes chat/memory contents).

**Implementation Tasks:**
1. Implement `WorkerSupervisor` and pre-flight RAM estimator in `backend/src/model_runtime/`.
2. Standardize error codes in `shared/error_codes.toml` and map them in Python/Rust/React error banners.
3. Add shutdown timing test and simulated worker-kill recovery test.

**Architecture Changes:**
- Replaces ad-hoc `Child` process handling with a supervised state machine (`Starting → Ready → Busy → Restarting → Stopped`).

**Testing:**
- Chaos test: kill Python worker mid-idle and mid-stream; verify Rust detects EOF, notifies UI cleanly, and recovers without freezing.
- Verify pre-flight RAM guard blocks oversized GGUF loads cleanly.

**Success Criteria:**
- Zero "Not Responding" UI hangs; clean recovery from worker crashes; app shuts down in < 2 seconds with 0 residual processes.

**Benefits for TAEL Agent:**
- **TAEL Agent v6** will run longer, multi-step workflows; a supervised worker, typed error envelope, and pre-flight RAM budgeter are mandatory for unattended reliability.

---

### Milestone 6: Model Management, Configuration & Conversation UX Polish
**Objective:** Elevate daily usability of the assistant across model management, settings, and chat workflows.

**Features:**
- **Model Manager v2:**
  - GGUF header parser (read architecture, parameter count, quantization, context length, estimated RAM requirement *before* loading).
  - Model registry sync in SQLite (`models` table) with SHA-256 verification and per-model recommended defaults.
- **Unified Configuration System:**
  - `config/default.toml` (immutable defaults) + `tael.user.toml` (user overrides) + SQLite `settings` (runtime UI state) with schema version validation and "Reset to Defaults".
- **Conversation Management v2:**
  - Auto-title generation (deterministic fast heuristic or optional 1-shot title).
  - Pin/archive chats, rename inline, regenerate assistant response, edit & branch from user message, and export session to Markdown/JSON.
  - Keyboard shortcuts (`Ctrl+N` new chat, `Ctrl+K` search, `Esc` stop generation, `Ctrl+/` shortcut help).
- **UI Accessibility & Polish:**
  - High-contrast focus rings, responsive layout for 1366×768 laptops, clear empty states, and live Hardware Pill tooltip showing exact RAM/CPU breakdown.

**Implementation Tasks:**
1. Implement lightweight GGUF metadata reader in Python (`struct` header parse, zero model load).
2. Unify config loader with schema validation and user override persistence.
3. Upgrade `Sidebar.tsx`, `ChatView.tsx`, and `ModelsSettingsView.tsx`.

**Architecture Changes:**
- Clean separation between read-only `default.toml` and writable user config in `%LOCALAPPDATA%\com.tael.ai.v5\`.

**Testing:**
- Unit tests for GGUF header parser and config precedence (`default.toml < user.toml < runtime`).
- Frontend component tests (Vitest + React Testing Library) for chat actions, keyboard shortcuts, and settings persistence.

**Risks:**
- GGUF format variants causing header parse errors. *Mitigation:* Graceful fallback to file-size-based RAM estimation (`file_size_gb * 1.25`).

**Success Criteria:**
- Users can inspect any GGUF's RAM fit before loading, manage/export chats effortlessly, and navigate the app via keyboard.

**Benefits for TAEL Agent:**
- **TAEL Agent v6** gains model capability introspection (knowing context window and RAM cost before selecting a model for planning vs execution) and unified configuration.

---

### Milestone 7: Security Hardening & Permission Engine Foundation
**Objective:** Lock down local data privacy, IPC boundaries, and implement the Permission Engine using the existing `tools` and `permissions` SQLite tables.

**Features:**
- **Permission Gate (`tael_core/security/permission_gate.py`):**
  - Enforces `allow_once`, `always_allow`, and `deny` decisions stored in `permissions`.
  - Risk-level classification (`low`, `medium`, `high`, `critical`) for any file/system/export action.
  - Audit log table (`audit_log`) recording sensitive actions (document ingest paths, memory exports, settings changes).
- **Path & IPC Hardening:**
  - Canonicalize and validate all file paths in Rust before passing to Python (prevent path traversal or symlink escapes).
  - Strict Tauri CSP (`Content-Security-Policy`) and capability scoping in `backend/capabilities/`.
  - Sanitize `markdown-it` HTML output (disable raw HTML tags or run strict allowlist) to prevent XSS from untrusted document chunks.
- **Privacy Controls:**
  - One-click "Wipe All Local Data" (chats, memories, documents, vectors, logs) with confirmation.

**Implementation Tasks:**
1. Add `database/migrations/004_audit_log.sql`.
2. Implement `PermissionGate` in `tael_core/security/` and wire it to file-access / export / wipe actions.
3. Audit `markdown-it` configuration in `ChatView.tsx` (ensure `html: false` and safe link handling).
4. Audit Tauri v2 capabilities (`backend/capabilities/default.json`).

**Architecture Changes:**
- Every privileged operation must pass through `PermissionGate.check(action, scope)` before execution.

**Testing:**
- Security unit tests: XSS payloads in Markdown/RAG chunks, path traversal attempts (`../../Windows/System32`), and permission `deny` enforcement.

**Risks:**
- Over-prompting users for benign actions in TAEL AI v5. *Mitigation:* Only prompt for `high`/`critical` actions (e.g., data wipe, bulk folder indexing); auto-allow `low` read-only UI actions.

**Success Criteria:**
- Zero XSS vectors in chat rendering; strict Tauri capability surface; working `PermissionGate` backed by SQLite.

**Benefits for TAEL Agent:**
- **Critical foundation for TAEL Agent v6:** Autonomous tools (shell, filesystem, coding) will plug directly into this exact `PermissionGate` and `audit_log` without inventing a new security model.

---

### Milestone 8: Packaging, Installer, Update Mechanism & DX
**Objective:** Make installation, updates, and developer onboarding frictionless, offline-friendly, and reproducible.

**Features:**
- **Signed/Verified Offline-Safe Update Mechanism:**
  - Built-in "Check for Updates" (user-initiated, never forced background polling) that checks GitHub Releases metadata when the user clicks it, verifies SHA-256 checksums, and downloads/launches the installer cleanly.
  - Also supports "Install from local `.exe`/`.msi`" for air-gapped environments.
- **First-Run Onboarding Wizard:**
  - Guides new users to select or browse for a GGUF model, explains the 3 memory privacy switches (with Personal/Long-Term OFF by default), and verifies Tesseract OCR availability.
- **Developer Experience (DX):**
  - Single-command dev/test runner scripts (`tools/dev.ps1`, `tools/test_all.ps1`) enforcing `CARGO_BUILD_JOBS=2` and sequential test execution so dev laptops never thrash.
  - GitHub Actions CI workflow (PR-only, running Python tests, Rust `cargo test`, `tsc --noEmit`, `vite build`, and import-boundary checks).

**Implementation Tasks:**
1. Build `FirstRunWizard.tsx` triggered when no GGUF model is configured.
2. Implement user-triggered update checker + SHA-256 verifier in `backend/src/commands/updater.rs`.
3. Create `.github/workflows/ci.yml` and `tools/test_all.ps1`.

**Architecture Changes:**
- Clean separation of dev-time vs installed resource resolution in `backend/src/lifecycle/mod.rs`.

**Testing:**
- Clean-VM Windows 11 test: install `.exe`/`.msi` on a machine with no Python/Rust dev tools, complete onboarding wizard, chat, ingest PDF, and verify clean uninstall.

**Risks:**
- False-positive Windows Defender SmartScreen warnings on unsigned binaries. *Mitigation:* Document code-signing pipeline in `docs/RELEASE_CHECKLIST.md` and publish SHA-256 checksums for every release.

**Success Criteria:**
- New user goes from installer to first local chat in < 3 minutes; CI blocks broken PRs before merge to `main`.

**Benefits for TAEL Agent:**
- Shared CI pipeline, onboarding/model-setup flow, and updater infrastructure carry straight over to TAEL Agent v6.

---

### Milestone 9: Stabilization, Soak Testing & Release Candidate (TAEL AI Stable)
**Objective:** Validate performance, memory stability, and zero-regression quality on target 8 GB RAM / Intel i5 hardware prior to declaring **TAEL AI Stable**.

**Features:**
- **8 GB Hardware Soak Suite:**
  - Automated 2-hour simulated session: 50+ chat turns, 5 PDFs ingested/queried, memory extraction/retrieval, model unload/reload, measuring RSS, CPU%, and SQLite WAL size over time.
- **Bug Triage & Zero-P0/P1 Gate:**
  - Fix all UI glitches, streaming edge cases, and installer quirks discovered during soak testing.
- **Final Documentation Sync:**
  - Complete user guide, architecture docs, API/IPC reference, and troubleshooting guide in `docs/`.

**Implementation Tasks:**
1. Write `tests/soak/test_8gb_soak.py` and run on constrained environment.
2. Execute full `docs/RELEASE_CHECKLIST.md`.
3. Tag `v5.1.0` / `TAEL AI Stable` via PR to `main`.

**Architecture Changes:**
- Freeze `tael-core` v1.0 internal APIs so `tael-agent` v6 development can begin against a stable contract.

**Testing:**
- Full Python + Rust + Frontend + Soak + Clean-VM Windows 11 install/uninstall pass.

**Risks:**
- Subtle memory leaks in `llama-cpp-python` or `onnxruntime` over 50+ turns. *Mitigation:* Track RSS delta per turn in soak test; enforce periodic `gc.collect()` and KV-cache reset if needed.

**Success Criteria:**
- All performance targets in Section 14 met; zero P0/P1 bugs; `tael-core` API frozen.

**Benefits for TAEL Agent:**
- Guarantees that TAEL Agent v6 is built on a **battle-tested, leak-free, CPU-safe foundation** rather than an unstable prototype.

---

## 10. Suggested Folder Organization

```text
TAEL/
├── tael-core/                      # Shared core (reused by TAEL AI & TAEL Agent)
│   ├── pyproject.toml
│   └── tael_core/
│       ├── analyzer/               # Prompt & task analyzer + adaptive parameters
│       ├── database/               # SQLite + sqlite-vec + FTS5 + migrations + repos
│       ├── hardware/               # psutil HardwareMonitor + ResourceBudgeter
│       ├── memory/                 # 3-tier memory, extractor, vector dedup, retriever
│       ├── rag/                    # Parsers, chunker, ONNX embedder, hybrid search
│       ├── runtime/                # IModelProvider, llama.cpp, GGUF inspector
│       └── security/               # PermissionGate, path validator, audit logger
├── tael-ai/                        # TAEL AI v5 Desktop Assistant
│   ├── backend/                    # Tauri v2 Rust host + WorkerSupervisor + IPC
│   ├── frontend/                   # React + TypeScript + Tailwind + shadcn/ui
│   ├── worker/                     # Assistant JSON-lines worker entrypoint
│   └── installer/                  # NSIS / WiX build scripts
├── tael-agent/                     # (Placeholder / v6 only — NOT implemented in v5)
├── shared/                         # Cross-language contracts
│   ├── ipc_contract.json
│   ├── error_codes.toml
│   └── config_schema.toml
├── config/
│   └── default.toml                # Default hardware-safe configuration
├── docs/                           # Engineering plans, architecture, user guides
├── tests/                          # Unit, integration, frontend, and soak tests
└── tools/                          # Dev/CI helper scripts (test_all.ps1, lint_boundaries.py)
```

---

## 11. Coding Standards

- **Python (`tael-core/`, `tael-ai/worker/`):** Python 3.12+, strict type hints (`from __future__ import annotations`), dataclasses for DTOs, `loguru` for structured logging (never `print()`), explicit resource cleanup (`with` context managers, `gc.collect()` after large batches), and max 400 lines per module.
- **Rust (`tael-ai/backend/`):** `rustfmt` + `clippy` clean, `async fn` + `spawn_blocking` for all worker IPC, no `.unwrap()` on runtime/IPC paths (use typed `Result<T, String>`), and explicit `CARGO_BUILD_JOBS=2`.
- **TypeScript / React (`tael-ai/frontend/`):** Strict TypeScript (`tsc --noEmit`), functional components, no direct `window.__TAURI__` calls outside `src/lib/ipc.ts`, `markdown-it` with `html: false`, and `requestAnimationFrame` batching for token streaming.
- **SQL (`tael-core/database/`):** Additive, idempotent migrations (`001_...`, `002_...`), parameterized queries only (zero string interpolation), and explicit `vec0` cleanup on deletes.

---

## 12. Documentation Standards

- **Internal Design Docs (`docs/`):** Written in Markdown with Mermaid diagrams for data flows/state machines and tables for schemas/thresholds.
- **Docstrings:** Every public class and function in `tael-core` must have a concise docstring explaining inputs, outputs, and thread/RAM assumptions.
- **Changelog & Memory:** Update `project_memory_2.md` after every milestone/PR; never leave stale architecture diagrams.
- **PR Descriptions:** Every PR must state: What changed, Why, Test results observed, and Hardware/RAM impact.

---

## 13. Testing Strategy

| Layer | Tooling | Scope & Rules |
| :--- | :--- | :--- |
| **Python Unit & Integration** | `unittest` / `pytest` | `tael-core` modules (memory, analyzer, RAG, DB, hardware) using temp SQLite DBs & tiny test fixtures |
| **Rust Unit & IPC** | `cargo test --offline -j 2` | DB health, config loading, supervisor state machine, path validation |
| **Frontend** | `tsc --noEmit`, `vite build`, Vitest | Type safety, component rendering, IPC mock tests, XSS sanitization |
| **Boundary & Lint** | `tools/lint_boundaries.py`, `clippy` | Enforce `tael-core` has zero imports from `tael-ai` |
| **8 GB Hardware Soak** | `tests/soak/test_8gb_soak.py` | 50+ turns, PDF ingest, memory extraction, RSS leak check |
| **Manual Clean-VM** | Windows 11 VM (8 GB RAM) | Fresh `.exe`/`.msi` install, onboarding, offline operation, uninstall |

*Rule:* Run Python and Rust test suites **sequentially** on Windows to prevent CPU contention and `LNK1104` file-lock noise.

---

## 14. Performance Targets (Windows 11 · Intel i5 · 8 GB RAM · CPU-Only)

| Metric | Target | Hard Ceiling |
| :--- | :--- | :--- |
| **Cold App Startup (to interactive UI)** | < 2.0 s | 3.5 s |
| **Idle RAM (UI + Worker, no model loaded)** | < 220 MB | 350 MB |
| **Active RAM (3B Q4_K_M loaded, 4K ctx)** | 2.4 – 2.8 GB | 3.5 GB (leaves >= 4.5 GB for OS/apps) |
| **Peak RAM (during PDF + ONNX indexing)** | < 3.2 GB | 4.0 GB (embedder unloads after batch) |
| **Idle CPU Usage** | < 1% | 2% |
| **Prompt Analyzer Latency** | < 5 ms | 15 ms |
| **Hybrid Search Latency (10K chunks)** | < 80 ms | 200 ms |
| **Streaming Token Smoothness** | 60 fps UI (rAF batched) | Zero UI thread blocking |
| **Clean Shutdown Time** | < 1.5 s | 3.0 s (0 residual processes) |
| **Installer Size (without GGUF)** | < 70 MB | 100 MB |

---

## 15. Release Checklist

- [ ] All PRs merged via feature branches (zero direct pushes to `main`).
- [ ] `python -m unittest` (all core & milestone tests) passing 100%.
- [ ] `cargo test --offline -j 2` and `cargo clippy` passing with zero warnings.
- [ ] `npm --prefix tael-ai/frontend run build` (`tsc --noEmit && vite build`) passing.
- [ ] `tools/lint_boundaries.py` confirms clean `tael-core` / `tael-ai` separation.
- [ ] 8 GB RAM soak test passes with < 5% RSS drift over 50 turns.
- [ ] Clean-VM Windows 11 install, offline chat, memory storage, PDF RAG, and uninstall verified.
- [ ] `docs/LICENSE_AUDIT.md` updated for any new dependencies.
- [ ] Version bumped in `tauri.conf.json`, `Cargo.toml`, `package.json`, `pyproject.toml`.
- [ ] Windows `.exe` (NSIS) and `.msi` (WiX) built and SHA-256 checksums published.

---

## 16. Stable v5 Definition ("TAEL AI Stable")

**TAEL AI Stable** means:
1. **Zero Data-Loss or Silent-Failure Bugs:** Conversations, memories (when enabled), documents, and settings persist reliably and sync immediately with the UI.
2. **Predictable 8 GB Hardware Behavior:** Runs smoothly for hours on a Windows 11 Intel i5 8 GB RAM laptop without OOM crashes, UI freezes, or thermal/CPU pegging.
3. **Transparent Privacy & Control:** Every memory switch, RAG source, prompt enhancement, and permission decision is visible, editable, and strictly enforced.
4. **Recoverable Execution:** Worker crashes, invalid GGUFs, or corrupt PDFs produce clear, actionable messages and recover without restarting the entire app.
5. **Frozen `tael-core` Contract:** Core APIs and schemas are documented, tested, and ready to be consumed by **TAEL Agent v6**.

---

## 17. Transition Strategy (TAEL AI v5 → TAEL Agent v6)

TAEL AI v5 evolves into TAEL Agent v6 **by composition, not fork or rewrite**:

```mermaid
flowchart LR
    V5["TAEL AI v5 Stable"] -->|"Add tael-agent/ package"| V6["TAEL Agent v6 Platform"]
    Core["tael-core/ (Frozen v1.0)"] --> V5
    Core --> V6
    V6 --> Planner["Task Planner (uses PromptAnalyzer)"]
    V6 --> Tools["Tool Registry & Sandbox (uses PermissionGate)"]
    V6 --> Context["Agent Working Memory (uses MemoryManager + HybridSearch)"]
```

1. **Step 1 (Branch `v6-foundation`):** Create `tael-agent/` importing `tael_core` (`runtime`, `analyzer`, `memory`, `rag`, `security`, `hardware`).
2. **Step 2 (Tool Registry & Permission Wiring):** Register concrete agent tools (filesystem read/write, local shell, code runner) in `tael_core.database` `tools` table, gated by `PermissionGate` built in Milestone 7.
3. **Step 3 (Task Router):** Extend `PromptAnalyzer` (`tael_core.analyzer`) to route simple queries to direct `tael-ai` chat and multi-step requests to the `tael-agent` planner loop.
4. **Step 4 (Unified Desktop UI):** Expose Agent mode as a workspace mode/tab inside the same Tauri v2 shell, sharing the exact same loaded GGUF model, SQLite database, and hardware budgeter.

---

## 18. Final Recommendations

1. **Fix Milestone 1 (Memory) & Milestone 2 (Prompt Analyzer) First:** They directly resolve the two active user-reported gaps and establish the `PromptAnalysis` + `MemoryStore` primitives needed everywhere else.
2. **Do Not Defer Milestone 3 (`tael-core` Extraction) Too Late:** Extracting `tael-core/` right after Milestones 1–2 prevents new features (Hybrid Search, Supervisor, Permissions) from deepening coupling inside `ai/`.
3. **Keep the 8 GB Intel i5 Laptop as Your Reference Machine:** Never merge a feature tested only on a 16 GB+ workstation without verifying RAM/CPU caps.
4. **Enforce the Branch Rule Rigorously:** Protect `main` on GitHub so all changes flow through tested PRs and `project_memory_2.md` stays accurate.
