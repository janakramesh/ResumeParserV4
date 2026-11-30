import spacy

import pymupdf

from src.resume_parser.extractors.pdf_extractor import PdfExtractor
from src.resume_parser.fields.education import EducationExtractor
from src.resume_parser.fields.experience import ExperienceExtractor
from src.resume_parser.fields.personal import PersonalExtractor
from src.resume_parser.fields.professional_links import ProfessionalLinksExtractor
from src.resume_parser.fields.skills import SkillsExtractor
from src.resume_parser.nlp.pipeline import ResumeNlpPipeline
from src.resume_parser.preprocessing.cleaner import clean_text
from src.resume_parser.preprocessing.section_detector import SectionDetector


RESUME_TEXT = """[PAGE 1]
Janak Ramesh
janak@example.com
PROFESSIONAL SUMMARY
B.Tech graduate interested in AI automation.
EDUCATION
Bachelor Of Technology In Computer Science And Engineering
2021–2025
Vimal Jyothi Engineering College, Kannur University
TECHNICAL SKILLS
• Programming Languages: C, Python
• Web Technologies: HTML, CSS, JS
• Frameworks & Libraries: Django, FastAPI, TensorFlow, Keras, OpenCV, Scikit-learn, NumPy, Pandas, Matplotlib
• Databases: Oracle SQL, MySQL
• Developer Tools: Git, GitHub, Power BI, Excel
PROJECTS
Crop Disease Detection
Tools: Python, TensorFlow, ESP32, SQLite
Tools: n8n, AI Automation
TRAINING and INTERNSHIP
• Python Full Stack Development with Data Science training at pyspiders:
• Automation Using n8n and AI Tools at MSquare automations:
Software Engineering Intern | Contoso
"""


def test_extracts_sections_education_and_resume_skills_without_section_mixing():
    cleaned = clean_text(RESUME_TEXT)
    sections = SectionDetector().detect(cleaned)
    doc = ResumeNlpPipeline()(cleaned)

    assert "Crop Disease Detection" in sections["projects"]
    assert "Crop Disease Detection" not in sections["skills"]
    assert "Janak Ramesh" not in sections["summary"]

    education = EducationExtractor().extract(sections)
    assert len(education) == 1
    assert "Bachelor Of Technology In Computer Science And Engineering" in education[0]
    assert "Vimal Jyothi Engineering College, Kannur University" in education[0]
    assert "2021–2025" in education[0]

    skills = SkillsExtractor().extract(sections)
    assert isinstance(skills, str)
    assert "Programming Languages: C, Python" in skills
    assert "Frameworks & Libraries: Django, FastAPI" in skills
    assert "Web Technologies: HTML, CSS, JS" in skills
    assert "Developer Tools: Git, GitHub, Power BI, Excel" in skills
    assert "Kannur University" not in skills
    assert "ESP32" not in skills
    assert "n8n" not in skills

    experience = ExperienceExtractor().extract(sections)
    assert len(experience) == 3
    assert experience[0].job_title == "Software Engineering Intern"
    assert experience[0].company_name == "Contoso"
    assert {entry.company_name for entry in experience[1:]} == {"pyspiders", "MSquare automations"}
    assert set(experience[0].model_dump()) == {
        "company_name", "job_title", "employment_dates", "description", "additional_details"
    }


def test_personal_name_skips_page_markers_and_can_join_split_uppercase_name():
    text = "[PAGE 1]\nlinkedin.com\nSan Jose, California\nMADISON\nTAYLOR\nIT Intern"
    result = PersonalExtractor().extract(text, spacy.blank("en").make_doc(text))
    assert result.name == "Madison Taylor"


def test_education_joins_wrapped_degree_and_month_year_dates():
    sections = {
        "education": (
            "Bachelor of Science in\nInformation Technology\n"
            "University of Houston\nJan 2013 - Jan 2017"
        )
    }
    entry = EducationExtractor().extract(sections)[0]
    assert entry == (
        "Bachelor of Science in Information Technology University of Houston Jan 2013 - Jan 2017"
    )


def test_education_keeps_multiple_entries_separate_and_excludes_adjacent_work():
    sections = {
        "education": (
            "Bachelor of Science in Computer Science\n"
            "State University\n2015 - 2019\n"
            "Technology Project Volunteer\n01/2025 - 04/2025\n"
            "Master of Science in Data Science\n"
            "Example Institute\n2020 - 2022"
        )
    }
    entries = EducationExtractor().extract(sections)
    assert entries == [
        "Bachelor of Science in Computer Science State University 2015 - 2019",
        "Master of Science in Data Science Example Institute 2020 - 2022",
    ]


def test_experience_parses_company_title_dates_and_wrapped_responsibilities():
    text = """EXPERIENCE
• Helped organize technical workshops.
the continuation of a previous section.
Systems Analyst
Houston, TX
Sysco
Aug 2020 - Sep 2023
• Led a project that redesigned system architecture, reducing
processing time by 30%.
Information Technology Intern
Houston, TX
ExxonMobil
May 2017 - Jul 2020
• Assisted in data analysis and reported findings.
"""
    sections = SectionDetector().detect(text)
    result = ExperienceExtractor().extract(sections)

    assert len(result) == 2
    assert (result[0].job_title, result[0].company_name) == ("Systems Analyst", "Sysco")
    assert result[0].employment_dates == "Aug 2020 - Sep 2023"
    assert result[0].description == (
        "Led a project that redesigned system architecture, reducing processing time by 30%."
    )
    assert "Houston, TX" in result[0].additional_details
    assert (result[1].job_title, result[1].company_name) == (
        "Information Technology Intern", "ExxonMobil"
    )


def test_undated_work_record_uses_null_dates_without_inventing_values():
    result = ExperienceExtractor().extract({
        "experience": (
            "Backend Engineer | Example Technologies\n"
            "Developed and maintained internal services."
        )
    })
    assert len(result) == 1
    assert result[0].model_dump() == {
        "company_name": "Example Technologies",
        "job_title": "Backend Engineer",
        "employment_dates": None,
        "description": "Developed and maintained internal services.",
        "additional_details": None,
    }


def test_training_and_internship_entries_extract_company_and_title():
    result = ExperienceExtractor().extract({
        "training": (
            "• Python Full Stack Development with Data Science training at pyspiders:\n"
            "• Automation Using n8n and AI Tools at MSquare automations:"
        )
    })
    assert len(result) == 2
    assert result[0].job_title == "Python Full Stack Development with Data Science Training"
    assert result[0].company_name == "pyspiders"


def test_wrapped_sentence_ending_in_section_word_does_not_truncate_experience():
    text = """EXPERIENCE
Systems Analyst
Sysco
Aug 2020 - Sep 2023
• Completed training for users and improved their workflow
skills.
Information Technology Intern
ExxonMobil
May 2017 - Jul 2020
• Assisted with software updates.
EDUCATION
Bachelor of Science
"""
    sections = SectionDetector().detect(text)
    entries = ExperienceExtractor().extract(sections)
    assert len(entries) == 2
    assert entries[1].job_title == "Information Technology Intern"
    assert entries[1].company_name == "ExxonMobil"


def test_recognizes_qualification_and_underlined_experience_headings():
    text = """QUALIFICATION AND EDUCATION
2015
M.Sc. (Comp. Sci.)
Dr. BAM University, Aurangabad
I Class - 61%
2007
B.Sc. (Comp. Sci.)
Dr. BAM University, Aurangabad
II Class - 59%

Professional Experience_________________________________________________________________
Jobin International Group May 2023 – Present
Chief Technology Officer
◼ Led global technology operations.
"""
    sections = SectionDetector().detect(text)

    assert "education" in sections
    education = EducationExtractor().extract(sections)
    assert len(education) == 2
    assert "M.Sc. (Comp. Sci.)" in education[0]
    assert "B.Sc. (Comp. Sci.)" in education[1]

    assert "experience" in sections
    experience = ExperienceExtractor().extract(sections)
    assert len(experience) == 1


def test_professional_links_include_bare_domains_and_pdf_hyperlink_annotations(tmp_path):
    text_links = ProfessionalLinksExtractor().extract(
        "github.com/oliverdavis/etl-framework linkedin.com/in/janak"
    )
    assert text_links.github == ["https://github.com/oliverdavis/etl-framework"]
    assert text_links.linkedin == ["https://linkedin.com/in/janak"]

    path = tmp_path / "linked.pdf"
    document = pymupdf.open()
    page = document.new_page()
    page.insert_link({
        "kind": pymupdf.LINK_URI,
        "from": pymupdf.Rect(0, 0, 80, 20),
        "uri": "https://github.com/janak",
    })
    second_page = document.new_page()
    second_page.insert_text(pymupdf.Point(72, 72), "Second page content")
    second_page.insert_link({
        "kind": pymupdf.LINK_URI,
        "from": pymupdf.Rect(0, 0, 80, 20),
        "uri": "https://linkedin.com/in/janak",
    })
    document.save(path)
    document.close()

    extracted = PdfExtractor().extract(path)
    links = ProfessionalLinksExtractor().extract(
        extracted.text, extracted.metadata["hyperlinks"]
    )
    assert extracted.metadata["pages"] == 2
    assert "Second page content" in extracted.text
    assert links.github == ["https://github.com/janak"]
    assert links.linkedin == ["https://linkedin.com/in/janak"]


def test_cleaner_joins_hyphenated_line_wraps():
    assert clean_text("under-\nstanding the process") == "understanding the process"
