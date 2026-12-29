# Visual styles / Estilos visuales

| ID | English | Español |
|---|---|---|
| `minimal` | Neutral canvas, fine horizontal rules, generous space | Neutro, separadores finos, espacio generoso |
| `enterprise` | Navy headers, balanced density, status cues | Encabezados azul marino e indicadores de estado |
| `compact` | Small vertical rhythm for long registers | Densidad alta para registros largos |
| `zebra` | Blue alternating bands for following rows | Bandas azules alternas para seguir los registros |
| `bordered` | Warm grid for administration and print | Cuadrícula cálida para administración e impresión |
| `modern-saas` | Lavender, rounded trims and sticky HTML headers | Lavanda, esquinas redondas y encabezado fijo en HTML |
| `analytical` | Teal, monospaced metrics, emphasis on supplied totals | Verde azulado, cifras monoespaciadas y totales aportados |
| `spreadsheet` | Green grid, frozen and filterable headers in XLSX | Cuadrícula verde, inmovilización y filtros en XLSX |
| `editorial` | Cream, serif typography and generous rhythm | Crema, tipografía serif y espaciado amplio |
| `dark` | Slate surfaces and bright status colors | Fondo pizarra con estados luminosos |

Compare actual outputs / Compara resultados reales:
[catalog](../assets/previews/index.html).

Custom themes start from any theme via `extends: enterprise` or from a sibling
YAML file via `extends: parent.yaml`. Override any token in `colors`,
`typography`, `spacing` or `components`. Files may also define tokens directly
and omit `extends`, in which case the selected style is the fallback.
See [configuration](configuration.md). Palette, density and font changes are
independent; nested overrides preserve the remaining properties.

Los estilos personalizados heredan con `extends: enterprise` o
`extends: parent.yaml`. Pueden sobrescribir tokens individuales sin modificar
el motor. Sin `extends` heredan del estilo seleccionado.
