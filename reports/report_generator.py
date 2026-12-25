from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, PolyLine, String
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

def generate_flight_report(
    run_id,
    scenario_name,
    metrics,
    assessment,
    planned_path=None,
    actual_path=None,
):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="AeroTwin Flight Report",
        author="AeroTwin",
    )

    styles = getSampleStyleSheet()
    story = []

    def paragraph(value, style="Normal"):
        return Paragraph(
            escape(str(value)), styles[style]
        )

    story.append(
        paragraph("AeroTwin", "Title")
    )

    story.append(
        paragraph(
            "Digital Twin - Flight Analysis Report",
            "Heading2",
        )
    )

    story.append(paragraph(f"Run ID: {run_id}"))
    story.append(
        paragraph(f"Scenario: {scenario_name}")
    )

    generated = datetime.now(timezone.utc)
    story.append(
        paragraph(
            f"Generated: {generated:%Y-%m-%d %H:%M} UTC"
        )
    )

    if planned_path is not None and actual_path is not None:
        story.append(Spacer(1, 12))
        story.append(paragraph("Planned and actual flight trajectory (local metres)", "Heading2"))
        story.append(trajectory_diagram(planned_path, actual_path))
    story.append(Spacer(1, 18))
    story.append(paragraph("Flight Metrics", "Heading2"))

    rows = [["Metric", "Value"]]

    for key, value in metrics.items():
        if isinstance(value, (dict, list)):
            continue

        if value is None:
            value = "Unavailable"

        elif isinstance(value, float):
            value = f"{value:.3f}"

        rows.append([
            paragraph(key.replace("_", " ").title()),
            paragraph(value),
        ])

    table = Table(
        rows,
        colWidths=[280, 160],
        repeatRows=1,
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0),
         colors.white),
        ("FONTNAME", (0, 0), (-1, 0),
         "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EDF2F7")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 18))

    story.append(
        paragraph("Intelligent Assessment", "Heading2")
    )

    for key in (
        "status",
        "method",
        "critical_events",
        "warning_events",
        "total_events",
    ):
        story.append(paragraph(
            f"{key.replace('_', ' ').title()}: "
            f"{assessment.get(key, 'Unavailable')}"
        ))

    story.append(
        paragraph("Detected Anomalies", "Heading2")
    )

    counts = assessment.get("event_counts", {})

    if counts:
        for code, count in counts.items():
            story.append(
                paragraph(f"{code}: {count}")
            )
    else:
        story.append(
            paragraph("No configured anomalies detected.")
        )

    story.append(
        paragraph("Recommendations", "Heading2")
    )

    for recommendation in assessment.get(
        "recommendations", []
    ):
        story.append(
            paragraph(f"- {recommendation}")
        )

    story.append(Spacer(1, 15))

    story.append(paragraph(
        "Simulation research report. "
        "Not a real-world flight safety certification."
    ))

    document.build(story)

    result = buffer.getvalue()
    buffer.close()

    return result



def trajectory_diagram(planned, actual):
    planned, actual = np.asarray(planned, dtype=float), np.asarray(actual, dtype=float)
    both = np.vstack((planned[:, :2], actual[:, :2]))
    lo, hi = both.min(axis=0), both.max(axis=0)
    scale = min(360/max(1.,hi[0]-lo[0]), 135/max(1.,hi[1]-lo[1]))
    drawing=Drawing(440,195)
    drawing.add(Rect(0,0,440,195,fillColor=colors.HexColor("#F1F5F9"),strokeColor=None))
    for path,color in ((planned,"#DC8729"),(actual,"#148E80")):
        stride=max(1,len(path)//600)
        sampled=path[np.unique(np.r_[np.arange(0,len(path),stride),len(path)-1]),:2]
        xy=(sampled-lo)*scale+[40,30]
        if len(xy)>1: drawing.add(PolyLine(xy.ravel().tolist(),strokeColor=colors.HexColor(color),strokeWidth=2))
    drawing.add(String(12,180,"Amber: planned   |   Green: actual",fontSize=9,fillColor=colors.HexColor("#34495E")))
    drawing.add(String(12,10,"East / North, same scale",fontSize=9))
    return drawing


def generate_comparison_report(rows):
    buffer=BytesIO()
    styles=getSampleStyleSheet()
    doc=SimpleDocTemplate(buffer,pagesize=A4,title="AeroTwin Scenario Comparison")
    story=[Paragraph("AeroTwin / Scenario comparison",styles["Title"]),
           Paragraph("Simulation results only. Differences may reflect multiple changed conditions.",styles["Normal"])]
    # Each run is a readable column; split into pairs to fit a printed page.
    for index in range(0,len(rows),2):
        pair=rows[index:index+2]
        keys=[key for key in pair[0] if key!="Run"]
        def cell(v):
            return Paragraph(escape(f"{v:.3f}" if isinstance(v,float) else str(v)),styles["Normal"])
        grid=[[cell("Metric")]+[cell(r["Run"]) for r in pair]]
        grid.extend([[cell(k)]+[cell(r.get(k,"Not recorded")) for r in pair] for k in keys])
        widths=[190]+[125]*len(pair)
        table=Table(grid,colWidths=widths,repeatRows=1)
        table.setStyle(TableStyle([("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#EDF2F7")]),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#B6D5D8")),("VALIGN",(0,0),(-1,-1),"TOP")]))
        story += [Spacer(1,12),table]
    doc.build(story)
    return buffer.getvalue()
