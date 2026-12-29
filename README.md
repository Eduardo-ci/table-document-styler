# Table Document Styler

[English](#english) · [Español](#español) · [Visual catalog / Catálogo visual](assets/previews/index.html)

## English

**What it does.** Converts tables, lists and records into styled HTML, PDF,
editable Word and editable Excel documents. It runs locally through an Agent
Skill, a terminal command or Python.

**What triggers it.** Ask for a styled export or report, for example: “Apply the
Editorial theme to this spreadsheet and export a landscape PDF.” The default
style is `minimal`. Ask for a preview when you want to compare styles first.

**How to use it.** Install the package, then provide a source and output path:

```sh
python -m pip install .
table-document-styler convert --input examples/input/registros.json --output registros.html --style modern-saas
```

### Formats and styles

- Input: CSV, TSV, XLSX, XLS, DOCX, TXT, JSON, Markdown, HTML and XML.
- Output: HTML, PDF, DOCX and XLSX. HTML is self-contained and can sort or filter.
  PDF supports pagination; DOCX and XLSX use native tables/cells.
- Styles: Minimal, Enterprise, Compact, Zebra, Bordered, Modern SaaS, Analytical,
  Spreadsheet, Editorial and Dark. See [tokens and styles](references/styles.md).

![Modern SaaS preview](assets/previews/modern-saas.png)

[Compare all ten styles](assets/previews/index.html) or
[browse the individual Chromium screenshots](assets/previews/). The catalog and
screenshots use the same data rendered by the implementation.

### Requirements and installation

Python 3.11 or newer. Install from the repository root in a virtual environment.
Use `python -m venv .venv`, then activate it (`source .venv/bin/activate` on
Linux/macOS or `.venv\Scripts\Activate.ps1` in PowerShell).

| Purpose | Install |
|---|---|
| HTML, Word and Excel | `python -m pip install .` |
| All formats | `python -m pip install ".[pdf]"` or `python -m pip install -r requirements.txt` |
| Development | `python -m pip install -e ".[dev,pdf]"` |
| Rebuild screenshots | `python -m pip install -e ".[preview]"` and `python -m playwright install chromium` |

PDF uses WeasyPrint/Pango. On Debian/Ubuntu install `libpango-1.0-0`,
`libpangoft2-1.0-0` and `libharfbuzz-subset0`; on macOS use `brew install pango`.
On Windows install MSYS2 UCRT64 Pango (`pacman -S mingw-w64-ucrt-x86_64-pango`)
and set `WEASYPRINT_DLL_DIRECTORIES` to the directory containing its DLLs, such
as `C:\msys64\ucrt64\bin`. Install system fonts for the characters you need.
See the [native installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).
Run `table-document-styler doctor` to check the actual environment.

### Agent installation

Install the Python package in an environment the agent can use. Copy the skill
directory named `table-document-styler` into one of the directories below.
Keep `SKILL.md`, `references/` and any optional resources together; you can
copy the repository without `.git` or your virtual environment. Project paths
are relative to the target project; global paths are under your home directory.

| Agent | Project skill directory | Global skill directory | Invocation |
|---|---|---|---|
| [OpenCode](https://opencode.ai/docs/skills) | `.opencode/skills/` | `~/.config/opencode/skills/` | `@table-document-styler` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/table-document-styler` |
| [Codex](https://developers.openai.com/codex/build-skills) | `.agents/skills/` | `~/.agents/skills/` | `$table-document-styler` |
| [Other compatible agents](https://agentskills.io/specification) | Use the agent’s documented discovery path | If supported | Use the agent's skill selector or instructions |

For a project-scoped installation shared by OpenCode and Codex:

```sh
mkdir -p /path/to/project/.agents/skills/table-document-styler
cp -R SKILL.md references /path/to/project/.agents/skills/table-document-styler/
```

For an example prompt: “Use table-document-styler to turn
`examples/input/ventas.csv` into an Enterprise PDF titled *Sales report*.”
These discovery paths are verified against official docs; automated tests
exercise the engine and skill metadata, rather than running the three agent clients.

### Terminal and Python examples

Run these commands from the repository root:

```sh
table-document-styler convert --input examples/input/ventas.csv --output informe_ventas.pdf --style enterprise --title "Informe de ventas" --subtitle "Resumen anual" --landscape
table-document-styler convert --input examples/input/datos.xlsx --output informe.docx --style editorial --title "Informe de gestión" --logo examples/input/logo.png
table-document-styler convert --input examples/input/registros.json --output registros.html --style modern-saas
table-document-styler convert --input examples/input/inventario.md --output inventario.xlsx --style compact
table-document-styler list-styles
table-document-styler preview --style all --output preview.html
table-document-styler inspect --input examples/input/datos.xlsx
table-document-styler validate --input informe.docx
table-document-styler convert --config examples/configs/report.yaml --dry-run
```

```python
from table_document_styler import convert

result = convert(
    "examples/input/ventas.csv",
    "report.html",
    style="enterprise",
    document={"title": "Sales report"},
    table={"filter": True, "sort": True},
)
print(result.path, result.warnings)
```

See [the CLI reference](references/usage.md) for all flags and exit codes.
Use `--config` for page settings, logos, narrative sections, groups and
conditional rules. See [configuration](references/configuration.md) for the
schema, units and precedence. Use `--theme-file
examples/configs/corporate-blue.yaml` to inherit/edit design tokens without
changing Python code.

### Compatibility, troubleshooting and contributions

See the [visual compatibility matrix and limits](references/compatibility.md)
for differences between screen, print and native Office documents. If CSV
structure is ambiguous, use `--delimiter ';'`, `--no-header`, `--encoding cp1252`
or `--text-values` as appropriate. Use larger paper or landscape for wide
tables. Select XLSX for preserving Excel-specific formats and native filters.
Use `--overwrite` only to replace an existing output deliberately. PDF
conversion needs local Pango and fonts; `doctor` reports what is available.

Contributions welcome. Run `python -m pytest`, `python -m ruff check .` and
`python -m ruff format --check .`. Use `scripts/generate_examples.py` and
`scripts/generate_previews.py` with the corresponding extras to refresh assets.
See [implementation and checks](references/implementation.md) for architecture
and verification. License: [MIT](LICENSE).

## Español

**Qué hace.** Convierte tablas, listas y registros en HTML, PDF, Word editable y
Excel editable. Funciona localmente como Agent Skill, desde la terminal o desde
Python.

**Qué lo activa.** Pide una exportación o informe con estilo, por ejemplo:
«Aplica el estilo Editorial a esta hoja de cálculo y genera un PDF horizontal».
El estilo predeterminado es `minimal`. Puedes pedir una previsualización antes
de elegir.

**Cómo se utiliza.** Instala el paquete e indica un origen y un destino:

```sh
python -m pip install .
table-document-styler convert --input examples/input/registros.json --output registros.html --style modern-saas
```

### Formatos y estilos

- Entrada: CSV, TSV, XLSX, XLS, DOCX, TXT, JSON, Markdown, HTML y XML.
- Salida: HTML, PDF, DOCX y XLSX. HTML es autocontenido y permite ordenar y
  filtrar. PDF incluye paginación; DOCX y XLSX usan tablas y celdas nativas.
- Estilos: Minimal, Enterprise, Compact, Zebra, Bordered, Modern SaaS, Analytical,
  Spreadsheet, Editorial y Dark. Consulta [los estilos y tokens](references/styles.md).

![Vista previa de Editorial](assets/previews/editorial.png)

[Compara los diez estilos](assets/previews/index.html) o
[abre las capturas individuales](assets/previews/). El catálogo y las capturas
provienen del renderizador real y usan los mismos datos.

### Requisitos e instalación

Python 3.11 o posterior. Instala desde la raíz del repositorio en un entorno
virtual: `python -m venv .venv` y actívalo con `source .venv/bin/activate`
(Linux/macOS) o `.venv\Scripts\Activate.ps1` (PowerShell).

| Propósito | Instalación |
|---|---|
| HTML, Word y Excel | `python -m pip install .` |
| Todos los formatos | `python -m pip install ".[pdf]"` o `python -m pip install -r requirements.txt` |
| Desarrollo | `python -m pip install -e ".[dev,pdf]"` |
| Regenerar capturas | `python -m pip install -e ".[preview]"` y `python -m playwright install chromium` |

PDF usa WeasyPrint y Pango. En Debian/Ubuntu instala `libpango-1.0-0`,
`libpangoft2-1.0-0` y `libharfbuzz-subset0`; en macOS usa `brew install pango`.
En Windows, instala Pango mediante MSYS2 UCRT64 (`pacman -S
mingw-w64-ucrt-x86_64-pango`) y configura `WEASYPRINT_DLL_DIRECTORIES` con la
carpeta que contiene las DLL, por ejemplo `C:\msys64\ucrt64\bin`. Instala las
fuentes necesarias para tus datos. Consulta [la guía oficial de instalación
nativa](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) y usa
`table-document-styler doctor` para comprobar el entorno.

### Instalación como skill

Instala el paquete en un entorno disponible para el agente. Copia la carpeta
`table-document-styler` dentro de uno de los directorios de la tabla. Conserva
`SKILL.md`, `references/` y los recursos opcionales juntos. Puedes copiar el
repositorio sin `.git` ni el entorno virtual. Las rutas de proyecto son
relativas al proyecto destino; las globales, a tu directorio de usuario.

| Agente | Ruta del proyecto | Ruta global | Invocación |
|---|---|---|---|
| [OpenCode](https://opencode.ai/docs/skills) | `.opencode/skills/` | `~/.config/opencode/skills/` | `@table-document-styler` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/table-document-styler` |
| [Codex](https://developers.openai.com/codex/build-skills) | `.agents/skills/` | `~/.agents/skills/` | `$table-document-styler` |
| [Otros agentes compatibles](https://agentskills.io/specification) | La ruta que documente el agente | Cuando el agente lo admita | Selector de skills o instrucciones del agente |

Ejemplo de instalación por proyecto, compartida entre OpenCode y Codex:

```sh
mkdir -p /ruta/al/proyecto/.agents/skills/table-document-styler
cp -R SKILL.md references /ruta/al/proyecto/.agents/skills/table-document-styler/
```

Ejemplo de solicitud: «Usa table-document-styler para convertir
`examples/input/ventas.csv` en un PDF Enterprise titulado *Informe de ventas*».
Las rutas se comprobaron en la documentación oficial. Las pruebas automatizadas
cubren el motor y los metadatos de la skill; no ejecutan los tres clientes.

### Ejemplos de terminal y Python

Ejecuta estos comandos desde la raíz del repositorio:

```sh
table-document-styler convert --input examples/input/ventas.csv --output informe_ventas.pdf --style enterprise --title "Informe de ventas" --subtitle "Resumen anual" --landscape
table-document-styler convert --input examples/input/datos.xlsx --output informe.docx --style editorial --title "Informe de gestión" --logo examples/input/logo.png
table-document-styler convert --input examples/input/registros.json --output registros.html --style modern-saas
table-document-styler convert --input examples/input/inventario.md --output inventario.xlsx --style compact
table-document-styler list-styles
table-document-styler preview --style all --output preview.html
table-document-styler inspect --input examples/input/datos.xlsx
table-document-styler validate --input informe.docx
table-document-styler convert --config examples/configs/report.yaml --dry-run
```

```python
from table_document_styler import convert

result = convert(
    "examples/input/ventas.csv",
    "informe.html",
    style="enterprise",
    document={"title": "Informe de ventas"},
    table={"filter": True, "sort": True},
)
print(result.path, result.warnings)
```

Consulta [la referencia de CLI](references/usage.md) para todos los argumentos
y códigos de salida. Usa `--config` para definir páginas, logos, secciones,
grupos y reglas condicionales. [Configuración](references/configuration.md)
describe el esquema, las unidades y la precedencia. Usa `--theme-file
examples/configs/corporate-blue.yaml` para heredar y editar tokens sin tocar
el motor.

### Compatibilidad, resolución de problemas y contribuciones

Consulta la [matriz de compatibilidad y las limitaciones](references/compatibility.md)
para ver diferencias entre pantalla, impresión y Office. Para CSV ambiguos usa,
según corresponda, `--delimiter ';'`, `--no-header`, `--encoding cp1252` o
`--text-values`. Si la tabla es ancha, usa papel más grande u orientación
horizontal. Elige XLSX para mantener formatos numéricos de Excel o filtros
nativos. Usa `--overwrite` solo si quieres sustituir un archivo existente.
Para diagnosticar PDF y fuentes, ejecuta `doctor`.

Las contribuciones son bienvenidas. Ejecuta `python -m pytest`,
`python -m ruff check .` y `python -m ruff format --check .`. Usa
`scripts/generate_examples.py` y `scripts/generate_previews.py` con las
dependencias opcionales correspondientes para regenerar los recursos.
Consulta [implementación y verificaciones](references/implementation.md).
Licencia: [MIT](LICENSE).
