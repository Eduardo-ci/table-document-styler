# Configuration / Configuración

Precedence / Precedencia: **CLI → document YAML → theme → engine defaults**.
YAML paths are relative to the YAML file; CLI paths are relative to the working
directory. / Las rutas YAML se resuelven desde su archivo; las de CLI, desde el
directorio de trabajo. Quote dates, IDs, and numeric mapping keys. / Usa
comillas para fechas, identificadores y claves numéricas.

See the executable example / Ejemplo ejecutable:
[examples/configs/report.yaml](../examples/configs/report.yaml).

| Scope / Ámbito | Keys and defaults / Claves y valores por defecto |
|---|---|
| Root / Raíz | `input`, `output`, `format` (suffix/extensión), `style: minimal`, `theme_file`, `tokens`, `locale` (source/ISO defaults), `table_selector`, `overwrite: false`, `dry_run: false` |
| `reader` | `encoding`, `delimiter`, `sheet`, `no_header: false`, `text_values: false` |
| `document` | `title`, `subtitle`, `description`, `author`, `organization`, `date` (text), `introduction` or `intro_file`, `afterword`, `notes` (list), `alignment: left`, `header`, `footer`, `sections`. All content fields are optional. |
| `document.header` | `text`, `logo`, `logo_position: left`, `logo_width: 26` (mm), `logo_alt: Logo` |
| `document.footer` | `text`, `page_numbers: false` |
| `page` | `size: A4` (`A3`, `Letter`, `Legal`), `orientation: portrait` or `landscape`, `margins` in mm (scalar or `top: 18`, `right: 15`, `bottom: 18`, `left: 15`) |
| `table` | `repeat_header`, `freeze_header`, `sticky`, `filter` (theme defaults), `freeze_columns: 0`, `sort: false`, `auto_width: true`, `density` (`compact`, `normal`, `comfortable`), `columns`, `groups`, `row_roles`, `row_groups`, `rules` |

`sections` accepts a list of `{title, blocks}`. Blocks use one action:
`{table: 1}` (name or number), `{paragraph: Text}`, `{note: Text}`,
`{image: logo.png, alt: Logo, width: 30, alignment: center}`,
`{separator: true}`, or `{page_break: true}`. Selected tables move into the
sections; unplaced source blocks follow in their original order.

`sections` admite una lista de `{title, blocks}`. Cada bloque usa una acción
de las anteriores. Las tablas referenciadas pasan a la sección; los bloques
restantes se conservan después, en su orden de origen.

```yaml
table:
  columns:
    Amount:
      kind: money
      currency: USD
      width: 16
      alignment: right
  groups:
    - { label: Source, span: 2 }
    - { label: Metrics, span: 1 }
  row_groups: { "1": North, "4": South }
  row_roles: { "3": subtotal, "7": total }
  rules:
    - { column: Amount, operator: lt, value: 0, state: error }
```

Selectors use a column name or a quoted 1-based index; group spans must cover
every column. Data row indices exclude headers. Table options apply to all
selected tables; use `--table` for heterogeneous sources. `kind`: `auto`,
`text`, `number`, `date`, `percent`, `money`, `status`. A percentage column
accepts `5%` or `0.05`; money uses an ISO currency code (default `USD`).
Widths are relative weights for HTML/Word/PDF and character units in Excel.
Rules use `eq`, `ne`, `lt`, `le`, `gt`, `ge`, `contains` and states `info`,
`success`, `warning`, `error`. Row roles format existing rows without computing
totals. Locale affects presentation, not source parsing.

Los selectores de columna aceptan nombres o índices entre comillas desde 1;
los de fila excluyen encabezados. Los grupos de columnas deben cubrir todo el
ancho. Las opciones se aplican a todas las tablas seleccionadas. Los anchos son
pesos relativos, excepto Excel (caracteres). Los totales se decoran, nunca se
calculan. El locale cambia la presentación, no la lectura del origen.

## Design tokens / Tokens de diseño

Use `--theme-file file.yaml`, or document `tokens` for inline overrides.
Unknown keys, duplicate keys, invalid values and inheritance cycles are
rejected. / Se rechazan claves y valores inválidos, claves duplicadas y ciclos.

| Token namespace | Properties / Propiedades |
|---|---|
| `colors` | `background`, `surface`, `table`, `header_background`, `header_text`, `even`, `odd`, `text`, `secondary`, `border`, `divider`, `accent`, `info`, `success`, `warning`, `error`, `hover`, `focus`, `selected`, `active`, `disabled` (`#RRGGBB`) |
| `typography` | `font_family`, `heading_family`, `numeric_family` (local font lists/lista local), `font_size`, `heading_size` (pt), `header_weight`, `line_height` (ratio), `letter_spacing` (px, HTML/PDF) |
| `spacing` | `margin`, `cell_padding_horizontal`, `cell_padding_vertical`, `gap`, `row_height`, `header_height` (px as baseline/como base); `density` scales spacing/escala el espaciado |
| `components` | `grid` (`none`, `horizontal`, `full`), `radius`, `shadow`, `border_width`, `min_width`, `max_width` (px), `alignment`, `vertical_alignment` (`top`, `middle`, `bottom`), `wrap`, `status_badges`, `group_headers`, `print_light`, `sticky`, `freeze_header`, `filter`, `repeat_header` |

`dark` keeps its screen palette with `--print-light`, which applies only to
browser print and PDF export. / `dark` conserva la paleta en pantalla con
`--print-light`; este cambio solo se activa al imprimir HTML o generar PDF.
