import io
import operator
import re
from dataclasses import replace
from pathlib import Path

from PIL import Image as PillowImage

from ..config import boolean, choice, mapping, number, sequence, text
from ..exceptions import StylerError
from ..readers.base import check_file, read_text
from .models import Break, Group, Image, Paragraph, Rule, Section, tables
from .style_engine import STATES

ALIGNMENTS = ("left", "center", "right")
KINDS = ("auto", "text", "number", "date", "money", "percent", "status")
OPERATORS = {
    "eq": operator.eq,
    "ne": operator.ne,
    "lt": operator.lt,
    "le": operator.le,
    "gt": operator.gt,
    "ge": operator.ge,
    "contains": lambda a, b: str(b) in str(a),
}


def pick(items, selector, names, context):
    matches = [index for index, name in enumerate(names) if name == selector]
    if len(matches) == 1:
        return items[matches[0]]
    if not matches and re.fullmatch(r"[0-9]{1,8}", selector):
        index = int(selector) - 1
        if 0 <= index < len(items):
            return items[index]
    valid = ", ".join(f"{index}: {name or '—'}" for index, name in enumerate(names, 1))
    raise StylerError(f"Unknown or ambiguous {context} {selector!r}. Available: {valid}.")


def image(path, alt, width, alignment):
    path = Path(text(path, "image path")).expanduser()
    check_file(path, 16 * 1024 * 1024)
    try:
        with PillowImage.open(path, formats=["PNG", "JPEG", "WEBP"]) as source:
            if source.width * source.height > 16_000_000 or getattr(source, "is_animated", False):
                raise StylerError("Image exceeds 16 megapixels or is animated.")
            source = source.convert("RGBA")
            source.info.clear()
            stream = io.BytesIO()
            source.save(stream, format="PNG")
    except (OSError, PillowImage.DecompressionBombError) as error:
        raise StylerError(f"Invalid image {path.name}: {error}") from error
    return Image(
        stream.getvalue(),
        text(alt, "image.alt"),
        number(width, 5, 200, "image width"),
        choice(alignment, ALIGNMENTS, "image alignment"),
    )


def configure_table(table, options):
    def column_index(key):
        columns = list(range(len(table.columns)))
        return pick(columns, text(key, "column"), [col.name for col in table.columns], "column")

    for key, raw in options.columns.items():
        index = column_index(key)
        raw = mapping(raw, f"column {key}", ("alignment", "width", "kind", "currency"))
        if "alignment" in raw:
            choice(raw["alignment"], ALIGNMENTS, "column.alignment")
        if "width" in raw:
            number(raw["width"], 1, 100, "column.width")
        if "kind" in raw:
            choice(raw["kind"], KINDS, "column.kind")
        if "currency" in raw and not re.fullmatch("[A-Z]{3}", text(raw["currency"], "currency")):
            raise StylerError("Use a three-letter currency code (e.g. USD).")
        table.columns[index] = replace(table.columns[index], **raw)
    if options.groups:
        groups = []
        for raw in options.groups:
            raw = mapping(raw, "column group", ("label", "span"))
            size = raw.get("span")
            if type(size) is not int or size < 1:
                raise StylerError("Column group span must be a positive integer.")
            groups.append(Group(text(raw.get("label"), "group label"), size))
        if not table.has_header or sum(group.span for group in groups) != len(table.columns):
            raise StylerError("Column groups require a header and must span exactly all columns.")
        table.groups = groups

    def row_index(key):
        if not re.fullmatch(r"[0-9]{1,8}", key) or not 1 <= int(key) <= len(table.rows):
            raise StylerError(f"Invalid 1-based data row: {key!r}.")
        return int(key) - 1

    for key, role in options.row_roles.items():
        table.row_roles[row_index(key)] = choice(role, ("subtotal", "total"), "row role")
    for key, label in options.row_groups.items():
        table.row_groups[row_index(key)] = text(label, "row group")
    for raw in options.rules:
        raw = mapping(raw, "conditional rule", ("column", "operator", "value", "state"))
        if "value" not in raw or type(raw["value"]) not in (str, int, float, bool, type(None)):
            raise StylerError("Conditional rule requires a scalar value.")
        table.rules.append(
            Rule(
                column_index(raw.get("column")),
                choice(raw.get("operator"), OPERATORS, "rule.operator"),
                raw["value"],
                choice(raw.get("state"), STATES, "rule.state"),
            )
        )


def compose(document, settings):
    raw = mapping(
        settings.document,
        "document",
        (
            "title",
            "subtitle",
            "description",
            "author",
            "organization",
            "date",
            "introduction",
            "intro_file",
            "afterword",
            "notes",
            "header",
            "footer",
            "sections",
            "alignment",
        ),
    )
    for key in ("title", "subtitle", "description", "author", "organization", "date"):
        if key in raw:
            setattr(document, key, text(raw[key], f"document.{key}"))
    header = mapping(
        raw.get("header", {}), "header", ("text", "logo", "logo_position", "logo_width", "logo_alt")
    )
    footer = mapping(raw.get("footer", {}), "footer", ("text", "page_numbers"))
    if "text" in header:
        document.header = text(header["text"], "header.text")
    if "text" in footer:
        document.footer = text(footer["text"], "footer.text")
    if "logo" in header:
        document.logo = image(
            header["logo"],
            header.get("logo_alt", "Logo"),
            header.get("logo_width", 26),
            header.get("logo_position", "left"),
        )
    elif any(key.startswith("logo_") for key in header):
        raise StylerError("Set a logo before specifying its position, size or alt text.")
    if "page_numbers" in footer:
        boolean(footer["page_numbers"], "footer.page_numbers")
    if "alignment" in raw:
        choice(raw["alignment"], ALIGNMENTS, "document.alignment")
    if settings.table_selector is not None:
        candidates = list(tables(document.blocks))
        chosen = pick(candidates, settings.table_selector, [t.name for t in candidates], "table")
        document.blocks = [chosen]
    source = list(tables(document.blocks))
    table_keys = {"columns", "groups", "row_roles", "row_groups", "rules"}
    if not source and any(getattr(settings.table, key) for key in table_keys):
        raise StylerError("There are no tables to configure.")
    for item in source:
        configure_table(item, settings.table)
    if "sections" in raw:
        inserted = set()
        sections = []
        for item in sequence(raw["sections"], "sections"):
            item = mapping(item, "section", ("title", "blocks"))
            section = Section(
                title=text(item["title"], "section.title") if "title" in item else None
            )
            for entry in sequence(item.get("blocks", []), "section.blocks"):
                entry = mapping(
                    entry,
                    "section block",
                    (
                        "table",
                        "paragraph",
                        "note",
                        "image",
                        "alt",
                        "width",
                        "alignment",
                        "page_break",
                        "separator",
                    ),
                )
                actions = set(entry) & {
                    "table",
                    "paragraph",
                    "note",
                    "image",
                    "page_break",
                    "separator",
                }
                if len(actions) != 1:
                    raise StylerError("Each section block must specify exactly one action.")
                action = actions.pop()
                value = entry[action]
                if action != "image" and len(entry) != 1:
                    raise StylerError("Image options can only be used with image blocks.")
                if action == "table":
                    if type(value) is int:
                        value = str(value)
                    item_table = pick(
                        source, text(value, "table selector"), [t.name for t in source], "table"
                    )
                    if id(item_table) in inserted:
                        raise StylerError("A source table can only be placed once in sections.")
                    inserted.add(id(item_table))
                    section.blocks.append(item_table)
                elif action in {"paragraph", "note"}:
                    section.blocks.append(
                        Paragraph(text(value, action), "note" if action == "note" else "body")
                    )
                elif action == "image":
                    section.blocks.append(
                        image(
                            value,
                            entry.get("alt", ""),
                            entry.get("width", 35),
                            entry.get("alignment", "left"),
                        )
                    )
                elif boolean(value, action):
                    section.blocks.append(Break(page=action == "page_break"))
            sections.append(section)
        document.blocks = sections + [item for item in document.blocks if id(item) not in inserted]
    if "introduction" in raw and "intro_file" in raw:
        raise StylerError("Use only one of introduction and intro_file.")
    if "introduction" in raw:
        document.blocks.insert(0, Paragraph(text(raw["introduction"], "introduction")))
    if "intro_file" in raw:
        document.blocks.insert(0, Paragraph(read_text(Path(text(raw["intro_file"], "intro_file")))))
    if "afterword" in raw:
        document.blocks.append(Paragraph(text(raw["afterword"], "afterword")))
    for note in sequence(raw.get("notes", []), "notes"):
        document.blocks.append(Paragraph(text(note, "note"), "note"))
    return document
