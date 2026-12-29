from datetime import date, datetime
from decimal import Decimal

import pytest
import xlwt
from docx import Document
from openpyxl import Workbook

from table_document_styler import StylerError, read_document
from table_document_styler.core.models import ListBlock, Paragraph, tables
from table_document_styler.readers.base import ReadOptions


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_csv_multiline_bom_delimiter_and_null_padding(tmp_path, newline):
    source = tmp_path / "source.csv"
    csv = 'ID;Fecha;Nota;Importe\n0007;2026-01-15;"Muñoz\nEspaña";12.30\n0008;;'
    source.write_bytes(csv.replace("\n", newline).encode("utf-16"))
    (table,) = tables(read_document(source, ReadOptions(delimiter=";")).blocks)
    assert [value.value for value in table.rows[0]] == [
        "0007",
        date(2026, 1, 15),
        f"Muñoz{newline}España",
        Decimal("12.30"),
    ]
    assert table.rows[1][-1].value is None


def test_tsv_no_header_and_encoding_override(tmp_path):
    source = tmp_path / "source.tsv"
    source.write_bytes("María\t3\nSofía\t4\n".encode("cp1252"))
    with pytest.raises(StylerError, match="--encoding"):
        read_document(source)
    (table,) = tables(
        read_document(
            source, ReadOptions(no_header=True, encoding="cp1252", text_values=True)
        ).blocks
    )
    assert len(table.rows) == 2 and not table.has_header
    assert table.rows[0][1].value == "3"


def test_ambiguous_csv_requires_delimiter(tmp_path):
    source = tmp_path / "source.csv"
    source.write_text("A;B\n2;3;4\n", encoding="utf-8")
    with pytest.raises(StylerError, match="separator"):
        read_document(source)


def test_json_heterogeneous_keys_and_nested_precision(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(
        '[{"id":"001","opaque":{"nested":[0.123456789012345678901,null]}},'
        '{"id":"002","extra":true}]',
        encoding="utf-8",
    )
    (table,) = tables(read_document(source).blocks)
    assert [column.name for column in table.columns] == ["id", "opaque", "extra"]
    assert table.rows[0][1].value == '{"nested": [0.123456789012345678901, null]}'
    assert table.rows[1][1].value is None
    assert table.rows[1][2].value is True


def test_xlsx_sheets_and_formulas(tmp_path):
    source = tmp_path / "source.xlsx"
    book = Workbook()
    book.active.title = "A"
    book.active.append(["ID", "Formula"])
    book.active.append([12, "=1+2"])
    book.active["A2"].number_format = "00000"
    other = book.create_sheet("B")
    other.append(["Date"])
    other.append([datetime(2026, 1, 1)])
    book.save(source)
    result = read_document(source)
    one, two = tables(result.blocks)
    assert one.rows[0][0].number_format == "00000"
    assert one.rows[0][1].value == "=1+2"
    assert two.name == "B" and isinstance(two.rows[0][0].value, datetime)
    assert len(list(tables(read_document(source, ReadOptions(sheet="2")).blocks))) == 1
    assert any("formula" in warning for warning in result.warnings)


def test_xls_types_and_formats(tmp_path):
    source = tmp_path / "source.xls"
    book = xlwt.Workbook()
    sheet = book.add_sheet("Legacy")
    sheet.write(0, 0, "Year")
    sheet.write(1, 0, date(2026, 1, 1), xlwt.easyxf(num_format_str="YYYY-MM-DD"))
    book.save(str(source))
    (table,) = tables(read_document(source).blocks)
    assert table.rows[0][0].value == datetime(2026, 1, 1)
    assert table.rows[0][0].number_format == "YYYY-MM-DD"


def test_docx_multiple_tables_in_document_order(tmp_path):
    source = tmp_path / "source.docx"
    doc = Document()
    for label in ("First", "Second"):
        doc.add_paragraph(label, "Heading 1")
        table = doc.add_table(2, 1)
        table.cell(0, 0).text = "ID"
        table.cell(1, 0).text = "009"
    doc.save(source)
    blocks = read_document(source).blocks
    assert [block.text for block in blocks if isinstance(block, Paragraph)] == ["First", "Second"]
    assert len(list(tables(blocks))) == 2
    assert blocks[1].rows[0][0].value == "009"


def test_html_column_groups_and_breaks(tmp_path):
    source = tmp_path / "source.htm"
    source.write_text(
        "<table><caption>Data</caption><thead><tr><th colspan=2>Group</th></tr>"
        "<tr><th>Id</th><th>Text</th></tr></thead>"
        "<tr><td>0008</td><td>First<br>Second</td></tr></table>",
        encoding="utf-8",
    )
    (table,) = tables(read_document(source).blocks)
    assert table.groups[0].span == 2
    assert table.name == "Data" and table.rows[0][1].value == "First\nSecond"


def test_markdown_multiples_and_text_list(tmp_path):
    source = tmp_path / "source.markdown"
    source.write_text(
        "# Resumen\n\n| A |\n| --- |\n| 0009 |\n\n3. Uno\n4. Dos\n\n| B |\n| --- |\n| 12 |\n",
        encoding="utf-8",
    )
    result = read_document(source)
    assert len(list(tables(result.blocks))) == 2
    assert result.blocks[2] == ListBlock(["Uno", "Dos"], True, 3)
    source = tmp_path / "source.txt"
    source.write_text("- Muñoz\n- Álvarez\n", encoding="utf-8")
    assert read_document(source).blocks == [ListBlock(["Muñoz", "Álvarez"])]


def test_xml_structure_and_attributes(tmp_path):
    source = tmp_path / "source.xml"
    source.write_text(
        '<data><row id="001"><name>Ana</name><role>one</role><role>two</role>'
        '</row><row id="002"><name>Peña</name><note x="y">ok</note></row></data>',
        encoding="utf-8",
    )
    (table,) = tables(read_document(source).blocks)
    assert [column.name for column in table.columns] == ["@id", "name", "role", "note"]
    assert table.rows[0][2].value == '["one", "two"]'
    assert '"x": "y"' in table.rows[1][3].value


@pytest.mark.parametrize(
    ("ext", "content"),
    [
        ("json", '{"key":1,"key":2}'),
        ("xlsx", "<html>"),
        ("docx", "text"),
        ("xml", "<root><unclosed></root>"),
        ("exe", "text"),
        ("html", "<script>abc</script>"),
        ("txt", "\n"),
        ("json", "[NaN]"),
    ],
)
def test_bad_or_unsupported_inputs(tmp_path, ext, content):
    source = tmp_path / f"invalid.{ext}"
    source.write_text(content, encoding="utf-8")
    with pytest.raises(StylerError):
        read_document(source)
