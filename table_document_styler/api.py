import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .config import Settings, settings
from .core.composer import compose
from .core.models import tables
from .core.style_engine import load_theme
from .core.validator import validate
from .exceptions import StylerError
from .readers import read_document
from .renderers import RENDERERS
from .renderers.base import RenderContext
from .renderers.pdf_renderer import backend


@dataclass(frozen=True)
class Result:
    path: Path
    format: str
    style: str
    warnings: tuple[str, ...]
    validation: dict
    dry_run: bool


def output_format(path, requested=None):
    suffix = path.suffix.lower().lstrip(".")
    suffix = "html" if suffix == "htm" else suffix
    format_name = requested.casefold() if requested is not None else suffix
    if format_name not in RENDERERS:
        raise StylerError(f"Unsupported output format: {format_name or '(no extension)'}.")
    if suffix != format_name:
        raise StylerError(f"Output extension must match --format {format_name}.")
    return format_name


def check_destination(path, overwrite):
    if path.is_dir():
        raise StylerError(f"Output is a directory: {path}.")
    if not overwrite and os.path.lexists(path):
        raise StylerError(f"Output exists: {path}. Use --overwrite to replace it.")
    parent = path.parent
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    if not parent.is_dir():
        raise StylerError(f"Output parent is not a directory: {parent}.")


def publish(path, overwrite, write, verify):
    check_destination(path, overwrite)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as file:
            temporary = Path(file.name)
        try:
            write(temporary)
            result = verify(temporary)
            if overwrite:
                os.replace(temporary, path)
            else:
                # An exclusive, atomic directory entry: a concurrent writer cannot be clobbered.
                os.link(temporary, path)
            return result
        finally:
            temporary.unlink(missing_ok=True)
    except FileExistsError as error:
        raise StylerError(f"Output exists: {path}. Use --overwrite to replace it.") from error
    except (OSError, ValueError, OverflowError) as error:
        if isinstance(error, StylerError):
            raise
        raise StylerError(f"Cannot create {path}: {error}") from error


def inspect_document(document):
    return {
        "tables": [
            {
                "index": index,
                "name": table.name,
                "rows": len(table.rows),
                "columns": [column.name for column in table.columns],
                "header": table.has_header,
            }
            for index, table in enumerate(tables(document.blocks), 1)
        ],
        "blocks": [type(block).__name__ for block in document.blocks],
        "warnings": document.warnings,
    }


def compatibility(context, format_name):
    warnings = context.document.warnings
    opts = context.settings.table
    features = {
        "sort": {"html"},
        "sticky": {"html"},
        "filter": {"html", "xlsx"},
        "freeze_header": {"xlsx"},
        "freeze_columns": {"xlsx"},
        "repeat_header": {"html", "pdf", "docx", "xlsx"},
    }
    for key, formats in features.items():
        if getattr(opts, key) and format_name not in formats:
            warnings.append(f"{key} is unavailable in {format_name.upper()}.")
    if context.page_numbers and format_name == "html":
        warnings.append("Page numbering is not generated in browser HTML.")
    if format_name == "xlsx" and context.document.logo:
        warnings.append("XLSX places the logo in the document sheet, anchored at the left.")
    if format_name != "html" and any(context.components[key] for key in ("shadow", "radius")):
        warnings.append(f"Rounded corners and shadows are omitted in {format_name.upper()}.")
    if format_name in {"docx", "xlsx"} and context.components["print_light"]:
        warnings.append("This format has no separate light print palette; export a light theme.")


def convert(input=None, output=None, *, config=None, options=None, **overrides):
    """Convert through the same validated pipeline used by the command line."""
    if options is not None:
        if (
            not isinstance(options, Settings)
            or any(value is not None for value in (input, output, config))
            or overrides
        ):
            raise StylerError("Use either a Settings instance or conversion arguments.")
        cfg = options
    else:
        if input is not None:
            overrides["input"] = os.fspath(input)
        if output is not None:
            overrides["output"] = os.fspath(output)
        if "theme_file" in overrides:
            overrides["theme_file"] = os.fspath(overrides["theme_file"])
        cfg = settings(config, overrides)
    format_name = output_format(cfg.output, cfg.format)
    if cfg.input.resolve() == cfg.output.resolve() or (
        cfg.input.exists() and cfg.output.exists() and cfg.input.samefile(cfg.output)
    ):
        raise StylerError("Input and output refer to the same file.")
    check_destination(cfg.output, cfg.overwrite)
    style, tokens = load_theme(cfg.style, cfg.theme_file, cfg.tokens, cfg.table.density)
    document = compose(read_document(cfg.input, cfg.reader), cfg)
    context = RenderContext(document, cfg, style, tokens)
    compatibility(context, format_name)
    if format_name == "pdf":
        backend()
    report = inspect_document(document)
    if not cfg.dry_run:
        report = publish(
            cfg.output,
            cfg.overwrite,
            lambda path: RENDERERS[format_name](context, path),
            lambda path: validate(path, format_name),
        )
    return Result(cfg.output, format_name, style, tuple(document.warnings), report, cfg.dry_run)
