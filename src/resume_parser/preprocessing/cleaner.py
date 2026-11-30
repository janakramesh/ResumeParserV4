import re


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = []
    previous = None
    for line in text.splitlines():
        line = line.strip()
        if line and line != previous:
            lines.append(line)
            previous = line
    return "\n".join(lines)
