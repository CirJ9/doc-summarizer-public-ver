import pytest

import extractors
from extractors import ExtractionError, extract_text

from conftest import make_blank_pdf, make_docx, make_pptx, make_text_pdf, make_xlsx


def test_txt_utf8():
    assert extract_text("notes.txt", "Hello world, café".encode("utf-8")) == "Hello world, café"


def test_txt_utf8_with_bom():
    assert extract_text("notes.txt", "﻿Hello".encode("utf-8")) == "Hello"


def test_txt_cp1252_fallback():
    # 0x93/0x94 are curly quotes in Windows-1252 and invalid as UTF-8
    assert "Quoted" in extract_text("win.txt", b"\x93Quoted\x94 text")


@pytest.mark.parametrize("name", ["readme.md", "data.csv", "UPPER.TXT"])
def test_other_text_extensions(name):
    assert extract_text(name, b"a,b,c\n1,2,3") == "a,b,c\n1,2,3"


def test_pdf_with_text():
    text = extract_text("report.pdf", make_text_pdf(["Quarterly report", "Revenue grew 12%"]))
    assert text.startswith("[Page 1]")
    assert "Quarterly report" in text
    assert "Revenue grew 12%" in text


def test_pdf_without_text_gives_scanned_hint():
    with pytest.raises(ExtractionError, match="No text found"):
        extract_text("scan.pdf", make_blank_pdf())


def test_damaged_pdf():
    with pytest.raises(ExtractionError, match="could not be opened"):
        extract_text("broken.pdf", b"this is not a pdf")


def test_docx_paragraphs_and_tables():
    data = make_docx(["Intro paragraph", "", "Second paragraph"], table=[["Name", "Score"], ["Ana", "95"]])
    text = extract_text("essay.docx", data)
    assert "Intro paragraph" in text
    assert "Second paragraph" in text
    assert "Name | Score" in text
    assert "Ana | 95" in text


def test_damaged_docx():
    with pytest.raises(ExtractionError, match="Word file"):
        extract_text("broken.docx", b"nope")


def test_pptx_slides_and_notes():
    data = make_pptx([("Welcome", "Agenda for today"), ("Results", "We won")], notes=["Say hi", None])
    text = extract_text("deck.pptx", data)
    assert "[Slide 1]" in text and "[Slide 2]" in text
    assert "Agenda for today" in text
    assert "(Speaker notes: Say hi)" in text
    assert text.index("Welcome") < text.index("Results")


def test_xlsx_sheets():
    data = make_xlsx({"Grades": [["Name", "Score"], ["Ana", 95], [None, None]], "Empty": []})
    text = extract_text("grades.xlsx", data)
    assert "[Sheet: Grades]" in text
    assert "Ana | 95" in text
    assert "Empty" not in text  # empty sheets are skipped


def test_xlsx_row_limit(monkeypatch):
    monkeypatch.setattr(extractors, "MAX_ROWS_PER_SHEET", 3)
    data = make_xlsx({"Big": [[i] for i in range(10)]})
    text = extract_text("big.xlsx", data)
    assert "only the first 3 rows" in text
    assert "9" not in text.split("\n", 1)[1]


@pytest.mark.parametrize("ext,new", [(".doc", ".docx"), (".ppt", ".pptx"), (".xls", ".xlsx")])
def test_legacy_formats_explained(ext, new):
    with pytest.raises(ExtractionError, match=f"save it as {new}"):
        extract_text(f"old{ext}", b"whatever")


@pytest.mark.parametrize("name", ["photo.png", "archive.zip", "noextension"])
def test_unsupported(name):
    with pytest.raises(ExtractionError, match="Unsupported file type"):
        extract_text(name, b"x")


def test_empty_file():
    with pytest.raises(ExtractionError, match="does not contain any readable text"):
        extract_text("empty.txt", b"   \n  ")
