
import streamlit as st
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="RFQ Agent",
    page_icon="🏭",
    layout="wide"
)

# Application heading
st.title("BMW-Inspired RFQ Agent")

st.subheader("Intelligent Automotive Procurement System")

st.write(
    "Welcome to the AI-powered Request for Quotation "
    "and Supplier Evaluation Platform."
)

st.divider()

# System information
st.header("System Status")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Application", "Running")

with col2:
    st.metric("Development Stage", "Stage 1")

with col3:
    st.metric("AI Agent", "Not Connected")

st.divider()

# Procurement information
st.header("Procurement Workspace")

st.info(
    "Our RFQ Agent will help procurement teams "
    "manage component requirements, supplier discovery, "
    "quotation collection and supplier evaluation."
)

st.subheader("Planned Procurement Modules")

modules = [
    "Requirement Extraction",
    "RFQ Document Generation",
    "Supplier Discovery",
    "RFQ Email Management",
    "Quotation Extraction",
    "Technical Compliance Checking",
    "Supplier Evaluation",
    "Procurement Recommendation"
]

for module in modules:
    st.write("⬜", module)

st.divider()

st.caption(
    f"System initialized: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
)

st.caption("BMW-Inspired RFQ Agent | Development Prototype")
import pandas as pd
import streamlit as st

from src.models.procurement import DiscoveryRequest
from src.services.supplier_discovery import load_procurement_data, run_discovery

st.set_page_config(page_title="BMW-Inspired RFQ Agent", layout="wide")
st.title("RFQ Agent — Stage 3: Supplier Discovery")

datasets = load_procurement_data()
components_df = datasets["components"]
comp_name_col = next(
    (c for c in components_df.columns if str(c).lower() in {"component_name", "part_name", "name"}),
    components_df.columns[0],
)
component_options = sorted(components_df[comp_name_col].dropna().astype(str).unique().tolist())

col1, col2, col3 = st.columns(3)
with col1:
    selected_comp = st.selectbox("Component", options=component_options)
with col2:
    required_qty = int(st.number_input("Required Monthly Quantity", min_value=1, value=1000, step=100))
with col3:
    cert_filter = st.multiselect(
        "Required Certifications",
        options=["ISO 9001", "IATF 16949", "ISO 14001"],
        default=["ISO 9001"],
    )

preferred_loc = st.text_input("Preferred Location (optional)", value="")

if st.button("Discover Suppliers", type="primary"):
    req = DiscoveryRequest(
        component_query=selected_comp,
        required_quantity=required_qty,
        required_certifications=cert_filter,
        preferred_location=preferred_loc.strip() or None,
    )
    summary = run_discovery(req, datasets=datasets)

    if not summary.shortlist:
        st.warning("No matching suppliers found for that component query.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Candidate Suppliers", summary.total_candidates)
        m2.metric("Capacity Ready", summary.capacity_ready_count)
        m3.metric("Top Match Score", summary.shortlist[0].match_score)

        rows = [
            {
                "Score": item.match_score,
                "Supplier ID": item.supplier_id,
                "Supplier Name": item.supplier_name,
                "Location": item.location,
                "Monthly Capacity": item.monthly_capacity_units,
                "Capacity OK": item.capacity_ok,
                "Certifications": ", ".join(item.certifications),
                "Missing Certs": ", ".join(item.certifications_missing),
                "Avg Historical Price": item.historical_avg_unit_price,
                "Notes": " | ".join(item.notes),
            }
            for item in summary.shortlist
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
        