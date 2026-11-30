import re


DEGREE_PATTERN = re.compile(
    r"\b(?:bachelor(?:'s)?|master(?:'s)?|b\.?\s?tech|m\.?\s?tech|"
    r"b\.?\s?sc|m\.?\s?sc|b\.?\s?e|m\.?\s?e|b\.?\s?com|m\.?\s?com|"
    r"mba|ph\.?\s?d|doctor(?:ate)?|associate(?:'s)?|hsc|ssc|"
    r"higher secondary|secondary school)\b",
    re.I,
)
DATE_OR_YEAR = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+|"
    r"(?:\d{1,2}/){1,2})?(?:19|20)\d{2}",
    re.I,
)
INSTITUTION_PATTERN = re.compile(r"\b(university|college|institute|school|academy)\b", re.I)
LOCATION_PATTERN = re.compile(r"^[A-Z][A-Za-z .'-]+,\s*(?:[A-Z]{2}|[A-Z][a-z]+)$")


class EducationExtractor:
    def extract(self, sections: dict[str, str], doc=None) -> list[str]:
        text = sections.get("education", "")
        lines = [
            re.sub(r"^[\s•●▪◦*\-]+", "", line).strip()
            for line in text.splitlines()
            if line.strip()
        ]
        if not lines:
            return []

        entity_terms = {
            entity.text.casefold()
            for entity in getattr(doc, "ents", ())
            if entity.label_ == "DEGREE"
        }
        degree_indexes = [
            index for index, line in enumerate(lines)
            if DEGREE_PATTERN.search(line)
            or any(term in line.casefold() for term in entity_terms)
        ]
        if not degree_indexes:
            return [" ".join(lines)]

        entries = []
        for index, degree_index in enumerate(degree_indexes):
            end = degree_indexes[index + 1] if index + 1 < len(degree_indexes) else len(lines)
            record = lines[degree_index:end]
            collected = record[:1]
            institution_seen = bool(INSTITUTION_PATTERN.search(record[0]))
            trailing_preposition = bool(re.search(r"\b(?:in|of|and|at|with)$", record[0], re.I))

            for line in record[1:]:
                if DATE_OR_YEAR.search(line) or LOCATION_PATTERN.fullmatch(line):
                    collected.append(line)
                    continue
                if INSTITUTION_PATTERN.search(line):
                    collected.append(line)
                    institution_seen = True
                    trailing_preposition = False
                    continue
                if trailing_preposition or (not institution_seen and len(collected) == 1):
                    collected.append(line)
                    trailing_preposition = bool(re.search(r"\b(?:in|of|and|at|with)$", line, re.I))
                    continue
                break

            prefix = lines[:degree_index] if index == 0 else []
            entry = " ".join([*prefix, *collected])
            if entry:
                entries.append(entry)
        return entries
