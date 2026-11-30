import re


class SkillsExtractor:
    def extract(self, sections: dict[str, str]) -> str:
        content = sections.get("skills", "")
        content = re.sub(r"(?m)^\s*[•●▪◦*-]\s*", "", content)
        return re.sub(r"\s+", " ", content).strip(" \t,;")
