import logging
from pathlib import Path

from src.resume_parser.extraction_engine import ResumeExtractionEngine


BASE_DIR = Path(__file__).resolve().parent
RESUME_FOLDER = BASE_DIR / "resume"
OUTPUT_FOLDER = BASE_DIR / "output"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    print("\n====================================")
    print("       RESUME PARSER V3")
    print("====================================")
    if not RESUME_FOLDER.exists():
        print(f"Resume folder not found: {RESUME_FOLDER}")
        return

    engine = ResumeExtractionEngine(RESUME_FOLDER, OUTPUT_FOLDER)
    engine.process_all()
    print("\nResume processing completed!")
    print(f"JSON output: {OUTPUT_FOLDER / 'json'}")
    print(f"Raw text: {OUTPUT_FOLDER / 'raw'}")
    print(f"Cleaned text: {OUTPUT_FOLDER / 'cleaned'}")


if __name__ == "__main__":
    main()