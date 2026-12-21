"""End-to-end 100% local RAG pipeline (Parse -> Chunk -> Embed -> sqlite-vec -> Retrieve)."""

from __future__ import annotations

from dataclasses import dataclass
import gc
from pathlib import Path
from typing import Any, Dict, List, Optional

from ai.embeddings import BgeSmallEmbedder, DEFAULT_EMBEDDING_MODEL_DIR
from ai.hardware import HardwareMonitor
from ai.inference.context_builder import estimate_tokens
from ai.rag.chunker import chunk_text
from ai.rag.parsers import parse_document
from database.db_manager import DatabaseManager


class RagPausedError(RuntimeError):
    """Raised when background RAG indexing pauses due to Critical/Emergency RAM pressure."""


@dataclass
class IngestResult:
    """Summary of an ingested document."""

    document_id: str
    filename: str
    chunk_count: int
    status: str


class RagPipeline:
    """Coordinates local document parsing, batched embedding, and sqlite-vec retrieval."""

    def __init__(
        self,
        db: DatabaseManager,
        app_config: Optional[Dict[str, Any]] = None,
        *,
        embedder: Optional[BgeSmallEmbedder] = None,
        hardware_monitor: Optional[HardwareMonitor] = None,
    ) -> None:
        self.db = db
        self.config = app_config or {}
        self.hardware_monitor = hardware_monitor

        rag_cfg = self.config.get("rag", {})
        paths_cfg = self.config.get("paths", {})

        self.chunk_size_chars = int(rag_cfg.get("chunk_size_chars", 800))
        self.chunk_overlap_chars = int(rag_cfg.get("chunk_overlap_chars", 120))
        self.batch_size = int(rag_cfg.get("embedding_batch_size", 8))
        self.top_k = int(rag_cfg.get("top_k", 4))
        self.tesseract_path = str(paths_cfg.get("tesseract_path", ""))

        if embedder is not None:
            self.embedder = embedder
        else:
            model_base = Path(paths_cfg.get("embeddings_model_dir", "ai/embeddings/models"))
            candidate = model_base / "bge-small-en-v1.5"
            self.embedder = BgeSmallEmbedder(
                candidate if candidate.is_dir() else DEFAULT_EMBEDDING_MODEL_DIR
            )

    def _check_ram_gate(self) -> None:
        if self.hardware_monitor is not None:
            policy = self.hardware_monitor.current_policy()
            if policy.unload_embeddings:
                self.embedder.unload()
            if policy.pause_rag_indexing:
                raise RagPausedError(
                    policy.warning_message
                    or "RAG indexing paused due to Critical/Emergency RAM pressure."
                )

    def ingest_file(self, file_path: Path | str) -> IngestResult:
        """Parse, chunk, embed in small batches, and store vectors in sqlite-vec."""
        path = Path(file_path)
        self._check_ram_gate()

        text, mime_type = parse_document(path, tesseract_path=self.tesseract_path)
        doc_row = self.db.documents.create(
            filename=path.name,
            file_path=str(path),
            mime_type=mime_type,
            file_size_bytes=path.stat().st_size,
            status="pending",
        )
        doc_id = doc_row["id"]

        try:
            chunks = chunk_text(
                text,
                chunk_size_chars=self.chunk_size_chars,
                chunk_overlap_chars=self.chunk_overlap_chars,
            )
            chunk_rows: List[Dict[str, Any]] = []
            for idx, content in enumerate(chunks):
                row = self.db.documents.add_chunk(
                    doc_id,
                    idx,
                    content,
                    token_count=estimate_tokens(content),
                )
                chunk_rows.append(row)

            # Embed in small bounded batches so RAM stays flat even on 50+ page PDFs.
            for start in range(0, len(chunk_rows), self.batch_size):
                self._check_ram_gate()
                batch_rows = chunk_rows[start : start + self.batch_size]
                vectors = self.embedder.embed_batch([r["content"] for r in batch_rows])
                for row, vec in zip(batch_rows, vectors):
                    self.db.embeddings.upsert(row["id"], vec)
                gc.collect()

            self.db.documents.update_status(doc_id, "indexed")
            return IngestResult(
                document_id=doc_id,
                filename=path.name,
                chunk_count=len(chunk_rows),
                status="indexed",
            )
        except Exception:
            self.db.documents.update_status(doc_id, "failed")
            raise

    def retrieve(
        self,
        query: str,
        *,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Embed query on-demand and return top-K matching document chunks."""
        cleaned = query.strip()
        if not cleaned:
            return []
        k = top_k if top_k is not None else self.top_k
        query_vec = self.embedder.embed_batch([cleaned])[0]
        return self.db.embeddings.search_top_k(query_vec, k=k, document_id=document_id)

    def retrieve_texts(
        self,
        query: str,
        *,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None,
    ) -> List[str]:
        """Return formatted chunk strings ready for ContextBuilder."""
        hits = self.retrieve(query, top_k=top_k, document_id=document_id)
        return [f"({h['filename']}) {h['content']}" for h in hits]

    def unload_embedder(self) -> None:
        self.embedder.unload()
