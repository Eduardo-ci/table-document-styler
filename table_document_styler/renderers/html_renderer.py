from base64 import b64encode

from jinja2 import Environment, PackageLoader, select_autoescape

from ..core.formatting import alignment, converted, sort_value, state_for, value_text, widths

ENV = Environment(
    loader=PackageLoader("table_document_styler", "templates"),
    autoescape=select_autoescape(),
    trim_blocks=True,
    lstrip_blocks=True,
)


def png_uri(image):
    return "data:image/png;base64," + b64encode(image.png).decode("ascii")


def css_text(value):
    return '"' + "".join(f"\\{ord(char):x} " for char in (value or "")) + '"'


def css_font(value):
    names = (part.strip().strip("'") for part in value.split(","))
    generic = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy"}
    return ", ".join(name if name in generic else css_text(name) for name in names if name)


def sheet(context, pdf, shared):
    page = context.settings.page
    light = context.components["print_light"]
    if light:
        from ..core.style_engine import DEFAULTS

        print_colors = DEFAULTS["colors"]
    else:
        print_colors = {}
    return ENV.get_template("document.css").render(
        ctx=context, font=css_font, pdf=pdf, shared=shared
    ) + (
        ENV.get_template("print.css").render(
            ctx=context, page=page, pdf=pdf, css_text=css_text, print_colors=print_colors
        )
    )


def html(contexts, *, pdf=False, catalog=False):
    first = contexts[0]
    script = ENV.loader.get_source(ENV, "table.js")[0]
    return ENV.get_template("document.html").render(
        contexts=contexts,
        catalog=catalog,
        pdf=pdf,
        first=first,
        locale=(first.settings.locale or "en").replace("_", "-"),
        css="\n".join(sheet(context, pdf, index == 0) for index, context in enumerate(contexts)),
        script=script,
        png_uri=png_uri,
        value_text=value_text,
        alignment=alignment,
        converted=converted,
        widths=widths,
        sort_value=sort_value,
        state_for=state_for,
    )


def render(context, destination):
    destination.write_text(html([context]), encoding="utf-8")
