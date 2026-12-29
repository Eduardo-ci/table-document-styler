"""Fail the build if packaged themes, templates or license are missing."""

from pathlib import Path
from zipfile import ZipFile

from table_document_styler.core.style_engine import list_styles

wheels = list(Path("dist").glob("*.whl"))
if len(wheels) != 1:
    raise SystemExit("Expected exactly one wheel in dist/")
with ZipFile(wheels[0]) as wheel:
    files = set(wheel.namelist())
    required = {f"table_document_styler/themes/{style}.yaml" for style in list_styles()}
    required.update(
        f"table_document_styler/templates/{name}"
        for name in ("document.html", "document.css", "print.css", "table.js")
    )
    if not required <= files or not any(name.endswith("/licenses/LICENSE") for name in files):
        raise SystemExit(f"Wheel lacks resources or license: {sorted(required - files)}")
print(f"Verified {wheels[0].name}")
