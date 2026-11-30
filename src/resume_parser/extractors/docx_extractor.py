from pathlib import Path

from docx import Document

from src.resume_parser.extractors.base import ExtractionResult


class DocxExtractor:
    def extract(self, path: Path) -> ExtractionResult:
        try:
            document = Document(path)
        except Exception as exc:
            raise ValueError(f"Cannot open DOCX: {exc}") from exc

        lines = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))

        hyperlinks = [
            relationship.target_ref
            for relationship in document.part.rels.values()
            if relationship.is_external and relationship.target_ref
        ]
        text = "\n".join(line for line in lines if line.strip())
        if hyperlinks:
            text += "\n" + "\n".join(hyperlinks)
        return ExtractionResult(text, {"hyperlinks": hyperlinks})