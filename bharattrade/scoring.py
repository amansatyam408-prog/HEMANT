"""Explainable opportunity scoring engine (Slide 05 / Decision Engine).

Proposed MVP weights — configurable, NOT a validated economic model:
  Import opportunity        30%
  Market demand             25%
  Cost competitiveness      25%
  Manufacturing feasibility 20%

Each factor is scored 0–100. The weighted score is reported together with
evidence confidence and unresolved risks, never as a bare number.
"""
from __future__ import annotations

from typing import Dict, List, Optional

DEFAULT_WEIGHTS = {
    "import_opportunity": 0.30,
    "market_demand": 0.25,
    "cost_competitiveness": 0.25,
    "manufacturing_feasibility": 0.20,
}


def _clamp(x: float) -> float:
    return max(0.0, min(100.0, round(float(x), 1)))


def import_opportunity_score(product: Dict) -> float:
    """Blend import size, import growth and export momentum (0–100)."""
    size = min(product.get("import_value_usd_m", 0) / 40.0, 100)          # $4bn → 100
    growth = _clamp(50 + product.get("import_growth_pct", 0) * 4)         # 12.5% → 100
    export_momentum = _clamp(50 + product.get("export_growth_pct", 0) * 3)
    return _clamp(0.5 * size + 0.3 * growth + 0.2 * export_momentum)


def market_demand_score(product: Dict, markets: Optional[List[Dict]] = None) -> float:
    """Product demand index blended with destination-market demand when given."""
    base = product.get("demand_index", 50)
    if markets:
        avg = sum(m.get("demand_index", 50) for m in markets) / len(markets)
        return _clamp(0.6 * base + 0.4 * avg)
    return _clamp(base)


def cost_competitiveness_score(product: Dict) -> float:
    """Export price vs production cost headroom (0–100)."""
    export = product.get("export_price_inr", 0)
    cost = product.get("production_cost_inr", 0)
    if export <= 0 or cost <= 0:
        return 50.0
    margin = (export - cost) / export  # e.g. 0.20 → 20% headroom
    return _clamp(50 + margin * 150)


def manufacturing_feasibility_score(product: Dict) -> float:
    """Feasibility net of competition and compliance risk (0–100)."""
    feas = product.get("feasibility", 50)
    comp = product.get("competition", 50)
    risk = product.get("compliance_risk", 50)
    return _clamp(feas - 0.3 * (comp - 50) - 0.3 * (risk - 50))


def score_opportunity(product: Dict, markets: Optional[List[Dict]] = None,
                      weights: Optional[Dict] = None) -> Dict:
    """Score one product (optionally against specific markets).

    Returns a fully explainable breakdown: factor scores, weighted total,
    evidence confidence, unresolved risks and a plain-English verdict.
    """
    w = dict(DEFAULT_WEIGHTS)
    if weights:
        w.update(weights)
    if set(w) != set(DEFAULT_WEIGHTS) or any(not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in w.values()):
        raise ValueError("Weights must contain only known factors with values between 0 and 1")
    total_w = sum(w.values())
    if total_w <= 0:
        raise ValueError("Scoring weights must sum to a positive value")
    w = {k: v / total_w for k, v in w.items()}

    factors = {
        "import_opportunity": import_opportunity_score(product),
        "market_demand": market_demand_score(product, markets),
        "cost_competitiveness": cost_competitiveness_score(product),
        "manufacturing_feasibility": manufacturing_feasibility_score(product),
    }
    weighted = {k: round(factors[k] * w[k], 2) for k in factors}
    total = round(sum(weighted.values()), 1)

    # Evidence confidence: how complete is the underlying data?
    checks = [
        product.get("import_value_usd_m", 0) > 0,
        product.get("export_price_inr", 0) > 0,
        product.get("demand_index", 0) > 0,
        product.get("feasibility", 0) > 0,
        product.get("production_cost_inr", 0) > 0,
    ]
    confidence = round(sum(checks) / len(checks) * 100)

    risks = _collect_risks(product, markets, factors)

    if total >= 75:
        verdict = "Strong opportunity — prioritise for detailed feasibility study."
    elif total >= 60:
        verdict = "Promising — verify the flagged risks before committing."
    elif total >= 45:
        verdict = "Selective — viable only in specific markets or niches."
    else:
        verdict = "Weak — do not prioritise without new evidence."

    return {
        "product_id": product["id"],
        "product_name": product["name"],
        "sector": product.get("sector", ""),
        "factors": factors,
        "weights": {k: round(v, 3) for k, v in w.items()},
        "weighted_contribution": weighted,
        "opportunity_score": total,
        "evidence_confidence": confidence,
        "risks": risks,
        "verdict": verdict,
        "disclaimer": ("Proposed MVP weights — configurable, not a validated "
                       "economic model. All bundled data is synthetic; verify before investment decisions."),
    }


def _collect_risks(product: Dict, markets: Optional[List[Dict]], factors: Dict) -> List[str]:
    risks: List[str] = []
    if product.get("competition", 0) >= 65:
        risks.append(f"High competition ({product['competition']:.0f}/100) — price pressure likely.")
    if product.get("compliance_risk", 0) >= 40:
        risks.append(f"Compliance risk ({product['compliance_risk']:.0f}/100) — certification lead time.")
    if factors["cost_competitiveness"] < 55:
        risks.append("Thin cost headroom — freight or input inflation could erase margin.")
    if factors["import_opportunity"] < 50:
        risks.append("Small or shrinking import pool — limited headroom for new entrants.")
    if markets:
        for m in markets:
            if m.get("risk_index", 0) >= 45:
                risks.append(f"{m['name']}: elevated country risk ({m['risk_index']:.0f}/100).")
            if m.get("compliance_risk", 0) >= 40:
                risks.append(f"{m['name']}: compliance risk ({m['compliance_risk']:.0f}/100).")
    if not risks:
        risks.append("No major risks flagged in current data — still verify with primary sources.")
    return risks


def rank_products(products: List[Dict], markets: Optional[List[Dict]] = None,
                  weights: Optional[Dict] = None) -> List[Dict]:
    """Score and rank every product, best opportunity first."""
    scored = [score_opportunity(p, markets, weights) for p in products]
    return sorted(scored, key=lambda s: s["opportunity_score"], reverse=True)
