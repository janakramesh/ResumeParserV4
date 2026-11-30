from src.resume_parser.fields.professional_links import ProfessionalLinksExtractor
from src.resume_parser.fields.skills import SkillsExtractor


def test_extract_skills_and_links():
    text = "Python, Django, PostgreSQL, Docker, Git, recruiting, Salesforce, SEO, Google Analytics"
    skills = SkillsExtractor().extract({"skills": text})
    links = ProfessionalLinksExtractor().extract(
        text + "\nhttps://github.com/ananya\nhttps://linkedin.com/in/ananya"
    )
    assert skills == text
    assert all(term in skills for term in ("Python", "recruiting", "Salesforce", "SEO"))
    assert links.github == ["https://github.com/ananya"]
    assert links.linkedin == ["https://linkedin.com/in/ananya"]
