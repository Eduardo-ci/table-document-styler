# Compatibility / Compatibilidad visual

| Feature / Característica | HTML | PDF | DOCX | XLSX |
|---|---|---|---|---|
| Theme colors / Colores del estilo | Yes | Yes | Yes | Yes |
| Local typography / Fuentes locales | Browser | Embedded subsets | App font substitution | App font substitution |
| Borders / Bordes | CSS | Print | Native | Native grid |
| Radius, shadow / Radio, sombra | Screen | Omitted | Omitted | Omitted |
| Conditional formatting / Formato condicional | Rendered | Rendered | Rendered | Native rules |
| Grouped cells / Celdas agrupadas | Column groups | Column groups | Merged | Merged |
| Row groups and totals / Agrupaciones y totales | Row groups | Styled rows | Styled rows | Outline and styled rows |
| Sticky headers / Encabezados fijos | Optional | — | — | Freeze panes |
| Hover, focus, active, selected, disabled | CSS and native controls | — | — | Application UI |
| Filtering / Filtros | Search | — | — | AutoFilter when no inline groups/totals |
| Sorting / Orden | In-browser, within each group | — | — | App via AutoFilter |
| Images/logo / Imágenes y logo | Embedded PNG | Embedded PNG | Native images | Anchored in narrative sheets |
| Page orientation & margins / Orientación y márgenes | Print CSS | Native | Native | Print settings |
| Repeated table headers / Encabezados repetidos | Browser print support varies | Yes | Yes | Print title rows |
| Page numbers / Numeración de páginas | — | Yes | PAGE field | Print footer |
| Light print variant / Impresión clara | Optional | Optional | Use a light theme | Use a light theme |

HTML is responsive and self-contained. It uses native table semantics,
labelled scroll regions and controls, keyboard-visible focus and opaque sticky
headers. Built-in text contrast is tested against a 4.5:1 threshold. This is a
WCAG 2.2 AA design target, not a conformance claim. Accessibility may change
with custom palettes and after opening the file in another app.

HTML es adaptable y autocontenido. Utiliza tablas semánticas, regiones de
desplazamiento etiquetadas, foco visible y encabezados fijos opacos. Se
comprueba un contraste de texto de al menos 4.5:1 para los estilos incluidos.
WCAG 2.2 AA es un objetivo de diseño, no una certificación.

## Fidelity and limits / Fidelidad y límites

- Data conversion preserves order and records. Blank CSV lines are ignored;
  a missing cell is null and an explicit empty field is empty text where the
  target can distinguish them. Blank headers get `Column N`. Delimited text
  inference supports unambiguous decimals and ISO dates and preserves leading
  zeros. `--text-values` opts out. TXT supports lists or explicitly delimited
  data; Markdown raw HTML is treated as text.
- Excel date/time types and custom formats are retained for XLSX within its
  constraints. Numbers beyond Excel's 15 significant digits/range are saved as
  text with a warning. Cells above 32,767 UTF-16 units are rejected. Spreadsheet
  apps may display long cells only partially even when the edit buffer retains
  the text. Text renderers translate common zero-padding, percentage and
  currency patterns; elaborate Excel number formats (e.g. accounting sections)
  require an explicit column kind or XLSX output.
- Structured JSON objects use the ordered union of keys; nested values are
  serialized without rounding. Missing and explicit null map to a blank.
  Complex XML is serialized as tree data with names, attributes, text and tails.
  Original visual styles, document macros, attachments, source page headers,
  revision history and image extraction are outside the conversion scope.
  Word merged cells may expand into blank continuations; nested tables and
  lists are reported or flattened, depending on the reader. XLSX imports
  formulas as literal strings; legacy XLS exposes cached values only. Array
  and data-table formula objects are rejected. No formula is executed or
  exported as a cell formula.
- PDF and Word can require larger paper or landscape for wide tables. PDF can
  continue exceptionally tall rows and rejects detected overflow. PDF margin boxes suit short
  headers/footers; Word applications recalculate page fields and pagination.
- The process is local and in-memory: source files ≤50 MiB, raster assets
  ≤16 MiB and 16 megapixels, Office expansion ≤150 MiB, tables ≤2 million
  cells. Same-directory temporary files are validated before publication.
  Without `--overwrite`, publication requires a filesystem that supports hard
  links (e.g. ext4, APFS, NTFS); it fails safely otherwise.

- Se conserva el orden y los registros. CSV distingue un campo ausente de una
  cadena vacía cuando la salida lo admite. `--text-values` desactiva la
  inferencia conservadora de fechas ISO y números; los ceros iniciales se
  conservan. XLSX guarda como texto los números fuera de la precisión de Excel
  y rechaza celdas que superarían su límite. Los formatos numéricos avanzados
  de Excel no se reproducen de forma exacta en salidas de texto.
- JSON conserva valores anidados como JSON de precisión completa; ausente y
  nulo se muestran vacíos. XML complejo conserva su árbol como datos. No se
  reproducen estilos, macros, adjuntos ni revisiones del original. Algunas
  estructuras anidadas o combinadas se aplanan. No se ejecutan fórmulas:
  XLSX las importa como texto, XLS expone los valores en caché.
- Para tablas muy anchas usa papel mayor u orientación horizontal. PDF puede
  continuar filas altas y rechaza el desbordamiento detectado. Word pagina y actualiza los campos al abrir o
  imprimir. Los logos de XLSX quedan anclados en hojas narrativas.
- El procesamiento es local y en memoria. Se aplican los límites de tamaño de
  arriba. Al guardar sin autorización para sobrescribir, el sistema de
  archivos debe admitir enlaces duros.
