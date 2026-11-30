import re

from src.resume_parser.models.resume import ExperienceEntry


MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
DATE = rf"(?:{MONTH}\s+\d{{4}}|(?:\d{{1,2}}/){{1,2}}\d{{4}}|\d{{4}})"
DATE_RANGE = re.compile(
    rf"(?P<start>{DATE})\s*(?:-|–|—|to)\s*"
    rf"(?P<end>present|current|{DATE})",
    re.I,
)
BULLET = re.compile(r"^\s*(?:[•●▪◦*-]\s*)+")
LOCATION_LINE = re.compile(
    r"^[A-Z][A-Za-z .'-]+,\s*(?:[A-Z]{2}|[A-Z][a-z]+)$"
)
ROLE_WORDS = re.compile(
    r"\b(engineer|developer|analyst|architect|manager|consultant|intern|"
    r"trainee|specialist|administrator|designer|officer|assistant|"
    r"coordinator|technician|volunteer|customer service|deliverer|"
    r"teacher|instructor|trainer|organizer|organiser|cashier|associate|"
    r"representative|support|scientist|technologist|accountant|"
    r"supervisor|director|lead|executive|operator)\b",
    re.I,
)
DESCRIPTION_START = re.compile(
    r"^(?:assisted|developed|implemented|led|managed|worked|collaborated|"
    r"designed|created|provided|supported|coordinated|responsible|"
    r"participated|utilized|utilised|improved|increased|reduced|"
    r"achieved|helped|built|contributed|performed|delivered|automated|"
    r"conducted|trained|organized|organised|executed|analyzed|analysed|"
    r"enhanced|maintained|spearheaded|oversaw|facilitated|resolved|"
    r"ensured|handled|served|assisted)\b",
    re.I,
)
DETAIL_PREFIX = re.compile(
    r"^\s*(?:location|employment type|work mode|technologies|technology|"
    r"tech stack|tools|environment|achievements?|awards?)\s*:",
    re.I,
)
TYPE_TERMS = re.compile(r"\b(full[- ]time|part[- ]time|contract|temporary|remote|hybrid|on[- ]site)\b", re.I)
TITLE_LABEL = re.compile(r"^\s*(?:job\s*)?title\s*:\s*(.+)$", re.I)
COMPANY_LABEL = re.compile(r"^\s*(?:company|employer|organization|organisation)\s*:\s*(.+)$", re.I)


class ExperienceExtractor:
    def extract(self, sections: dict[str, str], doc=None) -> list[ExperienceEntry]:
        organization_names = {
            entity.text.strip()
            for entity in getattr(doc, "ents", ())
            if entity.label_ in {"ORG", "ORGANIZATION"}
        }
        entries = self._extract_section(
            sections.get("experience", ""), organization_names
        )
        entries.extend(self._extract_section(
            sections.get("training", ""),
            organization_names,
            internships_only=True,
        ))
        return self._deduplicate(entries)

    def _extract_section(
        self,
        text: str,
        organization_names: set[str],
        internships_only: bool = False,
    ) -> list[ExperienceEntry]:
        lines = [line.strip() for line in text.splitlines()]
        training_entries = []
        if internships_only:
            for line in lines:
                content = BULLET.sub("", line).strip()
                at_match = re.search(r"\s+at\s+", content, re.I)
                if at_match:
                    title = content[:at_match.start()].strip().rstrip(":")
                    company = content[at_match.end():].strip().rstrip(":")
                    title = re.sub(r"\btraining\b\s*$", "", title, flags=re.I).strip().rstrip(":")
                    title = f"{title} Training"
                    training_entries.append(ExperienceEntry(
                        company_name=company,
                        job_title=title,
                        employment_dates=None,
                        description=None,
                        additional_details=None,
                    ))
        date_indexes = [
            index for index, line in enumerate(lines)
            if DATE_RANGE.search(line)
            and not BULLET.match(line)
            and not DESCRIPTION_START.match(line)
        ]
        dated, occupied = self._dated_entries(lines, date_indexes, organization_names)
        undated = self._undated_entries(
            lines, date_indexes, occupied, organization_names
        )
        entries = dated + undated + training_entries
        if internships_only:
            entries = [
                entry for entry in entries
                if entry.job_title and re.search(
                    r"\b(?:intern(?:ship)?|training)\b",
                    entry.job_title,
                    re.I,
                )
            ]
        return entries

    def _dated_entries(
        self,
        lines: list[str],
        date_indexes: list[int],
        organization_names: set[str],
    ) -> tuple[list[ExperienceEntry], set[int]]:
        if not date_indexes:
            return [], set()

        headers = []
        for date_index in date_indexes:
            match = DATE_RANGE.search(lines[date_index])
            if match is None:
                continue
            prefix = lines[date_index][:match.start()].strip(" |,-")
            suffix = lines[date_index][match.end():].strip(" |,-")
            preceding = self._preceding_header(lines, date_index)
            if prefix:
                preceding.append(prefix)
            headers.append((date_index, match, preceding, suffix))

        entries = []
        occupied: set[int] = set()
        for position, (date_index, date_match, header_lines, suffix) in enumerate(headers):
            next_header_start = (
                self._preceding_header_start(lines, headers[position + 1][0])
                if position + 1 < len(headers)
                else len(lines)
            )
            body_end = max(date_index + 1, next_header_start)
            following_lines = lines[date_index + 1:body_end]
            suffix_is_detail = bool(
                suffix
                and (
                    LOCATION_LINE.fullmatch(suffix)
                    or DETAIL_PREFIX.match(suffix)
                    or TYPE_TERMS.search(suffix)
                )
            )
            if suffix and not suffix_is_detail and not ROLE_WORDS.search(suffix):
                following_lines.insert(0, suffix)
            body_start = self._first_body_line(following_lines)
            post_date_header = following_lines[:body_start] if body_start is not None else following_lines
            body_lines = following_lines[body_start:] if body_start is not None else []
            if suffix and ROLE_WORDS.search(suffix) and not DESCRIPTION_START.match(suffix):
                post_date_header.append(suffix)
            header = self._parse_header(
                header_lines + post_date_header,
                organization_names,
            )
            details = self._additional_details(
                header_lines + post_date_header + ([suffix] if suffix_is_detail else [])
            )
            description_lines, body_details = self._parse_description(body_lines)
            details.extend(body_details)

            title = header[0]
            if (
                title
                and re.search(r"\b(training|course|certification|certificate)\b", title, re.I)
                and not ROLE_WORDS.search(title)
            ):
                continue
            entry = ExperienceEntry(
                company_name=header[1],
                job_title=title,
                employment_dates=date_match.group(0).strip(),
                description="\n".join(description_lines) or None,
                additional_details="\n".join(dict.fromkeys(details)) or None,
            )
            if entry.company_name or entry.job_title or entry.description or entry.additional_details:
                entries.append(entry)
                occupied.update(range(date_index, body_end))
                occupied.update(range(max(0, date_index - 4), date_index))
        return entries, occupied

    @staticmethod
    def _preceding_header(lines: list[str], date_index: int) -> list[str]:
        start = ExperienceExtractor._preceding_header_start(lines, date_index)
        return [line for line in lines[start:date_index] if line]

    @staticmethod
    def _preceding_header_start(lines: list[str], date_index: int) -> int:
        start = date_index
        while start > 0 and date_index - start < 4:
            candidate = lines[start - 1]
            if not candidate or BULLET.match(candidate) or DATE_RANGE.search(candidate):
                break
            if len(candidate) > 100 or DESCRIPTION_START.match(candidate):
                break
            if candidate[0].islower() and (
                len(candidate) > 25 or re.search(r"[.!?%]$", candidate)
            ):
                break
            start -= 1
        return start

    @staticmethod
    def _first_body_line(lines: list[str]) -> int | None:
        for index, line in enumerate(lines):
            content = BULLET.sub("", line).strip()
            if BULLET.match(line) or DESCRIPTION_START.match(content) or re.match(r"^(?:I |My )", content, re.I):
                return index
        return None

    @staticmethod
    def _parse_header(
        lines: list[str],
        organization_names: set[str],
    ) -> tuple[str | None, str | None]:
        candidates = [line.strip(" \t|,-") for line in lines if line.strip()]
        title: str | None = None
        company: str | None = None
        unlabeled = []
        for line in candidates:
            for field in re.split(r"\s*[|\t]\s*", line):
                title_match = TITLE_LABEL.match(field)
                company_match = COMPANY_LABEL.match(field)
                if title_match:
                    title = title_match.group(1).strip()
                elif company_match:
                    company = company_match.group(1).strip()
                else:
                    unlabeled.append(field.strip())

        fields = [
            field.strip()
            for field in unlabeled
            if field
            and not LOCATION_LINE.fullmatch(field)
            and not DETAIL_PREFIX.match(field)
            and not TYPE_TERMS.search(field)
        ]
        if len(fields) == 1 and not title and not company:
            at_match = re.search(r"\s+at\s+", fields[0], re.I)
            if at_match:
                title = fields[0][:at_match.start()].strip()
                company = fields[0][at_match.end():].strip()

        if fields:
            role_index = next(
                (index for index, field in enumerate(fields) if ROLE_WORDS.search(field)),
                None,
            )
            if title is None and role_index is not None:
                title = fields[role_index]
            elif title is None and len(fields) >= 2:
                title = fields[0]

            remaining = [
                field for index, field in enumerate(fields)
                if index != role_index and field != title
            ]
            organization_field = next(
                (
                    field for field in remaining
                    if any(field.casefold() == name.casefold() for name in organization_names)
                ),
                None,
            )
            if company is None:
                company = organization_field or (remaining[-1] if remaining else None)

        return title, company

    @staticmethod
    def _parse_description(lines: list[str]) -> tuple[list[str], list[str]]:
        descriptions: list[str] = []
        details: list[str] = []
        for line in lines:
            content = BULLET.sub("", line).strip(" \t-")
            if not content:
                continue
            if LOCATION_LINE.fullmatch(content) or DETAIL_PREFIX.match(content) or TYPE_TERMS.search(content):
                details.append(content)
                continue
            if descriptions and not BULLET.match(line):
                previous = descriptions[-1]
                if (
                    content[:1].islower()
                    or previous.endswith(("-", ",", ";", ":"))
                    or not re.search(r"[.!?]$", previous)
                ):
                    descriptions[-1] = f"{previous} {content}"
                    continue
            descriptions.append(content)
        return descriptions, details

    @staticmethod
    def _additional_details(lines: list[str]) -> list[str]:
        details = []
        for line in lines:
            content = BULLET.sub("", line).strip(" \t|,-")
            if (
                content
                and (
                    LOCATION_LINE.fullmatch(content)
                    or DETAIL_PREFIX.match(content)
                    or TYPE_TERMS.search(content)
                )
            ):
                details.append(content)
        return details

    def _undated_entries(
        self,
        lines: list[str],
        date_indexes: list[int],
        occupied: set[int],
        organization_names: set[str],
    ) -> list[ExperienceEntry]:
        candidates = [
            index for index, line in enumerate(lines)
            if index not in occupied
            and not any(abs(index - date_index) <= 4 for date_index in date_indexes)
            and not BULLET.match(line)
            and not DESCRIPTION_START.match(line)
            and not re.search(r"[.!?]$", line)
            and ROLE_WORDS.search(line)
            and (
                not re.search(r"\b(training|course|certification|certificate)\b", line, re.I)
                or ROLE_WORDS.search(line)
            )
        ]
        entries = []
        for position, title_index in enumerate(candidates):
            next_candidate = candidates[position + 1] if position + 1 < len(candidates) else len(lines)
            boundary_candidates = [
                index for index in date_indexes if index > title_index
            ]
            end = min([next_candidate, *boundary_candidates], default=next_candidate)
            block = lines[title_index:end]
            body_start = next(
                (
                    index for index, line in enumerate(block[1:], start=1)
                    if BULLET.match(line) or DESCRIPTION_START.match(line)
                ),
                len(block),
            )
            header_lines = block[:body_start]
            title, company = self._parse_header(header_lines, organization_names)

            if not title:
                continue
            if (
                re.search(r"\b(training|course|certification|certificate)\b", title, re.I)
                and not ROLE_WORDS.search(title)
            ):
                continue
            description_lines, body_details = self._parse_description(block[body_start:])
            details = self._additional_details(header_lines) + body_details
            entry = ExperienceEntry(
                company_name=company,
                job_title=title,
                description="\n".join(description_lines) or None,
                additional_details="\n".join(dict.fromkeys(details)) or None,
            )
            if entry.company_name or entry.job_title or entry.description or entry.additional_details:
                entries.append(entry)
        return entries

    @staticmethod
    def _deduplicate(entries: list[ExperienceEntry]) -> list[ExperienceEntry]:
        unique = []
        seen = set()
        for entry in entries:
            key = tuple(
                (getattr(entry, field) or "").strip().casefold()
                for field in (
                    "company_name", "job_title", "employment_dates",
                    "description", "additional_details",
                )
            )
            if key not in seen:
                seen.add(key)
                unique.append(entry)
        return unique
