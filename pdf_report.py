"""PDF report generation for Capital Gains Calculator using ReportLab."""

import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
)


def _fmt_currency(amount):
    """Format number as Indian currency string."""
    if amount is None:
        return "N/A"
    return f"Rs. {amount:,.2f}"


def _fmt_date(d):
    """Format date for display."""
    if isinstance(d, str):
        d = datetime.date.fromisoformat(d)
    return d.strftime("%d-%b-%Y")


def generate_pdf(properties: list[dict]) -> BytesIO:
    """Generate a consolidated PDF report for all properties.

    Args:
        properties: List of result dicts from calculate_capital_gains()

    Returns:
        BytesIO buffer containing the PDF.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=18,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=6,
    )
    subheading_style = ParagraphStyle(
        "CustomSubheading",
        parent=styles["Heading3"],
        fontSize=11,
        spaceBefore=8,
        spaceAfter=4,
    )
    normal_style = styles["Normal"]
    small_style = ParagraphStyle(
        "Small",
        parent=normal_style,
        fontSize=8,
        textColor=colors.grey,
    )

    elements = []

    # Title
    elements.append(Paragraph("Capital Gains Tax Calculation Report", title_style))
    elements.append(Paragraph(
        f"Generated on: {datetime.date.today().strftime('%d %B %Y')}",
        small_style
    ))
    elements.append(Spacer(1, 12))

    # Summary table
    if len(properties) > 1:
        elements.append(Paragraph("Summary", heading_style))
        summary_data = [["#", "Property", "Type", "Gain (No Index)", "Gain (Indexed)", "Recommended Tax"]]

        total_gain = 0
        total_tax = 0

        for i, p in enumerate(properties, 1):
            gain_no_idx = _fmt_currency(p["gain_without_indexation"])
            gain_idx = _fmt_currency(p.get("gain_with_indexation"))

            if p["is_long_term"]:
                if p.get("recommended_option") == "with_indexation":
                    rec_tax = f'{_fmt_currency(p["tax_with_indexation"])} @20%'
                    total_tax += p.get("tax_with_indexation", 0) or 0
                else:
                    rec_tax = f'{_fmt_currency(p["tax_without_indexation"])} @12.5%'
                    total_tax += p.get("tax_without_indexation", 0) or 0
            else:
                rec_tax = "Slab rate"

            total_gain += p["gain_without_indexation"]

            summary_data.append([
                str(i),
                p["property_name"][:30],
                p["asset_type"],
                gain_no_idx,
                gain_idx,
                rec_tax,
            ])

        summary_data.append([
            "", "TOTAL", "", _fmt_currency(total_gain), "", _fmt_currency(total_tax)
        ])

        summary_table = Table(summary_data, repeatRows=1)
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#198754")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#dee2e6")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8f9fa")]),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 16))

    # Detail for each property
    for i, p in enumerate(properties, 1):
        elements.append(Paragraph(f"Property {i}: {p['property_name']}", heading_style))

        # Property details
        details_data = [
            ["Purchase Date", _fmt_date(p["purchase_date"]), "Sale Date", _fmt_date(p["sale_date"])],
            ["Purchase Cost", _fmt_currency(p["purchase_cost"]), "Sale Consideration", _fmt_currency(p["sale_consideration"])],
            ["Holding Period", f'{p["holding_months"]} months', "Asset Type", p["asset_type"]],
            ["Purchase FY", p["purchase_fy"], "Sale FY", p["sale_fy"]],
            ["CII (Purchase)", str(p.get("cii_purchase") or "N/A"), "CII (Sale)", str(p.get("cii_sale") or "N/A")],
        ]

        details_table = Table(details_data, colWidths=[1.8 * inch, 1.7 * inch, 1.8 * inch, 1.7 * inch])
        details_table.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f8f9fa")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f8f9fa")),
        ]))
        elements.append(details_table)
        elements.append(Spacer(1, 8))

        # Cost breakdown
        elements.append(Paragraph("Cost Breakdown", subheading_style))
        if p.get("indexation_available"):
            cost_header = ["Item", "FY", "CII", "Original Cost", "Indexed Cost"]
            cost_data = [cost_header]
            cost_data.append([
                "Acquisition",
                p["purchase_fy"],
                str(p.get("cii_purchase") or ""),
                _fmt_currency(p["purchase_cost"]),
                _fmt_currency(p.get("indexed_acquisition_cost")),
            ])
            for imp in p.get("indexed_improvements", []):
                cost_data.append([
                    imp.get("description", "Improvement"),
                    imp.get("financial_year", ""),
                    str(imp.get("cii") or ""),
                    _fmt_currency(imp["original_cost"]),
                    _fmt_currency(imp["indexed_cost"]),
                ])
            total_orig = p["purchase_cost"] + p["total_improvement_cost"]
            total_idx = (p.get("indexed_acquisition_cost") or 0) + (p.get("total_indexed_improvement_cost") or 0)
            cost_data.append(["Total", "", "", _fmt_currency(total_orig), _fmt_currency(total_idx)])
        else:
            cost_header = ["Item", "FY", "Original Cost"]
            cost_data = [cost_header]
            cost_data.append(["Acquisition", p["purchase_fy"], _fmt_currency(p["purchase_cost"])])
            for imp in p.get("improvements", []):
                cost_data.append([
                    imp.get("description", "Improvement"),
                    "",
                    _fmt_currency(imp["cost"]),
                ])
            total_orig = p["purchase_cost"] + p["total_improvement_cost"]
            cost_data.append(["Total", "", _fmt_currency(total_orig)])

        cost_table = Table(cost_data, repeatRows=1)
        cost_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#dee2e6")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        elements.append(cost_table)
        elements.append(Spacer(1, 8))

        # Tax comparison
        elements.append(Paragraph("Capital Gains & Tax", subheading_style))
        tax_data = [["Metric", "Value"]]
        tax_data.append(["Sale Consideration", _fmt_currency(p["sale_consideration"])])
        tax_data.append(["Gain without Indexation", _fmt_currency(p["gain_without_indexation"])])
        if p.get("gain_with_indexation") is not None:
            tax_data.append(["Gain with Indexation", _fmt_currency(p["gain_with_indexation"])])

        if p["is_long_term"]:
            if p.get("tax_without_indexation") is not None:
                tax_data.append(["Tax @12.5% (without indexation)", _fmt_currency(p["tax_without_indexation"])])
            if p.get("tax_with_indexation") is not None:
                tax_data.append(["Tax @20% (with indexation)", _fmt_currency(p["tax_with_indexation"])])

            rec = p.get("recommended_option", "")
            if rec == "with_indexation":
                tax_data.append(["Recommended", "20% with indexation"])
            elif rec == "without_indexation":
                tax_data.append(["Recommended", "12.5% without indexation"])

        tax_table = Table(tax_data, colWidths=[3.5 * inch, 3 * inch], repeatRows=1)
        tax_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#198754")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#d1e7dd")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        elements.append(tax_table)

        # Tax note
        if p.get("tax_note"):
            elements.append(Spacer(1, 4))
            elements.append(Paragraph(f"<i>{p['tax_note']}</i>", small_style))

        elements.append(Spacer(1, 16))

    # Disclaimer
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(
        "Disclaimer: This report is for reference purposes only and does not constitute tax advice. "
        "Please consult a qualified Chartered Accountant for actual tax filing. "
        "CII data sourced from CBDT notifications under Section 48 of the Income Tax Act, 1961.",
        small_style,
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer
