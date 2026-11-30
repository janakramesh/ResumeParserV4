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
