from docx import Document

from src.resume_parser.extraction_engine import ResumeExtractionEngine


def test_process_simple_docx(tmp_path):
    resume_folder = tmp_path / "resume"
    output_folder = tmp_path / "output"
    resume_folder.mkdir()

    document = Document()
    document.add_paragraph("Ananya Rao")
    document.add_paragraph("ananya.rao@example.com")
    document.add_paragraph("Experience")
    document.add_paragraph("Backend Engineer | Example Technologies")
    document.add_paragraph("2019-2024")
    document.add_paragraph("Developed Python services using Django")
    document.add_paragraph("Education")
    document.add_paragraph("B.Tech | Example University | 2019")
    document.add_paragraph("Skills")
    document.add_paragraph("Python, Django, PostgreSQL, Docker")
    document.save(resume_folder / "ananya.docx")

    engine = ResumeExtractionEngine(resume_folder, output_folder)
    result = engine.process_document(resume_folder / "ananya.docx")

    assert result is not None
    assert result.personal_information.name == "Ananya Rao"
    assert result.personal_information.email == "ananya.rao@example.com"
    assert isinstance(result.skills, str)
    assert "Python" in result.skills
    assert "Django" in result.skills
    assert len(result.experience) == 1
    assert result.experience[0].company_name == "Example Technologies"
    assert result.experience[0].job_title == "Backend Engineer"
    assert result.experience[0].employment_dates == "2019-2024"
    assert result.experience[0].description == "Developed Python services using Django"
    assert (output_folder / "json" / "ananya.json").exists()


def test_processes_text_pdf_encrypted_and_bad_files_independently(tmp_path):
    resume_folder = tmp_path / "resume"
    output_folder = tmp_path / "output"
    resume_folder.mkdir()
    (resume_folder / "sample.txt").write_text(
        "Ada Lovelace\nada@example.com\nEducation\nB.Sc. Computer Science\nExample University 2015-2019\n"
        "Experience\nSoftware Engineer | Example Corp\nDeveloped APIs.",
        encoding="utf-8",
    )
    (resume_folder / "corrupt.pdf").write_bytes(b"not a pdf")

    engine = ResumeExtractionEngine(resume_folder, output_folder, max_workers=2)
    payloads = engine.process_all()

    assert len(payloads) == 2
    text_payload = next(item for item in payloads if item["source_file"] == "sample.txt")
    bad_payload = next(item for item in payloads if item["source_file"] == "corrupt.pdf")
    assert text_payload["personal_information"]["email"] == "ada@example.com"
    assert "raw_text" not in text_payload
    assert "cleaned_text" not in text_payload
    assert bad_payload["error_type"] == "ValueError"
    assert (output_folder / "json" / "corrupt.json").exists()


def test_parallel_processing_preserves_source_order(tmp_path):
    resume_folder = tmp_path / "resume"
    output_folder = tmp_path / "output"
    resume_folder.mkdir()
    for index in range(4):
        (resume_folder / f"{index}.txt").write_text(
            f"Candidate {index}\ncandidate{index}@example.com",
            encoding="utf-8",
        )

    engine = ResumeExtractionEngine(resume_folder, output_folder, max_workers=3)
    payloads = engine.process_all()
    assert [item["source_file"] for item in payloads] == [
        "0.txt", "1.txt", "2.txt", "3.txt",
    ]


def test_streaming_processing_and_missing_spacy_model(tmp_path):
    from src.resume_parser.nlp.pipeline import load_resume_nlp

    resume_folder = tmp_path / "resume"
    output_folder = tmp_path / "output"
    resume_folder.mkdir()
    (resume_folder / "candidate.txt").write_text(
        "Grace Hopper\ngrace@example.com\nSkills\nCOBOL, Python",
        encoding="utf-8",
    )

    engine = ResumeExtractionEngine(resume_folder, output_folder, max_workers=2)
    streamed = list(engine.process_all_stream())
    assert streamed[0]["personal_information"]["email"] == "grace@example.com"

    pipeline = load_resume_nlp("missing-spacy-model")
    assert pipeline is not None


def test_encrypted_pdf_records_structured_error(tmp_path):
    from src.resume_parser.extractors.pdf_extractor import PdfExtractor
    import pymupdf

    path = tmp_path / "encrypted.pdf"
    document = pymupdf.open()
    document.new_page()
    document.save(path, encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="secret", user_pw="secret")
    document.close()

    try:
        PdfExtractor().extract(path)
        assert False, "Encrypted PDF should raise"
    except ValueError as exc:
        assert "Password-protected" in str(exc)
