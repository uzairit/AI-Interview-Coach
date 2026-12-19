import re
from pathlib import Path

import fitz


class ResumeParseError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def validate_pdf_header(path: Path) -> None:
    with path.open("rb") as file:
        if file.read(5) != b"%PDF-":
            raise ResumeParseError("INVALID_PDF", "The file is not a valid PDF.")


def extract_pdf_text(path: Path) -> str:
    validate_pdf_header(path)
    try:
        with fitz.open(path) if isinstance(path, Path) else fitz.open(str(path)) as document:
            if document.is_encrypted:
                raise ResumeParseError("ENCRYPTED_PDF", "Encrypted PDFs are not supported.")
            pages = [page.get_text("text") for page in document]
    except fitz.FileDataError as exc:
        raise ResumeParseError("CORRUPT_PDF", "The PDF could not be read safely.") from exc

    text = "\n".join(pages)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    if len(text) < 100:
        raise ResumeParseError(
            "SCANNED_PDF_UNSUPPORTED",
            "We could not find enough text. This MVP does not support scanned PDFs or OCR.",
        )
    return text
