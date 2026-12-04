
import pytest

from src.services.supplier_engine import discover_suppliers


def test_supplier_discovery_returns_results():
    results = discover_suppliers("CMP006", 900)

    assert not results.empty
    assert len(results) == 3
    assert "SUP009" in results["supplier_id"].values


def test_supplier_ranking_is_descending():
    results = discover_suppliers("CMP006", 900)

    scores = results["total_score"].tolist()

    assert scores == sorted(scores, reverse=True)


def test_supplier_scores_are_valid():
    results = discover_suppliers("CMP006", 900)

    assert results["total_score"].between(0, 100).all()


def test_unknown_component_returns_error():
    with pytest.raises(ValueError):
        discover_suppliers("CMP999", 100)


def test_zero_quantity_returns_error():
    with pytest.raises(ValueError):
        discover_suppliers("CMP006", 0)
