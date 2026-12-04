
import pandas as pd
import streamlit
import fastapi
import openpyxl
import pydantic


def test_python_libraries():
    assert pd is not None
    assert streamlit is not None
    assert fastapi is not None
    assert openpyxl is not None
    assert pydantic is not None


def test_dataframe():
    data = pd.DataFrame({
        "component": ["Dashboard", "Air Duct"],
        "quantity": [100, 200]
    })

    assert len(data) == 2
    assert data["quantity"].sum() == 300
