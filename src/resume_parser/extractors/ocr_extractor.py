import io
import shutil
from pathlib import Path

import pymupdf

from src.resume_parser.extractors.base import ExtractionResult


class OcrExtractor:
    def extract(self, path: Path, dpi_scale: float = 2.0, max_pages: int = 20) -> ExtractionResult:
        path = Path(path)
        if dpi_scale < 1.0:
            raise ValueError("dpi_scale must be at least 1.0")
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        if not shutil.which("tesseract"):
            return ExtractionResult("", {"ocr_available": False})
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            return ExtractionResult("", {"ocr_available": False})

        try:
            document = pymupdf.open(path)
        except Exception as exc:
            return ExtractionResult("", {"ocr_available": True, "error": str(exc)})
        try:
            pages = []
            for number, page in enumerate(document, start=1):
                if number > max_pages:
                    break
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(dpi_scale, dpi_scale), alpha=False)
                with Image.open(io.BytesIO(pixmap.tobytes("png"))) as image:
                    text = pytesseract.image_to_string(image, config="--psm 6")
                if text.strip():
                    pages.append(f"[PAGE {number}]\n{text}")
        finally:
            document.close()
        return ExtractionResult("\n".join(pages), {"ocr_available": True})