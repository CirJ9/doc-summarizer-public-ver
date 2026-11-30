"""Shared test setup. Run from the backend folder with:  python -m pytest"""
import io
import os
import sys

import pytest

# Make `import app`, `import llm` ... work no matter where pytest is started from.
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

# Safe defaults so importing the app never needs real secrets.
os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")
os.environ.setdefault("FIREBASE_PROJECT_ID", "test-project")

import app as app_module  # noqa: E402
import auth  # noqa: E402
import llm  # noqa: E402

FAKE_ANALYSIS = {
    "title": "Photosynthesis Basics",
    "summary": "Plants turn light into chemical energy.",
    "takeaways": ["Light is absorbed by chlorophyll.", "Oxygen is released."],
    "questions": ["What absorbs light?", "What gas is released?", "Where does it happen?"],
}


@pytest.fixture
def client(monkeypatch):
    """Flask test client with auth switched off and the Gemini calls faked."""
    monkeypatch.setattr(auth, "AUTH_DISABLED", True)
    monkeypatch.setattr(app_module, "ALLOWED_ORIGINS", {"http://localhost:5173"})
    monkeypatch.setattr(llm, "analyze_document", lambda text: dict(FAKE_ANALYSIS))
    monkeypatch.setattr(llm, "answer_question", lambda text, q, history: f"Answer to: {q}")
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


@pytest.fixture
def secured_client(monkeypatch):
    """Flask test client with auth switched ON (the real production setting)."""
    monkeypatch.setattr(auth, "AUTH_DISABLED", False)
    monkeypatch.setattr(llm, "analyze_document", lambda text: dict(FAKE_ANALYSIS))
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


# ---------------------------------------------------------------------------
# Small sample files built in memory
# ---------------------------------------------------------------------------
def make_docx(paragraphs, table=None) -> bytes:
    from docx import Document

    d = Document()
    for p in paragraphs:
        d.add_paragraph(p)
    if table:
        t = d.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, val in enumerate(row):
                t.cell(r, c).text = val
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pptx(slides, notes=None) -> bytes:
    from pptx import Presentation

    prs = Presentation()
    for i, (title, body) in enumerate(slides):
        s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = title
        s.placeholders[1].text = body
        if notes and i < len(notes) and notes[i]:
            s.notes_slide.notes_text_frame.text = notes[i]
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def make_xlsx(sheets) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_text_pdf(lines) -> bytes:
    """A tiny valid one-page PDF with real (selectable) text."""
    stream = "BT /F1 12 Tf 72 720 Td 14 TL " + " ".join(
        "(" + line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") '" for line in lines
    ) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def make_blank_pdf() -> bytes:
    """A PDF with no text at all (like a scanned image)."""
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()
