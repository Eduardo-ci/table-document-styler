import csv
import io

from ..core.models import Document
from ..core.normalizer import matrix
from ..exceptions import StylerError
from .base import read_text


def delimited(text, delimiter=None):
    if delimiter == r"\t":
        delimiter = "\t"
    if delimiter is None:
        lines = [line for line in text.splitlines() if line.strip()]
        try:
            delimiter = csv.Sniffer().sniff("\n".join(lines[:25])[:8192], ",;\t|").delimiter
        except csv.Error:
            if lines and any(char in lines[0] for char in ",;\t|"):
                raise StylerError("Ambiguous separator; specify --delimiter.") from None
            delimiter = ","
    if len(delimiter) != 1 or delimiter in '\r\n"':
        raise StylerError("Delimiter must be a single character other than quotes or newlines.")
    return [
        row
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
        if row
    ]


def read(path, options):
    separator = options.delimiter or ("\t" if path.suffix.lower() == ".tsv" else None)
    rows = delimited(read_text(path, options.encoding), separator)
    return Document(
        [matrix(rows, header=not options.no_header, infer_text=not options.text_values)]
    )
