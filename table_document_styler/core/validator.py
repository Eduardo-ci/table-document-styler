import zipfile

from bs4 import BeautifulSoup
from docx import Document as WordDocument
from lxml.etree import LxmlError
from openpyxl import load_workbook

from ..exceptions import StylerError
from ..readers.base import check_office


def validate(path, format_name):
    try:
        if format_name == "html":
            soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
            if not (soup.html and soup.head and soup.body and soup.find(["main", "article"])):
                raise StylerError("Expected generated HTML with a document body.")
            return {"format": "html", "tables": len(soup.find_all("table"))}
        if format_name == "pdf":
            try:
                from pypdf import PdfReader
                from pypdf.errors import PdfReadError
            except ImportError as error:
                raise StylerError("PDF validation requires the [pdf] extra.") from error
            try:
                with path.open("rb") as stream:
                    reader = PdfReader(stream, strict=True)
                    if not reader.pages:
                        raise StylerError("PDF has no pages.")
                    return {"format": "pdf", "pages": len(reader.pages)}
            except PdfReadError as error:
                raise StylerError(f"Invalid PDF: {error}") from error
        if format_name not in {"docx", "xlsx"}:
            raise StylerError(f"Unsupported output format: {format_name}.")
        check_office(path, "word/document.xml" if format_name == "docx" else "xl/workbook.xml")
        if format_name == "docx":
            word = WordDocument(path)
            return {"format": "docx", "tables": len(word.tables), "sections": len(word.sections)}
        with path.open("rb") as stream:
            book = load_workbook(stream, read_only=True, keep_links=False)
            try:
                if not book.worksheets:
                    raise StylerError("Workbook has no worksheets.")
                return {"format": "xlsx", "sheets": book.sheetnames}
            finally:
                book.close()
    except StylerError:
        raise
    except (OSError, ValueError, KeyError, LxmlError, zipfile.BadZipFile, TypeError) as error:
        raise StylerError(f"Invalid {format_name.upper()} file: {error}") from error
