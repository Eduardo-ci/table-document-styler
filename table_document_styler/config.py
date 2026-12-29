import math
from dataclasses import dataclass, field, fields
from pathlib import Path

import yaml
from babel import Locale, UnknownLocaleError

from .exceptions import StylerError
from .readers.base import ReadOptions, read_text

PAGE_SIZES = {"A4": (210, 297), "A3": (297, 420), "Letter": (215.9, 279.4), "Legal": (215.9, 355.6)}
DENSITIES = {"compact": 0.65, "normal": 1, "comfortable": 1.35}


class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise StylerError("YAML mappings require unique string keys.")
            result[key] = self.construct_object(value_node, deep=deep)
        return result

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise StylerError("YAML aliases are not supported; use theme inheritance instead.")
        return super().compose_node(parent, index)


def yaml_mapping(path):
    try:
        result = yaml.load(read_text(Path(path)), Loader=StrictLoader)
    except (OSError, UnicodeError, yaml.YAMLError, RecursionError) as error:
        raise StylerError(f"Invalid YAML {path}: {error}") from error
    return mapping(result, str(path))


def mapping(value, context, keys=None):
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise StylerError(f"{context} must be a mapping with string keys.")
    if keys is not None and (unknown := set(value) - set(keys)):
        raise StylerError(f"Unknown {context} keys: {', '.join(sorted(unknown))}.")
    return value


def choice(value, choices, context):
    if not isinstance(value, str) or value not in choices:
        raise StylerError(f"{context} must be one of: {', '.join(choices)}.")
    return value


def text(value, context):
    if not isinstance(value, str):
        raise StylerError(f"{context} must be text (quote numbers/dates in YAML).")
    return value


def boolean(value, context):
    if not isinstance(value, bool):
        raise StylerError(f"{context} must be true or false.")
    return value


def number(value, minimum, maximum, context):
    if (
        type(value) not in (int, float)
        or not minimum <= value <= maximum
        or not math.isfinite(value)
    ):
        raise StylerError(f"{context} must be a number between {minimum} and {maximum}.")
    return value


def sequence(value, context):
    if not isinstance(value, list):
        raise StylerError(f"{context} must be a list.")
    return value


@dataclass(frozen=True)
class Page:
    size: str = "A4"
    orientation: str = "portrait"
    margins: tuple[float, ...] = (18, 15, 18, 15)

    @property
    def dimensions(self):
        dimensions = PAGE_SIZES[self.size]
        return dimensions[::-1] if self.orientation == "landscape" else dimensions

    @property
    def width(self):
        return self.dimensions[0] - self.margins[1] - self.margins[3]


@dataclass(frozen=True)
class TableOptions:
    repeat_header: bool | None = None
    freeze_header: bool | None = None
    freeze_columns: int = 0
    filter: bool | None = None
    sort: bool = False
    sticky: bool | None = None
    auto_width: bool = True
    density: str | None = None
    columns: dict = field(default_factory=dict)
    groups: list = field(default_factory=list)
    row_roles: dict = field(default_factory=dict)
    row_groups: dict = field(default_factory=dict)
    rules: list = field(default_factory=list)


@dataclass(frozen=True)
class Settings:
    input: Path
    output: Path
    style: str = "minimal"
    format: str | None = None
    theme_file: Path | None = None
    tokens: dict = field(default_factory=dict)
    locale: str | None = None
    document: dict = field(default_factory=dict)
    page: Page = field(default_factory=Page)
    table: TableOptions = field(default_factory=TableOptions)
    reader: ReadOptions = field(default_factory=ReadOptions)
    table_selector: str | None = None
    overwrite: bool = False
    dry_run: bool = False


def parse_page(raw):
    raw = mapping(raw, "page", ("size", "orientation", "margins"))
    size = choice(raw.get("size", "A4"), PAGE_SIZES, "page.size")
    orientation = choice(
        raw.get("orientation", "portrait"), ("portrait", "landscape"), "page.orientation"
    )
    margins = raw.get("margins", {})
    sides = ("top", "right", "bottom", "left")
    if isinstance(margins, dict):
        mapping(margins, "page.margins", sides)
        margins = tuple(
            number(margins.get(side, default), 0, 100, f"margins.{side}")
            for side, default in zip(sides, Page().margins)
        )
    else:
        margins = (number(margins, 0, 100, "page.margins"),) * 4
    page = Page(size, orientation, margins)
    if page.width < 40 or page.dimensions[1] - margins[0] - margins[2] < 40:
        raise StylerError("Page margins leave less than 40 mm of usable space.")
    return page


def parse_table(raw):
    raw = mapping(raw, "table", (item.name for item in fields(TableOptions)))
    for key, value in raw.items():
        if key in {"repeat_header", "freeze_header", "filter", "sort", "sticky", "auto_width"}:
            boolean(value, f"table.{key}")
        elif key == "density":
            choice(value, DENSITIES, "table.density")
        elif key == "freeze_columns":
            if type(value) is not int or not 0 <= value < 16384:
                raise StylerError("table.freeze_columns must be an integer from 0 to 16383.")
        elif key in {"groups", "rules"}:
            sequence(value, f"table.{key}")
        else:
            mapping(value, f"table.{key}")
    return TableOptions(**raw)


def parse_locale(value):
    try:
        return str(Locale.parse(text(value, "locale").replace("-", "_")))
    except (ValueError, UnknownLocaleError) as error:
        raise StylerError(f"Unknown locale: {value}.") from error


def merge(base, overrides):
    result = dict(base)
    for key, value in overrides.items():
        previous = result.get(key)
        result[key] = (
            merge(previous, value)
            if isinstance(previous, dict) and isinstance(value, dict)
            else value
        )
    return result


def config_paths(raw, base):
    for key in ("input", "output", "theme_file"):
        if key in raw:
            raw[key] = str(base / Path(text(raw[key], key)).expanduser())
    document = mapping(raw.get("document", {}), "document")
    header = mapping(document.get("header", {}), "document.header")
    for key in ("intro_file",):
        if key in document:
            document[key] = str(base / Path(text(document[key], key)).expanduser())
    if "logo" in header:
        header["logo"] = str(base / Path(text(header["logo"], "header.logo")).expanduser())
    for block in sequence(document.get("sections", []), "document.sections"):
        block = mapping(block, "section")
        for item in sequence(block.get("blocks", []), "section.blocks"):
            item = mapping(item, "section block")
            if "image" in item:
                item["image"] = str(base / Path(text(item["image"], "image")).expanduser())


def settings(config=None, overrides=None):
    raw = yaml_mapping(config) if config else {}
    if config:
        config_paths(raw, Path(config).resolve().parent)
    if "intro_file" in (overrides or {}).get("document", {}) and "document" in raw:
        raw["document"].pop("introduction", None)
    raw = merge(raw, overrides or {})
    mapping(raw, "configuration", (item.name for item in fields(Settings)))
    for key in ("input", "output"):
        if key not in raw or not text(raw[key], key).strip():
            raise StylerError(f"Specify --{key} or '{key}' in YAML.")
        raw[key] = Path(raw[key]).expanduser()
    for key in ("style", "format", "table_selector"):
        if key in raw:
            text(raw[key], key)
    if "theme_file" in raw:
        raw["theme_file"] = Path(text(raw["theme_file"], "theme_file")).expanduser()
    if "locale" in raw:
        raw["locale"] = parse_locale(raw["locale"])
    for key in ("overwrite", "dry_run"):
        if key in raw:
            boolean(raw[key], key)
    read = mapping(raw.get("reader", {}), "reader", (item.name for item in fields(ReadOptions)))
    for key, value in read.items():
        if key in {"no_header", "text_values"}:
            boolean(value, f"reader.{key}")
        else:
            text(value, f"reader.{key}")
    raw["reader"] = ReadOptions(**read)
    raw["page"] = parse_page(raw.get("page", {}))
    raw["table"] = parse_table(raw.get("table", {}))
    mapping(raw.get("tokens", {}), "tokens")
    mapping(raw.get("document", {}), "document")
    return Settings(**raw)
