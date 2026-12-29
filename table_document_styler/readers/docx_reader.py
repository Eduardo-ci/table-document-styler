from docx import Document as WordDocument

from ..core.models import Document, Paragraph
from ..core.normalizer import matrix
from .base import check_office


def read(path, options):
    check_office(path, "word/document.xml")
    source = WordDocument(path)
    document = Document()
    warnings = set()
    for block in source.iter_inner_content():
        if hasattr(block, "rows"):
            rows = []
            seen = set()
            for row in block.rows:
                values = [None] * row.grid_cols_before
                for cell in row.cells:
                    if cell.tables:
                        warnings.add("Nested Word tables are not imported.")
                    if cell._tc in seen:
                        warnings.add(
                            "Merged Word cells were expanded with empty continuation cells."
                        )
                        values.append(None)
                    else:
                        values.append(cell.text)
                        seen.add(cell._tc)
                rows.append(values + [None] * row.grid_cols_after)
            if any(rows):
                document.blocks.append(
                    matrix(rows, header=not options.no_header, infer_text=not options.text_values)
                )
        elif block.text:
            role = "heading" if block.style and block.style.name.startswith("Heading") else "body"
            document.blocks.append(Paragraph(block.text, role))
    if source.element.xpath(".//w:drawing | .//w:pict | .//w:numPr"):
        warnings.add("Word images and numbering are not imported; paragraph text is retained.")
    if any(
        part.tag.endswith(("}headerReference", "}footerReference"))
        for section in source.sections
        for part in section._sectPr
    ):
        warnings.add("Source Word headers and footers are not imported.")
    document.warnings.extend(sorted(warnings))
    return document
