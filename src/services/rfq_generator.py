
from pathlib import Path
from datetime import date, timedelta
import re
import sys

# Set project root before importing other project modules
ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from src.services.supplier_engine import (
    discover_suppliers,
    load_procurement_data
)




# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = ROOT / "data" / "generated_rfqs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def safe_filename(value):
    """Convert text into a safe filename."""
    value = str(value)
    value = re.sub(r"[^A-Za-z0-9_-]+", "_", value)
    return value.strip("_")


def get_value(record, possible_columns, default="Not specified"):
    """Get the first available field from a data record."""

    for column in possible_columns:
        if column in record.index:
            value = record[column]

            if pd.notna(value) and str(value).strip():
                return str(value)

    return default


# --------------------------------------------------
# WORD DOCUMENT GENERATION
# --------------------------------------------------

def create_word_rfq(
    rfq_id,
    component,
    supplier,
    quantity,
    delivery_date,
    submission_deadline,
    delivery_location,
    payment_terms,
    notes
):

    document = Document()

    section = document.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)

    # Document title
    title = document.add_heading(
        "REQUEST FOR QUOTATION",
        level=0
    )
    title.alignment = 1

    subtitle = document.add_paragraph(
        "AUTOMOTIVE PROCUREMENT | SUPPLIER RFQ"
    )
    subtitle.alignment = 1

    document.add_paragraph("")

    # RFQ details
    document.add_heading("1. RFQ Details", level=1)

    details = document.add_table(rows=0, cols=2)
    details.style = "Table Grid"

    detail_rows = [
        ("RFQ Reference", rfq_id),
        ("Issue Date", str(date.today())),
        ("Supplier", supplier["supplier_name"]),
        ("Component ID", str(component["component_id"])),
        ("Required Quantity", str(quantity)),
        ("Required Delivery Date", delivery_date),
        ("Quotation Submission Deadline", submission_deadline),
        ("Delivery Location", delivery_location),
    ]

    for key, value in detail_rows:
        cells = details.add_row().cells
        cells[0].text = key
        cells[1].text = str(value)

    # Component specifications
    document.add_heading(
        "2. Component Specifications",
        level=1
    )

    component_fields = [
        ("Component Name", ["component_name", "name"]),
        ("Description", ["description"]),
        ("Category", ["category"]),
        ("Material", ["material"]),
        ("Specification", ["specification", "specifications"]),
        ("Quality Standard", ["quality_standard"]),
        ("Unit", ["unit", "uom"]),
    ]

    component_table = document.add_table(rows=0, cols=2)
    component_table.style = "Table Grid"

    for label, columns in component_fields:
        value = get_value(component, columns)

        if value != "Not specified":
            cells = component_table.add_row().cells
            cells[0].text = label
            cells[1].text = value

    # Supplier response requirements
    document.add_heading(
        "3. Information Requested from Supplier",
        level=1
    )

    requested_information = [
        "Unit price and total quotation value",
        "Applicable taxes and additional charges",
        "Production and delivery lead time",
        "Available monthly production capacity",
        "Quality certifications and inspection process",
        "Payment terms",
        "Quotation validity period",
        "Warranty and after-sales support, if applicable"
    ]

    for item in requested_information:
        document.add_paragraph(item, style="List Bullet")

    # Commercial terms
    document.add_heading(
        "4. Commercial Requirements",
        level=1
    )

    document.add_paragraph(
        f"Payment Terms: {payment_terms}"
    )

    document.add_paragraph(
        f"Delivery Requirement: {delivery_date}"
    )

    document.add_paragraph(
        f"Delivery Location: {delivery_location}"
    )

    # Additional instructions
    document.add_heading(
        "5. Additional Instructions",
        level=1
    )

    document.add_paragraph(notes)

    document.add_paragraph("")

    document.add_heading(
        "6. Supplier Confirmation",
        level=1
    )

    document.add_paragraph(
        "Please submit your quotation before the stated "
        "submission deadline. Kindly confirm your ability "
        "to meet the specified quantity, quality and "
        "delivery requirements."
    )

    document.add_paragraph("")
    document.add_paragraph("Authorized Procurement Representative")
    document.add_paragraph("Procurement Department")
    document.add_paragraph(
        "This is an automatically generated educational RFQ document."
    )

    filename = OUTPUT_DIR / f"{rfq_id}.docx"

    document.save(filename)

    return filename


# --------------------------------------------------
# PDF DOCUMENT GENERATION
# --------------------------------------------------

def create_pdf_rfq(
    rfq_id,
    component,
    supplier,
    quantity,
    delivery_date,
    submission_deadline,
    delivery_location,
    payment_terms,
    notes
):

    filename = OUTPUT_DIR / f"{rfq_id}.pdf"

    pdf = SimpleDocTemplate(
        str(filename),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "RFQTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F3A5F"),
        fontSize=19
    )

    story = []

    story.append(
        Paragraph("REQUEST FOR QUOTATION", title_style)
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            "AUTOMOTIVE PROCUREMENT | SUPPLIER RFQ",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 8 * mm))

    story.append(
        Paragraph("1. RFQ Details", styles["Heading2"])
    )

    detail_data = [
        ["Field", "Details"],
        ["RFQ Reference", rfq_id],
        ["Issue Date", str(date.today())],
        ["Supplier", supplier["supplier_name"]],
        ["Component ID", str(component["component_id"])],
        ["Required Quantity", str(quantity)],
        ["Required Delivery Date", delivery_date],
        ["Submission Deadline", submission_deadline],
        ["Delivery Location", delivery_location]
    ]

    table = Table(
        detail_data,
        colWidths=[48 * mm, 112 * mm]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(table)
    story.append(Spacer(1, 7 * mm))

    story.append(
        Paragraph("2. Component Specifications", styles["Heading2"])
    )

    component_fields = [
        ("Component Name", ["component_name", "name"]),
        ("Description", ["description"]),
        ("Category", ["category"]),
        ("Material", ["material"]),
        ("Specification", ["specification", "specifications"]),
        ("Quality Standard", ["quality_standard"]),
        ("Unit", ["unit", "uom"])
    ]

    component_data = [["Field", "Details"]]

    for label, columns in component_fields:
        value = get_value(component, columns)

        if value != "Not specified":
            component_data.append([label, value])

    component_table = Table(
        component_data,
        colWidths=[48 * mm, 112 * mm]
    )

    component_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(component_table)
    story.append(Spacer(1, 7 * mm))

    story.append(
        Paragraph(
            "3. Information Requested from Supplier",
            styles["Heading2"]
        )
    )

    requested_information = [
        "Unit price and total quotation value",
        "Applicable taxes and additional charges",
        "Production and delivery lead time",
        "Available monthly production capacity",
        "Quality certifications and inspection process",
        "Payment terms",
        "Quotation validity period",
        "Warranty and after-sales support, if applicable"
    ]

    for item in requested_information:
        story.append(
            Paragraph(f"&bull; {item}", styles["Normal"])
        )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph("4. Commercial Requirements", styles["Heading2"])
    )

    story.append(
        Paragraph(
            f"Payment Terms: {payment_terms}<br/>"
            f"Delivery Date: {delivery_date}<br/>"
            f"Delivery Location: {delivery_location}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph("5. Additional Instructions", styles["Heading2"])
    )

    story.append(
        Paragraph(notes, styles["Normal"])
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph("6. Supplier Confirmation", styles["Heading2"])
    )

    story.append(
        Paragraph(
            "Please submit your quotation before the stated "
            "submission deadline. Confirm your ability to meet "
            "the specified quantity, quality and delivery "
            "requirements.",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 10 * mm))

    story.append(
        Paragraph(
            "Authorized Procurement Representative<br/>"
            "Procurement Department<br/>"
            "<i>Automatically generated educational RFQ document.</i>",
            styles["Normal"]
        )
    )

    pdf.build(story)

    return filename


# --------------------------------------------------
# MAIN RFQ GENERATION FUNCTION
# --------------------------------------------------

def generate_rfqs(
    component_id,
    required_quantity,
    supplier_ids=None,
    delivery_date=None,
    submission_deadline=None,
    delivery_location="To be confirmed",
    payment_terms="To be mutually agreed",
    notes="Please provide your best commercial and technical quotation."
):

    if required_quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    suppliers, components, capabilities, quotations = (
        load_procurement_data()
    )

    component_data = components[
        components["component_id"] == component_id
    ]

    if component_data.empty:
        raise ValueError(
            f"Component {component_id} does not exist."
        )

    component = component_data.iloc[0]

    # Discover eligible suppliers
    supplier_results = discover_suppliers(
        component_id,
        required_quantity
    )

    if supplier_results.empty:
        raise ValueError(
            "No eligible suppliers found for this requirement."
        )

    # Optionally select specific suppliers
    if supplier_ids is not None:
        supplier_results = supplier_results[
            supplier_results["supplier_id"].isin(supplier_ids)
        ]

    if supplier_results.empty:
        raise ValueError(
            "None of the selected suppliers is eligible."
        )

    # Default dates
    if delivery_date is None:
        delivery_date = str(date.today() + timedelta(days=45))

    if submission_deadline is None:
        submission_deadline = str(date.today() + timedelta(days=7))

    generated_documents = []

    # Generate one RFQ per supplier
    for _, supplier in supplier_results.iterrows():

        rfq_id = (
            f"RFQ_{component_id}_"
            f"{supplier['supplier_id']}_"
            f"{date.today().strftime('%Y%m%d')}"
        )

        supplier_data = supplier.to_dict()

        word_file = create_word_rfq(
            rfq_id,
            component,
            supplier_data,
            required_quantity,
            str(delivery_date),
            str(submission_deadline),
            delivery_location,
            payment_terms,
            notes
        )

        pdf_file = create_pdf_rfq(
            rfq_id,
            component,
            supplier_data,
            required_quantity,
            str(delivery_date),
            str(submission_deadline),
            delivery_location,
            payment_terms,
            notes
        )

        generated_documents.append({
            "rfq_id": rfq_id,
            "supplier_id": supplier["supplier_id"],
            "supplier_name": supplier["supplier_name"],
            "word_file": str(word_file),
            "pdf_file": str(pdf_file)
        })

    return pd.DataFrame(generated_documents)


# --------------------------------------------------
# RUN FROM TERMINAL
# --------------------------------------------------

if __name__ == "__main__":

    print("\nBMW-INSPIRED RFQ GENERATION ENGINE")
    print("=" * 55)

    component_id = input(
        "Enter component ID (example CMP006): "
    ).strip().upper()

    try:
        quantity = int(
            input("Enter required quantity: ").strip()
        )

        results = generate_rfqs(
            component_id=component_id,
            required_quantity=quantity,
            delivery_location="Automotive Manufacturing Plant, India",
            payment_terms="30 days from accepted invoice"
        )

        print("\nRFQ DOCUMENTS GENERATED")
        print("=" * 55)

        print(results.to_string(index=False))

        print("\nAll RFQ documents generated successfully.")

    except (ValueError, FileNotFoundError) as error:
        print(f"\nError: {error}")
