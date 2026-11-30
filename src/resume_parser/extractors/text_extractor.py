from pathlib import Path

from src.resume_parser.extractors.base import ExtractionResult


class TextExtractor:
    def extract(self, path: Path) -> ExtractionResult:
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Text file does not exist: {path}")
        try:
            if path.read_bytes().startswith((b"\xff\xfe", b"\xfe\xff")):
                text = path.read_text(encoding="utf-16")
                encoding = "utf-16"
            else:
                text = path.read_text(encoding="utf-8-sig")
                encoding = "utf-8-sig"
        except UnicodeDecodeError as exc:
            raise ValueError(f"Text file encoding is unsupported: {exc}") from exc
        except OSError as exc:
            raise ValueError(f"Cannot read text file: {exc}") from exc
        return ExtractionResult(text, {"encoding": encoding})
