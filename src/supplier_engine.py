
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

SUPPLIER_FILE = ROOT / "data/suppliers/suppliers.xlsx"
COMPONENT_FILE = ROOT / "data/components/components.xlsx"
CAPABILITY_FILE = ROOT / "data/components/supplier_capabilities.xlsx"
QUOTATION_FILE = ROOT / "data/quotations/historical_quotations.xlsx"


# --------------------------------------------------
# LOAD PROCUREMENT DATA
# --------------------------------------------------

def load_procurement_data():

    files = [
        SUPPLIER_FILE,
        COMPONENT_FILE,
        CAPABILITY_FILE,
        QUOTATION_FILE
    ]

    for file in files:
        if not file.exists():
            raise FileNotFoundError(
                f"Required dataset not found: {file}"
            )

    suppliers = pd.read_excel(SUPPLIER_FILE)
    components = pd.read_excel(COMPONENT_FILE)
    capabilities = pd.read_excel(CAPABILITY_FILE)
    quotations = pd.read_excel(QUOTATION_FILE)

    return suppliers, components, capabilities, quotations


# --------------------------------------------------
# SUPPLIER DISCOVERY
# --------------------------------------------------

def discover_suppliers(component_id, required_quantity):

    if required_quantity <= 0:
        raise ValueError(
            "Required quantity must be greater than zero."
        )

    suppliers, components, capabilities, quotations = (
        load_procurement_data()
    )

    # Find requested component
    component = components[
        components["component_id"] == component_id
    ]

    if component.empty:
        raise ValueError(
            f"Component {component_id} does not exist."
        )

    component = component.iloc[0]

    # Find suppliers capable of manufacturing component
    matches = capabilities[
        (capabilities["component_id"] == component_id)
        & (
            capabilities["can_supply"]
            .astype(str)
            .str.lower() == "yes"
        )
    ].copy()

    if matches.empty:
        return pd.DataFrame()

    # Connect supplier information
    matches = matches.merge(
        suppliers,
        on="supplier_id",
        how="inner"
    )

    # Check supplier production capacity
    matches = matches[
        matches["monthly_capacity_units"] >= required_quantity
    ].copy()

    if matches.empty:
        return pd.DataFrame()

    # Connect historical quotations
    quote_data = quotations[
        quotations["component_id"] == component_id
    ].copy()

    results = matches.merge(
        quote_data[
            [
                "supplier_id",
                "unit_price",
                "currency",
                "lead_time_days",
                "quality_score"
            ]
        ],
        on="supplier_id",
        how="left"
    )

    # --------------------------------------------------
    # SCORING MODEL
    # --------------------------------------------------

    # 1. Capability score: maximum 30
    results["capability_score"] = (
        results["capability_level"]
        .astype(str)
        .str.lower()
        .map({
            "high": 30,
            "medium": 20,
            "low": 10
        })
        .fillna(0)
    )

    # 2. Certification score: maximum 20
    required_certification = str(
        component["quality_standard"]
    )

    results["certification_score"] = results[
        "certifications"
    ].apply(
        lambda cert: 20
        if required_certification.lower()
        in str(cert).lower()
        else 0
    )

    # 3. Quality score: maximum 20
    results["quality_score"] = pd.to_numeric(
        results["quality_score"],
        errors="coerce"
    )

    results["quality_points"] = (
        results["quality_score"].fillna(0) / 100 * 20
    )

    # 4. Price score: maximum 20
    prices = pd.to_numeric(
        results["unit_price"],
        errors="coerce"
    )

    if prices.notna().any():

        lowest_price = prices.min()

        results["price_points"] = prices.apply(
            lambda price: 20 * lowest_price / price
            if pd.notna(price) and price > 0
            else 0
        )

    else:
        results["price_points"] = 0

    # 5. Delivery score: maximum 10
    lead_times = pd.to_numeric(
        results["lead_time_days"],
        errors="coerce"
    )

    if lead_times.notna().any():

        fastest_delivery = lead_times.min()

        results["delivery_points"] = lead_times.apply(
            lambda days: 10 * fastest_delivery / days
            if pd.notna(days) and days > 0
            else 0
        )

    else:
        results["delivery_points"] = 0

    # --------------------------------------------------
    # FINAL SUPPLIER SCORE
    # --------------------------------------------------

    results["total_score"] = (
        results["capability_score"]
        + results["certification_score"]
        + results["quality_points"]
        + results["price_points"]
        + results["delivery_points"]
    ).round(2)

    results["quotation_status"] = results[
        "unit_price"
    ].apply(
        lambda price:
        "Historical quotation available"
        if pd.notna(price)
        else "Quotation required"
    )

    # Rank suppliers
    results = results.sort_values(
        by="total_score",
        ascending=False
    ).reset_index(drop=True)

    results.insert(
        0,
        "rank",
        range(1, len(results) + 1)
    )

    # Return useful fields
    output_columns = [
        "rank",
        "supplier_id",
        "supplier_name",
        "location",
        "specialization",
        "capability_level",
        "certifications",
        "monthly_capacity_units",
        "unit_price",
        "currency",
        "lead_time_days",
        "quality_score",
        "quotation_status",
        "total_score"
    ]

    return results[output_columns]


# --------------------------------------------------
# RUN ENGINE DIRECTLY
# --------------------------------------------------

if __name__ == "__main__":

    print("\nBMW-INSPIRED SUPPLIER DISCOVERY ENGINE")
    print("=" * 55)

    component_id = input(
        "Enter component ID (example CMP001): "
    ).strip().upper()

    quantity = int(
        input("Enter required quantity: ")
    )

    try:

        results = discover_suppliers(
            component_id,
            quantity
        )

        if results.empty:

            print(
                "\nNo suppliers meet the capacity "
                "and capability filters."
            )

        else:

            print("\nSUPPLIER RECOMMENDATIONS")
            print("=" * 55)

            print(results.to_string(index=False))

            print("\nDiscovery completed successfully.")

    except (ValueError, FileNotFoundError) as error:

        print(f"\nError: {error}")
