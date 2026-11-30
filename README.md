# ResumeParserV4

ResumeParserV4 extracts structured data from PDF, DOCX, and UTF-8 text resumes.
It is a local Python application; it does not send resume data to external services.

## Features

- PDF, DOCX, and UTF-8 text input
- Names, email, phone numbers, addresses, professional links
- Education, skills, experience/training sections, and detected resume sections
- Targeted OCR fallback for PDFs containing little or no extractable text
- Structured per-document JSON and separate raw/cleaned text files
- Bounded parallel batch processing
- Graceful handling of unsupported, corrupted, and password-protected files

## Requirements

- Python 3.10 or newer
- Windows, Linux, or macOS
- Optional: Tesseract OCR for scanned PDFs

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

SpaCy uses its bundled blank English pipeline by default, so no large spaCy model download is required.

### Optional OCR setup

Install Tesseract and ensure `tesseract` is available on `PATH`.

- Windows: install Tesseract OCR and add its executable directory to `PATH`
- Debian/Ubuntu: `sudo apt-get install tesseract-ocr`
- macOS: `brew install tesseract`

OCR is invoked only when a PDF yields fewer than 100 extracted characters. OCR scans at most 20 pages by default at 2x scale.

## Usage

Place resumes in `resume/` and run:

```bash
python main.py
```

Outputs:

- `output/json/<name>.json`: structured result
- `output/raw/<name>.txt`: extracted text
- `output/cleaned/<name>.txt`: cleaned text

Python API:

```python
from src.resume_parser.extraction_engine import ResumeExtractionEngine

engine = ResumeExtractionEngine("resume", "output", max_workers=4)
results = engine.process_all()
```

For large folders, use the streaming API:

```python
for result in engine.process_all_stream():
    print(result["source_file"])
```

Supported PDF, DOCX, and UTF-8 `.txt` files are processed independently. One bad document does not stop the batch.

## Configuration

Environment variables:

- `RESUME_PARSER_MAX_WORKERS`: maximum document workers
- `RESUME_PARSER_LOG_LEVEL`: `DEBUG`, `INFO`, `WARNING`, or `ERROR`
- `RESUME_PARSER_PHONE_REGION`: default phone parsing region, for example `US` or `IN`

Constructor options:

- `max_workers`: bounded parallel processing limit
- `ocr_min_text_chars`: threshold for OCR fallback
- `ocr_dpi_scale`: OCR rendering scale
- `ocr_max_pages`: OCR page limit

## Example JSON

```json
{
  "source_file": "resume.pdf",
  "personal_information": {
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "address": "London, UK",
    "phone": ["+44 20 7946 0958"]
  },
  "education": ["B.Sc. Computer Science Example University 2015-2019"],
  "skills": "Python, SQL",
  "experience": [],
  "sections": {}
}
```

Raw and cleaned text are intentionally not embedded in JSON. They remain available under `output/raw` and `output/cleaned`.

## Testing

```bash
python -m pytest -q
```

Run a sample benchmark:

```bash
python -m timeit -n 1 -r 1 -s "from src.resume_parser.extraction_engine import ResumeExtractionEngine" "ResumeExtractionEngine('resume', 'output', max_workers=4).process_all()"
```

## Known limitations

- Password-protected PDFs cannot be decrypted.
- OCR quality depends on scan quality and Tesseract language packs.
- Layout-heavy resumes may require layout-specific accuracy improvements.
- DOCX drawings and image-only DOCX content are not OCR'd.
- Phone parsing requires the configured default region.
- Addresses and multi-column experience records are heuristic and may be incomplete.
