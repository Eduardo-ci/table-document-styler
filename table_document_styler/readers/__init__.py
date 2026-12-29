import csv
import zipfile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from defusedxml.common import DefusedXmlException
from docx.opc.exceptions import PackageNotFoundError
from lxml.etree import LxmlError
from openpyxl.utils.exceptions import InvalidFileException
from xlrd import XLRDError

from ..exceptions import StylerError
from . import (
    csv_reader,
    docx_reader,
    excel_reader,
    html_reader,
    json_reader,
    markdown_reader,
    text_reader,
    xml_reader,
)
from .base import ReadOptions, check_file

READERS = {
    ".csv": csv_reader,
    ".tsv": csv_reader,
    ".xlsx": excel_reader,
    ".xls": excel_reader,
    ".docx": docx_reader,
    ".txt": text_reader,
    ".json": json_reader,
    ".md": markdown_reader,
    ".markdown": markdown_reader,
    ".html": html_reader,
    ".htm": html_reader,
    ".xml": xml_reader,
}


def read_document(path: str | Path, options: ReadOptions | None = None):
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise StylerError(f"Unsupported input extension: {path.suffix or '(none)'}.")
    options = options or ReadOptions()
    if options.sheet is not None and reader != excel_reader:
        raise StylerError("--sheet applies only to Excel input.")
    if options.delimiter is not None and reader not in {csv_reader, text_reader}:
        raise StylerError("--delimiter applies only to CSV, TSV and TXT.")
    try:
        check_file(path)
        result = reader.read(path, options)
    except StylerError:
        raise
    except UnicodeDecodeError as error:
        raise StylerError(f"{path.name}: invalid text encoding; use --encoding.") from error
    except (
        OSError,
        ValueError,
        LookupError,
        csv.Error,
        zipfile.BadZipFile,
        ParseError,
        LxmlError,
        XLRDError,
        PackageNotFoundError,
        InvalidFileException,
        RecursionError,
        DefusedXmlException,
        TypeError,
        AttributeError,
        OverflowError,
    ) as error:
        raise StylerError(f"Cannot read {path.name}: {error}") from error
    if not result.blocks:
        raise StylerError(f"No compatible content in {path.name}. {' '.join(result.warnings)}")
    return result
