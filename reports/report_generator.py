from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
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
