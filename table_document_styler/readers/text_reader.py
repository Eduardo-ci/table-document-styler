import re

from ..core.models import Document, ListBlock
from ..core.normalizer import matrix
from ..exceptions import StylerError
from .base import read_text
from .csv_reader import delimited

MARKER = re.compile(r"^\s*(?:(\d+)[.)]|[-*+•])\s+(.*)$")


def read(path, options):
    text = read_text(path, options.encoding)
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise StylerError("Empty text file.")
    if options.delimiter or all("\t" in line for line in lines):
        return Document(
            [
                matrix(
                    delimited(text, options.delimiter or "\t"),
                    header=not options.no_header,
                    infer_text=not options.text_values,
                )
            ]
        )
    matches = [MARKER.match(line) for line in lines]
    if all(matches):
        numbers = [int(match[1]) if match[1] else None for match in matches]
        if all(number is None for number in numbers):
            return Document([ListBlock([match[2] for match in matches])])
        if numbers[0] is not None and numbers == list(range(numbers[0], numbers[0] + len(lines))):
            return Document([ListBlock([match[2] for match in matches], True, numbers[0])])
    return Document([ListBlock(lines)])
