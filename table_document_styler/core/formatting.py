import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation, localcontext

from babel.dates import format_date, format_datetime, format_time
from babel.numbers import format_currency, format_decimal, format_percent

from .composer import OPERATORS

NUMERIC = (int, float, Decimal)


def numeric(value):
    return isinstance(value, NUMERIC) and not isinstance(value, bool)


def converted(cell, column):
    value = cell.value
    if value is None:
        return None
    if column.kind == "text":
        return str(value)
    if column.kind == "date" and isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return value
    if column.kind in {"money", "percent", "number"} and isinstance(value, str):
        try:
            number = Decimal(value.removesuffix("%") if column.kind == "percent" else value)
            if number.is_finite():
                if column.kind == "percent" and value.endswith("%"):
                    return Decimal(
                        (
                            number.as_tuple().sign,
                            number.as_tuple().digits,
                            number.as_tuple().exponent - 2,
                        )
                    )
                return number
        except InvalidOperation:
            pass
    return value


def value_text(cell, column, locale=None):
    value = converted(cell, column)
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if numeric(value):
        value = Decimal(str(value))
        if value.adjusted() > 60 or value.adjusted() < -100:
            return str(value)
        with localcontext() as precision:
            precision.prec = max(precision.prec, len(value.as_tuple().digits) + 104)
            return number_text(value, cell.number_format or "", column, locale)
    if isinstance(value, datetime):
        return format_datetime(value, locale=locale) if locale else value.isoformat(" ")
    if isinstance(value, date):
        return format_date(value, locale=locale) if locale else value.isoformat()
    if isinstance(value, time):
        return format_time(value, locale=locale) if locale else value.isoformat()
    return str(value)


def number_text(value, pattern, column, locale):
    default_locale = locale or "en_US"
    fixed = re.fullmatch(r"(0+)(?:\.(0+))?", pattern)
    if column.kind == "percent" or pattern.strip().endswith("%"):
        return format_percent(value, locale=default_locale, decimal_quantization=False)
    excel_currency = re.match(r'^(?:\[\$([A-Z]{3})-[^\]]+\]|"?([$€£¥])"?)', pattern)
    if column.kind == "money" or excel_currency:
        code = "USD"
        if excel_currency:
            code = (
                excel_currency[1]
                or {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY"}[excel_currency[2]]
            )
        return format_currency(
            value, column.currency or code, locale=default_locale, decimal_quantization=False
        )
    if fixed and len(fixed[1]) <= 32:
        integer, decimals = fixed.groups()
        picture = integer + ("." + decimals if decimals else "")
        return format_decimal(
            value, format=picture, locale=default_locale, decimal_quantization=False
        )
    if locale:
        return format_decimal(value, locale=locale, decimal_quantization=False)
    return str(value)


def alignment(cell, column, default="left"):
    if column.alignment:
        return column.alignment
    value = converted(cell, column)
    return "right" if numeric(value) else default


def state_for(table, index, cell, badges):
    value = converted(cell, table.columns[index])
    if value is None:
        return None
    for rule in table.rules:
        if rule.column == index:
            try:
                if OPERATORS[rule.operator](value, rule.value):
                    return rule.state
            except TypeError:
                continue
    if badges and isinstance(value, str):
        by_status = {
            "paid": "success",
            "active": "success",
            "approved": "success",
            "pagado": "success",
            "aprobado": "success",
            "activo": "success",
            "pending": "warning",
            "pendiente": "warning",
            "review": "warning",
            "failed": "error",
            "error": "error",
            "rechazado": "error",
            "overdue": "error",
            "draft": "info",
            "borrador": "info",
            "info": "info",
        }
        return by_status.get(value.strip().casefold())
    return None


def widths(table, auto=True):
    weights = []
    for index, column in enumerate(table.columns):
        if column.width is not None:
            weights.append(column.width)
        elif auto:
            sample = [column.name, *(str(row[index].value or "") for row in table.rows[:100])]
            weights.append(
                max(
                    5,
                    min(
                        38,
                        max(
                            (len(line) for item in sample for line in item.splitlines()), default=0
                        ),
                    ),
                )
            )
        else:
            weights.append(1)
    total = sum(weights)
    return [weight / total for weight in weights]


def sort_value(value):
    if numeric(value):
        return "number", str(value)
    if isinstance(value, (date, time, timedelta)):
        return "date", str(value)
    return "text", "" if value is None else str(value)
