import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from collections.abc import Iterator

from src.resume_parser.extractors.docx_extractor import DocxExtractor
from src.resume_parser.extractors.ocr_extractor import OcrExtractor
from src.resume_parser.extractors.pdf_extractor import PdfExtractor
from src.resume_parser.extractors.text_extractor import TextExtractor
from src.resume_parser.fields.education import EducationExtractor
from src.resume_parser.fields.experience import ExperienceExtractor
from src.resume_parser.fields.personal import PersonalExtractor
from src.resume_parser.fields.professional_links import ProfessionalLinksExtractor
from src.resume_parser.fields.skills import SkillsExtractor
from src.resume_parser.ingestion.file_scanner import scan_supported_files
from src.resume_parser.models.resume import ResumeResult
from src.resume_parser.nlp.pipeline import ResumeNlpPipeline
from src.resume_parser.preprocessing.cleaner import clean_text
from src.resume_parser.preprocessing.section_detector import SectionDetector


LOGGER = logging.getLogger(__name__)


class ResumeExtractionEngine:
    def __init__(
        self,
        resume_folder: Path,
        output_folder: Path,
        *,
        max_workers: int | None = None,
        ocr_min_text_chars: int = 100,
        ocr_dpi_scale: float = 2.0,
        ocr_max_pages: int = 20,
    ) -> None:
        self.resume_folder = Path(resume_folder)
        self.output_folder = Path(output_folder)
        self.raw_folder = self.output_folder / "raw"
        self.cleaned_folder = self.output_folder / "cleaned"
        self.json_folder = self.output_folder / "json"
        for folder in (self.raw_folder, self.cleaned_folder, self.json_folder):
            folder.mkdir(parents=True, exist_ok=True)
        self.pdf_extractor = PdfExtractor()
        self.docx_extractor = DocxExtractor()
        self.ocr_extractor = OcrExtractor()
        self.text_extractor = TextExtractor()
        self.nlp = ResumeNlpPipeline()
        self.sections = SectionDetector()
        configured_workers = os.getenv("RESUME_PARSER_MAX_WORKERS")
        worker_count = max_workers or (
            int(configured_workers) if configured_workers else min(32, (os.cpu_count() or 1) + 4)
        )
        if worker_count < 1:
            raise ValueError("max_workers must be at least 1")
        self.max_workers = worker_count
        self.ocr_min_text_chars = max(0, ocr_min_text_chars)
        self.ocr_dpi_scale = ocr_dpi_scale
        self.ocr_max_pages = ocr_max_pages

    def process_all(self) -> list[dict]:
        documents = scan_supported_files(self.resume_folder)
        if not documents:
            LOGGER.info("No supported resumes found in %s", self.resume_folder)
            return []
        if len(documents) == 1 or self.max_workers == 1:
            return [self._document_payload(document) for document in documents]

        payloads: dict[int, dict] = {}
        with ThreadPoolExecutor(
            max_workers=min(self.max_workers, len(documents)),
            thread_name_prefix="resume",
        ) as executor:
            futures = {
                executor.submit(self._document_payload, document): index
                for index, document in enumerate(documents)
            }
            for future in as_completed(futures):
                index = futures[future]
                document = documents[index]
                try:
                    payloads[index] = future.result()
                except Exception as exc:
                    LOGGER.exception("Unexpected batch failure for %s", document)
                    payloads[index] = self._error_payload(document, exc)
        return [payloads[index] for index in range(len(documents))]

    def process_all_stream(self) -> Iterator[dict]:
        documents = scan_supported_files(self.resume_folder)
        if not documents:
            LOGGER.info("No supported resumes found in %s", self.resume_folder)
            return
        if len(documents) == 1 or self.max_workers == 1:
            for document in documents:
                yield self._document_payload(document)
            return

        with ThreadPoolExecutor(
            max_workers=min(self.max_workers, len(documents)),
            thread_name_prefix="resume",
        ) as executor:
            futures = {
                executor.submit(self._document_payload, document): index
                for index, document in enumerate(documents)
            }
            for future in as_completed(futures):
                index = futures[future]
                document = documents[index]
                try:
                    yield future.result()
                except Exception as exc:
                    LOGGER.exception("Unexpected batch failure for %s", document)
                    yield self._error_payload(document, exc)

    def _document_payload(self, document: Path) -> dict:
        result = self.process_document(document)
        if result:
            return result.model_dump()
        error_file = self.json_folder / f"{document.stem}.json"
        if error_file.exists():
            try:
                return json.loads(error_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                LOGGER.exception("Could not read structured error output for %s", document)
        return self._error_payload(document, RuntimeError("processing failed"))

    @staticmethod
    def _error_payload(document: Path, exc: Exception) -> dict:
        return {
            "source_file": document.name,
            "personal_information": {"address": None},
            "error_type": exc.__class__.__name__,
            "error": str(exc),
        }

    def process_document(self, path: Path) -> ResumeResult | None:
        started = time.perf_counter()
        try:
            extracted = self._extract_text(path)
            raw_text = extracted.text
            cleaned_text = clean_text(raw_text)
            if not cleaned_text.strip():
                raise ValueError("No usable text was extracted")
            doc = self.nlp(cleaned_text)
            section_map = self.sections.detect(cleaned_text)
            result = ResumeResult(
                source_file=path.name,
                personal_information=PersonalExtractor().extract(cleaned_text, doc),
                professional_links=ProfessionalLinksExtractor().extract(
                    cleaned_text, extracted.metadata.get("hyperlinks", [])
                ),
                education=EducationExtractor().extract(section_map, doc),
                skills=SkillsExtractor().extract(section_map),
                experience=ExperienceExtractor().extract(section_map, doc),
                sections=section_map,
            )
            self._write_outputs(path, raw_text, cleaned_text, result)
            LOGGER.info("Processed %s in %.3fs", path.name, time.perf_counter() - started)
            return result
        except Exception as exc:
            LOGGER.exception("Failed to process %s", path)
            self._write_error(path, exc)
            return None

    def _extract_text(self, path: Path):
        suffix = path.suffix.lower()
        if suffix == ".txt":
            return self.text_extractor.extract(path)
        if suffix == ".pdf":
            result = self.pdf_extractor.extract(path)
            if len(result.text.strip()) < self.ocr_min_text_chars:
                ocr_result = self.ocr_extractor.extract(
                    path,
                    dpi_scale=self.ocr_dpi_scale,
                    max_pages=self.ocr_max_pages,
                )
                ocr_text = ocr_result.text
                if len(ocr_text.strip()) > len(result.text.strip()):
                    result.text = ocr_text
                    result.metadata["ocr_fallback"] = True
            return result
        if suffix == ".docx":
            return self.docx_extractor.extract(path)
        raise ValueError(f"Unsupported file type: {suffix}")

    def _write_outputs(self, path: Path, raw_text: str, cleaned_text: str, result: ResumeResult) -> None:
        stem = path.stem
        (self.raw_folder / f"{stem}.txt").write_text(raw_text, encoding="utf-8")
        (self.cleaned_folder / f"{stem}.txt").write_text(cleaned_text, encoding="utf-8")
        (self.json_folder / f"{stem}.json").write_text(
            json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _write_error(self, path: Path, exc: Exception) -> None:
        payload = {
            "source_file": path.name,
            "personal_information": {"address": None},
            "error_type": exc.__class__.__name__,
            "error": str(exc),
        }
        (self.json_folder / f"{path.stem}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )