from datetime import date
from decimal import Decimal

from .api import output_format, publish
from .config import Settings, TableOptions
from .core.models import Cell, Column, Document, Group, Rule, Table
from .core.style_engine import list_styles, load_theme
from .core.validator import validate
from .exceptions import StylerError
from .renderers import RENDERERS
from .renderers.base import RenderContext
from .renderers.html_renderer import html


def sample():
    fields = [
        Column("ID"),
        Column("Project"),
        Column("Updated"),
        Column("Units"),
        Column("Net", kind="money", currency="USD"),
        Column("Status"),
    ]
    rows = [
        ("0012", "La Estación\nPhase II", date(2026, 5, 18), 14, Decimal("1280.50"), "Approved"),
        ("0017", "Montaña Norte", date(2026, 5, 22), 8, Decimal("740.00"), "Pending"),
        ("0024", "Línea Costera", date(2026, 6, 1), 5, Decimal("-95.75"), "Review"),
        (None, "North subtotal", None, 27, Decimal("1924.75"), None),
        ("0029", "Jardín Central", date(2026, 6, 8), 12, Decimal("980.00"), "Paid"),
        ("0031", "Atelier Cañada", date(2026, 6, 14), 3, Decimal("140.25"), "Draft"),
        (None, "Grand total", None, 42, Decimal("3045.00"), None),
    ]
    table = Table(
        fields,
        [[Cell(value) for value in row] for row in rows],
        "Project register",
        groups=[Group("Projects", 3), Group("Performance", 3)],
        row_roles={3: "subtotal", 6: "total"},
        row_groups={0: "North", 4: "South"},
        rules=[Rule(4, "lt", 0, "error")],
    )
    return Document([table], title="Operations ledger", subtitle="May–June 2026 · Portfolio review")


def preview(output, style, overwrite=False):
    format_name = output_format(output)
    all_styles = style == "all"
    if all_styles and format_name != "html":
        raise StylerError("The full style catalog must be rendered as HTML.")
    names = list_styles() if all_styles else (style,)
    options = Settings(output, output, table=TableOptions(sort=all_styles))
    contexts = []
    for name in names:
        label, tokens = load_theme(name)
        contexts.append(RenderContext(sample(), options, label, tokens))

    def write(path):
        if all_styles:
            path.write_text(html(contexts, catalog=True), encoding="utf-8")
        else:
            RENDERERS[format_name](contexts[0], path)

    return publish(output, overwrite, write, lambda path: validate(path, format_name))
