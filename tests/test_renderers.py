from datetime import datetime

import pytest
from bs4 import BeautifulSoup
from docx import Document
from openpyxl import load_workbook
from PIL import Image

from table_document_styler import convert
from table_document_styler.core.style_engine import list_styles
from table_document_styler.preview import preview


def test_docx_crlf_uses_one_break_in_cells_and_prose(tmp_path):
    source = tmp_path / "in.csv"
    source.write_bytes('Name,Note\r\nMuñoz,"Uno\r\nDos"\r\n'.encode("utf-8"))
    output = tmp_path / "out.docx"
    convert(source, output, document={"introduction": "A\r\nB"})
    doc = Document(output)
    assert doc.paragraphs[0].text == "A\nB"
    assert doc.tables[0].cell(1, 1).text == "Uno\nDos"


def test_xlsx_multiple_images_keep_distinct_rows(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text("ID\n001\n", encoding="utf-8")
    image = tmp_path / "image.png"
    Image.new("RGB", (80, 40)).save(image)
    output = tmp_path / "out.xlsx"
    convert(
        source,
        output,
        document={
            "header": {"logo": str(image)},
            "sections": [
                {
                    "blocks": [
                        {"image": str(image)},
                        {"image": str(image)},
                        {"page_break": True},
                        {"paragraph": "After images"},
                    ]
                }
            ],
        },
    )
    book = load_workbook(output)
    try:
        sheet = book["Document"]
        assert [picture.anchor._from.row for picture in sheet._images] == [0, 1, 2]
        assert sheet.row_breaks.brk[0].id == 3
        assert sheet["A4"].value == "After images"
    finally:
        book.close()


@pytest.mark.parametrize("style", list_styles())
@pytest.mark.parametrize("ext", ["html", "docx", "xlsx", "pdf"])
def test_all_themes_with_real_renderers(tmp_path, style, ext):
    if ext == "pdf":
        pytest.importorskip("weasyprint")
        pytest.importorskip("pypdf")
    output = tmp_path / f"{style}.{ext}"
    assert preview(output, style)["format"] == ext
    if ext == "html":
        table = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser").table
        assert len(table.select("tr[data-row]")) == 7
        assert table.select_one("th[scope=colgroup]").text.strip() == "Projects"
    elif ext == "docx":
        doc = Document(output)
        assert len(doc.tables) == 1
        assert doc.tables[0].cell(3, 0).text == "0012"
        assert doc.tables[0].rows[0]._tr.xpath(".//w:tblHeader")
    elif ext == "xlsx":
        book = load_workbook(output)
        sheet = book["Project register"]
        assert sheet["A4"].value == "0012"
        assert isinstance(sheet["C4"].value, datetime)
        assert sheet["E4"].value == 1280.5 and "USD" in sheet["E4"].number_format
        assert len(sheet.conditional_formatting) > 0
        book.close()
    else:
        from pypdf import PdfReader

        reader = PdfReader(output)
        assert len(reader.pages) == 1
        extracted = reader.pages[0].extract_text()
        assert all(token in extracted for token in ("0012", "Subtotal".lower(), "Cañada"))


def test_catalog_contains_same_record_set(tmp_path):
    output = tmp_path / "catalog.html"
    assert preview(output, "all")["tables"] == 10
    source = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
    assert len(source.select("article")) == 10
    assert len(source.select("article tr.total")) == 10
    assert len(source.select("article td.string")) == 0


def test_pdf_pagination_margins_header_footer_and_long_text(tmp_path):
    pytest.importorskip("weasyprint")
    pypdf = pytest.importorskip("pypdf")
    source = tmp_path / "in.csv"
    phrase = "texto_multilínea_largo_sin_cortes"
    rows = [f'{index:04d},"{phrase} número {index}.\nSegunda línea."' for index in range(120)]
    source.write_text("IDENTIFIER,Descripción\n" + "\n".join(rows), encoding="utf-8")
    output = tmp_path / "out.pdf"
    result = convert(
        source,
        output,
        style="enterprise",
        page={"orientation": "landscape"},
        document={
            "header": {"text": "Page header"},
            "footer": {"text": "Internal", "page_numbers": True},
        },
    )
    assert result.validation["pages"] > 2
    pages = pypdf.PdfReader(output).pages
    for page in pages:
        assert page.mediabox.width > page.mediabox.height
        assert all(
            token in page.extract_text() for token in ("IDENTIFIER", "Internal", "Page header")
        )
    combined = "".join(page.extract_text() for page in pages)
    assert combined.count("Segunda línea.") == 120


def test_oversize_pdf_row_can_continue_without_losing_text(tmp_path):
    pytest.importorskip("weasyprint")
    pypdf = pytest.importorskip("pypdf")
    source, output = tmp_path / "in.csv", tmp_path / "out.pdf"
    source.write_text('Label\n"' + "text\n" * 350 + 'end"\n', encoding="utf-8")
    result = convert(source, output)
    assert result.validation["pages"] > 1
    lines = "\n".join(page.extract_text() for page in pypdf.PdfReader(output).pages).splitlines()
    assert lines.count("text") == 350 and lines[-1] == "end"


def test_composition_docx_and_xlsx_native_content(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text("ID,Ratio\n001,5%\n002,8%\n", encoding="utf-8")
    logo = tmp_path / "logo.png"
    Image.new("RGB", (120, 40), "#349855").save(logo)
    cfg = {
        "style": "spreadsheet",
        "document": {
            "title": "Gestión",
            "date": "2026-01-01",
            "header": {"logo": str(logo), "text": "Team"},
            "footer": {"text": "Internal", "page_numbers": True},
            "notes": ["Last note"],
            "sections": [
                {
                    "title": "Data",
                    "blocks": [
                        {"paragraph": "Intro"},
                        {"table": 1},
                        {"page_break": True},
                        {"image": str(logo)},
                    ],
                }
            ],
        },
        "table": {"columns": {"Ratio": {"kind": "percent"}}, "freeze_columns": 1},
    }
    convert(source, tmp_path / "out.docx", **cfg)
    word = Document(tmp_path / "out.docx")
    assert word.tables[0].cell(1, 1).text == "5%"
    assert word.sections[0].header.paragraphs[0]._p.xpath(".//w:drawing")
    assert word.sections[0].footer.paragraphs[0]._p.xpath(".//w:fldSimple")
    assert len(word.inline_shapes) == 1
    convert(source, tmp_path / "out.xlsx", **cfg)
    book = load_workbook(tmp_path / "out.xlsx")
    assert book["Table"].freeze_panes == "B2"
    assert book["Table"].auto_filter.ref == "A1:B3"
    assert book["Table"]["B2"].value == 0.05
    assert len(book["Document"]._images) == 1
    assert book["Document (2)"].row_breaks.brk
    book.close()


def test_large_and_wide_tables(tmp_path):
    source, output = tmp_path / "input.tsv", tmp_path / "wide.xlsx"
    header = "\t".join(f"Col{i}" for i in range(48))
    row = "\t".join(str(i) for i in range(48))
    source.write_text(header + "\n" + (row + "\n") * 4000, encoding="utf-8")
    convert(source, output, style="compact")
    book = load_workbook(output, read_only=True)
    assert book.active.max_row == 4001
    assert book.active.max_column == 48
    book.close()
