
from pathlib import Path
import json
import re

import pandas as pd


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "data" / "analysis_results"
    / "analyzed_quotations.xlsx"
)

OUTPUT_FILE = (
    ROOT / "data" / "analysis_results"
    / "supplier_comparison.xlsx"
)

WEIGHTS = {
    "price": 0.40,
    "delivery": 0.25,
    "quality": 0.20,
    "payment": 0.10,
    "completeness": 0.05
}


# --------------------------------------------------
# DATA CLEANING
# --------------------------------------------------

def parse_list(value):

    if isinstance(value, list):
        return value

    if pd.isna(value) or value is None:
        return []

    try:
        result = json.loads(value)

        if isinstance(result, list):
            return result

    except (ValueError, TypeError):
        pass

    return []


def extract_payment_days(value):

    if not isinstance(value, str):
        return 0

    match = re.search(r"(\d+)\s*days?", value.lower())

    if match:
        return int(match.group(1))

    return 0


# --------------------------------------------------
# INDIVIDUAL SCORING FUNCTIONS
# --------------------------------------------------

def calculate_price_score(price, lowest_price):

    if price <= 0 or lowest_price <= 0:
        return 0

    return (lowest_price / price) * 100


def calculate_delivery_score(days, fastest_days):

    if days <= 0 or fastest_days <= 0:
        return 0

    return (fastest_days / days) * 100


def calculate_quality_score(certifications):

    certifications = [
        str(item).strip().upper()
        for item in certifications
    ]

    score = 0

    if "ISO 9001" in certifications:
        score += 50

    if "IATF 16949" in certifications:
        score += 50

    return score


def calculate_payment_score(payment_days, maximum_days):

    if payment_days <= 0 or maximum_days <= 0:
        return 0

    return (payment_days / maximum_days) * 100


def calculate_completeness_score(row):

    required_fields = [
        "supplier_name",
        "component_id",
        "unit_price",
        "currency",
        "quoted_quantity",
        "lead_time_days",
        "payment_terms",
        "quotation_validity_days"
    ]

    completed = 0

    for field in required_fields:

        value = row.get(field)

        if pd.notna(value) and str(value).strip():
            completed += 1

    missing_information = parse_list(
        row.get("missing_information")
    )

    # Missing details reduce completeness.
    score = (completed / len(required_fields)) * 100
    score -= min(len(missing_information) * 15, 60)

    return max(0, score)


# --------------------------------------------------
# MAIN COMPARISON ENGINE
# --------------------------------------------------

def compare_quotations(component_id=None, quantity=None):

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    df = pd.read_excel(INPUT_FILE)

    if df.empty:
        raise ValueError("No quotation records found.")

    # Filter component
    if component_id:
        df = df[
            df["component_id"].astype(str).str.upper()
            == component_id.upper()
        ]

    # Filter quantity
    if quantity is not None:
        df = df[
            pd.to_numeric(df["quoted_quantity"], errors="coerce")
            == quantity
        ]

    if df.empty:
        raise ValueError(
            "No quotations match the requested component and quantity."
        )

    # Ensure prices and delivery values are numeric.
    df["unit_price"] = pd.to_numeric(
        df["unit_price"], errors="coerce"
    )

    df["lead_time_days"] = pd.to_numeric(
        df["lead_time_days"], errors="coerce"
    )

    df = df.dropna(
        subset=["unit_price", "lead_time_days"]
    )

    if df.empty:
        raise ValueError(
            "No valid prices or lead times available."
        )

    # Never compare different currencies directly.
    currencies = df["currency"].dropna().astype(str).str.upper().unique()

    if len(currencies) != 1:
        raise ValueError(
            "Mixed currencies detected. Convert prices to one currency "
            "before comparison."
        )

    # Find best reference values.
    lowest_price = df["unit_price"].min()
    fastest_days = df["lead_time_days"].min()

    payment_days = df["payment_terms"].apply(
        extract_payment_days
    )

    maximum_payment_days = payment_days.max()

    results = []

    for _, row in df.iterrows():

        certifications = parse_list(
            row.get("quality_certifications")
        )

        missing_information = parse_list(
            row.get("missing_information")
        )

        risk_flags = parse_list(
            row.get("risk_flags")
        )

        price_score = calculate_price_score(
            row["unit_price"],
            lowest_price
        )

        delivery_score = calculate_delivery_score(
            row["lead_time_days"],
            fastest_days
        )

        quality_score = calculate_quality_score(
            certifications
        )

        supplier_payment_days = extract_payment_days(
            row.get("payment_terms")
        )

        payment_score = calculate_payment_score(
            supplier_payment_days,
            maximum_payment_days
        )

        completeness_score = calculate_completeness_score(
            row
        )

        total_score = (
            price_score * WEIGHTS["price"]
            + delivery_score * WEIGHTS["delivery"]
            + quality_score * WEIGHTS["quality"]
            + payment_score * WEIGHTS["payment"]
            + completeness_score * WEIGHTS["completeness"]
        )

        results.append({

            "supplier_id": row.get("supplier_id"),
            "supplier_name": row.get("supplier_name"),
            "component_id": row.get("component_id"),
            "quantity": row.get("quoted_quantity"),
            "currency": row.get("currency"),
            "unit_price": row["unit_price"],
            "lead_time_days": row["lead_time_days"],

            "price_score": round(price_score, 2),
            "delivery_score": round(delivery_score, 2),
            "quality_score": round(quality_score, 2),
            "payment_score": round(payment_score, 2),
            "completeness_score": round(completeness_score, 2),

            "total_score": round(total_score, 2),

            "missing_information": ", ".join(
                str(item) for item in missing_information
            ),

            "risk_flags": ", ".join(
                str(item) for item in risk_flags
            )
        })

    result_df = pd.DataFrame(results)

    # Rank highest scoring supplier first.
    result_df = result_df.sort_values(
        by="total_score",
        ascending=False
    ).reset_index(drop=True)

    result_df.insert(
        0,
        "rank",
        range(1, len(result_df) + 1)
    )

    result_df["recommendation"] = result_df["rank"].apply(
        lambda rank: (
            "Top-scoring supplier"
            if rank == 1
            else "Alternative supplier"
        )
    )

    # Save comparison.
    result_df.to_excel(
        OUTPUT_FILE,
        index=False
    )

    return result_df


# --------------------------------------------------
# RUN FROM TERMINAL
# --------------------------------------------------

if __name__ == "__main__":

    print("\nSUPPLIER QUOTATION COMPARISON ENGINE")
    print("=" * 55)

    component = input(
        "Enter component ID (e.g. CMP006): "
    ).strip().upper()

    quantity = int(
        input("Enter required quantity (e.g. 900): ").strip()
    )

    try:

        comparison = compare_quotations(
            component_id=component,
            quantity=quantity
        )

        print("\nSUPPLIER RANKING")
        print("=" * 55)

        print(
            comparison[
                [
                    "rank",
                    "supplier_name",
                    "unit_price",
                    "lead_time_days",
                    "total_score",
                    "recommendation"
                ]
            ].to_string(index=False)
        )

        print("\nDetailed comparison saved to:")
        print(OUTPUT_FILE)

    except Exception as error:

        print("\nCOMPARISON ERROR:", error)
