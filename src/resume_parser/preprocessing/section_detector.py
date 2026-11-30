import re


SECTION_NAMES = {
    "education": {
        "education", "academic", "academic background", "academic qualifications",
        "academics", "educational qualification", "education qualification",
        "qualification", "qualifications", "qualification and education",
        "qualification education",
    },
    "experience": {
        "experience", "work experience", "employment", "work history",
        "professional experience", "internship", "internships",
        "internship experience",
        "volunteering", "volunteer experience", "leadership roles",
    },
    "training": {
        "training", "trainings", "training internship", "training internships",
        "training and internship", "training and internships", "internship training",
        "internships training",
    },
    "skills": {
        "skills", "technical skills", "key skills", "core skills", "professional skills",
        "soft skills", "sales skills", "marketing skills", "hr skills",
        "technologies", "technical skills tools", "skills and technologies",
        "skill set", "technical expertise", "competencies", "core competencies",
        "key competencies", "areas of expertise",
    },
    "projects": {"projects", "project experience", "academic projects", "selected projects"},
    "certifications": {"certifications", "licenses", "courses", "training courses"},
    "summary": {
        "summary", "profile", "objective", "career objective", "professional summary",
        "about me",
    },
}
BOUNDARY_HEADINGS = {
    "languages", "language", "key achievements", "achievements", "interests",
    "interests hobbies", "hobbies", "references", "awards", "honors", "honours",
    "publications", "additional information", "personal details", "contact",
    "availability",
}


class SectionDetector:
    def detect(self, text: str) -> dict[str, str]:
        headings: list[tuple[int, str | None, int]] = []
        for match in re.finditer(r"(?m)^([^:\n]{2,100})\s*:?[ \t]*$", text):
            raw_heading = re.sub(r"[\s_]+$", "", match.group(1)).strip()
            raw_heading = re.sub(r"_+", " ", raw_heading)
            if raw_heading.endswith((".", ",", ";", "!", "?")):
                continue
            heading = re.sub(r"\s+", " ", raw_heading).lower()
            heading = re.sub(r"[^a-z0-9 ]", " ", heading)
            heading = re.sub(r"\s+", " ", heading).strip()
            section_name = next(
                (name for name, aliases in SECTION_NAMES.items() if heading in aliases),
                None,
            )
            if section_name or heading in BOUNDARY_HEADINGS:
                headings.append((match.start(), section_name, match.end()))

        sections: dict[str, str] = {}
        for index, (_, section_name, heading_end) in enumerate(headings):
            if section_name is None:
                continue
            end = headings[index + 1][0] if index + 1 < len(headings) else len(text)
            content = text[heading_end:end].strip()
            if content:
                sections[section_name] = "\n".join(
                    part for part in (sections.get(section_name), content) if part
                )
        return sections
