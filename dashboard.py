
from pathlib import Path

import pandas as pd
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent

DATA_FILE = (
    ROOT / "data" / "analysis_results"
    / "supplier_comparison.xlsx"
)

st.set_page_config(
    page_title="RFQ Intelligence Dashboard",
    page_icon="🏭",
    layout="wide"
)


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("RFQ Intelligence Dashboard")

st.caption(
    "Automotive Procurement | Supplier Evaluation & Decision Support"
)

st.divider()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():

    if not DATA_FILE.exists():
        return pd.DataFrame()

    return pd.read_excel(DATA_FILE)


df = load_data()


if df.empty:

    st.error(
        "No comparison data found. Run Stage 6 first."
    )

    st.stop()


# --------------------------------------------------
# DATA VALIDATION
# --------------------------------------------------

required_columns = [
    "supplier_name",
    "unit_price",
    "lead_time_days",
    "total_score",
    "rank"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:

    st.error(
        f"Missing columns in Excel file: {missing_columns}"
    )

    st.stop()


df["total_score"] = pd.to_numeric(
    df["total_score"], errors="coerce"
)

df["unit_price"] = pd.to_numeric(
    df["unit_price"], errors="coerce"
)

df["lead_time_days"] = pd.to_numeric(
    df["lead_time_days"], errors="coerce"
)

df = df.dropna(
    subset=["total_score", "unit_price", "lead_time_days"]
)

if df.empty:
    st.error("No valid supplier records available.")
    st.stop()


df = df.sort_values(
    "total_score",
    ascending=False
).reset_index(drop=True)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.header("RFQ Controls")

components = sorted(
    df["component_id"].dropna().astype(str).unique()
) if "component_id" in df.columns else []

if components:

    selected_component = st.sidebar.selectbox(
        "Select Component",
        components
    )

    df = df[
        df["component_id"].astype(str)
        == selected_component
    ]

if "quantity" in df.columns:

    quantities = sorted(
        pd.to_numeric(
            df["quantity"], errors="coerce"
        ).dropna().unique()
    )

    if len(quantities) > 0:

        selected_quantity = st.sidebar.selectbox(
            "Required Quantity",
            quantities
        )

        df = df[
            pd.to_numeric(
                df["quantity"], errors="coerce"
            ) == selected_quantity
        ]

if df.empty:
    st.warning("No suppliers available for this selection.")
    st.stop()


st.sidebar.divider()

st.sidebar.info(
    "Scores are based on the prototype's weighted "
    "supplier evaluation methodology."
)


# --------------------------------------------------
# TOP SUPPLIER
# --------------------------------------------------

top_supplier = df.sort_values(
    "total_score",
    ascending=False
).iloc[0]


st.subheader("Procurement Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Suppliers Evaluated",
    len(df)
)

col2.metric(
    "Top Supplier",
    str(top_supplier["supplier_name"])
)

col3.metric(
    "Highest Score",
    f"{top_supplier['total_score']:.2f}/100"
)

col4.metric(
    "Lowest Quoted Price",
    f"{df['unit_price'].min():,.2f}"
)


st.divider()


# --------------------------------------------------
# SUPPLIER RANKING
# --------------------------------------------------

st.subheader("Supplier Ranking")

ranking_chart = df.set_index(
    "supplier_name"
)[["total_score"]]

st.bar_chart(
    ranking_chart,
    x_label="Supplier",
    y_label="Evaluation Score"
)


# --------------------------------------------------
# PRICE AND DELIVERY COMPARISON
# --------------------------------------------------

st.subheader("Commercial Comparison")

left, right = st.columns(2)

with left:

    st.markdown("**Unit Price Comparison**")

    price_chart = df.set_index(
        "supplier_name"
    )[["unit_price"]]

    st.bar_chart(
        price_chart,
        x_label="Supplier",
        y_label="Unit Price"
    )

with right:

    st.markdown("**Delivery Lead Time Comparison**")

    delivery_chart = df.set_index(
        "supplier_name"
    )[["lead_time_days"]]

    st.bar_chart(
        delivery_chart,
        x_label="Supplier",
        y_label="Days"
    )


st.divider()


# --------------------------------------------------
# DETAILED SCORE BREAKDOWN
# --------------------------------------------------

st.subheader("Supplier Score Breakdown")

score_columns = [
    "price_score",
    "delivery_score",
    "quality_score",
    "payment_score",
    "completeness_score"
]

available_scores = [
    col for col in score_columns
    if col in df.columns
]

if available_scores:

    score_data = df[
        ["supplier_name"] + available_scores
    ].set_index("supplier_name")

    st.dataframe(
        score_data,
        use_container_width=True
    )


# --------------------------------------------------
# RISK ANALYSIS
# --------------------------------------------------

st.subheader("Supplier Risk Analysis")

for _, supplier in df.iterrows():

    with st.expander(
        f"{supplier['supplier_name']} — "
        f"Score: {supplier['total_score']:.2f}"
    ):

        missing = supplier.get(
            "missing_information", ""
        )

        risks = supplier.get(
            "risk_flags", ""
        )

        if pd.notna(missing) and str(missing).strip():

            st.warning(
                f"Missing Information: {missing}"
            )

        else:

            st.success(
                "No missing information flagged."
            )

        if pd.notna(risks) and str(risks).strip():

            st.error(
                f"Risk Flags: {risks}"
            )

        else:

            st.success(
                "No risk flags recorded."
            )


# --------------------------------------------------
# SUPPLIER COMPARISON TABLE
# --------------------------------------------------

st.divider()

st.subheader("Complete Supplier Comparison")

display_columns = [
    col for col in [
        "rank",
        "supplier_id",
        "supplier_name",
        "unit_price",
        "currency",
        "lead_time_days",
        "total_score",
        "recommendation",
        "missing_information",
        "risk_flags"
    ]
    if col in df.columns
]

st.dataframe(
    df[display_columns],
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# EXPORT
# --------------------------------------------------

st.subheader("Export Results")

csv_data = df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Supplier Comparison CSV",
    data=csv_data,
    file_name="supplier_comparison.csv",
    mime="text/csv"
)


# --------------------------------------------------
# PROCUREMENT RECOMMENDATION
# --------------------------------------------------

st.divider()

st.subheader("Decision Support")

st.write(
    f"The highest-scoring supplier in this comparison is "
    f"**{top_supplier['supplier_name']}**, with a score of "
    f"**{top_supplier['total_score']:.2f}/100**."
)

st.info(
    "This is a decision-support recommendation, not an "
    "automatic purchase award. Procurement teams should "
    "validate supplier documents, certifications, capacity, "
    "pricing and contractual terms before making a decision."
)

st.caption(
    "RFQ Intelligence Dashboard | Educational Prototype | "
    "Demonstration supplier data"
)
