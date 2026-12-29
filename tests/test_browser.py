import json

import pytest

from table_document_styler import convert


def test_responsive_sticky_keyboard_sort_and_filter(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as driver:
        try:
            browser = driver.chromium.launch()
        except playwright.Error as error:
            if "Executable doesn't exist" in str(error):
                pytest.skip("Install Chromium with python -m playwright install chromium.")
            raise
        with browser:
            source, output = tmp_path / "source.json", tmp_path / "out.html"
            rows = [
                {"ID": f"{idx:04d}", "Metric": 10000000000000000004 - idx, "Note": f"Item {idx}"}
                for idx in range(35)
            ]
            source.write_text(json.dumps(rows), encoding="utf-8")
            convert(
                source,
                output,
                style="spreadsheet",
                table={"sort": True, "sticky": True, "filter": True},
            )
            page = browser.new_page(viewport={"width": 320, "height": 520})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(output.as_uri())
            region = page.get_by_role("region")
            region.evaluate("(el) => el.scrollTop = 240")
            sticky = region.evaluate("""el => {
                const header = el.querySelector('thead');
                return [header.getBoundingClientRect().top - el.getBoundingClientRect().top,
                        getComputedStyle(header).position, getComputedStyle(header).backgroundColor];
            }""")
            assert sticky[0] < 2 and sticky[1] == "sticky" and sticky[2].startswith("rgb(")
            assert page.evaluate("document.documentElement.scrollWidth") <= 320
            button = page.get_by_role("button", name="Metric")
            button.focus()
            page.keyboard.press("Enter")
            assert button.locator("..").get_attribute("aria-sort") == "ascending"
            assert page.locator("[data-row]").first.locator("td").first.inner_text() == "0034"
            page.keyboard.press("Enter")
            assert page.locator("[data-row]").first.locator("td").first.inner_text() == "0000"
            page.get_by_role("searchbox").fill("Item 22")
            assert page.locator("[data-row]:visible").count() == 1
            assert page.locator("output").inner_text() == "1 rows"
            assert not errors
