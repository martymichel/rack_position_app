"""Export-Modul: PDF-Report fuer Vergleichsergebnisse.

Bild-Export ist direkt in rack_app.py integriert (ohne tempfile-Sperre).
"""

import os
import tempfile
from datetime import datetime


def _canvas_screenshot(canvas, filepath):
    """Erstellt einen Screenshot des Canvas-Widgets."""
    from PIL import ImageGrab

    canvas.update_idletasks()
    x = canvas.winfo_rootx()
    y = canvas.winfo_rooty()
    w = canvas.winfo_width()
    h = canvas.winfo_height()

    img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    img.save(filepath, "PNG")
    return filepath


def export_comparison_pdf(soll_canvas, ist_canvas, comparison_result,
                           rack_id, rack_name, filepath):
    """Erstellt einen PDF-Report mit Vergleichsergebnissen."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage,
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from PIL import Image as PILImage

    # Canvas-Screenshots direkt in Speicher -> temp-Dateien fuer reportlab
    tmpdir = tempfile.mkdtemp()
    try:
        soll_path = os.path.join(tmpdir, "soll.png")
        ist_path = os.path.join(tmpdir, "ist.png")
        _canvas_screenshot(soll_canvas, soll_path)
        _canvas_screenshot(ist_canvas, ist_path)

        doc = SimpleDocTemplate(filepath, pagesize=landscape(A4),
                                 leftMargin=15*mm, rightMargin=15*mm,
                                 topMargin=15*mm, bottomMargin=15*mm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CustomTitle", parent=styles["Title"],
            fontSize=16, spaceAfter=5*mm, textColor=colors.HexColor("#333333")
        )
        heading_style = ParagraphStyle(
            "CustomHeading", parent=styles["Heading2"],
            fontSize=12, spaceAfter=3*mm, textColor=colors.HexColor("#333333")
        )
        normal_style = ParagraphStyle(
            "CustomNormal", parent=styles["Normal"],
            fontSize=10, textColor=colors.HexColor("#333333")
        )

        elements = []

        elements.append(Paragraph("Rack-Position Vergleichsreport", title_style))
        elements.append(Paragraph(
            f"Rack-ID: {rack_id} | Name: {rack_name} | "
            f"Datum: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            normal_style
        ))
        elements.append(Spacer(1, 5*mm))
        elements.append(Paragraph("Visuelle Darstellung", heading_style))

        img_width = 120*mm

        soll_pil = PILImage.open(soll_path)
        ist_pil = PILImage.open(ist_path)
        aspect_soll = soll_pil.height / soll_pil.width
        aspect_ist = ist_pil.height / ist_pil.width
        soll_pil.close()
        ist_pil.close()

        soll_rl = RLImage(soll_path, width=img_width, height=img_width * aspect_soll)
        ist_rl = RLImage(ist_path, width=img_width, height=img_width * aspect_ist)

        img_table = Table(
            [[Paragraph("SOLL (Dummy Rack)", heading_style),
              Paragraph("IST (Erkanntes Muster)", heading_style)],
             [soll_rl, ist_rl]],
            colWidths=[img_width + 10*mm, img_width + 10*mm]
        )
        img_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        elements.append(img_table)
        elements.append(Spacer(1, 8*mm))

        elements.append(Paragraph("Vergleichsergebnis", heading_style))

        if comparison_result:
            result = comparison_result
            data = [
                ["Metrik", "Wert"],
                ["Uebereinstimmung", f"{result.match_count} / 105"],
                ["Quote", f"{result.match_rate:.1f} %"],
                ["Falsch Positiv", str(len(result.false_positives))],
                ["Falsch Negativ", str(len(result.false_negatives))],
                ["Gesamtabweichungen", str(result.mismatch_count)],
            ]

            if result.match_rate >= 100:
                rate_color = colors.HexColor("#2ECC71")
            elif result.match_rate >= 90:
                rate_color = colors.HexColor("#F39C12")
            else:
                rate_color = colors.HexColor("#E74C3C")

            result_table = Table(data, colWidths=[60*mm, 40*mm])
            result_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#333333")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F5F5")]),
                ("TEXTCOLOR", (1, 2), (1, 2), rate_color),
                ("FONTNAME", (1, 2), (1, 2), "Helvetica-Bold"),
            ]))
            elements.append(result_table)

            if result.details:
                elements.append(Spacer(1, 5*mm))
                elements.append(Paragraph("Abweichungsdetails", heading_style))

                state_names = {"leer": "Leer", "gut": "Gut", "schlecht": "Schlecht"}
                detail_data = [["Position", "Erwartet (Soll)", "Erkannt (Ist)"]]
                for pos_num, exp, rec in result.details:
                    detail_data.append([
                        str(pos_num), state_names[exp.value], state_names[rec.value],
                    ])

                detail_table = Table(detail_data, colWidths=[30*mm, 45*mm, 45*mm])
                detail_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#333333")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FFF5F5")]),
                ]))
                elements.append(detail_table)
        else:
            elements.append(Paragraph("Kein Vergleich durchgefuehrt.", normal_style))

        doc.build(elements)
    finally:
        # Temp-Dateien aufraeumen
        for f in [soll_path, ist_path]:
            try:
                os.remove(f)
            except OSError:
                pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass
