from datetime import time

import xlrd
from openpyxl import load_workbook

from ..core.models import Cell, Document
from ..core.normalizer import matrix
from ..exceptions import StylerError
from .base import check_office


def selected(names, choice):
    if choice is None:
        return names
    if choice in names:
        return [choice]
    if choice.isascii() and choice.isdigit() and len(choice) < 10:
        index = int(choice) - 1
        if 0 <= index < len(names):
            return [names[index]]
    raise StylerError(f"Unknown sheet {choice!r}; available: {', '.join(names)}.")


def unpack_xlsx(path, options, document):
    check_office(path, "xl/workbook.xml")
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        for name in selected([sheet.title for sheet in book.worksheets], options.sheet):
            sheet = book[name]
            sheet.reset_dimensions()  # Producers sometimes declare a smaller used range.
            rows = []
            formula_count = 0
            cell_count = 0
            for source in sheet.iter_rows():
                row = [Cell(cell.value, getattr(cell, "number_format", None)) for cell in source]
                formula_count += sum(cell.data_type == "f" for cell in source)
                for index, cell in enumerate(source):
                    if cell.data_type == "f" and not isinstance(row[index].value, str):
                        raise StylerError(f"Unsupported array/data-table formula in {name!r}.")
                cell_count += len(row)
                if cell_count > 2_000_000 or len(rows) >= 250_000:
                    raise StylerError(f"Worksheet exceeds cell or row limit: {name!r}.")
                rows.append(row)
            if formula_count:
                document.warnings.append(f"{name}: {formula_count} formula(s) imported as text.")
            yield name, rows
    finally:
        book.close()


def unpack_xls(path, options, document):
    book = xlrd.open_workbook(path, on_demand=True, formatting_info=True)
    try:
        document.warnings.append("Legacy XLS: formula cells expose their cached values only.")
        for name in selected(book.sheet_names(), options.sheet):
            sheet = book.sheet_by_name(name)
            if sheet.nrows * sheet.ncols > 2_000_000:
                raise StylerError(f"Worksheet exceeds cell limit: {name!r}.")
            rows = []
            for index in range(sheet.nrows):
                row = []
                for cell in sheet.row(index):
                    value = cell.value
                    if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                        value = None
                    elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                        value = bool(value)
                    elif cell.ctype == xlrd.XL_CELL_DATE:
                        value = xlrd.xldate_as_datetime(value, book.datemode)
                        if 0 <= cell.value < 1:
                            value = time(value.hour, value.minute, value.second, value.microsecond)
                    elif cell.ctype == xlrd.XL_CELL_ERROR:
                        value = xlrd.error_text_from_code.get(value, f"Excel error {value}")
                    number_format = None
                    if cell.xf_index is not None:
                        record = book.format_map.get(book.xf_list[cell.xf_index].format_key)
                        number_format = record.format_str if record else None
                    row.append(Cell(value, number_format))
                rows.append(row)
            yield name, rows
    finally:
        book.release_resources()


def read(path, options):
    document = Document()
    unpack = unpack_xlsx if path.suffix.lower() == ".xlsx" else unpack_xls
    for name, rows in unpack(path, options, document):
        while rows and all(cell.value is None for cell in rows[-1]):
            rows.pop()
        if rows:
            document.blocks.append(matrix(rows, name=name, header=not options.no_header))
        else:
            document.warnings.append(f"Empty worksheet skipped: {name}.")
    return document
