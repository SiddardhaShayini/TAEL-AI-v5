"""TAEL AI v5 local RAG package."""

from ai.rag.chunker import chunk_text
from ai.rag.parsers import DocumentParseError, OcrUnavailableError, parse_document, resolve_tesseract_cmd
from ai.rag.pipeline import IngestResult, RagPausedError, RagPipeline

__all__ = [
    "DocumentParseError",
    "IngestResult",
    "OcrUnavailableError",
    "RagPausedError",
    "RagPipeline",
    "chunk_text",
    "parse_document",
    "resolve_tesseract_cmd",
]
