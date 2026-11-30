import re
import os

import phonenumbers

from src.resume_parser.models.resume import PersonalInformation


EMAIL_PATTERN = re.compile(r"(?<![\w.-])[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?![\w.-])")
PAGE_MARKER = re.compile(r"^\[?page\s+\d+\]?$", re.I)
SECTION_HEADINGS = {
    "education", "experience", "work experience", "skills", "technical skills",
    "projects", "summary", "professional summary", "career objective",
    "certifications", "training and internship", "training / internship",
}
ROLE_WORDS = re.compile(
    r"\b(intern|engineer|developer|analyst|architect|manager|consultant|"
    r"specialist|administrator|designer|officer|assistant|coordinator|"
    r"technician|volunteer|organizer|organiser|support|enthusiast|"
    r"scientist|expert|technologist|accountant|educator|student)\b",
    re.I,
)
NAME_LINE = re.compile(r"^[A-Za-z][A-Za-z.'’-]*(?:\s+[A-Za-z][A-Za-z.'’-]*){1,4}$")


class PersonalExtractor:
    def extract(self, text: str, doc) -> PersonalInformation:
        email = EMAIL_PATTERN.search(text)
        phones = self._extract_phones(text)
        name = self._name_from_entities(doc) or self._name_from_layout(text)
        address = self._address_from_layout(text)
        return PersonalInformation(
            name=name,
            email=email.group(0) if email else None,
            address=address,
            phone=phones,
        )

    def _address_from_layout(self, text: str) -> str | None:
        address_lines = []
        address_label = re.compile(
            r"^\s*(?:(?:present|current|permanent|home)\s+)?address\s*:\s*(.+)$",
            re.I,
        )
        for line in text.splitlines():
            match = address_label.match(line)
            if match:
                address_lines.append(match.group(1).strip())

        if address_lines:
            return address_lines[0]

        location_pattern = re.compile(
            r"^[A-Za-z][A-Za-z .'-]+,\s*[A-Za-z][A-Za-z .'-]+(?:,\s*[A-Z]{2,3})?$"
        )
        for line in text.splitlines()[:5]:
            separator_parts = re.split(r"\s+[—|]\s+", line)
            for candidate in reversed(separator_parts):
                candidate = candidate.strip(" ,")
                if location_pattern.fullmatch(candidate):
                    return candidate

        location_pattern = re.compile(
            r"^[A-Za-z][A-Za-z .'-]+,\s*[A-Za-z][A-Za-z .'-]+(?:,\s*[A-Z]{2,3})?$"
        )
        excluded_location_words = {
            "graduate", "foundation", "development", "automation", "integration",
            "summary", "experience", "skills", "projects",
        }
        for index, line in enumerate(text.splitlines()[:5]):
            match = re.search(r"\b(?:address|location)\b\s*:", line, re.I)
            if match:
                value = re.split(r"\b(?:address|location)\b\s*:", line, maxsplit=1, flags=re.I)[-1].strip()
                if value:
                    return value
            candidate = line.strip(" ,")
            words = set(re.findall(r"[A-Za-z]+", candidate.casefold()))
            if (
                location_pattern.fullmatch(candidate)
                and not EMAIL_PATTERN.search(candidate)
                and not words.intersection(excluded_location_words)
            ):
                return candidate
        return None

    def _name_from_entities(self, doc) -> str | None:
        for entity in getattr(doc, "ents", ()):
            if entity.label_ == "PERSON" and 1 < len(entity.text.split()) <= 5:
                return entity.text.strip()
        return None

    def _name_from_layout(self, text: str) -> str | None:
        lines = []
        for line in text.splitlines():
            candidate = line.strip()
            if not candidate or PAGE_MARKER.fullmatch(candidate):
                continue
            lines.append(candidate)
            if len(lines) == 12:
                break

        for line in lines:
            if (
                line.casefold() in SECTION_HEADINGS
                or not NAME_LINE.fullmatch(line)
                or ROLE_WORDS.search(line)
            ):
                continue
            return line.title() if line.isupper() else line

        for index in range(len(lines) - 1):
            first, second = lines[index:index + 2]
            if (
                first.isupper()
                and second.isupper()
                and re.fullmatch(r"[A-Z][A-Z.'’-]*", first)
                and re.fullmatch(r"[A-Z][A-Z.'’-]*", second)
                and first.casefold() not in SECTION_HEADINGS
                and second.casefold() not in SECTION_HEADINGS
            ):
                return f"{first.title()} {second.title()}"
        return None

    def _extract_phones(self, text: str) -> list[str]:
        results = []
        region = os.getenv("RESUME_PARSER_PHONE_REGION", "IN")
        for match in phonenumbers.PhoneNumberMatcher(text, region):
            if phonenumbers.is_possible_number(match.number):
                results.append(phonenumbers.format_number(match.number, phonenumbers.PhoneNumberFormat.INTERNATIONAL))
        return list(dict.fromkeys(results))
