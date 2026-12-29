"""Convert tables, lists and structured records into styled documents."""

from .api import Result, convert
from .exceptions import StylerError
from .readers import read_document

__version__ = "0.1.1"
__all__ = ["Result", "StylerError", "convert", "read_document"]
