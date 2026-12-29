import argparse
import json
import platform
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from . import __version__
from .api import convert, inspect_document, output_format
from .config import merge
from .core.style_engine import list_styles
from .core.validator import validate
from .exceptions import StylerError
from .preview import preview
from .readers import read_document
from .readers.base import ReadOptions
from .renderers.pdf_renderer import backend


def reader_args(parser):
    parser.add_argument("--encoding", help="Text codec (default UTF-8/BOM detection)")
    parser.add_argument("--delimiter", help=r"Explicit CSV/TSV/TXT separator, e.g. ';' or '\t'")
    parser.add_argument("--sheet", help="Excel sheet name or 1-based index")
    parser.add_argument(
        "--no-header", action="store_true", help="Treat the first table row as data"
    )
    parser.add_argument("--text-values", action="store_true", help="Do not infer text table types")


def parser():
    root = argparse.ArgumentParser(
        prog="table-document-styler", description="Style and convert tabular documents locally."
    )
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subs = root.add_subparsers(dest="command", required=True)
    conversion = subs.add_parser("convert", help="Convert a source document")
    conversion.argument_default = argparse.SUPPRESS
    for key in (
        "input",
        "output",
        "title",
        "subtitle",
        "description",
        "author",
        "organization",
        "header-text",
        "footer-text",
        "intro-file",
        "logo",
        "theme-file",
        "config",
        "style",
        "font-family",
        "table",
        "locale",
    ):
        conversion.add_argument(f"--{key}")
    conversion.add_argument("--format", choices=("html", "pdf", "docx", "xlsx"))
    conversion.add_argument("--logo-position", choices=("left", "center", "right"))
    conversion.add_argument("--page-size", choices=("A4", "A3", "Letter", "Legal"))
    orientation = conversion.add_mutually_exclusive_group()
    for choice in ("portrait", "landscape"):
        orientation.add_argument(
            f"--{choice}", dest="orientation", action="store_const", const=choice
        )
    conversion.add_argument("--margin", type=float, help="All page margins in mm")
    conversion.add_argument("--font-size", type=float, help="Base font size in points")
    conversion.add_argument("--density", choices=("compact", "normal", "comfortable"))
    for key in (
        "repeat-header",
        "freeze-header",
        "filter",
        "sort",
        "sticky",
        "page-numbers",
        "print-light",
    ):
        conversion.add_argument(f"--{key}", action=argparse.BooleanOptionalAction)
    for key in ("overwrite", "dry-run", "verbose"):
        conversion.add_argument(f"--{key}", action="store_true")
    reader_args(conversion)
    subs.add_parser("list-styles", help="List built-in themes")
    previews = subs.add_parser("preview", help="Render the sample or the full HTML catalog")
    previews.add_argument("--style", default="all", choices=("all", *list_styles()))
    previews.add_argument("--output", required=True, type=Path)
    previews.add_argument("--overwrite", action="store_true")
    inspect = subs.add_parser("inspect", help="Read the source and report its structure")
    inspect.add_argument("--input", required=True, type=Path)
    reader_args(inspect)
    validation = subs.add_parser("validate", help="Validate a generated file")
    validation.add_argument("--input", required=True, type=Path)
    subs.add_parser("doctor", help="Probe local renderers and PDF's native dependencies")
    return root


def cli_options(arguments):
    nested = {
        key: ("document", key)
        for key in ("title", "subtitle", "description", "author", "organization", "intro_file")
    }
    nested.update(
        {
            "header_text": ("document", "header", "text"),
            "footer_text": ("document", "footer", "text"),
            "logo": ("document", "header", "logo"),
            "logo_position": ("document", "header", "logo_position"),
            "page_numbers": ("document", "footer", "page_numbers"),
            "page_size": ("page", "size"),
            "orientation": ("page", "orientation"),
            "margin": ("page", "margins"),
            "font_family": ("tokens", "typography", "font_family"),
            "font_size": ("tokens", "typography", "font_size"),
            "print_light": ("tokens", "components", "print_light"),
            "table": ("table_selector",),
        }
    )
    for key in ("density", "repeat_header", "freeze_header", "filter", "sort", "sticky"):
        nested[key] = ("table", key)
    for key in ("encoding", "delimiter", "sheet", "no_header", "text_values"):
        nested[key] = ("reader", key)
    result = {}
    for key, value in arguments.items():
        option = value
        for name in reversed(nested.get(key, (key,))):
            option = {name: option}
        result = merge(result, option)
    return result


def pretty(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def doctor():
    print(f"Python: {platform.python_version()} | {platform.system()} {platform.machine()}")
    for name in ("Jinja2", "python-docx", "openpyxl", "WeasyPrint", "pypdf"):
        try:
            print(f"{name}: {version(name)}")
        except PackageNotFoundError:
            print(f"{name}: not installed")
    print("HTML / DOCX / XLSX: available")
    try:
        from pypdf import PdfReader
        from weasyprint.text.ffi import pango

        engine, fetcher = backend()
        from io import BytesIO

        data = engine(string="<p>PDF probe ñ</p>", url_fetcher=fetcher()).write_pdf()
        if "PDF probe" not in PdfReader(BytesIO(data)).pages[0].extract_text():
            raise StylerError("Pango font output was not readable; install a system font.")
        print(f"PDF: available (Pango {pango.pango_version()})")
    except (ImportError, OSError, StylerError) as error:
        print(f"PDF: unavailable ({error})")
        return 1
    return 0


def main(argv=None):
    arguments = vars(parser().parse_args(argv))
    command = arguments.pop("command")
    try:
        if command == "doctor":
            return doctor()
        if command == "list-styles":
            print("\n".join(list_styles()))
        elif command == "inspect":
            source = arguments.pop("input")
            pretty(inspect_document(read_document(source, ReadOptions(**arguments))))
        elif command == "validate":
            source = arguments["input"]
            pretty(validate(source, output_format(source)))
        elif command == "preview":
            pretty(preview(**arguments))
        else:
            config = arguments.pop("config", None)
            verbose = arguments.pop("verbose", False)
            result = convert(config=config, **cli_options(arguments))
            print(
                f"{'Dry run' if result.dry_run else 'Created'}: {result.path} "
                f"({result.format}, {result.style})"
            )
            if verbose or result.dry_run:
                pretty(result.validation)
            for warning in result.warnings:
                print(f"Warning: {warning}", file=sys.stderr)
    except (StylerError, OSError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
