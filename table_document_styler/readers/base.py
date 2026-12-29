import codecs
import zipfile
from dataclasses import dataclass
from pathlib import Path

from ..exceptions import StylerError

MAX_BYTES = 50 * 1024 * 1024


@dataclass(frozen=True)
class ReadOptions:
    encoding: str | None = None
    delimiter: str | None = None
    no_header: bool = False
    sheet: str | None = None
    text_values: bool = False


def check_file(path: Path, limit=MAX_BYTES):
    if not path.is_file():
        raise StylerError(f"File not found: {path}")
    if path.stat().st_size > limit:
        raise StylerError(f"File exceeds {limit // (1024 * 1024)} MiB: {path}")


def decode(data: bytes, encoding=None):
    if encoding:
        return data.decode(encoding)
    for bom, codec in (
        (codecs.BOM_UTF32_LE, "utf-32"),
        (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF16_LE, "utf-16"),
        (codecs.BOM_UTF16_BE, "utf-16"),
    ):
        if data.startswith(bom):
            return data.decode(codec)
    return data.decode("utf-8-sig")


def read_text(path: Path, encoding=None):
    check_file(path)
    text = decode(path.read_bytes(), encoding)
    if "\0" in text:
        raise StylerError("NUL in text: specify --encoding for non-UTF-8 input.")
    return text


def check_office(path: Path, required: str):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        names = [item.filename for item in entries]
        if required not in names or len(names) != len(set(names)):
            raise StylerError("Invalid Office package.")
        if len(entries) > 10_000 or sum(item.file_size for item in entries) > 150 * 1024**2:
            raise StylerError("Office package exceeds safe expansion limits.")
