from . import docx_renderer, html_renderer, pdf_renderer, xlsx_renderer

RENDERERS = {
    "html": html_renderer.render,
    "pdf": pdf_renderer.render,
    "docx": docx_renderer.render,
    "xlsx": xlsx_renderer.render,
}
