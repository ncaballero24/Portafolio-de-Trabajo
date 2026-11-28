"""Genera en Word un reporte mensual a partir de un archivo JSON."""

import argparse
import json
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.image.exceptions import InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


BLUE = "0B3B66"
NAVY = "102033"
MUTED = "566678"
LIGHT = "EEF6FA"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, color=NAVY):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def style_doc(doc):
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(NAVY)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for style_name, size, color, before, after in [
        ("Heading 1", 16, BLUE, 14, 7),
        ("Heading 2", 13, BLUE, 10, 5),
        ("Heading 3", 12, "1F4D78", 8, 4),
    ]:
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.bold = True
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)


def add_title_block(doc, report, logo):
    if logo:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(logo), width=Inches(3.0))

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(2)
    title.paragraph_format.space_after = Pt(2)
    r = title.add_run("Reporte mensual de actividades")
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(22)
    r.font.color.rgb = RGBColor.from_string(BLUE)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(14)
    r = subtitle.add_run(report["organizacion"])
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor.from_string(MUTED)

    table = doc.add_table(rows=3, cols=2)
    table.autofit = False
    widths = [Inches(1.9), Inches(4.6)]
    labels = [
        ("Número de reporte", report["numero"]),
        ("Fecha de entrega", report["fecha_entrega"]),
        ("Periodo reportado", report["periodo"]),
    ]
    for row, (label, value) in zip(table.rows, labels):
        for idx, width in enumerate(widths):
            row.cells[idx].width = width
        set_cell_shading(row.cells[0], LIGHT)
        set_cell_text(row.cells[0], label, bold=True, color=BLUE)
        set_cell_text(row.cells[1], value)
    doc.add_paragraph()


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        p.add_run(item)


def add_footer(doc, report):
    section = doc.sections[0]
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.space_before = Pt(6)
    run = footer.add_run(f'{report["organizacion"]} · Reporte {report["numero"]}')
    run.font.name = "Calibri"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string(MUTED)


def require_text(record, key, context):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{context}.{key} debe ser texto no vacío.')
    return value.strip()


def load_report(path):
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(report, dict):
        raise ValueError("El archivo debe contener un objeto JSON.")
    for key in ("organizacion", "numero", "fecha_entrega", "periodo", "resumen"):
        report[key] = require_text(report, key, "reporte")
    sections = report.get("secciones")
    if not isinstance(sections, list) or not sections:
        raise ValueError("Incluye al menos una sección en «secciones».")
    for index, section in enumerate(sections, 1):
        context = f"secciones[{index}]"
        if not isinstance(section, dict):
            raise ValueError(f"{context} debe ser un objeto.")
        section["titulo"] = require_text(section, "titulo", context)
        items = section.get("puntos")
        if not isinstance(items, list) or not items or any(
            not isinstance(item, str) or not item.strip() for item in items
        ):
            raise ValueError(f"{context}.puntos debe contener textos no vacíos.")
    return report


def write_report(report, destination, logo=None):
    if destination.suffix.lower() != ".docx":
        raise ValueError("La salida debe terminar en .docx.")
    if logo is not None and not logo.is_file():
        raise ValueError("No se encontró la imagen indicada con --logo.")
    doc = Document()
    style_doc(doc)
    add_title_block(doc, report, logo)
    doc.add_heading("Resumen", level=1)
    doc.add_paragraph(report["resumen"])
    for section in report["secciones"]:
        doc.add_heading(section["titulo"], level=1)
        add_bullets(doc, section["puntos"])
    add_footer(doc, report)
    content = BytesIO()
    doc.save(content)
    with destination.open("xb") as output:
        output.write(content.getbuffer())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="Archivo JSON con los datos del reporte")
    parser.add_argument("salida", type=Path, help="Ruta de un archivo .docx nuevo")
    parser.add_argument("--logo", type=Path, help="Imagen PNG o JPG para el encabezado")
    args = parser.parse_args(argv)
    try:
        write_report(load_report(args.entrada), args.salida, args.logo)
    except FileExistsError:
        parser.exit(1, "Error: la salida ya existe. Elige otro nombre.\n")
    except (InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError):
        parser.exit(1, "Error: no se pudo leer la imagen del logo.\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")
    print(f"Reporte generado: {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
