"""Regenerate demonstration inputs and the documented conversion outputs."""

from pathlib import Path

from openpyxl import Workbook
from PIL import Image, ImageDraw

from table_document_styler import convert

ROOT = Path(__file__).resolve().parents[1] / "examples"


def main():
    source, output = ROOT / "input", ROOT / "output"
    book = Workbook()
    book.active.title = "Equipo"
    book.active.append(["ID", "Nombre", "Proyecto", "Estado"])
    book.active.append(["0004", "Mónica Peña", "La Estación", "Activo"])
    book.active.append(["0005", "Nicolás Pérez", "Montaña Norte", "Pendiente"])
    other = book.create_sheet("Operaciones")
    other.append(["Periodo", "Movimientos"])
    other.append(["Marzo", 19])
    book.save(source / "datos.xlsx")
    book.close()

    logo = Image.new("RGBA", (160, 54))
    graphic = ImageDraw.Draw(logo)
    graphic.rounded_rectangle((0, 0, 159, 53), radius=12, fill="#214E60")
    graphic.line([(19, 34), (30, 17), (41, 34)], fill="#E6CC8D", width=4)
    graphic.line([(25, 29), (36, 29)], fill="#E6CC8D", width=3)
    graphic.text((50, 20), "LA ESTACIÓN", fill="#FFFFFF")
    logo.save(source / "logo.png")

    convert(
        source / "ventas.csv",
        output / "informe_ventas.pdf",
        style="enterprise",
        document={"title": "Informe de ventas", "subtitle": "Resumen anual"},
        page={"orientation": "landscape"},
        overwrite=True,
    )
    convert(
        source / "datos.xlsx",
        output / "informe.docx",
        style="editorial",
        document={"title": "Informe de gestión", "header": {"logo": str(source / "logo.png")}},
        overwrite=True,
    )
    convert(
        source / "registros.json", output / "registros.html", style="modern-saas", overwrite=True
    )
    convert(source / "inventario.md", output / "inventario.xlsx", style="compact", overwrite=True)
    convert(config=ROOT / "configs/report.yaml", overwrite=True)


if __name__ == "__main__":
    main()
