"""Render the complete catalog and capture each real document in Chromium."""

from pathlib import Path

from playwright.sync_api import sync_playwright

from table_document_styler.core.style_engine import list_styles
from table_document_styler.preview import preview

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT / "assets/previews"
    index = target / "index.html"
    preview(index, "all", overwrite=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 870}, device_scale_factor=1)
        page.goto(index.as_uri())
        page.evaluate("document.fonts.ready")
        for style in list_styles():
            page.locator(f"article#{style}").screenshot(
                path=target / f"{style}.png", animations="disabled"
            )
        browser.close()


if __name__ == "__main__":
    main()
