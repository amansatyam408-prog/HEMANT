"""Export economics — net contribution before exporting (Slide 10).

Formula: selling price − purchase cost − freight − other variable expenses.
All inputs are per-unit (kg / pair / piece) unless stated otherwise.
"""
from __future__ import annotations

from typing import Dict, Optional
import math


def estimate_contribution(selling_price: float, purchase_cost: float,
                          freight: float, other_expenses: float,
                          quantity: float = 1.0) -> Dict:
    """Estimate per-unit and shipment-level contribution.

    Example (Slide 10): ₹110 − ₹65 − ₹12 − ₹8 = ₹25/kg;
    10,000 kg → ₹2.50 lakh; margin 22.7%.
    """
    for name, v in [("selling_price", selling_price), ("purchase_cost", purchase_cost),
                    ("freight", freight), ("other_expenses", other_expenses)]:
        if not math.isfinite(v) or v < 0:
            raise ValueError(f"{name} cannot be negative")
    if not math.isfinite(quantity) or quantity <= 0:
        raise ValueError("quantity must be positive")

    contribution_per_unit = selling_price - purchase_cost - freight - other_expenses
    margin_pct = (contribution_per_unit / selling_price * 100) if selling_price else 0.0
    shipment = contribution_per_unit * quantity

    if contribution_per_unit < 0:
        verdict = "Loss-making at these prices — renegotiate or do not ship."
    elif margin_pct < 10:
        verdict = "Thin margin — sensitive to freight and FX swings."
    elif margin_pct < 20:
        verdict = "Viable — confirm freight lock-in and payment terms."
    else:
        verdict = "Healthy margin — proceed to compliance and logistics checks."

    return {
        "selling_price": selling_price,
        "purchase_cost": purchase_cost,
        "freight": freight,
        "other_expenses": other_expenses,
        "contribution_per_unit": round(contribution_per_unit, 2),
        "contribution_margin_pct": round(margin_pct, 1),
        "quantity": quantity,
        "shipment_contribution": round(shipment, 2),
        "break_even_selling_price": round(purchase_cost + freight + other_expenses, 2),
        "verdict": verdict,
        "formula": "selling price − purchase cost − freight − other variable expenses",
    }


def product_economics(product: Dict, quantity: float = 10000.0,
                      market: Optional[Dict] = None) -> Dict:
    """Run the contribution estimate for a product (optionally in a market).

    Market price premium and freight index adjust the base export price.
    """
    selling = product.get("export_price_inr", 0)
    freight = product.get("logistics_cost_inr", 0)
    if market:
        selling = selling * (1 + market.get("price_premium_pct", 0) / 100.0)
        freight = freight * (market.get("freight_index", 100) / 100.0)
    result = estimate_contribution(
        selling_price=round(selling, 2),
        purchase_cost=product.get("production_cost_inr", 0),
        freight=round(freight, 2),
        other_expenses=product.get("other_cost_inr", 0),
        quantity=quantity,
    )
    result["product_id"] = product["id"]
    result["product_name"] = product["name"]
    result["market"] = market["name"] if market else "Domestic / generic"
    result["currency"] = "INR"
    return result
