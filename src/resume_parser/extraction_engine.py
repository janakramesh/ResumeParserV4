import json
import logging
import time
from pathlib import Path

from src.resume_parser.extractors.docx_extractor import DocxExtractor
from src.resume_parser.extractors.ocr_extractor import OcrExtractor
from src.resume_parser.extractors.pdf_extractor import PdfExtractor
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
    def __init__(self, resume_folder: Path, output_folder: Path) -> None:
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
        self.nlp = ResumeNlpPipeline()
        self.sections = SectionDetector()

    def process_all(self) -> list[dict]:
        results = []
        for document in scan_supported_files(self.resume_folder):
            result = self.process_document(document)
            results.append(
                result.model_dump()
                if result
                else {
                    "source_file": document.name,
                    "personal_information": {"address": None},
                    "error": "processing failed",
                }
            )
        return results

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
        if suffix == ".pdf":
            result = self.pdf_extractor.extract(path)
            if len(result.text.strip()) < 100:
                ocr_text = self.ocr_extractor.extract(path).text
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
            "error": str(exc),
        }
        (self.json_folder / f"{path.stem}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )