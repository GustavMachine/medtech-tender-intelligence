"""Generate the editable proposal, executive deck and PDF for the audited case."""
from typing import cast

from docx import Document
from docx.shared import Inches as WordInches
from docx.shared import Pt as WordPt
from docx.styles.style import ParagraphStyle
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Flowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from medtech.build import ROOT, assess, load_catalog

NAVY = "102B43"
TEAL = "086F67"
SLATE = "475E72"
LIGHT = "EEF4F7"
WHITE = "FFFFFF"
LABELS = {"pass": "Cumple", "missing": "Información insuficiente",
          "review": "Revisión técnica", "fail": "No cumple"}


def proposal_data():
    catalog = load_catalog()
    matrix, summary = assess(catalog)
    summary = {row["equipment_id"]: row for row in summary if row["case_id"] == "pmesut"}
    rows = [row for row in matrix if row["case_id"] == "pmesut"]
    rules = [rule for rule in catalog["requirements"] if rule["case_id"] == "pmesut"]
    models = catalog["equipment"]
    source_index = {source["id"]: source for source in catalog["sources"]}
    return {
        "title": "Evaluación técnico-comercial de ecógrafos",
        "subtitle": "LPI 005-2025-PMESUT · Lote 5 · BIO-036",
        "summary": [
            ["Equipo", "Cumple", "Falta información", "Revisión", "No cumple"],
            *[[model["name"], *[str(summary[model["id"]][status])
                 for status in ("pass", "missing", "review", "fail")]] for model in models]
        ],
        "matrix": [
            ["Criterio enmendado", "Samsung V7", "Mindray DC-70 X-Insight"],
            *[[f"{rule['id']} · {rule['label']} (p. {rule['page']})", *[
                LABELS[row["status"]] + (
                    " · " + ", ".join(dict.fromkeys(
                        f"{source_index[fact['source']]['publisher']} p. {fact['page']}"
                        for fact in row["facts"]
                    )) if row["facts"] else "")
                for row in rows if row["id"] == rule["id"]
            ]] for rule in rules]
        ],
        "sections": [
            ("Resumen ejecutivo",
             ("La evidencia pública acredita las diagonales mínimas de las dos pantallas "
             "en los dos catálogos evaluados. Ambos equipos siguen pendientes de validación "
             "documental para este lote histórico.")),
            ("Justificación técnica",
             ("El criterio A02 se descompone en verificaciones independientes. El Samsung V7 "
             "documenta 21,5 y 14 pulgadas. El Mindray DC-70 X-Insight documenta 21,5 y "
             "13,3 pulgadas. La ficha solicita al menos 21 y 12 pulgadas. Las diagonales "
             "no resuelven la tecnología de pantalla, la profundidad ni el control TGC.")),
            ("Evaluación económica",
             ("La notificación del 23 de marzo de 2026 adjudica el lote 5 a Sievert Perú E.I.R.L. "
             "por S/ 560 000. El objeto incluye accesorios, instalación y capacitación. "
             "Faltan precios verificables por configuración y costos recurrentes, por lo que "
             "el TCO de ambos modelos y la clasificación multicriterio permanecen pendientes.")),
            ("Evidencia pendiente",
             ("Solicitar configuración ofertada y fichas de sondas, licencias DICOM activadas, "
             "desglose e inclusión del equipamiento auxiliar, garantía y cronograma. Confirmar "
             "los rubros de operación, consumibles y mantenimiento antes de comparar TCO.")),
        ],
        "sources": [source_index[key] for key in
                    ("eett", "changes", "bases", "award", "v7", "dc70", "mindrayprobes")],
        "notice": "Documento demostrativo de portafolio. Cribado documental parcial de un caso histórico."
    }


def word_table(doc, rows, widths):
    table = doc.add_table(rows=0, cols=len(widths))
    table.style = "Light Shading Accent 1"
    table.autofit = False
    for column, width in zip(table.columns, widths, strict=True):
        column.width = WordInches(width)
    for index, row in enumerate(rows):
        entry = table.add_row()
        if index == 0:
            from docx.oxml import OxmlElement
            entry._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell, value, width in zip(entry.cells, row, widths, strict=True):
            cell.width = WordInches(width)
            cell.text = value
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = WordPt(3)
                paragraph.paragraph_format.space_before = WordPt(3)
                for run in paragraph.runs:
                    run.font.size = WordPt(9)


def word(output, report):
    doc = Document()
    normal = cast(ParagraphStyle, doc.styles["Normal"])
    normal.font.name = "Times New Roman"
    normal.font.size = WordPt(12)
    normal.paragraph_format.line_spacing = 1.1
    for heading in ("Title", "Subtitle", "Heading 1"):
        cast(ParagraphStyle, doc.styles[heading]).font.name = "Times New Roman"
    doc.add_heading(report["title"], 0)
    doc.add_paragraph(report["subtitle"], style="Subtitle")
    doc.add_paragraph(report["notice"])
    for heading, body in report["sections"]:
        doc.add_heading(heading, 1)
        doc.add_paragraph(body)
        if heading == "Resumen ejecutivo":
            word_table(doc, report["summary"], [2.13, .7, 1.18, .78, .95])
    doc.add_page_break()
    doc.add_heading("Matriz de cumplimiento", 1)
    doc.add_paragraph("La página indicada en cada criterio corresponde a la ficha enmendada BIO-036.")
    word_table(doc, report["matrix"], [3.22, 1.58, 1.58])
    doc.add_heading("Referencias documentales", 1)
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    for source in report["sources"]:
        paragraph = doc.add_paragraph()
        relation = paragraph.part.relate_to(source["url"], RT.HYPERLINK, is_external=True)
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), relation)
        run = OxmlElement("w:r")
        label = OxmlElement("w:t")
        label.text = f"{source['publisher']} · {source['title']}"
        run.append(label)
        link.append(run)
        paragraph._p.append(link)
    doc.save(output)


def pdf(output, report):
    from xml.sax.saxutils import escape

    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#" + NAVY)
    styles["Heading2"].textColor = colors.HexColor("#" + TEAL)
    cells = styles["BodyText"].clone("Cell", fontSize=8.3, leading=10.5)
    def table(rows, widths):
        values = [[Paragraph(escape(value), cells) for value in row] for row in rows]
        result = Table(values, colWidths=widths, repeatRows=1, hAlign="LEFT")
        result.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DAE9EE")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F7FA")]),
            ("VALIGN", (0,0), (-1,-1), "TOP"), ("LINEBELOW",(0,0),(-1,0),.4,colors.grey),
        ]))
        return result
    flow: list[Flowable] = [Paragraph(escape(report["title"]), styles["Title"]),
            Paragraph(escape(report["subtitle"]), styles["Heading3"]),
            Paragraph(escape(report["notice"]), styles["Normal"])]
    for heading, copy in report["sections"]:
        flow += [Paragraph(escape(heading), styles["Heading2"]), Paragraph(escape(copy), styles["BodyText"])]
        if heading == "Resumen ejecutivo":
            flow += [Spacer(1, 8), table(report["summary"], [158, 60, 103, 67, 70])]
    flow += [Paragraph("Matriz de cumplimiento", styles["Heading2"]),
             table(report["matrix"], [222, 115, 121]),
             Paragraph("Referencias documentales", styles["Heading2"])]
    for source in report["sources"]:
        title = escape(f"{source['publisher']} · {source['title']}")
        url = escape(source["url"], {'"': "&quot;"})
        flow.append(Paragraph(f'<link href="{url}" color="#086F67">{title}</link>', styles["BodyText"]))
    def footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#" + SLATE))
        canvas.drawString(54, 34, "MedTech Tender Intelligence · Documento demostrativo")
        canvas.drawRightString(558, 34, str(document.page))
    SimpleDocTemplate(str(output), title=report["title"], leftMargin=54, rightMargin=54,
                      topMargin=45, bottomMargin=52).build(flow, onFirstPage=footer, onLaterPages=footer)


def deck(output, report):
    presentation = Presentation()
    presentation.slide_width = Inches(13.3333)
    presentation.slide_height = Inches(7.5)

    def rgb(hex_color):
        return RGBColor.from_string(hex_color)

    def text(slide, value, x, y, width, height, size, color=NAVY, bold=False):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
        frame = shape.text_frame
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = Inches(0)
        run = frame.paragraphs[0].add_run()
        run.text = value
        run.font.name = "Aptos"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
        return run

    def panel(slide, x, y, w, h, color):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(color)
        shape.line.fill.background()

    def page(title, section):
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        panel(slide, .7, .65, .12, .38, TEAL)
        text(slide, section, .94, .62, 11.6, .36, 13, TEAL, True)
        text(slide, title, .7, 1.04, 11.8, 1.12, 34, NAVY, True)
        text(slide, "MEDTECH TENDER INTELLIGENCE", .7, 7.04, 9, .25, 9, SLATE)
        return slide

    cover = presentation.slides.add_slide(presentation.slide_layouts[6])
    panel(cover, 0, 0, 13.334, 7.5, NAVY)
    panel(cover, .8, 1.01, .12, .51, "9AE8D9")
    text(cover, "PORTAFOLIO DE INGENIERÍA TÉCNICO-COMERCIAL", 1.05, 1.05, 11, .5, 15, "9AE8D9", True)
    text(cover, "MedTech Tender\nIntelligence", .8, 1.81, 11.65, 2.45, 62, WHITE, True)
    text(cover, "Evaluación documental de ecógrafos para adquisiciones públicas en Perú",
         .84, 4.58, 11.65, 1.05, 24, "D5E5F0")
    text(cover, report["subtitle"], .86, 6.45, 11.55, .38, 15, "9AE8D9")

    case = page("Un lote adjudicado por S/ 560 000", "EXPEDIENTE PÚBLICO")
    for x, heading, body in (
        (.72, "Requerimiento", "Ecógrafo Doppler color 4D para la Facultad de Medicina de la UNMSM."),
        (4.73, "Alcance del lote", "Equipo principal, equipamiento auxiliar, instalación y capacitación."),
        (8.74, "Resultado público", "Lote 5 adjudicado a Sievert Perú E.I.R.L. Notificación del 23 de marzo de 2026."),
    ):
        panel(case, x, 2.55, 3.83, 2.65, LIGHT)
        text(case, heading, x+.21, 2.77, 3.38, .42, 19, TEAL, True)
        text(case, body, x+.21, 3.36, 3.38, 1.55, 20)
    run = text(case, "Notificación de resultados de UE118 (p. 1)", .72, 5.77, 11, .55, 15, TEAL)
    run.hyperlink.address = report["sources"][3]["url"]

    findings = page("Las pantallas cumplen. La oferta requiere validación.", "CRIBADO TÉCNICO")
    for index, row in enumerate(report["summary"][1:]):
        x = .75 + index * 6.05
        panel(findings, x, 2.52, 5.76, 2.56, LIGHT)
        text(findings, row[0], x+.22, 2.75, 5.28, .6, 24, TEAL, True)
        text(findings, f"{row[1]} cumplen   /   {row[2]} sin evidencia   /   {row[3]} en revisión",
             x+.22, 3.55, 5.28, 1.15, 20)
    text(findings, "Evidencia pendiente: configuración de sondas, licencias, accesorios y prestaciones del proveedor.",
         .75, 5.55, 11.9, .75, 19, SLATE)

    costs = page("El TCO requiere costos por configuración", "EVALUACIÓN ECONÓMICA")
    text(costs, "Descuento de flujos", .75, 2.45, 5.75, .5, 24, TEAL, True)
    text(costs, "Adquisición, instalación y capacitación al inicio. Mantenimiento, consumibles y operación al cierre de cada año.",
         .75, 3.08, 5.45, 1.8, 22)
    text(costs, "Decisión de compra", 7, 2.45, 5.55, .5, 24, TEAL, True)
    text(costs, "La clasificación requiere alternativas elegibles y costos equivalentes en alcance, moneda y horizonte.",
         7, 3.08, 5.35, 1.8, 22)
    text(costs, "Los dos modelos tienen TCO y clasificación pendientes con la documentación disponible.",
         .75, 5.65, 11.55, .72, 19, SLATE)

    trace = page("De la cláusula a la evidencia verificable", "REPRODUCIBILIDAD")
    for i, (title, body) in enumerate((
        ("Documento", "Ficha enmendada, catálogo, página y fecha o revisión disponible."),
        ("Motor", "Unidades, reglas, cuatro estados y restricciones obligatorias independientes."),
        ("Consumo", "SQLite, web, Excel, Power BI y propuesta editable con la misma evaluación."),
    )):
        y = 2.36 + i*1.15
        text(trace, title, .76, y, 2.85, .48, 21, TEAL, True)
        text(trace, body, 3.45, y, 8.8, .81, 19)
    run = text(trace, "Abrir dashboard público ↗", .76, 6.11, 9, .48, 16, TEAL, True)
    run.hyperlink.address = "https://gustavmachine.github.io/medtech-tender-intelligence/"
    presentation.save(output)


def generate(directory=ROOT / "docs/deliverables"):
    directory.mkdir(parents=True, exist_ok=True)
    report = proposal_data()
    word(directory / "propuesta.docx", report)
    pdf(directory / "propuesta.pdf", report)
    deck(directory / "resumen.pptx", report)


if __name__ == "__main__":
    generate()
