# Implementación y verificación / Implementation and verification

## Arquitectura / Architecture

```text
table-document-styler/
├── SKILL.md, README.md, LICENSE, CHANGELOG.md
├── pyproject.toml, requirements.txt, MANIFEST.in
├── .github/workflows/ci.yml
├── table_document_styler/
│   ├── api.py, cli.py, config.py, exceptions.py, preview.py
│   ├── core/         # models, normalizer, composer, formatting, styles, validation
│   ├── readers/      # CSV/TSV, Excel, DOCX, TXT, JSON, Markdown, HTML, XML
│   ├── renderers/   # HTML, PDF, DOCX, XLSX
│   ├── themes/       # ten separately overridable YAML definitions
│   └── templates/    # HTML, print and screen CSS, optional local JS
├── assets/previews/  # catalog + ten actual Chromium PNG captures
├── examples/         # input, output and YAML configs
├── references/       # skill usage, styles, configuration, compatibility, implementation
├── scripts/          # runner, reproducible examples/previews, wheel inspection
└── tests/            # readers, configuration, renderers, CLI/security, browser
```

The extension selects a reader, which normalizes content into typed document
blocks. Composition and validated theme tokens are applied to the internal
model. The renderer writes to a temporary file, which is reopened and
validated before publication. DOCX and XLSX render directly from the model;
PDF shares the print presentation with HTML.

La extensión selecciona un lector que construye bloques tipados. La composición y
los tokens del estilo se aplican al modelo intermedio. Después de renderizar
se valida el archivo temporal antes de guardarlo en la ruta de destino.
DOCX y XLSX se generan directamente desde el modelo. PDF comparte las
plantillas de impresión con HTML.

- `argparse`, `csv`, `json`, `dataclasses`, `pathlib`: standard-library CLI,
  tabular parsing, typed model and paths; no dataframe or CLI framework needed.
- `openpyxl`, `xlrd`, `python-docx`: modern native workbooks, legacy XLS and
  native editable Word files; Pandas would add an unnecessary intermediate.
- `markdown-it-py`, Beautiful Soup and `defusedxml`: structured Markdown,
  local HTML parsing and XML without DTD or entities.
- PyYAML, Jinja2, Pillow and Babel: validated declarative configuration,
  escaping/templates, sanitized local PNG assets and locale-aware display.
- WeasyPrint was selected over ReportLab because paged CSS, font fallback,
  embedded font subsets, table header repetition and running page headers
  fit the required output. ReportLab would avoid Pango but require custom
  layout and pagination alongside the HTML renderer. `pypdf` validates
  generated PDFs; it does not generate them.
- Pytest, Ruff, build and Twine cover tests, linting and packaging.
  Playwright/Chromium is optional and used only for local visual verification.

## Verificación / Verification

The local verification environment is Linux x86_64 with Python 3.13.5,
WeasyPrint 70 and Pango 1.56.3. All 93 tests passed, including all 40 output-format/theme
combinations and reopen or extract their contents. The browser test checks
keyboard sort, filtering, sticky header paint and narrow-screen overflow.
The example PDF was rasterized with Poppler; the example Word and Excel files
were opened and printed by LibreOffice for visual checks. See the
[limitations](compatibility.md) for known fidelity and application differences.

La verificación local se realizó en Linux x86_64 con Python 3.13.5,
WeasyPrint 70 y Pango 1.56.3. Pasaron 93 pruebas, con las 40 combinaciones de
estilo y salida. Se verificó ordenación por teclado, filtro y encabezado fijo
en Chromium; se revisaron páginas del PDF, Word y Excel de ejemplo con
Poppler y LibreOffice. La matriz de GitHub Actions programa pruebas en Linux,
macOS y Windows; en Windows comprueba el núcleo sin PDF. Consulta
[las limitaciones](compatibility.md) para las diferencias de fidelidad.

```sh
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m build
python -m twine check --strict dist/*
python scripts/verify_wheel.py
```
