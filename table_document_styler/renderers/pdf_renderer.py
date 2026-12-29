from ..core.models import tables
from ..exceptions import StylerError
from .html_renderer import html


def backend():
    try:
        from weasyprint import HTML
        from weasyprint.urls import FatalURLFetchingError, URLFetcher
    except (ImportError, OSError) as error:
        raise StylerError(f"PDF requires the [pdf] extra and Pango: {error}") from error

    class EmbeddedImagesOnly(URLFetcher):
        def fetch(self, url, headers=None):
            if not url.startswith("data:image/png;base64,"):
                raise FatalURLFetchingError("External PDF resource blocked.")
            return super().fetch(url, headers)

    return HTML, EmbeddedImagesOnly


def render(context, destination):
    page = context.settings.page
    for table in tables(context.document.blocks):
        if len(table.columns) * 7 > page.width:
            raise StylerError("Table too wide for PDF; use landscape, larger paper or XLSX.")
    if (
        (context.document.logo or context.document.header)
        and page.margins[0] < 15
        or (context.document.footer or context.page_numbers)
        and page.margins[2] < 8
    ):
        raise StylerError("PDF headers require 15 mm top margin; footers require 8 mm bottom.")
    engine, fetcher = backend()
    try:
        rendered = engine(string=html([context], pdf=True), url_fetcher=fetcher()).render()
        for sheet in rendered.pages:
            # WeasyPrint can place a single non-breakable row below the page boundary.
            # Its 70.x box API is private; keep this check covered by the pagination tests.
            box = sheet._page_box
            limit = box.content_box_y() + box.height + 1
            if any(
                item.element_tag == "tr" and item.border_box_y() + item.border_height() > limit
                for item in box.descendants()
            ):
                raise StylerError(
                    "A table row is taller than the printable area; use larger paper, "
                    "a smaller font, or an editable output."
                )
        rendered.write_pdf(destination)
    except (OSError, ValueError, RuntimeError) as error:
        raise StylerError(f"PDF rendering failed: {error}") from error
