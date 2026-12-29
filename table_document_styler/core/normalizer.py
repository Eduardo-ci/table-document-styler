import json
import math
import re
from datetime import date
from decimal import Decimal

from ..exceptions import StylerError
from .models import Cell, Column, Table

DECIMAL = re.compile(r"[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def infer(value):
    """Conservative inference for delimited/plain/table text; identifiers stay text."""
    if not isinstance(value, str):
        return value
    if DECIMAL.fullmatch(value):
        return Decimal(value)
    if ISO_DATE.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    return value


def json_text(value):
    """Serialize nested JSON without casting arbitrary-precision numbers to floats."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(map(json_text, value)) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ", ".join(
                f"{json.dumps(key, ensure_ascii=False)}: {json_text(item)}"
                for key, item in value.items()
            )
            + "}"
        )
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def normalize(value, infer_text=False):
    if isinstance(value, Cell):
        return value
    if isinstance(value, (dict, list)):
        return Cell(json_text(value))
    if isinstance(value, float) and not math.isfinite(value):
        raise StylerError("Non-finite numbers are not supported.")
    return Cell(infer(value) if infer_text else value)


def matrix(rows, *, name=None, header=True, infer_text=False):
    if not rows or not any(rows):
        raise StylerError(f"Empty table{f': {name}' if name else ''}.")
    width = max(map(len, rows))
    if width * len(rows) > 2_000_000:
        raise StylerError("Table exceeds the 2,000,000-cell limit.")
    if header:
        headings, *rows = rows
    else:
        headings = []
    columns = []
    for index in range(width):
        label = headings[index] if index < len(headings) else None
        if isinstance(label, Cell):
            label = label.value
        columns.append(
            Column(f"Column {index + 1}" if label is None or not str(label).strip() else str(label))
        )
    return Table(
        columns,
        [
            [normalize(item, infer_text) for item in row] + [Cell()] * (width - len(row))
            for row in rows
        ],
        name,
        header,
    )
