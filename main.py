import logging
import os
from pathlib import Path

from src.resume_parser.extraction_engine import ResumeExtractionEngine


BASE_DIR = Path(__file__).resolve().parent
RESUME_FOLDER = BASE_DIR / "resume"
OUTPUT_FOLDER = BASE_DIR / "output"


def main() -> None:
    logging.basicConfig(
        level=os.getenv("RESUME_PARSER_LOG_LEVEL", "INFO").upper(),
        format="%(levelname)s %(name)s: %(message)s",
    )
    LOGGER = logging.getLogger(__name__)
    LOGGER.info("Resume parser started")
    if not RESUME_FOLDER.exists():
        LOGGER.error("Resume folder not found: %s", RESUME_FOLDER)
        return

    engine = ResumeExtractionEngine(
        RESUME_FOLDER,
        OUTPUT_FOLDER,
        max_workers=int(os.getenv("RESUME_PARSER_MAX_WORKERS", "0") or "0") or None,
    )
    engine.process_all()
    LOGGER.info("Resume processing completed")
    LOGGER.info("JSON output: %s", OUTPUT_FOLDER / "json")
    LOGGER.info("Raw text: %s", OUTPUT_FOLDER / "raw")
    LOGGER.info("Cleaned text: %s", OUTPUT_FOLDER / "cleaned")


if __name__ == "__main__":
    main()