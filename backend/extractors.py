"""
Text extraction for the supported file types.

Each extractor takes the raw file bytes and returns plain text.
Supported: .txt, .md, .csv, .pdf, .docx, .pptx, .xlsx
"""
import io
import os

from pypdf import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation
from openpyxl import load_workbook

SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".pdf", ".docx", ".pptx", ".xlsx"}

# Old binary Office formats that these libraries cannot read.
LEGACY_FORMATS = {".doc": ".docx", ".ppt": ".pptx", ".xls": ".xlsx"}

# Limits for spreadsheets so one big sheet doesn't explode the prompt.
MAX_ROWS_PER_SHEET = 500
MAX_COLS = 30


class ExtractionError(Exception):
    """Raised with a user-friendly message when a file can't be read."""


def _extract_txt(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ExtractionError("Could not decode this text file.")


def _extract_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("This PDF could not be opened. It may be damaged.") from exc

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:
            raise ExtractionError("This PDF is password-protected.") from exc

    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"[Page {number}]\n{text}")

    if not pages:
        raise ExtractionError(
            "No text found in this PDF. It is probably a scanned image. "
            "Try a PDF with selectable text, or paste the text instead."
        )
    return "\n\n".join(pages)


def _extract_docx(data: bytes) -> str:
    try:
        document = DocxDocument(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("This Word file could not be opened.") from exc

    parts = [p.text for p in document.paragraphs if p.text.strip()]

    # Tables are not included in .paragraphs, so read them separately.
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))

    return "\n".join(parts)


def _extract_pptx(data: bytes) -> str:
    try:
        presentation = Presentation(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("This PowerPoint file could not be opened.") from exc

    slides = []
    for number, slide in enumerate(presentation.slides, start=1):
        lines = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    lines.append(text)
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    if any(cells):
                        lines.append(" | ".join(cells))
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                lines.append(f"(Speaker notes: {notes})")
        if lines:
            slides.append(f"[Slide {number}]\n" + "\n".join(lines))

    return "\n\n".join(slides)


def _extract_xlsx(data: bytes) -> str:
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise ExtractionError("This Excel file could not be opened.") from exc

    sheets = []
    for sheet in workbook.worksheets:
        rows = []
        cut_off = False
        for index, row in enumerate(sheet.iter_rows(values_only=True)):
            if index >= MAX_ROWS_PER_SHEET:
                cut_off = True
                break
            values = ["" if v is None else str(v) for v in row[:MAX_COLS]]
            if any(v.strip() for v in values):
                rows.append(" | ".join(values))
        if rows:
            header = f"[Sheet: {sheet.title}]"
            if cut_off:
                header += f" (only the first {MAX_ROWS_PER_SHEET} rows were read)"
            sheets.append(header + "\n" + "\n".join(rows))
    workbook.close()
    return "\n\n".join(sheets)


EXTRACTORS = {
    ".txt": _extract_txt,
    ".md": _extract_txt,
    ".csv": _extract_txt,
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
    ".pptx": _extract_pptx,
    ".xlsx": _extract_xlsx,
}


def extract_text(filename: str, data: bytes) -> str:
    """Return the plain text of an uploaded file, or raise ExtractionError."""
    extension = os.path.splitext(filename or "")[1].lower()

    if extension in LEGACY_FORMATS:
        raise ExtractionError(
            f"Old {extension} files are not supported. Please save it as "
            f"{LEGACY_FORMATS[extension]} and upload again."
        )
    if extension not in EXTRACTORS:
        raise ExtractionError(
            "Unsupported file type. Please upload a .txt, .pdf, .docx, .pptx or .xlsx file."
        )

    text = EXTRACTORS[extension](data).strip()
    if not text:
        raise ExtractionError("This file does not contain any readable text.")
    return text
