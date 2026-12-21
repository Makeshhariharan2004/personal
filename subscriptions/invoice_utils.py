
from io import BytesIO

from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def generate_invoice(billing):
    """Generate and save a PDF invoice for a subscription record."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    story = []

    invoice_number = f"INV-{billing.id:06d}"

    story.append(Paragraph("BLOG SUBSCRIPTION", styles["Title"]))
    story.append(Paragraph("Subscription Invoice / Receipt", styles["Heading2"]))
    story.append(Spacer(1, 12))

    details = [
        ["Invoice Number", invoice_number],
        ["Invoice Date", timezone.localtime(timezone.now()).strftime("%d-%m-%Y %H:%M")],
        ["Customer", billing.user.username],
        ["Email", billing.user.email or "Not provided"],
        ["Subscription Plan", billing.plan.get_name_display()],
        ["Start Date", timezone.localtime(billing.start_date).strftime("%d-%m-%Y")],
        ["End Date", timezone.localtime(billing.end_date).strftime("%d-%m-%Y")],
        ["Transaction Reference", billing.transaction_id],
        ["Record Status", billing.status.title()],
        ["Amount", f"INR {billing.plan.price}"],
    ]

    table = Table(details, colWidths=[55 * mm, 95 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF0FF")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#202938")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D6DCE5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 20))
    story.append(Paragraph(
        "Demo invoice: subscription activation is simulated for this project. "
        "No real payment has been processed. Taxes and payment-gateway charges "
        "are not calculated in this demonstration.",
        styles["BodyText"],
    ))

    document.build(story)

    pdf_content = buffer.getvalue()
    buffer.close()

    filename = f"invoice_{invoice_number}.pdf"

    billing.invoice_pdf.save(
        filename,
        ContentFile(pdf_content),
        save=True,
    )

    return billing.invoice_pdf.name
