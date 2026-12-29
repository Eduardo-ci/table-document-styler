from io import BytesIO

from docx import Document as WordDocument
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from ..core.formatting import alignment, state_for, value_text, widths
from ..core.models import Break, Image, ListBlock, Paragraph, Section, Table
from ..exceptions import StylerError

PARAGRAPH_ALIGN = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
}


def xml(parent, tag, **attributes):
    element = OxmlElement(f"w:{tag}")
    for key, value in attributes.items():
        element.set(qn(f"w:{key}"), str(value))
    parent.append(element)
    return element


def color(hex_color):
    return RGBColor.from_string(hex_color[1:].upper())


def font_name(value):
    return value.split(",")[0].strip().strip("'")


def word_text(value):
    # python-docx emits a break for each CR and LF, so a CRLF pair needs one LF.
    return value.replace("\r\n", "\n")


def add_picture(paragraph, item, max_width, max_height):
    paragraph.alignment = PARAGRAPH_ALIGN[item.alignment]
    shape = paragraph.add_run().add_picture(
        BytesIO(item.png), width=Mm(min(max_width, item.width_mm))
    )
    if shape.height > Mm(max_height):
        shape.width = round(shape.width * Mm(max_height) / shape.height)
        shape.height = Mm(max_height)
    shape._inline.docPr.set("descr", item.alt)


def add_table(word, source, ctx):
    colors, components, page = ctx.colors, ctx.components, ctx.settings.page
    if len(source.columns) * 7 > page.width:
        raise StylerError("Table too wide for DOCX; use landscape, larger paper or XLSX.")
    if source.name:
        word.add_paragraph(word_text(source.name), "Styler caption")
    target = word.add_table(rows=0, cols=len(source.columns))
    target.autofit = False
    target.alignment = getattr(WD_TABLE_ALIGNMENT, ctx.alignment.upper())
    widths_mm = [
        weight * (page.width - 1) for weight in widths(source, ctx.settings.table.auto_width)
    ]
    for column, size in zip(target.columns, widths_mm):
        column.width = Mm(size)
    props = target._tbl.tblPr
    borders = xml(props, "tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        vertical = side in {"left", "right", "insideV"}
        visible = (
            components["grid"] == "full" or components["grid"] == "horizontal" and not vertical
        )
        if visible and components["border_width"]:
            xml(
                borders,
                side,
                val="single",
                sz=max(2, round(components["border_width"] * 6)),
                color=colors["border" if vertical else "divider"][1:],
            )
        else:
            xml(borders, side, val="nil")
    margins = xml(props, "tblCellMar")
    min_width = min(widths_mm)
    for side, direction in (
        ("top", "vertical"),
        ("bottom", "vertical"),
        ("left", "horizontal"),
        ("right", "horizontal"),
    ):
        padding = ctx.spacing[f"cell_padding_{direction}"] * ctx.density * 15
        if direction == "horizontal":
            padding = min(padding, min_width * 56.7 * 0.18)
        xml(margins, side, w=round(padding), type="dxa")

    def new_row(header=False):
        row = target.add_row()
        trpr = row._tr.get_or_add_trPr()
        xml(trpr, "cantSplit")
        if header and ctx.feature("repeat_header"):
            xml(trpr, "tblHeader")
        for cell, size in zip(row.cells, widths_mm):
            cell.width = Mm(size)
        return row

    def write(cell, value, bg, fg, align="left", bold=False, numeric=False, keep=False):
        xml(cell._tc.get_or_add_tcPr(), "shd", fill=bg[1:].upper())
        vertical = {"top": "TOP", "middle": "CENTER", "bottom": "BOTTOM"}
        cell.vertical_alignment = getattr(
            WD_CELL_VERTICAL_ALIGNMENT, vertical[components["vertical_alignment"]]
        )
        paragraph = cell.paragraphs[0]
        paragraph.style = "Styler cell"
        paragraph.alignment = PARAGRAPH_ALIGN[align]
        paragraph.paragraph_format.keep_with_next = keep
        run = paragraph.add_run(word_text(value))
        run.bold = bold
        run.font.color.rgb = color(fg)
        if numeric:
            run.font.name = font_name(ctx.typography["numeric_family"])

    if source.has_header:
        if source.groups and components["group_headers"]:
            row = new_row(True)
            cells = row.cells
            index = 0
            for group in source.groups:
                cell = cells[index]
                if group.span > 1:
                    cell = cell.merge(cells[index + group.span - 1])
                write(cell, group.label, colors["selected"], colors["text"], bold=True, keep=True)
                index += group.span
        row = new_row(True)
        for cell, column in zip(row.cells, source.columns):
            write(
                cell,
                column.name,
                colors["header_background"],
                colors["header_text"],
                column.alignment or "left",
                ctx.typography["header_weight"] >= 600,
                keep=True,
            )
    for index, values in enumerate(source.rows):
        if index in source.row_groups:
            cells = new_row().cells
            cell = cells[0].merge(cells[-1]) if len(cells) > 1 else cells[0]
            write(
                cell,
                source.row_groups[index],
                colors["selected"],
                colors["text"],
                bold=True,
                keep=True,
            )
        row = new_row()
        role = source.row_roles.get(index)
        background = colors["selected" if role else "even" if index % 2 else "odd"]
        for col_index, (cell, value, col) in enumerate(zip(row.cells, values, source.columns)):
            state = state_for(source, col_index, value, components["status_badges"])
            align = alignment(value, col, components["alignment"])
            write(
                cell,
                value_text(value, col, ctx.settings.locale),
                background,
                colors[state or "text"],
                align,
                bool(role or state),
                align == "right",
            )
            if role == "total":
                xml(
                    xml(cell._tc.get_or_add_tcPr(), "tcBorders"),
                    "top",
                    val="single",
                    sz=12,
                    color=colors["accent"][1:],
                )


def add_list(word, block):
    numbering = word.part.numbering_part.element
    abstract_id = (
        max(
            (
                int(elem.get(qn("w:abstractNumId")))
                for elem in numbering.findall(qn("w:abstractNum"))
            ),
            default=-1,
        )
        + 1
    )
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    numbering.insert(len(numbering.findall(qn("w:abstractNum"))), abstract)
    xml(abstract, "multiLevelType", val="singleLevel")
    level = xml(abstract, "lvl", ilvl=0)
    xml(level, "start", val=block.start if block.ordered else 1)
    xml(level, "numFmt", val="decimal" if block.ordered else "bullet")
    xml(level, "lvlText", val="%1." if block.ordered else "•")
    xml(level, "lvlJc", val="left")
    xml(xml(level, "pPr"), "ind", left=420, hanging=240)
    num_id = numbering.add_num(abstract_id).numId
    for item in block.items:
        paragraph = word.add_paragraph(word_text(item), "Styler body")
        properties = paragraph._p.get_or_add_pPr().get_or_add_numPr()
        properties.get_or_add_ilvl().val = 0
        properties.get_or_add_numId().val = num_id


def render(ctx, destination):
    word = WordDocument()
    doc, page = ctx.document, ctx.settings.page
    section = word.sections[0]
    section.orientation = 1 if page.orientation == "landscape" else 0
    section.page_width, section.page_height = (Mm(value) for value in page.dimensions)
    section.top_margin, section.right_margin, section.bottom_margin, section.left_margin = (
        Mm(value) for value in page.margins
    )
    section.header_distance = Mm(min(5, page.margins[0] / 3))
    section.footer_distance = Mm(min(5, page.margins[2] / 3))
    word.core_properties.title = doc.title or ""
    word.core_properties.subject = doc.description or ""
    word.core_properties.author = doc.author or ""
    if ctx.style == "dark":
        background = OxmlElement("w:background")
        background.set(qn("w:color"), ctx.colors["surface"][1:])
        word.element.insert(0, background)
        xml(word.settings.element, "displayBackgroundShape")

    def style(name, family, size, fg, bold=False, space=4):
        result = word.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        result.font.name = font_name(ctx.typography[family])
        result.font.size = Pt(size)
        result.font.color.rgb = color(ctx.colors[fg])
        result.font.bold = bold
        result.paragraph_format.space_after = Pt(space)
        result.paragraph_format.line_spacing = ctx.typography["line_height"]
        result.paragraph_format.alignment = PARAGRAPH_ALIGN[ctx.alignment]
        return result

    size = ctx.typography["font_size"]
    style("Styler body", "font_family", size, "text")
    style("Styler note", "font_family", size, "secondary")
    style("Styler cell", "font_family", size, "text", space=0)
    style(
        "Styler title", "heading_family", ctx.typography["heading_size"], "text", True
    ).paragraph_format.keep_with_next = True
    style("Styler subtitle", "heading_family", size + 2, "secondary")
    for name in ("Styler section", "Styler caption"):
        style(
            name, "heading_family", size + 1, "accent", True
        ).paragraph_format.keep_with_next = True
    style("Styler margin", "font_family", min(size, 9), "secondary", space=0)
    if doc.header or doc.logo:
        if page.margins[0] < 15:
            raise StylerError("DOCX headers require at least 15 mm top margin.")
        header = section.header.paragraphs[0]
        header.style = "Styler margin"
        if doc.logo:
            add_picture(header, doc.logo, page.width, min(10, page.margins[0] - 7))
        if doc.header:
            if doc.logo:
                header = section.header.add_paragraph(style="Styler margin")
            header.add_run(word_text(doc.header))
    if doc.footer or ctx.page_numbers:
        if page.margins[2] < 8:
            raise StylerError("DOCX footers require at least 8 mm bottom margin.")
        footer = section.footer.paragraphs[0]
        footer.style = "Styler margin"
        footer.add_run(word_text(doc.footer or ""))
        if ctx.page_numbers:
            footer.add_run("  " if doc.footer else "")
            xml(footer._p, "fldSimple", instr="PAGE")
    for value, name in (
        (doc.title, "title"),
        (doc.subtitle, "subtitle"),
        (doc.description, "body"),
        (" · ".join(filter(None, [doc.author, doc.organization, doc.date])), "note"),
    ):
        if value:
            word.add_paragraph(word_text(value), f"Styler {name}")

    def blocks(items):
        for item in items:
            if isinstance(item, Table):
                add_table(word, item, ctx)
                word.add_paragraph(style="Styler cell")
            elif isinstance(item, Paragraph):
                word.add_paragraph(
                    word_text(item.text),
                    "Styler section" if item.role == "heading" else f"Styler {item.role}",
                )
            elif isinstance(item, Section):
                if item.title:
                    word.add_paragraph(word_text(item.title), "Styler section")
                blocks(item.blocks)
            elif isinstance(item, ListBlock):
                add_list(word, item)
            elif isinstance(item, Image):
                add_picture(
                    word.add_paragraph(style="Styler body"),
                    item,
                    page.width,
                    page.dimensions[1] - page.margins[0] - page.margins[2] - 10,
                )
            elif isinstance(item, Break):
                if item.page:
                    word.add_page_break()
                else:
                    paragraph = word.add_paragraph(style="Styler cell")
                    xml(
                        xml(paragraph._p.get_or_add_pPr(), "pBdr"),
                        "bottom",
                        val="single",
                        sz=6,
                        color=ctx.colors["divider"][1:],
                    )

    blocks(doc.blocks)
    word.save(destination)
