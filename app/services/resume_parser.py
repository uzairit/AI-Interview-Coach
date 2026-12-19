import re
from pathlib import Path

import fitz


class ResumeParseError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def validate_pdf_header(source: Path | bytes) -> None:
    if isinstance(source, bytes):
        header = source[:5]
    else:
        with source.open("rb") as file:
            header = file.read(5)
    if header != b"%PDF-":
        raise ResumeParseError("INVALID_PDF", "The file is not a valid PDF.")


def extract_pdf_text(source: Path | bytes) -> str:
    validate_pdf_header(source)
    try:
        document_context = (
            fitz.open(stream=source, filetype="pdf")
            if isinstance(source, bytes)
            else fitz.open(source)
        )
        with document_context as document:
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
