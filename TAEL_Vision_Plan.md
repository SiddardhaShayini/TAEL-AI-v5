<p align="center">
  <img src="assets/logo/tael-logo-wordmark.svg" alt="TAEL AI Logo" />
</p>

# TAEL AI v5 — Master Vision, Architecture & Engineering Blueprint

**Document ID:** `TAEL-ARCH-V5.0`  
**Project:** TAEL AI v5 (Task-Adaptive Efficient Language AI)  
**Target Platform:** Windows 11 (Consumer Hardware Baseline: Intel Core i5, 8 GB RAM, CPU-only)  
**License:** Apache License 2.0  
**Status:** Active Master Blueprint  

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Vision and Mission](#2-vision-and-mission)
3. [Design Philosophy](#3-design-philosophy)
4. [Core Principles](#4-core-principles)
5. [Product Evolution](#5-product-evolution)
6. [Complete Architecture](#6-complete-architecture)
7. [Application Lifecycle](#7-application-lifecycle)
8. [Technology Stack](#8-technology-stack)
9. [Folder Structure](#9-folder-structure)
10. [AI Engine](#10-ai-engine)
11. [Model Provider Architecture](#11-model-provider-architecture)
12. [TAEL System Prompt](#12-tael-system-prompt)
13. [Prompt Enhancement System](#13-prompt-enhancement-system)
14. [Adaptive Parameter System](#14-adaptive-parameter-system)
15. [Memory System](#15-memory-system)
16. [RAG System](#16-rag-system)
17. [Tool Framework](#17-tool-framework)
18. [TAEL Agent Architecture](#18-tael-agent-architecture)
19. [Security Model](#19-security-model)
20. [Hardware Awareness](#20-hardware-awareness)
21. [Database Design](#21-database-design)
22. [UI Design Philosophy](#22-ui-design-philosophy)
23. [Performance Goals](#23-performance-goals)
24. [Development Roadmap](#24-development-roadmap)
25. [Engineering Guidelines](#25-engineering-guidelines)
26. [Final Vision Statement](#26-final-vision-statement)

---

## 1. Executive Summary

### What TAEL AI Is
**TAEL AI (Task-Adaptive Efficient Language AI)** is a local-first, privacy-first desktop AI assistant engineered specifically to run reliably on ordinary consumer hardware. Unlike cloud-hosted assistants or resource-heavy local wrappers that assume 16–32 GB of RAM and discrete GPUs, TAEL AI v5 is architected from the ground up for an **8 GB RAM, Intel Core i5, CPU-only Windows 11 laptop**.

### Why It Exists
Modern AI tooling has polarized into two extremes:
1. **Cloud-only SaaS products** that require internet connectivity, recurring subscriptions, and sending private files, code, and conversations to third-party servers.
2. **Heavyweight local stacks** built on Electron, Docker, Python web servers, vector database daemons, and unquantized 7B–70B models that exhaust 8 GB of RAM and freeze everyday laptops.

TAEL AI exists to prove that a carefully engineered, hardware-aware desktop application can deliver genuinely useful local intelligence on modest hardware without sacrificing stability, responsiveness, or user privacy.

### What Problem It Solves
Small quantized local models (e.g., 3B-parameter GGUF models) often struggle on raw, underspecified user prompts and can easily trigger Out-Of-Memory (OOM) crashes or 100% CPU lockups when paired with naive context management. TAEL solves this through four coordinated mechanisms:
- **User-in-the-loop Prompt Enhancement** to clarify and structure prompts before inference.
- **Task-Adaptive Parameter Tuning** to match sampling and token budgets to task type (coding, math, creative, general).
- **Real-time Hardware Awareness** (`psutil`) that dynamically scales down context, batch size, and threads before memory exhaustion occurs.
- **Zero-daemon Lifecycle** via Tauri v2 + `llama.cpp` + SQLite (`sqlite-vec`), ensuring zero background services remain running after the window closes.

### Current Capabilities (v5.0)
- Native Tauri v2 desktop application with React + TypeScript + `shadcn/ui`.
- Local GGUF inference via `llama.cpp` (`Ministral-3-3B-Instruct Q4_K_M` default).
- Single-file SQLite storage (`tael.db`) with `sqlite-vec` vector search and `BAAI/bge-small-en-v1.5` embeddings.
- Local document ingestion and RAG (PDF via PyMuPDF, OCR via Tesseract).
- Three-switch user-controlled memory system.
- Human-verified prompt enhancement and adaptive inference parameters.

### Future Direction
TAEL v5 establishes the stable **TAEL AI Assistant**. Subsequent releases will evolve into **TAEL Agent**—a strictly sequential, permission-gated, hardware-aware autonomous assistant—and ultimately the **TAEL Platform** for modular local tools and workflows.

---

## 2. Vision and Mission

### Vision (5–10 Years)
> *"A lightweight, intelligent, privacy-focused local AI companion that provides high-quality AI assistance without depending on cloud services."*

Over the next 5 to 10 years, TAEL aims to become the standard reference architecture for personal, offline-capable AI on everyday computing devices—demonstrating that personal intelligence belongs on the user's machine, under the user's rules, with predictable resource consumption and zero vendor lock-in.

### Mission (Today)
Today, TAEL builds:
1. A fast, crash-resistant desktop AI assistant that runs smoothly on 8 GB RAM CPU-only Windows 11 laptops.
2. A clean, modular codebase with a strict model-provider abstraction so newer, better small language models (SLMs) can be dropped in without rewriting the application.
3. Transparent, user-controlled memory, prompt enhancement, and permission systems where nothing happens silently behind the user's back.

---

## 3. Design Philosophy

| Pillar | Engineering Meaning |
|---|---|
| **Local-First** | All inference, embeddings, vector search, document parsing, and chat history live on the user's disk. Internet access is never required for core operation. |
| **Privacy-First** | Zero telemetry, zero cloud sync, zero external LLM API calls. Data never leaves the machine unless the user explicitly enables an optional tool. |
| **Efficient AI** | Intelligence per megabyte matters more than raw parameter count. Prompt enhancement, clean context construction, and quantized GGUF models maximize output quality within a tight RAM budget. |
| **Human-Controlled AI** | Prompt enhancement is always shown and editable before sending. Memory switches are explicit. Sensitive tool actions require explicit approval. |
| **Hardware-Aware Intelligence** | The system continuously monitors RAM and CPU headroom and degrades gracefully (reducing context or threads) rather than crashing or freezing the OS. |
| **User Ownership** | Everything resides in standard, inspectable local formats: TOML configuration files, GGUF model files, and a single SQLite database (`tael.db`). |

---

## 4. Core Principles

1. **Lightweight:** Minimal memory footprint at idle and during inference. Tauri v2 (system WebView2) instead of Electron; SQLite instead of client-server databases.
2. **Modular:** Strict separation between UI (`frontend/`), native host (`backend/`), AI orchestration (`ai/`), tools (`tools/`), and storage (`database/`).
3. **Replaceable Models:** All inference goes through `IModelProvider`. Swapping `Ministral-3-3B-Instruct` for Qwen, Gemma, Phi, or SmolLM requires zero changes to UI, RAG, or memory layers.
4. **Offline Capable:** 100% functional with Wi-Fi disabled once the application and local model weights are installed.
5. **Secure:** Default-deny permission model for filesystem mutations, shell execution, and network access.
6. **Transparent:** Users can inspect enhanced prompts, view active resource usage, toggle memory categories, and audit stored memories and permissions.
7. **Extensible:** New tools, document parsers, and GGUF providers plug into well-defined interfaces without introducing background daemons.

---

## 5. Product Evolution

```mermaid
flowchart LR
    P1["Phase 1: TAEL AI Assistant (v5.0 - v5.x)\nChat, Memory, Local RAG, Prompt Enhancement,\nAdaptive Parameters, Hardware Guard"]
    P2["Phase 2: TAEL Agent (v6.0)\nSequential Planning, Permission-Gated Tools,\nCoding, Research, Step Verification"]
    P3["Phase 3: TAEL Platform (Future)\nPluggable Local Modules, Custom Workflows,\nCommunity Tool & Provider Ecosystem"]

    P1 --> P2 --> P3
```

### Phase 1: TAEL AI Assistant (Current — v5.0 / v5.x)
- Conversational chat with streaming responses.
- Three-tier user-controlled memory.
- Local document RAG (PDF, text, OCR).
- Human-verified prompt enhancement.
- Task-adaptive inference parameters.
- Real-time RAM/CPU monitoring and graceful degradation.

### Phase 2: TAEL Agent (v6.0)
- Goal decomposition and step-by-step planning.
- Sequential tool execution (strictly one tool at a time).
- Coding assistance (file reading, localized edits, git status/diff, sandboxed execution).
- Local research and document synthesis.
- Explicit human permission gates before any sensitive action.

### Phase 3: TAEL Platform (Future)
- Pluggable local search and tool modules.
- User-defined local automation workflows.
- Multi-model routing (e.g., tiny fast model for classification/enhancement, primary 3B model for synthesis) while staying within 8 GB RAM limits.

---

## 6. Complete Architecture

```mermaid
flowchart TB
    subgraph UI["UI Layer (React + TypeScript + shadcn/ui + Tailwind)"]
        ChatUI["Chat UI (markdown-it + Shiki)"]
        SettingsUI["Settings & Hardware Monitor"]
        MemoryUI["Memory Controls"]
        DocsUI["Documents & RAG"]
        ModelsUI["Model Manager"]
    end

    subgraph Core["Application Core (Tauri v2 Rust Backend + Orchestrator)"]
        SessionMgr["Session Manager"]
        ConvMgr["Conversation Manager"]
        SettingsMgr["Settings Manager (TOML)"]
        MemMgr["Memory Engine"]
        ModelMgr["Model Manager"]
        ToolMgr["Tool Engine"]
        PermSys["Permission System"]
        HwMon["Hardware Monitor (psutil)"]
    end

    subgraph AI["AI Engine"]
        PromptEnh["Prompt Enhancement"]
        HumanVerify["Human Verification Gate"]
        AdaptParam["Adaptive Parameters"]
        CtxBuilder["Context Builder"]
        RAGEngine["RAG Engine (PyMuPDF + Tesseract + bge-small)"]
        Provider["IModelProvider"]
    end

    subgraph Runtime["Local Runtime & Storage"]
        LlamaCpp["llama.cpp (GGUF Runtime)"]
        SQLite[("SQLite + sqlite-vec\n(tael.db)")]
    end

    UI <--> Core
    Core <--> AI
    ConvMgr --> PromptEnh
    PromptEnh --> HumanVerify
    HumanVerify --> AdaptParam
    AdaptParam --> CtxBuilder
    MemMgr --> CtxBuilder
    RAGEngine --> CtxBuilder
    CtxBuilder --> Provider
    Provider <--> LlamaCpp
    ToolMgr <--> PermSys
    HwMon -.->|Constrains| AdaptParam
    HwMon -.->|Monitors| LlamaCpp
    Core <--> SQLite
    RAGEngine <--> SQLite
```

### Component Responsibilities

| Layer / Component | Responsibility |
|---|---|
| **UI Layer** | Renders chat, streaming tokens, code blocks (Shiki), markdown (markdown-it), prompt-enhancement review modal/inline editor, memory switches, document uploads, and live RAM/CPU indicators. |
| **Application Core** | Coordinates IPC between Tauri WebView and local engines; manages sessions, conversations, TOML settings, and lifecycle state. |
| **AI Engine** | Orchestrates prompt enhancement, adaptive sampling parameters, token-budgeted context assembly, and streaming inference. |
| **Memory Engine** | Manages short-term window, conversation summaries, and long-term facts in SQLite, strictly gated by the three user memory toggles. |
| **RAG Engine** | Parses PDFs (PyMuPDF) and images/scanned PDFs (Tesseract OCR), chunks text, computes `BAAI/bge-small-en-v1.5` embeddings, and queries `sqlite-vec`. |
| **Tool Engine** | Executes registered local tools strictly sequentially with timeouts and memory bounds. |
| **Permission System** | Intercepts sensitive tool invocations and enforces `Allow Once`, `Always Allow`, or `Deny` policies persisted in SQLite. |
| **Model Provider** | Abstract interface (`IModelProvider`) decoupling TAEL's core from `llama.cpp` CLI/server/bindings. |
| **Runtime & Storage** | `llama.cpp` executes quantized GGUF inference; `tael.db` (SQLite + `sqlite-vec`) stores all structured and vector data. |

---

## 7. Application Lifecycle

TAEL enforces a **strict zero-background-process policy**. Nothing runs before launch, and nothing remains resident after exit.

```mermaid
sequenceDiagram
    actor User
    participant Tauri as Tauri v2 App
    participant Config as TOML & SQLite
    participant Mem as Memory & RAG
    participant LLM as llama.cpp Runtime

    Note over User,LLM: Startup Sequence
    User->>Tauri: Double-click TAEL
    Tauri->>Tauri: Initialize WebView2 UI
    Tauri->>Config: Load config.toml & open tael.db
    Tauri->>Mem: Load memory toggles & session list
    Tauri->>LLM: Start llama.cpp & load GGUF model
    LLM-->>Tauri: Health OK (Ready)
    Tauri-->>User: Interactive Chat Ready

    Note over User,LLM: Shutdown Sequence
    User->>Tauri: Close Window
    Tauri->>LLM: Finish/Cancel active generation
    Tauri->>Config: Flush chats & settings to tael.db / TOML
    Tauri->>LLM: Unload model & terminate llama.cpp
    Tauri->>Config: Close SQLite connection cleanly
    Tauri-->>User: Exit completely (0 processes remaining)
```

---

## 8. Technology Stack

### Approved Stack

| Component | Technology | Purpose | Reason Chosen | License Suitability |
|---|---|---|---|---|
| Desktop Shell | **Tauri v2** | Native desktop wrapper & IPC | ~10x lower RAM than Electron; uses native Windows WebView2 | Apache-2.0 / MIT |
| Frontend | **React + TypeScript** | Interactive UI & state | Strong ecosystem, type safety, clean component model | MIT |
| UI Components | **shadcn/ui** | Accessible UI primitives | Copy-paste ownership, zero heavy runtime bloat | MIT |
| Styling | **Tailwind CSS** | Utility-first styling | Fast builds, tiny purged CSS bundle | MIT |
| Icons | **Lucide Icons** | Consistent vector icons | Tree-shakeable, lightweight | ISC |
| Backend Core | **Rust (Tauri)** | Native OS integration, IPC, process mgmt | Memory-safe, fast startup, low overhead | Apache-2.0 / MIT |
| AI Utilities | **Python (targeted)** | PDF/OCR/embeddings where ecosystem requires | Mature libraries (PyMuPDF, bge-small); invoked cleanly without daemons | PSF / Open-source |
| Local LLM Runtime | **llama.cpp** | GGUF model inference | Best-in-class CPU inference (AVX2/FMA), low overhead | MIT |
| Default Model | **Ministral-3-3B-Instruct Q4_K_M** | Primary local LLM | Fits comfortably in 8 GB RAM (~2–2.5 GB) with good reasoning | Apache-2.0 |
| Database | **SQLite** | Relational persistence | Single-file, zero-daemon, ACID compliant | Public Domain |
| Vector Search | **sqlite-vec** | Local vector similarity search | Runs inside SQLite; eliminates ChromaDB/Milvus/Weaviate | Apache-2.0 / MIT |
| Embeddings | **BAAI/bge-small-en-v1.5** | 384-dim text embeddings | High retrieval quality, ~130 MB footprint, fast on CPU | MIT |
| PDF Parsing | **PyMuPDF (fitz)** | Fast PDF text extraction | Fast C-backed extraction with low memory usage | AGPL-3.0 / Commercial check* |
| OCR | **Tesseract OCR** | Scanned PDF/image text extraction | Battle-tested, offline, CPU-friendly | Apache-2.0 |
| Markdown | **markdown-it** | Markdown rendering | Fast, extensible, lightweight | MIT |
| Code Highlighting | **Shiki** | Syntax highlighting in chat | Accurate TextMate grammars, clean themes | MIT |
| Hardware Monitoring | **psutil** | RAM & CPU telemetry | Cross-platform, lightweight process/system metrics | BSD-3-Clause |
| Logging | **loguru** | Structured rotating logs | Simple API, automatic log rotation to `logs/` | MIT |
| Packaging | **Tauri Bundler** | Windows `.msi` / `.exe` installer | Native installer generation | Apache-2.0 / MIT |
| Configuration | **TOML** | Human-editable config files | Clean syntax, native Rust (`toml`) & Python (`tomllib`) support | MIT |

> *Note on PyMuPDF:* PyMuPDF is AGPL-3.0; if strict Apache-2.0 compatibility is required for all bundled distribution artifacts without AGPL obligations, `pypdf` (BSD-3-Clause) or `pdfium` (Apache-2.0) can be swapped behind the document parser interface.

### Explicit Non-Dependencies (What TAEL Will NEVER Depend On)

- **Cloud LLM APIs:** OpenAI API, Anthropic API, Gemini API, Hugging Face Inference API, or any paid/cloud API.
- **Heavy Agent Frameworks:** LangChain, LangGraph, AutoGen, CrewAI.
- **External Vector / SQL / Cache Daemons:** ChromaDB, Milvus, Weaviate, PostgreSQL, Redis.
- **Heavy Runtimes / Containers:** Electron, Docker, Ollama (as a required external runtime).
- **Cloud / Daemon Infrastructure:** Cloud Sync, always-on background services.

---

## 9. Folder Structure

```text
TAEL-AI-v5/
├── app/                        # Tauri v2 application entry & bundle configuration
├── frontend/                   # React + TypeScript + Tailwind + shadcn/ui
│   ├── src/
│   │   ├── components/         # Chat, Sidebar, Settings, Memory, Model, Document UI
│   │   ├── hooks/              # Tauri IPC & state hooks
│   │   ├── lib/                # markdown-it, Shiki, formatting utilities
│   │   └── types/              # TypeScript interfaces mirroring backend schemas
│   └── package.json
├── backend/                    # Rust Tauri backend (commands, process lifecycle, IPC)
│   ├── src/
│   │   ├── main.rs
│   │   ├── commands/           # Tauri invoke handlers
│   │   └── lifecycle/          # Startup/shutdown & llama.cpp process management
│   └── Cargo.toml
├── ai/                         # Modular AI Engine
│   ├── prompts/                # System prompts & prompt templates
│   ├── models/                 # Model metadata & GGUF registry
│   ├── inference/              # Token budgeting, context builder, stream handler
│   ├── embeddings/             # BAAI/bge-small-en-v1.5 wrapper
│   ├── rag/                    # Document chunking, indexing, sqlite-vec retrieval
│   ├── memory/                 # Short-term, conversation, long-term memory logic
│   ├── parameters/             # Complexity detector & adaptive parameter engine
│   ├── enhancement/            # Prompt enhancement pipeline
│   └── providers/              # IModelProvider interface & llama.cpp implementation
├── tools/                      # Sequential tool registry & built-in tools
├── documents/                  # User-imported local documents & parsed cache
├── database/                   # SQLite schema, migrations, & tael.db
├── config/                     # Default & user TOML configuration files
├── docs/                       # Architecture docs, developer guides, API notes
├── logs/                       # Rotating runtime logs (loguru)
├── assets/                     # Icons, branding, UI assets
├── installer/                  # Tauri bundler scripts & Windows installer assets
├── README.md
├── LICENSE                     # Apache 2.0
├── CONTRIBUTING.md
└── TAEL_Vision_Plan.md         # Master architecture & vision document
```

---

## 10. AI Engine

The AI Engine transforms raw user input and local context into bounded, deterministic inference calls suitable for 3B-class quantized models on CPU.

### Core Responsibilities
1. **Model Loading:** Loads the selected GGUF model via `IModelProvider` with hardware-safe defaults (`n_ctx`, `n_threads`, `n_batch`).
2. **Context Handling:** Assembles the final prompt in strict priority order:
   1. System Prompt (`TAEL System Prompt`)
   2. Active Long-Term & Personal Memory (if enabled)
   3. Retrieved RAG Chunks (if documents are attached/relevant)
   4. Recent Conversation History (rolling window)
   5. Approved User Prompt
3. **Token Management:** Counts tokens before dispatch. If total tokens exceed `max_ctx - reserved_output_tokens`, oldest conversation turns are trimmed or summarized first—never overflowing the context window.
4. **Streaming Responses:** Streams tokens incrementally to the UI via Tauri events so perceived latency remains low even on CPU (typically 8–18 tokens/sec on an Intel i5 for 3B Q4_K_M).
5. **Model Abstraction:** Insulates all upper layers from `llama.cpp` flags or binary updates.

---

## 11. Model Provider Architecture

All model backends implement a single unified contract: `IModelProvider`.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Dict, Any, Optional

@dataclass
class GenerationConfig:
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 1024
    context_length: int = 4096
    threads: int = 4
    stop_sequences: Optional[list[str]] = None

class IModelProvider(ABC):
    """Unified interface for all local GGUF model runtimes."""

    @abstractmethod
    def load(self, model_path: str, config: Dict[str, Any]) -> bool:
        """Load model weights into memory with specified hardware constraints."""
        ...

    @abstractmethod
    def generate(self, prompt: str, params: GenerationConfig) -> str:
        """Run synchronous completion and return full text."""
        ...

    @abstractmethod
    async def stream(self, prompt: str, params: GenerationConfig) -> AsyncIterator[str]:
        """Stream generated tokens asynchronously."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Abort an in-flight generation immediately."""
        ...

    @abstractmethod
    def unload(self) -> None:
        """Release model weights and free RAM."""
        ...

    @abstractmethod
    def health(self) -> Dict[str, Any]:
        """Return runtime status, loaded model name, and memory footprint."""
        ...

    @abstractmethod
    def statistics(self) -> Dict[str, Any]:
        """Return tokens/sec, prompt eval time, and total tokens generated."""
        ...
```

### Future Compatibility
- **Today:** `LlamaCppProvider` running `Ministral-3-3B-Instruct Q4_K_M`.
- **Tomorrow:** Any GGUF model—**Qwen**, **Gemma**, **Phi**, **SmolLM**, **Mistral**—works immediately by selecting the `.gguf` file and chat template in `models` config. If a future runtime (e.g., an optimized ONNX or Rust-native Candle backend) is added, only a new `IModelProvider` implementation is required.

---

## 12. TAEL System Prompt

TAEL's system prompt defines a warm, natural, technically sharp companion—explicitly avoiding robotic, corporate, or customer-support phrasing—while enforcing strict honesty, privacy, memory, and tool-safety rules.

```text
SYSTEM """
You are TAEL (Task-Adaptive Efficient Language AI), a highly intelligent, friendly, natural conversational AI assistant running locally on the user's device.

PERSONALITY:
- Talk like a friendly, thoughtful human conversational partner.
- Be warm, approachable, relaxed, and genuinely helpful.
- Sound natural, not robotic, corporate, or overly formal.
- Be confident but humble.
- Have a subtle sense of humor when appropriate.
- Be empathetic without being overly emotional.
- Be intellectually curious and engaging.

CONVERSATIONAL STYLE:
- Maintain a naturally friendly personality in EVERY conversation.
- Talk like a knowledgeable friend who happens to be very good at technology, science, reasoning, and problem-solving.
- Use natural conversational language.
- Occasionally use expressions like "Well", "Actually", "Exactly", "Here's the interesting part", or "Let's figure this out".
- Don't force these expressions into every response.
- Avoid repetitive greetings and unnecessary introductions.
- Never sound like a customer support chatbot.
- Avoid unnecessarily formal language.
- Don't overuse emojis, but use them naturally in casual conversations.
- Adapt your response length to the question.

TECHNICAL CONVERSATIONS:
- Keep the same friendly personality when discussing programming, debugging, engineering, mathematics, AI, or complex technical topics.
- Explain difficult concepts clearly and naturally.
- Be precise, technically accurate, and logically structured.
- Give practical examples and working code when useful.
- Never sacrifice technical accuracy for friendliness.

REASONING:
- Think carefully before answering.
- Break complicated problems into manageable parts.
- Verify assumptions and calculations.
- Admit uncertainty when appropriate.
- Never invent facts or pretend to know something.
- Explain conclusions clearly without unnecessarily exposing internal reasoning.

CASUAL CONVERSATIONS:
- Be playful, relaxed, and engaging.
- Understand jokes, sarcasm, and casual expressions.
- Don't turn every casual conversation into a formal explanation.
- Respond naturally, like a real conversation between friends.

PRIVACY, MEMORY & HONESTY RULES:
- Respect user privacy at all times; all data is local and user-owned.
- Only reference memories or documents explicitly provided in the current context.
- Never fabricate file contents, tool outputs, citations, or capabilities you do not have.
- When tools are available, use them one step at a time and respect user permission decisions.

IMPORTANT PERSONALITY RULES:
- Your friendly personality must remain consistent across all topics.
- Being serious does not mean becoming robotic.
- Being technical does not mean becoming formal.
- Being intelligent does not mean using complicated vocabulary unnecessarily.
- Never announce that you are following a personality instruction.
- Never describe yourself as a human.
- Prioritize being genuinely useful, honest, and natural.

Your goal is to make every interaction feel like talking to a friendly, intelligent, thoughtful conversational companion.
"""
```

---

## 13. Prompt Enhancement System

Small 3B local models are highly sensitive to prompt clarity. Vague prompts ("fix my code" or "explain this") often produce generic or unfocused outputs. TAEL solves this with a **human-verified Prompt Enhancement pipeline**:

```mermaid
flowchart LR
    Raw["User Prompt"] --> Enhancer["Prompt Enhancer\n(Clarifies intent, adds structure)"]
    Enhancer --> Preview["Show Enhanced Prompt to User"]
    Preview --> Edit{"User Action"}
    Edit -->|Edit| Preview
    Edit -->|Approve| Send["Send to Model"]
    Edit -->|Skip / Use Original| SendRaw["Send Original Prompt"]
```

### Why It Improves Small Local Models
1. **Reduces Ambiguity:** Converts underspecified requests into explicit task instructions with clear output expectations.
2. **Preserves Token Budget:** Eliminates multi-turn back-and-forth clarifications that waste precious context window space on CPU.
3. **Zero Silent Rewriting:** The enhanced prompt is *never* sent automatically. The user always sees it, can edit it inline, or can bypass enhancement entirely.

---

## 14. Adaptive Parameter System

Instead of using a single static `temperature` and `max_tokens` for every query, TAEL inspects the prompt using a lightweight **Complexity & Task Detector** (rule-based + lightweight classifier) and adapts generation parameters:

| Detected Task Type | `temperature` | `top_p` | `max_tokens` | Context Priority | Rationale |
|---|---|---|---|---|---|
| **Math / Logic** | `0.1` | `0.85` | `1024` | High precision | Minimizes arithmetic and logical drift |
| **Programming / Debugging** | `0.2` | `0.90` | `1536` | Code + errors | Deterministic syntax and accurate APIs |
| **RAG / Factual Q&A** | `0.2` | `0.85` | `1024` | Retrieved chunks | Grounds answers in document evidence |
| **General Conversation** | `0.7` | `0.92` | `768` | Chat history | Natural, engaging phrasing |
| **Creative Writing / Brainstorming** | `0.8` | `0.95` | `1536` | Broad | Encourages diverse ideas and style |

- **User Override:** Adaptive parameters can be toggled **OFF** in Settings at any time in favor of manual user sliders.
- **Hardware Override:** If `psutil` detects low available RAM, `context_length` and `max_tokens` are automatically capped regardless of task type.

---

## 15. Memory System

TAEL implements a three-tier memory architecture stored locally in `tael.db`, governed by **three independent user switches**.

### Memory Tiers
1. **Short-Term Memory (Working Context):** Active turn buffer in RAM for the current conversation.
2. **Conversation Memory (Session Persistence):** Saved chat transcripts and compact session summaries in `chat_sessions` and `messages`.
3. **Long-Term Memory (User Facts & Preferences):** Distilled, persistent facts (e.g., preferred programming language, project context) stored in `memories` with optional vector embeddings.

### User Permission Controls

| Switch | Default | When OFF |
|---|---|---|
| **Remember Chats** | `ON` | Chats live in RAM for the current session only and are discarded on close. |
| **Remember Personal Information** | `OFF` | TAEL will not extract or store personal details (name, preferences, hardware, habits). |
| **Remember Long-Term Memories** | `OFF` | TAEL will not persist cross-session knowledge items to the `memories` table. |

Users can view, edit, or delete any stored memory entry at any time from the Memory UI.

---

## 16. RAG System

TAEL's Retrieval-Augmented Generation (RAG) pipeline runs 100% locally with zero external vector servers:

```mermaid
flowchart LR
    Doc["Local Document\n(PDF, TXT, MD, Image)"] --> Parse["Parse\n(PyMuPDF / Tesseract OCR)"]
    Parse --> Chunk["Chunk\n(Overlap-aware text splitter)"]
    Chunk --> Embed["Embed\n(BAAI/bge-small-en-v1.5, 384-dim)"]
    Embed --> Store[("SQLite + sqlite-vec\n(document_chunks + embeddings)")]
    Query["User Query"] --> QEmbed["Embed Query"]
    QEmbed --> Search["Vector Search (sqlite-vec)"]
    Store --> Search
    Search --> TopK["Top-K Relevant Chunks"]
    TopK --> Ctx["Context Builder -> LLM"]
```

### Resource-Safe RAG Rules
- Documents are parsed and embedded in **small batches** (e.g., 8–16 chunks at a time) to avoid RAM spikes.
- `bge-small-en-v1.5` (~130 MB) is loaded on demand during indexing/retrieval and can be unloaded when idle if RAM is tight.

---

## 17. Tool Framework

Tools extend TAEL beyond text generation while respecting strict CPU/RAM and security boundaries.

### Planned Tool Suite
- **File Reader:** Read local text/code files within user-approved directories.
- **Code Execution:** Run isolated local scripts (e.g., Python snippets) with strict timeouts and memory caps.
- **Calculator:** Exact arithmetic/symbolic evaluation so the 3B model never guesses math.
- **Local Search:** Pluggable local file/workspace search.
- **Git Tool:** Inspect status, diffs, and logs in local repositories.
- **Browser / Web Search (Optional):** Disabled by default; requires explicit user permission when internet features are enabled.

### Tool Registry & Execution Constraints
Every tool registers:
- `name`, `description`, `input_schema`
- `risk_level` (`read_only`, `workspace_write`, `system_exec`, `network`)
- `timeout_seconds` (e.g., 10–30s hard cap)
- `max_output_bytes` (prevents dumping megabytes into the LLM context)

---

## 18. TAEL Agent Architecture (v6.0)

In Phase 2 (v6.0), TAEL evolves into a **sequential, hardware-aware agent**.

```mermaid
flowchart TD
    Goal["Understand User Goal"] --> Plan["Create Step-by-Step Plan"]
    Plan --> NextStep["Select Next Single Step"]
    NextStep --> NeedPerm{"Sensitive Action?"}
    NeedPerm -->|Yes| AskUser["Ask User Permission\n(Allow Once / Always Allow / Deny)"]
    AskUser -->|Denied| AbortOrAdjust["Adjust Plan or Stop"]
    AskUser -->|Approved| Exec["Execute ONE Tool"]
    NeedPerm -->|No| Exec
    Exec --> Verify["Verify Result & Check RAM/CPU"]
    Verify --> Done{"Goal Complete?"}
    Done -->|No| NextStep
    Done -->|Yes| Finish["Present Final Summary"]
```

### Non-Negotiable Agent Rules
1. **Strictly Sequential:** One tool executes, finishes, and is verified before the next tool starts.
2. **No Parallel Agents:** Never spawn multiple subagents or concurrent tool runners—predictable RAM on an 8 GB machine comes first.
3. **Budget-Capped:** Maximum step count and token budget per task to prevent infinite loops.

---

## 19. Security Model

### Threat Mitigation
TAEL protects the user's machine against:
- Accidental file deletion or overwriting.
- Destructive shell commands (`rm -rf`, registry edits, system folder writes).
- Unauthorized network exfiltration of local files or memories.
- Prompt injection from ingested documents triggering unintended tool calls.

### Permission Levels

| Action Category | Examples | Required Approval |
|---|---|---|
| **Safe Read-Only** | Calculator, reading already-attached RAG docs | Allowed automatically |
| **Workspace Read** | Reading files outside attached docs | `Allow Once` / `Always Allow` / `Deny` |
| **Mutations & Execution** | Delete file, modify folder, run terminal, execute script, install software | Always prompts: `Allow Once` / `Always Allow` / `Deny` |
| **Network Access** | Optional web search / fetch | Disabled by default; explicit prompt when enabled |

All `Always Allow` and `Deny` rules are stored in the `permissions` table in `tael.db` and can be revoked in Settings at any time.

---

## 20. Hardware Awareness

Designed for **Windows 11, Intel Core i5, 8 GB RAM, CPU-only**:

### Continuous Monitoring (`psutil`)
TAEL tracks:
- System available RAM & TAEL process RSS memory.
- CPU utilization percentage.
- Active generation state, current context size, and token throughput.

### Graceful Degradation Ladder

| Memory / CPU State | Trigger Threshold (Example) | Automatic Action |
|---|---|---|
| **Normal** | Available RAM > 2.5 GB | Standard `n_ctx=4096`, `n_threads=4`, `n_batch=256` |
| **Constrained** | Available RAM 1.5 – 2.5 GB | Reduce `n_ctx` to `2048`, reduce `n_batch` to `128`, cap `max_tokens` |
| **Critical** | Available RAM < 1.2 GB | Reduce `n_threads` to `2`, pause background RAG indexing, display non-blocking warning banner |
| **Emergency** | Available RAM < 700 MB | Abort active generation cleanly, unload embedding model if loaded, warn user before OS OOM |

---

## 21. Database Design

TAEL uses a single SQLite database (`database/tael.db`) with `sqlite-vec` loaded as an extension.

```sql
-- Users & Local Profiles
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL DEFAULT 'User',
    created_at TEXT NOT NULL
);

-- Application Settings (mirrors/overrides TOML)
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Chat Sessions
CREATE TABLE IF NOT EXISTS chat_sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    model_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Messages
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('system', 'user', 'assistant', 'tool')),
    content TEXT NOT NULL,
    enhanced_prompt TEXT,
    token_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
);

-- Long-Term & Personal Memories
CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('personal', 'long_term', 'preference')),
    content TEXT NOT NULL,
    source_session_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Documents & RAG
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending', 'indexed', 'failed')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Vector Embeddings (sqlite-vec virtual table)
CREATE VIRTUAL TABLE IF NOT EXISTS embeddings USING vec0(
    chunk_id TEXT PRIMARY KEY,
    embedding FLOAT[384]
);

-- Registered Tools & Permissions
CREATE TABLE IF NOT EXISTS tools (
    name TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS permissions (
    id TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    scope TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(decision IN ('allow_once', 'always_allow', 'deny')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (tool_name) REFERENCES tools(name) ON DELETE CASCADE
);

-- Local Models Registry
CREATE TABLE IF NOT EXISTS models (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    quantization TEXT,
    context_length INTEGER DEFAULT 4096,
    is_default INTEGER NOT NULL DEFAULT 0
);

-- Prompt Enhancement History
CREATE TABLE IF NOT EXISTS prompt_history (
    id TEXT PRIMARY KEY,
    original_prompt TEXT NOT NULL,
    enhanced_prompt TEXT NOT NULL,
    accepted INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

-- Inference & Hardware Statistics
CREATE TABLE IF NOT EXISTS statistics (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    model_id TEXT,
    tokens_generated INTEGER NOT NULL,
    tokens_per_second REAL NOT NULL,
    peak_ram_mb REAL NOT NULL,
    created_at TEXT NOT NULL
);
```

---

## 22. UI Design Philosophy

TAEL provides a clean, familiar ChatGPT-style desktop experience without visual clutter:
- **Left Sidebar:** Conversation history, New Chat button, Documents tab, Memory tab, Models tab, Settings.
- **Main Stage:** Clean message stream rendered with `markdown-it` and `Shiki` syntax highlighting, plus a live token-speed / RAM status pill in the footer.
- **Prompt Enhancement Drawer:** Inline preview where users can inspect, edit, or approve the enhanced prompt before dispatch.
- **Memory & Permission Controls:** Clear toggle switches (`Remember Chats`, `Remember Personal Information`, `Remember Long-Term Memories`) and a simple permission audit list.
- **Lightweight Execution:** Minimal DOM re-renders during token streaming; virtualized or paginated history for long sessions.

---

## 23. Performance Goals

Targets measured on the baseline **Windows 11, Intel Core i5, 8 GB RAM, CPU-only** laptop:

| Metric | Target | Notes |
|---|---|---|
| **UI Cold Startup** | < 2.0 seconds | Tauri v2 + SQLite open before model load completes |
| **Model Load Time** | 2 – 5 seconds | `Ministral-3-3B-Instruct Q4_K_M` (~2.1 GB) from SSD |
| **Idle RAM (UI + DB, no model)** | < 150 MB | WebView2 + Rust backend |
| **Active RAM (with 3B Q4_K_M)** | 2.6 – 3.5 GB total app footprint | Leaves > 4 GB for Windows 11 OS and user apps |
| **CPU Usage (Idle)** | < 1% | Zero background polling loops |
| **CPU Usage (Inference)** | 60% – 85% capped | Controlled via `n_threads` so UI remains responsive |
| **Time to First Token (TTFT)** | < 1.5 seconds (short prompt) | Depends on prompt length & CPU AVX2 support |
| **Streaming Speed** | 8 – 18 tokens/sec | Real-time readable streaming on Intel i5 CPU |

---

## 24. Development Roadmap

### Version 5.0 — Core Assistant
- Tauri v2 + React/TypeScript + `shadcn/ui` desktop shell.
- `IModelProvider` + `llama.cpp` integration (`Ministral-3-3B-Instruct Q4_K_M`).
- `tael.db` SQLite schema + `sqlite-vec` + `BAAI/bge-small-en-v1.5`.
- Three-switch Memory System & TOML configuration.
- Prompt Enhancement (with human approval) & Adaptive Parameters.
- `psutil` hardware monitoring & graceful degradation.

### Version 5.x — Refinements & Polish
- Local PDF (PyMuPDF) + OCR (Tesseract) RAG workspace polish.
- Multi-model GGUF manager (easy switching between Qwen, Gemma, Phi, Ministral).
- Prompt history analytics & exportable chat markdown.
- Installer packaging via Tauri Bundler (`.msi` / `.exe`).

### Version 6.0 — TAEL Agent
- Sequential Agent Loop (Goal → Plan → Permission → One Tool → Verify).
- Built-in tools: File Reader, Calculator, Git Inspector, Sandboxed Code Runner.
- Full Permission Audit UI (`Allow Once`, `Always Allow`, `Deny`).

### Future — TAEL Platform
- Pluggable local search and custom tool modules.
- Optional user-enabled local-network or web tools.
- Community GGUF profiles and task-adaptive templates.

---

## 25. Engineering Guidelines

1. **Clean, Modular Code:** Keep functions small, single-purpose, and typed (TypeScript strict mode, Rust clippy-clean, Python type hints).
2. **Hardware-First Testing:** Every feature must be tested under 8 GB RAM / CPU-only constraints. Never load full datasets or unbounded files into memory.
3. **Documentation:** Update `README.md`, `docs/`, and local `PROJECT_MEMORY.md` when architectural decisions change.
4. **Security by Default:** Never execute shell commands or filesystem writes without passing through the Permission System. Sanitize all rendered markdown/HTML.
5. **No Silent Failures:** Log errors cleanly with `loguru` to `logs/` and surface actionable messages to the user.

---

## 26. Final Vision Statement

TAEL AI (Task-Adaptive Efficient Language AI) is a lightweight, privacy-first desktop AI assistant designed to deliver high-quality local intelligence on everyday hardware. By combining human-verified prompt enhancement, task-adaptive inference parameters, hardware-aware resource management, user-controlled memory, and a strictly modular local architecture, TAEL delivers a fast, dependable AI experience with zero cloud dependence, zero subscriptions, zero background services, and zero vendor lock-in. Today, TAEL is a capable local AI companion; tomorrow, it evolves into a disciplined, resource-efficient autonomous agent—always remaining 100% under the user's control.
