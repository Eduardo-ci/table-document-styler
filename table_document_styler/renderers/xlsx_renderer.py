import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from functools import lru_cache
from io import BytesIO

from openpyxl import Workbook
from openpyxl.drawing.image import Image as SheetImage
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break as RowBreak

from ..core.formatting import alignment, converted, numeric
from ..core.models import Break, Image, ListBlock, Paragraph, Section, Table
from ..exceptions import StylerError

XML_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
OPERATORS = {
    "eq": "equal",
    "ne": "notEqual",
    "lt": "lessThan",
    "le": "lessThanOrEqual",
    "gt": "greaterThan",
    "ge": "greaterThanOrEqual",
}


def put(cell, value):
    if isinstance(value, str):
        if len(value.encode("utf-16-le", errors="surrogatepass")) // 2 > 32_767:
            raise StylerError(f"Text exceeds Excel's cell limit at {cell.coordinate}.")
        if XML_INVALID.search(value):
            raise StylerError(f"Unsupported XML character at {cell.coordinate}.")
        cell.value = value
        cell.data_type = "s"  # Includes leading =,+,-,@, tabs, and Excel error-looking strings.
    else:
        cell.value = value


def formula_text(value):
    return '"' + str(value).replace('"', '""') + '"'


def native_rules(sheet, table, ctx, regions):
    if not regions:
        return
    for index, col in enumerate(table.columns):
        suffix = get_column_letter(index + 1)
        applicable = [rule for rule in table.rules if rule.column == index]
        for first, last in regions:
            address = f"{suffix}{first}:{suffix}{last}"
            anchor = f"{suffix}{first}"
            for rule in applicable:
                value = rule.value
                font = Font(color=ctx.colors[rule.state][1:], bold=True)
                if isinstance(value, str) and (len(value) > 200 or XML_INVALID.search(value)):
                    raise StylerError(
                        "XLSX conditional text must be at most 200 XML-safe characters."
                    )
                if rule.operator == "contains":
                    escaped = str(value).replace("~", "~~").replace("*", "~*").replace("?", "~?")
                    condition = f"ISNUMBER(SEARCH({formula_text(escaped)},{anchor}))"
                    effect = FormulaRule(formula=[condition], font=font, stopIfTrue=True)
                elif value is None:
                    condition = f"ISBLANK({anchor})"
                    if rule.operator == "ne":
                        condition = f"NOT({condition})"
                    elif rule.operator != "eq":
                        continue
                    effect = FormulaRule(formula=[condition], font=font, stopIfTrue=True)
                else:
                    literal = formula_text(value) if isinstance(value, str) else str(value).upper()
                    effect = CellIsRule(
                        operator=OPERATORS[rule.operator],
                        formula=[literal],
                        font=font,
                        stopIfTrue=True,
                    )
                sheet.conditional_formatting.add(address, effect)
            if ctx.components["status_badges"]:
                status = {
                    "success": ["paid", "active", "approved", "pagado", "activo", "aprobado"],
                    "warning": ["pending", "pendiente", "review"],
                    "error": ["error", "failed", "rechazado", "overdue"],
                    "info": ["draft", "borrador", "info"],
                }
                for state, values in status.items():
                    font = Font(color=ctx.colors[state][1:], bold=True)
                    checks = ",".join(f"TRIM({anchor})={formula_text(value)}" for value in values)
                    sheet.conditional_formatting.add(
                        address, FormulaRule(formula=[f"OR({checks})"], font=font, stopIfTrue=True)
                    )


def excel_value(source, column, warnings):
    value = converted(source, column)
    pattern = source.number_format or "General"
    if numeric(value):
        decimal = Decimal(str(value))
        digits = list(decimal.as_tuple().digits)
        while len(digits) > 1 and digits[-1] == 0:
            digits.pop()
        if len(digits) > 15 or decimal.adjusted() > 307 or decimal and decimal.adjusted() < -307:
            message = "XLSX values outside Excel's numeric precision/range were stored as text."
            if message not in warnings:
                warnings.append(message)
            return str(value), "General"
        if column.kind == "money":
            pattern = f'"{column.currency or "USD"}" #,##0.00'
        elif column.kind == "percent":
            pattern = "0.00%"
        if isinstance(value, Decimal):
            value = (
                int(value)
                if value == value.to_integral_value() and abs(value) < 1e15
                else float(value)
            )
    elif isinstance(value, datetime):
        if value.tzinfo is not None or value.year < 1900:
            return value.isoformat(), "General"
        if pattern == "General":
            pattern = "yyyy-mm-dd hh:mm:ss"
    elif isinstance(value, date):
        if value.year < 1900:
            return value.isoformat(), "General"
        if pattern == "General":
            pattern = "yyyy-mm-dd"
    elif isinstance(value, (time, timedelta)):
        if isinstance(value, time) and value.tzinfo is not None:
            return value.isoformat(), "General"
        if pattern == "General":
            pattern = "[h]:mm:ss" if isinstance(value, timedelta) else "hh:mm:ss"
    return value, pattern


def render(ctx, destination):
    book = Workbook()
    book.remove(book.active)
    doc, page = ctx.document, ctx.settings.page
    book.properties.title = doc.title
    book.properties.creator = doc.author
    book.properties.description = doc.description
    colors = ctx.colors
    typography = ctx.typography
    components = ctx.components
    used_names = set()

    def new_sheet(name):
        original = re.sub(r"[\[\]:*?/\\\x00-\x1f]", "_", name).strip("'") or "Table"
        name, serial = original[:31], 1
        while name.casefold() in used_names:
            serial += 1
            suffix = f" ({serial})"
            name = original[: 31 - len(suffix)] + suffix
        used_names.add(name.casefold())
        sheet = book.create_sheet(name)
        sheet.sheet_view.showGridLines = False
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.sheet_properties.outlinePr.summaryBelow = True
        sheet.sheet_properties.tabColor = colors["header_background"][1:]
        sheet.page_setup.paperSize = getattr(sheet, f"PAPERSIZE_{page.size.upper()}")
        sheet.page_setup.orientation = page.orientation
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        for side, margin in zip(("top", "right", "bottom", "left"), page.margins):
            setattr(sheet.page_margins, side, margin / 25.4)
        sheet.page_margins.header = min(page.margins[0] / 2, 7) / 25.4
        sheet.page_margins.footer = min(page.margins[2] / 2, 7) / 25.4
        sheet.print_options.horizontalCentered = ctx.alignment == "center"
        if doc.header:
            sheet.oddHeader.center.text = doc.header.replace("&", "&&")
        if doc.footer:
            sheet.oddFooter.left.text = doc.footer.replace("&", "&&")
        if ctx.page_numbers:
            sheet.oddFooter.right.text = "&P"
        return sheet

    @lru_cache(maxsize=160)
    def cell_style(role, align, numeric_font=False):
        bg = colors[role] if role in colors else colors["selected"]
        head = role == "header_background"
        fg = colors["header_text" if head else "text"]
        bold = (
            typography["header_weight"] >= 600
            if head
            else role in {"total", "subtotal", "selected"}
        )
        family = typography["numeric_family" if numeric_font else "font_family"].split(",")[0]
        font = Font(
            name=family.strip().strip("'"), size=typography["font_size"], color=fg[1:], bold=bold
        )
        fill = PatternFill("solid", fgColor=bg[1:])
        vert = (
            "center"
            if components["vertical_alignment"] == "middle"
            else components["vertical_alignment"]
        )
        align = Alignment(horizontal=align, vertical=vert, wrap_text=components["wrap"])
        grid = components["grid"] if components["border_width"] else "none"
        v = Side(style="thin", color=colors["border"][1:]) if grid == "full" else Side()
        h = Side(style="thin", color=colors["divider"][1:]) if grid != "none" else Side()
        top = Side(style="medium", color=colors["accent"][1:]) if role == "total" else h
        return font, fill, align, Border(top=top, bottom=h, left=v, right=v)

    def styled(cell, value, role, align, number_format=None):
        put(cell, value)
        cell.font, cell.fill, cell.alignment, cell.border = cell_style(role, align, numeric(value))
        if number_format:
            cell.number_format = number_format

    def picture(sheet, item, row):
        image = SheetImage(BytesIO(item.png))
        max_width = min(item.width_mm, page.width) * 96 / 25.4
        image.height = image.height * max_width / image.width
        image.width = max_width
        sheet.add_image(image, f"A{row}")
        sheet.row_dimensions[row].height = min(409, image.height * 0.75 + 4)

    narrative = None
    next_row = 1

    def prose():
        nonlocal narrative, next_row
        if narrative is None:
            narrative = new_sheet("Document")
            narrative.column_dimensions["A"].width = 95
            next_row = 1
        return narrative

    def append_prose():
        nonlocal next_row
        sheet = prose()
        row = next_row
        next_row += 1
        return sheet, row

    def label(value, role="odd"):
        if not value:
            return
        sheet, row = append_prose()
        styled(sheet.cell(row, 1), value, role, ctx.alignment)
        estimate = sum(max(1, (len(line) + 75) // 76) for line in value.split("\n"))
        sheet.row_dimensions[row].height = min(409, 16 * estimate + 4)

    if doc.logo:
        sheet, row = append_prose()
        picture(sheet, doc.logo, row)
    label(doc.title, "header_background")
    for value in (doc.subtitle, doc.description, doc.author, doc.organization, doc.date):
        label(value)

    def tabulate(source):
        nonlocal narrative
        narrative = None
        count = len(source.columns)
        if count > 16_384:
            raise StylerError("Table exceeds Excel's 16,384-column limit.")
        sheet = new_sheet(source.name or "Table")
        if len(source.rows) + len(source.row_groups) + 2 > 1_048_576:
            raise StylerError("Table exceeds Excel's row limit.")
        row = 1
        if source.has_header and source.groups and components["group_headers"]:
            index = 1
            for group in source.groups:
                last = index + group.span - 1
                styled(sheet.cell(row, index), group.label, "selected", "left")
                if last > index:
                    sheet.merge_cells(
                        start_row=row, start_column=index, end_row=row, end_column=last
                    )
                index = last + 1
            row += 1
        header_row = row if source.has_header else None
        sizes = []
        for index, col in enumerate(source.columns, 1):
            sample = [col.name, *(str(line[index - 1].value or "") for line in source.rows[:100])]
            longest = max((len(part) for item in sample for part in item.splitlines()), default=0)
            units = min(
                70,
                max(
                    7,
                    col.width
                    if col.width is not None
                    else longest + 3
                    if ctx.settings.table.auto_width
                    else 16,
                ),
            )
            sheet.column_dimensions[get_column_letter(index)].width = units
            sizes.append(units)
            if header_row:
                styled(
                    sheet.cell(row, index), col.name, "header_background", col.alignment or "left"
                )
        if header_row:
            sheet.row_dimensions[row].height = max(
                15, ctx.spacing["header_height"] * ctx.density * 0.75
            )
            if ctx.feature("repeat_header"):
                sheet.print_title_rows = f"1:{header_row}"
            row += 1
        freeze = ctx.settings.table.freeze_columns
        if freeze >= count:
            raise StylerError("table.freeze_columns must leave at least one unfrozen column.")
        if (header_row and ctx.feature("freeze_header")) or freeze:
            sheet.freeze_panes = (
                f"{get_column_letter(freeze + 1)}{row if ctx.feature('freeze_header') else 1}"
            )
        regions = []
        start = row
        grouped = False
        for index, values in enumerate(source.rows):
            if index in source.row_groups:
                if row > start:
                    regions.append((start, row - 1))
                styled(sheet.cell(row, 1), source.row_groups[index], "selected", "left")
                if count > 1:
                    sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=count)
                row += 1
                start = row
                grouped = True
            role = source.row_roles.get(index)
            lines = 1
            for col_num, (record, col, width) in enumerate(zip(values, source.columns, sizes), 1):
                value, pattern = excel_value(record, col, doc.warnings)
                styled(
                    sheet.cell(row, col_num),
                    value,
                    role or ("even" if index % 2 else "odd"),
                    alignment(record, col, components["alignment"]),
                    pattern,
                )
                if isinstance(value, str):
                    size = max(1, int(width - 2))
                    lines = max(
                        lines,
                        sum(max(1, (len(part) + size - 1) // size) for part in value.split("\n")),
                    )
            dimension = sheet.row_dimensions[row]
            dimension.height = min(
                409,
                max(
                    ctx.spacing["row_height"] * ctx.density * 0.75,
                    lines * typography["font_size"] * 1.25 + 4,
                ),
            )
            if grouped and not role:
                dimension.outlineLevel = 1
            row += 1
        if row > start:
            regions.append((start, row - 1))
        if header_row and ctx.feature("filter"):
            if source.row_groups or source.row_roles:
                message = "XLSX AutoFilter disabled on tables with inline groups or summary rows."
                if message not in doc.warnings:
                    doc.warnings.append(message)
            else:
                sheet.auto_filter.ref = f"A{header_row}:{get_column_letter(count)}{row - 1}"
        native_rules(sheet, source, ctx, regions)

    def blocks(items):
        for item in items:
            if isinstance(item, Table):
                tabulate(item)
            elif isinstance(item, Paragraph):
                label(item.text, "header_background" if item.role == "heading" else "odd")
            elif isinstance(item, Section):
                label(item.title, "header_background")
                blocks(item.blocks)
            elif isinstance(item, ListBlock):
                for index, entry in enumerate(item.items, item.start):
                    label(f"{index}. {entry}" if item.ordered else f"• {entry}")
            elif isinstance(item, Image):
                sheet, row = append_prose()
                picture(sheet, item, row)
            elif isinstance(item, Break):
                if item.page:
                    sheet = prose()
                    if next_row == 1:
                        append_prose()
                    row = next_row - 1
                    sheet.row_breaks.append(RowBreak(id=row))
                else:
                    sheet, row = append_prose()
                    styled(sheet.cell(row, 1), "", "selected", "left")

    blocks(doc.blocks)
    if not book.worksheets:
        new_sheet("Document")
    book.save(destination)
