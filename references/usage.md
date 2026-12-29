# Command line / Línea de comandos

```sh
python -m pip install .
python -m pip install ".[pdf]"
table-document-styler doctor
table-document-styler convert --help
```

On Windows, use `py -3 -m pip` if `python` is not available. If PDF is not
installed, `doctor` returns 1 and reports the missing capability while the
other outputs remain usable. / En Windows, usa `py -3 -m pip` si no tienes
`python`. `doctor` devuelve 1 si falta PDF; los demás formatos siguen disponibles.

| Command / Comando | Use / Uso |
|---|---|
| `convert` | Read, compose, render, validate and publish / Lee, compone, renderiza, valida y guarda |
| `inspect --input FILE` | List blocks, tables, headings and data row counts / Lista bloques, tablas, encabezados y filas |
| `validate --input FILE` | Reopen an output and report structure / Reabre una salida y comprueba su estructura |
| `preview --style all --output preview.html` | Render the complete visual catalog; one style supports any output / Genera el catálogo; un estilo admite cualquier salida |
| `list-styles` | One built-in style ID per line / Un ID por línea |
| `doctor` | Report versions and probe PDF fonts and Pango / Verifica versiones, fuentes y Pango |

`--input` and `--output` can come from YAML; the output suffix determines
the format unless `--format` is supplied, and both must agree. `--style`
defaults to `minimal`. Use `--config` for a report specification, `--theme-file`
for a theme, `--sheet`/`--table` for a name or 1-based index, and `--delimiter`,
`--encoding`, `--no-header` and `--text-values` for ambiguous input.

`--title`, `--subtitle`, `--description`, `--intro-file`, `--header-text`,
`--footer-text`, `--author`, `--organization`, `--logo`/`--logo-position`,
`--page-size`, `--portrait`/`--landscape`, `--margin`, `--font-family`,
`--font-size`, `--density`, `--locale`, `--page-numbers`, `--repeat-header`,
`--freeze-header`, `--filter`, `--sort`, `--sticky`, `--print-light` and their
applicable `--no-…` forms control presentation. `--dry-run` makes no output
directories and reports the normalized structure; it does not render.
Use `--verbose` for the validation summary and `--overwrite` to replace an output.

La extensión de `--output` determina el formato y debe coincidir con `--format`
si lo indicas. `--style` usa `minimal` por defecto. Usa nombres o índices desde 1
para `--sheet` y `--table`. `--dry-run` muestra la estructura sin renderizar ni
crear carpetas; `--verbose` muestra el resumen de validación y `--overwrite`
permite reemplazar un resultado. `--help` enumera parámetros y valores admitidos.

Exit codes / Códigos: `0` success/éxito, `1` processing error/error de
procesamiento (or unavailable PDF for/ o PDF no disponible en `doctor`),
`2` invalid CLI arguments/argumentos CLI inválidos.
