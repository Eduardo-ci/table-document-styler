from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from ..core.models import Break, Document, Group, ListBlock, Paragraph
from ..core.normalizer import matrix
from ..exceptions import StylerError
from .base import read_text

VOID_CONTENT = ["script", "style", "template", "iframe", "object", "svg", "canvas", "noscript"]


def span(cell, key):
    try:
        value = int(cell.get(key, 1))
    except ValueError:
        raise StylerError(f"Invalid HTML {key}.") from None
    if not 1 <= value <= 1000:
        raise StylerError(f"Unsupported HTML {key}: {value}.")
    return value


def table_block(tag, options, warnings):
    rows, occupied, header_rows, first_groups = [], {}, [], []
    for row_index, row in enumerate(
        row for row in tag.find_all("tr") if row.find_parent("table") is tag
    ):
        values, column, row_cells = {}, 0, row.find_all(["th", "td"], recursive=False)
        if row_cells and (row.find_parent("thead") or all(c.name == "th" for c in row_cells)):
            header_rows.append(row_index)
        for cell in row_cells:
            while occupied.get(column, -1) >= row_index:
                column += 1
            width, height = span(cell, "colspan"), span(cell, "rowspan")
            if column + width > 16_384:
                raise StylerError("HTML table exceeds 16,384 columns.")
            if cell.table:
                warnings.append("Nested HTML table was flattened into cell text.")
            value = cell.get_text("", strip=False).strip()
            values[column] = value
            if row_index == 0:
                first_groups.append(Group(value, width))
            for index in range(column, column + width):
                if occupied.get(index, -1) >= row_index:
                    raise StylerError("HTML table has overlapping cell spans.")
                occupied[index] = row_index + height - 1
            if height != 1 or width != 1 and row_index != 0:
                warnings.append("Merged HTML cells were expanded with empty continuation cells.")
            column += width
        width = max((index + 1 for index, last in occupied.items() if last >= row_index), default=0)
        rows.append([values.get(index) for index in range(width)])
    caption = tag.find("caption", recursive=False)
    name = caption.get_text(" ", strip=True) if caption else None
    header = not options.no_header and bool(header_rows and header_rows[0] == 0)
    grouping = header and header_rows[:2] == [0, 1] and any(g.span > 1 for g in first_groups)
    result = matrix(
        rows[1:] if grouping else rows, name=name, header=header, infer_text=not options.text_values
    )
    if grouping and sum(group.span for group in first_groups) == len(result.columns):
        result.groups = first_groups
    elif grouping:
        result = matrix(rows, name=name, header=header, infer_text=not options.text_values)
        warnings.append("Complex HTML column groups were retained as ordinary rows.")
    if options.no_header or not grouping:
        if any(group.span > 1 for group in first_groups):
            warnings.append("Merged HTML cells were expanded with empty continuation cells.")
    return result


def parse(text, options):
    soup = BeautifulSoup(text, "html.parser")
    for tag in soup.find_all(VOID_CONTENT):
        tag.decompose()
    for tag in soup.find_all("br"):
        tag.replace_with("\n")
    document = Document()
    if soup.find("img"):
        document.warnings.append("Input HTML images were skipped; supply local images in config.")

    def visit(tag):
        if isinstance(tag, Comment):
            return
        if isinstance(tag, NavigableString):
            if tag.strip():
                document.blocks.append(Paragraph(str(tag).strip()))
            return
        if not isinstance(tag, Tag) or tag.name == "head":
            return
        if tag.name == "table":
            document.blocks.append(table_block(tag, options, document.warnings))
        elif tag.name in {"ol", "ul"}:
            items = [item.get_text(" ", strip=True) for item in tag.find_all("li", recursive=False)]
            if tag.find(["ol", "ul"]):
                document.warnings.append("Nested HTML lists were flattened into their parent item.")
            if items:
                try:
                    start = int(tag.get("start", 1))
                except ValueError:
                    raise StylerError("Invalid HTML list start.") from None
                document.blocks.append(ListBlock(items, tag.name == "ol", start))
        elif tag.name in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote"}:
            if tag.get_text().strip():
                document.blocks.append(
                    Paragraph(tag.get_text(), "heading" if tag.name[0] == "h" else "body")
                )
        elif tag.name == "hr":
            document.blocks.append(Break())
        else:
            for child in tag.children:
                visit(child)

    visit(soup.body or soup)
    document.warnings = list(dict.fromkeys(document.warnings))
    return document


def read(path, options):
    return parse(read_text(path, options.encoding), options)
