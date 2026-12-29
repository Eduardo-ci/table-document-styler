from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from openpyxl import load_workbook

from table_document_styler import StylerError, __version__, convert
from table_document_styler.cli import main


def test_cli_commands_and_dry_run(tmp_path, capsys):
    source, output = tmp_path / "in.csv", tmp_path / "private/out.html"
    source.write_text("Id,Name\n001,Peña\n", encoding="utf-8")
    assert main(["list-styles"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 10
    assert main(["inspect", "--input", str(source)]) == 0
    assert '"rows": 1' in capsys.readouterr().out
    args = ["convert", "--input", str(source), "--output", str(output), "--style", "zebra"]
    assert main([*args, "--dry-run"]) == 0
    assert not output.parent.exists()
    assert main(args) == 0
    assert main(["validate", "--input", str(output)]) == 0
    assert main(args) == 1
    assert main([*args, "--overwrite"]) == 0
    with pytest.raises(SystemExit) as error:
        main([*args, "--landscape", "--portrait"])
    assert error.value.code == 2
    capsys.readouterr()
    with pytest.raises(SystemExit) as version:
        main(["--version"])
    assert version.value.code == 0
    assert capsys.readouterr().out.strip() == f"table-document-styler {__version__}"


def test_cli_intro_file_overrides_config_with_paths(tmp_path):
    source, intro, cfg = (tmp_path / name for name in ("data.csv", "intro.txt", "doc.yaml"))
    source.write_text("A\n1\n", encoding="utf-8")
    intro.write_text("New introduction", encoding="utf-8")
    cfg.write_text(
        "input: data.csv\noutput: result.html\ndocument:\n  introduction: Original\n",
        encoding="utf-8",
    )
    assert main(["convert", "--config", str(cfg), "--intro-file", str(intro)]) == 0
    html = (tmp_path / "result.html").read_text(encoding="utf-8")
    assert "New introduction" in html and "Original" not in html


def test_source_protected_and_publish_exclusive(tmp_path):
    source, output = tmp_path / "in.html", tmp_path / "result.html"
    source.write_text("<p>original</p>", encoding="utf-8")
    with pytest.raises(StylerError, match="same file"):
        convert(source, source, overwrite=True)

    def worker(_):
        try:
            convert(source, output)
            return True
        except StylerError as error:
            assert "Output exists" in str(error)
            return False

    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(worker, range(8))) == 1
    assert sorted(tmp_path.iterdir()) == [source, output]
    assert source.read_text(encoding="utf-8") == "<p>original</p>"


def test_html_escaped_local_only(tmp_path):
    source, output = tmp_path / "in.html", tmp_path / "result.html"
    source.write_text(
        "<script>alert(1)</script><img src='https://example.org/image'>"
        "<table><tr><th>Input</th></tr><tr><td>&lt;svg onload=alert(1)&gt;</td>"
        "</tr></table>",
        encoding="utf-8",
    )
    result = convert(source, output, document={"title": "</style><script>bad()</script>"})
    soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
    assert soup.script is None and soup.img is None and soup.svg is None
    assert soup.td.get_text(strip=True) == "<svg onload=alert(1)>"
    assert soup.h1.get_text() == "</style><script>bad()</script>"
    assert "https://example.org" not in output.read_text(encoding="utf-8")
    assert any("images" in warning for warning in result.warnings)


def test_xml_rejects_dtd(tmp_path):
    source = tmp_path / "not_allowed.xml"
    source.write_text(
        "<!DOCTYPE inventory><inventory><item>paper</item></inventory>", encoding="utf-8"
    )
    with pytest.raises(StylerError, match="DTDForbidden"):
        convert(source, tmp_path / "not_created.html")


def test_formula_like_strings_and_numeric_precision(tmp_path):
    source, output = tmp_path / "in.json", tmp_path / "out.xlsx"
    source.write_text(
        '[{"a":"=1+2","b":"+1","c":"-1","d":"@name","e":"0001",'
        '"f":12345678901234567890123456,"g":12.5}]',
        encoding="utf-8",
    )
    result = convert(source, output)
    book = load_workbook(output)
    row = book.active[2]
    assert [cell.value for cell in row] == [
        "=1+2",
        "+1",
        "-1",
        "@name",
        "0001",
        "12345678901234567890123456",
        12.5,
    ]
    assert [cell.data_type for cell in row] == ["s", "s", "s", "s", "s", "s", "n"]
    assert any("precision" in warning for warning in result.warnings)
    book.close()


def test_too_long_excel_value_fails_without_truncating(tmp_path):
    source, output = tmp_path / "in.json", tmp_path / "out.xlsx"
    source.write_text('[{"field":"' + "A" * 32_768 + '"}]', encoding="utf-8")
    with pytest.raises(StylerError, match="cell limit"):
        convert(source, output)
    assert not output.exists()


def test_require_matching_output_extension(tmp_path):
    source = Path(tmp_path, "in.txt")
    source.write_text("text", encoding="utf-8")
    with pytest.raises(StylerError, match="must match"):
        convert(source, tmp_path / "out.docx", format="html")
