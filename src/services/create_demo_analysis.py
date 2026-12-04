
from pathlib import Path
import json
import pandas as pd
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = ROOT / "data" / "analysis_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "analyzed_quotations.xlsx"

# FICTIONAL DEMONSTRATION QUOTATIONS
demo_quotations = [
    {
        "supplier_name": "Titan Metal Industries",
        "supplier_id": "SUP005",
        "component_id": "CMP006",
        "unit_price": 810,
        "currency": "INR",
        "quoted_quantity": 900,
        "lead_time_days": 23,
        "payment_terms": "30 days from accepted invoice",
        "quality_certifications": json.dumps(
            ["ISO 9001", "IATF 16949"]
        ),
        "quotation_validity_days": 30,
        "taxes_and_charges": "GST extra as applicable",
        "delivery_location": "Ahmedabad, India",
        "missing_information": json.dumps([]),
        "risk_flags": json.dumps([]),
        "summary": "Complete demonstration quotation with quality certifications.",
        "source_file": "sample_titan_quote.txt",
        "analyzed_at": datetime.now().isoformat(timespec="seconds")
    },
    {
        "supplier_name": "Nordic Precision",
        "supplier_id": "SUP003",
        "component_id": "CMP006",
        "unit_price": 835,
        "currency": "INR",
        "quoted_quantity": 900,
        "lead_time_days": 18,
        "payment_terms": "45 days from invoice",
        "quality_certifications": json.dumps(
            ["ISO 9001", "IATF 16949"]
        ),
        "quotation_validity_days": 30,
        "taxes_and_charges": "GST extra",
        "delivery_location": "Pune, India",
        "missing_information": json.dumps([]),
        "risk_flags": json.dumps([]),
        "summary": "Higher price but shorter delivery lead time.",
        "source_file": "demo_nordic_quote.txt",
        "analyzed_at": datetime.now().isoformat(timespec="seconds")
    },
    {
        "supplier_name": "MotionDrive Engineering",
        "supplier_id": "SUP009",
        "component_id": "CMP006",
        "unit_price": 790,
        "currency": "INR",
        "quoted_quantity": 900,
        "lead_time_days": 32,
        "payment_terms": "15 days from invoice",
        "quality_certifications": json.dumps(
            ["ISO 9001"]
        ),
        "quotation_validity_days": 15,
        "taxes_and_charges": "Not specified",
        "delivery_location": "Chennai, India",
        "missing_information": json.dumps(
            ["IATF 16949 status", "Taxes and charges"]
        ),
        "risk_flags": json.dumps(
            ["Longer lead time", "Short quotation validity"]
        ),
        "summary": "Lowest quoted price but has incomplete commercial information.",
        "source_file": "demo_motiondrive_quote.txt",
        "analyzed_at": datetime.now().isoformat(timespec="seconds")
    }
]

df = pd.DataFrame(demo_quotations)

df.to_excel(OUTPUT_FILE, index=False)

print("\nOFFLINE DEMONSTRATION DATA CREATED")
print("=" * 45)
print("Number of quotations:", len(df))
print("Component:", "CMP006")
print("Quantity:", 900)
print("Output file:", OUTPUT_FILE)
print("\nSuppliers:")
print(df[["supplier_name", "unit_price", "lead_time_days"]].to_string(index=False))
