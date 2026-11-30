from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def scan_supported_files(folder: Path) -> list[Path]:
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f"Resume folder not found: {folder}")
    return sorted(
        path for path in folder.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )