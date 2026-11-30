from pathlib import Path

import pymupdf

from src.resume_parser.extractors.base import ExtractionResult


class PdfExtractor:
    def extract(self, path: Path) -> ExtractionResult:
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"PDF does not exist: {path}")
        try:
            document = pymupdf.open(path)
        except (OSError, RuntimeError, pymupdf.FileDataError) as exc:
            raise ValueError(f"Cannot open PDF: {exc}") from exc
        try:
            if document.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported")
            pages = []
            hyperlinks = []
            for page_number, page in enumerate(document, start=1):
                blocks = page.get_text("blocks")
                blocks.sort(key=lambda block: (round(block[1], 1), block[0]))
                page_text = "\n".join(str(block[4]).strip() for block in blocks if len(block) > 4)
                if page_text:
                    pages.append(f"[PAGE {page_number}]\n{page_text}")
                hyperlinks.extend(link["uri"] for link in page.get_links() if link.get("uri"))
            metadata = {
                "pages": len(document),
                "encrypted": False,
                "hyperlinks": list(dict.fromkeys(hyperlinks)),
            }
        finally:
            document.close()
        return ExtractionResult("\n".join(pages), metadata)