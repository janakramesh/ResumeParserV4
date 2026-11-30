import re

from src.resume_parser.models.resume import ProfessionalLinks


GITHUB_PATTERN = re.compile(
    r"(?<![\w.-])(?:https?://)?(?:www\.)?github\.com/"
    r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",
    re.I,
)
LINKEDIN_PATTERN = re.compile(
    r"(?<![\w.-])(?:https?://)?(?:www\.)?(?:[a-z]{2}\.)?linkedin\.com/"
    r"(?:in|pub)/[A-Za-z0-9_%\-./]+",
    re.I,
)


class ProfessionalLinksExtractor:
    def extract(self, text: str, hyperlinks: list[str] | None = None) -> ProfessionalLinks:
        sources = [text, *(hyperlinks or [])]
        content = "\n".join(sources)
        github = self._extract(GITHUB_PATTERN, content)
        linkedin = self._extract(LINKEDIN_PATTERN, content)
        return ProfessionalLinks(github=github, linkedin=linkedin)

    @staticmethod
    def _extract(pattern: re.Pattern, text: str) -> list[str]:
        links = (match.rstrip(".,);]") for match in pattern.findall(text))
        return list(dict.fromkeys(
            link if link.lower().startswith(("http://", "https://")) else f"https://{link}"
            for link in links
        ))
