"""Load seed data from data/*.csv using only the Python standard library.

The MVP ships with bundled CSVs so it runs offline with zero downloads.
In production, replace the CSV source with TradeStat / Trade Intelligence
& Analytics Portal / ASI downloads (see README → Data strategy).
"""
from __future__ import annotations

import csv
import os
from typing import Dict, List

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# numeric columns per table
_NUMERIC = {
    "products": ["domestic_price_inr", "export_price_inr", "import_value_usd_m",
                 "export_value_usd_m", "import_growth_pct", "export_growth_pct",
                 "demand_index", "cost_competitiveness", "feasibility",
                 "competition", "compliance_risk", "logistics_cost_inr",
                 "production_cost_inr", "other_cost_inr"],
    "markets": ["demand_index", "price_premium_pct", "competition",
                "compliance_risk", "risk_index", "freight_index"],
    "prices": ["price_low", "price_high"],
    "trade": ["value_usd_m", "quantity_tonnes", "unit_value_usd"],
}


def _load(name: str, filename: str) -> List[Dict]:
    path = os.path.join(DATA_DIR, filename)
    rows: List[Dict] = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for col in _NUMERIC.get(name, []):
                if col in row and row[col] not in ("", None):
                    try:
                        row[col] = float(row[col])
                    except ValueError:
                        pass
            if "verified" in row:
                row["verified"] = str(row["verified"]).strip().lower() == "true"
            rows.append(row)
    return rows


def load_products() -> List[Dict]:
    return _load("products", "products.csv")


def load_markets() -> List[Dict]:
    return _load("markets", "markets.csv")


def load_prices() -> List[Dict]:
    return _load("prices", "prices.csv")


def load_trade() -> List[Dict]:
    return _load("trade", "trade.csv")


def load_policies() -> List[Dict]:
    return _load("policies", "policies.csv")


def load_all() -> Dict[str, List[Dict]]:
    return {
        "products": load_products(),
        "markets": load_markets(),
        "prices": load_prices(),
        "trade": load_trade(),
        "policies": load_policies(),
    }


def get_product(product_id: str) -> Dict:
    for p in load_products():
        if p["id"] == product_id:
            return p
    raise KeyError(f"Product {product_id!r} not found. See data/products.csv")


def get_market(market_id: str) -> Dict:
    for m in load_markets():
        if m["id"] == market_id:
            return m
    raise KeyError(f"Market {market_id!r} not found. See data/markets.csv")
