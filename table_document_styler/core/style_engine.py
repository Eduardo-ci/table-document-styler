import re
from importlib.resources import files
from pathlib import Path

import yaml

from ..config import DENSITIES, StrictLoader, choice, mapping, merge, number, text, yaml_mapping
from ..exceptions import StylerError

THEME_DIR = files("table_document_styler").joinpath("themes")
STATES = ("info", "success", "warning", "error")
FONT = re.compile(r"[\w ,'-]{1,100}")
HEX = re.compile(r"#[\da-fA-F]{6}", re.ASCII)
DEFAULTS = {
    "colors": {
        "background": "#F5F5F4",
        "surface": "#FFFFFF",
        "table": "#FFFFFF",
        "header_background": "#F3F4F6",
        "header_text": "#20252D",
        "even": "#FFFFFF",
        "odd": "#FFFFFF",
        "text": "#23262D",
        "secondary": "#515767",
        "border": "#CBD0D8",
        "divider": "#E0E3E8",
        "accent": "#315A8A",
        "info": "#23518C",
        "success": "#146246",
        "warning": "#805000",
        "error": "#A72C41",
        "hover": "#EEF3FA",
        "focus": "#245A9C",
        "selected": "#DFE9F8",
        "active": "#D4E1F3",
        "disabled": "#687181",
    },
    "typography": {
        "font_family": "DejaVu Sans, Arial, sans-serif",
        "heading_family": "DejaVu Sans, sans-serif",
        "numeric_family": "DejaVu Sans, sans-serif",
        "font_size": 10,
        "heading_size": 24,
        "header_weight": 700,
        "line_height": 1.45,
        "letter_spacing": 0,
    },
    "spacing": {
        "margin": 26,
        "cell_padding_horizontal": 12,
        "cell_padding_vertical": 9,
        "gap": 20,
        "row_height": 32,
        "header_height": 36,
        "density": "normal",
    },
    "components": {
        "grid": "horizontal",
        "radius": 0,
        "shadow": 0,
        "border_width": 1,
        "alignment": "left",
        "vertical_alignment": "middle",
        "wrap": True,
        "min_width": 85,
        "max_width": 520,
        "status_badges": False,
        "group_headers": True,
        "print_light": False,
        "sticky": False,
        "freeze_header": False,
        "filter": False,
        "repeat_header": True,
    },
}

RANGES = {
    "font_size": (6, 36),
    "heading_size": (10, 60),
    "header_weight": (100, 900),
    "line_height": (1, 2.5),
    "letter_spacing": (0, 4),
    "min_width": (25, 1000),
    "max_width": (25, 1500),
    "shadow": (0, 32),
    "border_width": (0, 4),
}
CHOICES = {
    "density": DENSITIES,
    "grid": ("none", "horizontal", "full"),
    "alignment": ("left", "center", "right"),
    "vertical_alignment": ("top", "middle", "bottom"),
}


def list_styles():
    return tuple(
        sorted(
            item.name.removesuffix(".yaml")
            for item in THEME_DIR.iterdir()
            if item.name.endswith(".yaml")
        )
    )


def checked_tokens(data):
    for group, values in mapping(data, "theme tokens", DEFAULTS).items():
        for key, value in mapping(values, group, DEFAULTS[group]).items():
            context = f"{group}.{key}"
            default = DEFAULTS[group][key]
            if group == "colors":
                if not HEX.fullmatch(text(value, context)):
                    raise StylerError(f"{context} must be a #RRGGBB color.")
            elif key.endswith("_family"):
                if not FONT.fullmatch(text(value, context)) or not any(c.isalnum() for c in value):
                    raise StylerError(f"{context} must be a safe comma-separated font list.")
            elif key in CHOICES:
                choice(value, CHOICES[key], context)
            elif isinstance(default, bool):
                if not isinstance(value, bool):
                    raise StylerError(f"{context} must be true or false.")
            else:
                number(value, *RANGES.get(key, (0, 100)), context)
    return data


def load_theme(name="minimal", path=None, overrides=None, density=None):
    names = list_styles()

    def load(identifier, local=None, trail=(), fallback="minimal"):
        if local is None:
            choice(identifier, names, "style")
            source = THEME_DIR.joinpath(f"{identifier}.yaml")
            marker = ("builtin", identifier)
            raw = yaml.load(source.read_text(encoding="utf-8"), Loader=StrictLoader)
        else:
            local = Path(local).resolve()
            marker = ("file", local)
            raw = yaml_mapping(local)
        if marker in trail or len(trail) > 32:
            raise StylerError("Cycle or excessive depth in theme inheritance.")
        mapping(raw, "theme", (*DEFAULTS, "name", "extends"))
        label = text(raw.get("name", identifier), "theme.name")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", label) or len(label) > 64:
            raise StylerError("Theme name must be lowercase kebab-case (max 64 characters).")
        parent = raw.get("extends", fallback if local else None)
        base = DEFAULTS
        if parent is not None:
            parent = text(parent, "theme.extends")
            if parent in names:
                base, _ = load(parent, trail=(*trail, marker))
            elif local and Path(parent).suffix.lower() in {".yaml", ".yml"}:
                base, _ = load(identifier, local.parent / parent, (*trail, marker), fallback)
            else:
                raise StylerError(f"Unknown parent theme: {parent}.")
        return merge(base, checked_tokens({key: raw[key] for key in DEFAULTS if key in raw})), label

    choice(name, names, "style")
    tokens, label = load(name, Path(path) if path else None, fallback=name)
    tokens = merge(tokens, checked_tokens(overrides or {}))
    if density is not None:
        tokens["spacing"]["density"] = choice(density, DENSITIES, "density")
    components = tokens["components"]
    if components["min_width"] > components["max_width"]:
        raise StylerError("Theme min_width exceeds max_width.")
    return label, tokens
