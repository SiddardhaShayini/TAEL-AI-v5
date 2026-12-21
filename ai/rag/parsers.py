"""Document parsers for plain text, Markdown, PDF (PyMuPDF), and OCR (Tesseract)."""

from __future__ import annotations

import io
from pathlib import Path
import shutil
from typing import Optional

TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".py", ".json", ".toml", ".csv", ".log"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}


class DocumentParseError(RuntimeError):
    """Raised when a document cannot be read or parsed."""


class OcrUnavailableError(DocumentParseError):
    """Raised when OCR is needed but Tesseract OCR binary is not installed."""


def resolve_tesseract_cmd(configured_path: str = "") -> Optional[str]:
    """Locate tesseract.exe from config, PATH, or standard Windows install path."""
    if configured_path and Path(configured_path).is_file():
        return configured_path
    from_path = shutil.which("tesseract")
    if from_path:
        return from_path
    default_win = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if default_win.is_file():
        return str(default_win)
    return None


def _ocr_pil_image(image: object, tesseract_cmd: str = "") -> str:
    import pytesseract

    resolved = resolve_tesseract_cmd(tesseract_cmd)
    if resolved is None:
        raise OcrUnavailableError(
            "Tesseract OCR binary not found. Install UB-Mannheim.TesseractOCR or set "
            "[paths].tesseract_path in config/default.toml."
        )
    pytesseract.pytesseract.tesseract_cmd = resolved
    return str(pytesseract.image_to_string(image)).strip()


def parse_document(file_path: Path | str, *, tesseract_path: str = "") -> tuple[str, str]:
    """Extract text and MIME type from a local file.

    Returns ``(extracted_text, mime_type)``.
    """
    path = Path(file_path)
    if not path.is_file():
        raise DocumentParseError(f"Document file not found: {path}")

    ext = path.suffix.lower()

    if ext in TEXT_EXTENSIONS:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        mime = "text/markdown" if ext in (".md", ".markdown") else "text/plain"
        return text, mime

    if ext == ".pdf":
        import pymupdf
        from PIL import Image

        pages_text: list[str] = []
        with pymupdf.open(str(path)) as doc:
            for page_index in range(len(doc)):
                page = doc.load_page(page_index)
                page_txt = page.get_text("text").strip()
                if len(page_txt) < 20:
                    # Scanned/image page fallback -> render at 150 DPI and run Tesseract OCR.
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    with Image.open(io.BytesIO(img_bytes)) as img:
                        ocr_txt = _ocr_pil_image(img, tesseract_cmd=tesseract_path)
                    if ocr_txt:
                        page_txt = ocr_txt
                if page_txt:
                    pages_text.append(page_txt)
        return "\n\n".join(pages_text).strip(), "application/pdf"

    if ext in IMAGE_EXTENSIONS:
        from PIL import Image

        with Image.open(path) as img:
            ocr_txt = _ocr_pil_image(img, tesseract_cmd=tesseract_path)
        return ocr_txt, f"image/{ext.lstrip('.')}"

    raise DocumentParseError(f"Unsupported document extension: {ext}")
