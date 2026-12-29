"""Build the denormalized extract for the Tableau version of the Executive Summary.

Follows the rules in docs/data_model.md. One deliberate difference: year-over-year figures
compare the same months, ending at the last complete month of the data.
Grain: one row per item of a valid order (a valid order with no items keeps one blank row).

Usage: python tableau/export_extract.py --data-dir data/raw --out data/tableau/olist_exec_summary.csv
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

INVALID_STATUSES = {"canceled", "unavailable"}
# Later months hold almost no orders, so comparisons stop at the end of this one.
LAST_COMPLETE_MONTH = "2018-08"
FILES = {
    "orders": ("olist_orders_dataset.csv",
               ["order_id", "customer_id", "order_status", "order_purchase_timestamp",
                "order_delivered_customer_date", "order_estimated_delivery_date"]),
    "items": ("olist_order_items_dataset.csv",
              ["order_id", "order_item_id", "product_id", "price"]),
    "customers": ("olist_customers_dataset.csv",
                  ["customer_id", "customer_unique_id", "customer_state"]),
    "products": ("olist_products_dataset.csv", ["product_id", "product_category_name"]),
    "translation": ("product_category_name_translation.csv",
                    ["product_category_name", "product_category_name_english"]),
    "reviews": ("olist_order_reviews_dataset.csv",
                ["order_id", "review_score", "review_answer_timestamp"]),
}
STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará",
    "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro",
    "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima",
    "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}


class ExportError(Exception):
    """Raised when an input file is missing or invalid."""


def read_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Read the CSVs and check the columns the export needs."""
    tables = {}
    for name, (filename, columns) in FILES.items():
        path = data_dir / filename
        if not path.is_file():
            raise ExportError(f"Missing file: {path}")
        try:
            frame = pd.read_csv(path, encoding="utf-8-sig", dtype={"review_score": "float"})
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, ValueError) as exc:
            raise ExportError(f"Cannot read {filename}: {exc}") from exc
        missing = [c for c in columns if c not in frame.columns]
        if missing or frame.empty:
            raise ExportError(f"{filename}: empty, or missing columns {missing}")
        tables[name] = frame[columns]
    return tables


def build_extract(t: dict[str, pd.DataFrame],
                  last_month: str = LAST_COMPLETE_MONTH) -> pd.DataFrame:
    """Join and derive the columns Tableau needs."""
    orders = t["orders"].copy()
    for col in ("order_purchase_timestamp", "order_delivered_customer_date",
                "order_estimated_delivery_date"):
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    if orders["order_id"].duplicated().any():
        raise ExportError("Duplicate order_id in the orders file")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", last_month):
        raise ExportError(f"Last complete month must look like 2018-08, got {last_month!r}")
    compare_end = pd.Period(last_month, freq="M").end_time.date()

    orders = orders.merge(t["customers"], on="customer_id", how="left", validate="one_to_one")
    # One state per person: the state on their most recent order, as in dim_customer.
    latest = orders.sort_values("order_purchase_timestamp").drop_duplicates(
        "customer_unique_id", keep="last")
    state = latest.set_index("customer_unique_id")["customer_state"]
    orders["state"] = orders["customer_unique_id"].map(state)

    reviews = t["reviews"].assign(
        answered=pd.to_datetime(t["reviews"]["review_answer_timestamp"], errors="coerce"))
    reviews = reviews.sort_values("answered").drop_duplicates("order_id", keep="last")
    reviews = reviews[reviews["review_score"].between(1, 5)]
    orders = orders.merge(reviews[["order_id", "review_score"]], on="order_id", how="left")

    orders = orders[~orders["order_status"].isin(INVALID_STATUSES)].copy()
    delivered = (orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].notna()
    orders["is_delivered"] = delivered.astype(int)
    late = orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]
    orders["is_late"] = late.astype("Int64").where(delivered)
    days = orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
    orders["delivery_days"] = (days.dt.total_seconds() / 86400).where(delivered).round(2)
    orders["purchase_date"] = orders["order_purchase_timestamp"].dt.date
    orders["compare_end_date"] = compare_end

    products = t["products"].merge(t["translation"], on="product_category_name", how="left")
    category = products["product_category_name_english"].fillna(products["product_category_name"])
    products["category"] = category.fillna("unknown").str.replace("_", " ").str.title()

    items = t["items"].merge(products[["product_id", "category"]], on="product_id", how="left")
    out = orders.merge(items, on="order_id", how="left")
    out["category"] = out["category"].fillna("No Items")
    out["state_name"] = out["state"].map(STATE_NAMES)
    out["country"] = "Brazil"
    return out[["order_id", "order_item_id", "purchase_date", "compare_end_date", "customer_unique_id",
                "state", "state_name", "country", "category", "price", "is_delivered", "is_late",
                "delivery_days", "review_score"]].astype({"order_item_id": "Int64"})


def kpis(extract: pd.DataFrame, year: int) -> dict[str, float]:
    """The five headline KPIs and their change against the same period of the year before."""
    dates = pd.to_datetime(extract["purchase_date"])
    end = pd.to_datetime(extract["compare_end_date"].iloc[0])
    cutoff = end - pd.DateOffset(years=1)

    def one(frame: pd.DataFrame) -> dict[str, float]:
        if frame.empty:
            return dict.fromkeys(("revenue", "orders", "aov", "late_pct", "review"), float("nan"))
        order = frame.drop_duplicates("order_id")
        revenue = frame["price"].sum()
        return {"revenue": revenue, "orders": len(order), "aov": revenue / len(order),
                "late_pct": order["is_late"].astype("float").mean() * 100,
                "review": order["review_score"].mean()}

    now = one(extract[(dates.dt.year == year) & (dates <= end)])
    before = one(extract[(dates.dt.year == year - 1) & (dates <= cutoff)])
    change = {f"{k}_vs_py_pct": (now[k] / before[k] - 1) * 100 for k in ("revenue", "orders", "aov")}
    return {**now, **change, "late_vs_py_pp": now["late_pct"] - before["late_pct"],
            "review_vs_py": now["review"] - before["review"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the Tableau extract.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--last-month", default=LAST_COMPLETE_MONTH, help="e.g. 2018-08")
    parser.add_argument("--out", type=Path, default=Path("data/tableau/olist_exec_summary.csv"))
    args = parser.parse_args(argv)
    try:
        extract = build_extract(read_tables(args.data_dir), args.last_month)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        extract.to_csv(args.out, index=False, encoding="utf-8")
    except (ExportError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {args.out}: {len(extract):,} rows")
    print("Check these against the Tableau KPI tiles (2018):")
    for name, value in kpis(extract, 2018).items():
        print(f"  {name}: {value:,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
