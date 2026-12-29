"""Run with: python -m pytest tests"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tableau"))
import export_extract as ex


def tables():
    orders = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4"],
        "customer_id": ["c1", "c2", "c3", "c4"],
        "order_status": ["delivered", "delivered", "canceled", "shipped"],
        "order_purchase_timestamp": ["2017-03-01", "2018-03-01", "2018-03-02", "2018-10-05"],
        "order_delivered_customer_date": ["2017-03-05", "2018-03-20", None, None],
        "order_estimated_delivery_date": ["2017-03-10", "2018-03-10", "2018-03-10", "2018-10-20"],
    })
    return {
        "orders": orders,
        "items": pd.DataFrame({"order_id": ["o1", "o2", "o2"], "order_item_id": [1, 1, 2],
                               "product_id": ["p1", "p1", "p2"], "price": [100.0, 150.0, 50.0]}),
        "customers": pd.DataFrame({"customer_id": ["c1", "c2", "c3", "c4"],
                                   "customer_unique_id": ["u1", "u1", "u3", "u4"],
                                   "customer_state": ["RJ", "SP", "SP", "MG"]}),
        "products": pd.DataFrame({"product_id": ["p1", "p2"],
                                  "product_category_name": ["beleza_saude", None]}),
        "translation": pd.DataFrame({"product_category_name": ["beleza_saude"],
                                     "product_category_name_english": ["health_beauty"]}),
        "reviews": pd.DataFrame({"order_id": ["o2", "o2"], "review_score": [1, 4],
                                 "review_answer_timestamp": ["2018-03-21", "2018-03-25"]}),
    }


def test_business_rules():
    out = ex.build_extract(tables())
    assert "o3" not in set(out["order_id"])
    assert set(out.loc[out["order_id"] == "o1", "state"]) == {"SP"}  # most recent order wins
    assert set(out.loc[out["order_id"] == "o2", "review_score"]) == {4}
    assert set(out["category"]) == {"Health Beauty", "Unknown", "No Items"}
    assert out.loc[out["order_id"] == "o4", "is_late"].isna().all()


def test_kpis_compare_matching_months():
    result = ex.kpis(ex.build_extract(tables()), 2018)
    assert result["orders"] == 1  # the October order is after the last complete month
    assert result["revenue_vs_py_pct"] == pytest.approx(100)
    assert result["late_pct"] == 100 and result["late_vs_py_pp"] == 100


def test_bad_month_and_missing_file(tmp_path):
    with pytest.raises(ex.ExportError):
        ex.build_extract(tables(), "August")
    with pytest.raises(ex.ExportError, match="Missing file"):
        ex.read_tables(tmp_path)
