import json
from decimal import Decimal

from ..core.models import Document
from ..core.normalizer import matrix
from ..exceptions import StylerError
from .base import read_text


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise StylerError("JSON contains duplicate object keys.")
    return result


def invalid_number(value):
    raise StylerError(f"Invalid JSON number: {value}.")


def structured(data, name=None):
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not data:
        raise StylerError("Expected a nonempty array or object.")
    if all(isinstance(item, dict) for item in data):
        keys = list(dict.fromkeys(key for record in data for key in record))
        if not keys:
            raise StylerError("JSON records have no fields.")
        return matrix([keys, *[[record.get(key) for key in keys] for record in data]], name=name)
    if all(isinstance(item, list) for item in data):
        return matrix(data, name=name, header=False)
    return matrix([[item] for item in data], name=name, header=False)


def read(path, options):
    data = json.loads(
        read_text(path, options.encoding),
        parse_float=Decimal,
        parse_int=Decimal,
        parse_constant=invalid_number,
        object_pairs_hook=unique_object,
    )
    return Document([structured(data)])
