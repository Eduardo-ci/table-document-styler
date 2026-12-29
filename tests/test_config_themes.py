from pathlib import Path

import pytest
import yaml

from table_document_styler import StylerError, convert
from table_document_styler.config import settings
from table_document_styler.core.style_engine import list_styles, load_theme


def test_skill_frontmatter_and_references():
    root = Path(__file__).resolve().parents[1]
    separator, frontmatter, body = (root / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
    assert separator == ""
    metadata = yaml.safe_load(frontmatter)
    assert metadata["name"] == "table-document-styler"
    assert 1 <= len(metadata["description"]) <= 1024
    for name in ("usage", "configuration", "compatibility", "styles"):
        assert f"references/{name}.md" in body
        assert (root / f"references/{name}.md").is_file()


def luminance(color):
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


@pytest.mark.parametrize("style", list_styles())
def test_themes_have_contrasting_text(style):
    name, tokens = load_theme(style)
    assert name == style
    colors = tokens["colors"]
    pairs = [("header_text", "header_background"), ("secondary", "surface")]
    pairs += [
        (fg, bg)
        for fg in ("text", "info", "success", "warning", "error")
        for bg in ("odd", "even", "selected", "hover")
    ]
    for fg, bg in pairs:
        lo, hi = sorted((luminance(colors[fg]), luminance(colors[bg])))
        assert (hi + 0.05) / (lo + 0.05) >= 4.5, (style, fg, bg)


def test_custom_inheritance_and_cli_override(tmp_path):
    file = tmp_path / "custom.yaml"
    file.write_text(
        "name: custom\nextends: enterprise\ncolors:\n  accent: '#123456'\n", encoding="utf-8"
    )
    name, result = load_theme("minimal", file, {"typography": {"font_size": 12}}, "compact")
    assert name == "custom" and result["colors"]["header_background"] == "#183351"
    assert result["colors"]["accent"] == "#123456" and result["typography"]["font_size"] == 12
    assert result["spacing"]["density"] == "compact"
    assert load_theme()[1]["typography"]["font_size"] == 10


def test_theme_cycle_and_invalid_css(tmp_path):
    a, b = tmp_path / "a.yaml", tmp_path / "b.yaml"
    a.write_text("name: a\nextends: b.yaml\n", encoding="utf-8")
    b.write_text("name: b\nextends: a.yaml\n", encoding="utf-8")
    with pytest.raises(StylerError, match="Cycle"):
        load_theme(path=a)
    with pytest.raises(StylerError, match="font"):
        load_theme(overrides={"typography": {"font_family": "</style><script>"}})


def test_configuration_paths_and_precedence(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text("ID,Total\n0007,2.50\n", encoding="utf-8")
    file = tmp_path / "project.yaml"
    file.write_text(
        "input: in.csv\noutput: nested/out.html\nstyle: dark\n"
        "document:\n  title: Config title\n  footer:\n    page_numbers: true\n"
        "page:\n  size: Letter\n  margins:\n    left: 20\n"
        "table:\n  filter: true\n",
        encoding="utf-8",
    )
    result = convert(config=file, style="enterprise", document={"title": "CLI title"})
    html = result.path.read_text(encoding="utf-8")
    assert result.path == tmp_path / "nested/out.html" and result.style == "enterprise"
    assert "<h1>CLI title</h1>" in html and "<input type=" in html
    assert result.warnings == ("Page numbering is not generated in browser HTML.",)


@pytest.mark.parametrize(
    "content",
    [
        "input: x\ninput: y\noutput: z\n",
        "input: &source x\noutput: *source\n",
        "input: x\noutput: y\npage:\n  orientation: sideways\n",
        "input: x\noutput: y\ntable:\n  filter: yes-no\n",
        "input: x\noutput: y\nunexpected: true\n",
        "input: x\noutput: y\npage:\n  margins: 100\n",
        "input: x\noutput: y\nlocale: fake-LANG\n",
    ],
)
def test_invalid_configuration(tmp_path, content):
    file = tmp_path / "invalid.yaml"
    file.write_text(content, encoding="utf-8")
    with pytest.raises(StylerError):
        settings(file)
