import io
import shutil
from pathlib import Path

import pymupdf

from src.resume_parser.extractors.base import ExtractionResult


class OcrExtractor:
    def extract(self, path: Path) -> ExtractionResult:
        if not shutil.which("tesseract"):
            return ExtractionResult("", {"ocr_available": False})
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            return ExtractionResult("", {"ocr_available": False})

        document = pymupdf.open(path)
        pages = []
        for number, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))
            text = pytesseract.image_to_string(image, config="--psm 6")
            if text.strip():
                pages.append(f"[PAGE {number}]\n{text}")
        document.close()
        return ExtractionResult("\n".join(pages), {"ocr_available": True})