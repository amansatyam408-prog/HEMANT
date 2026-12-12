"""Agentic architecture (Slide 03): eight specialist agents, one coordinated decision.

The orchestrator assigns tasks, validates evidence, flags missing data and
combines reports into a manufacturing + export strategy report.

Each agent is deterministic and rule-based in the MVP (no LLM key required),
so every number is reproducible. An LLM layer can be plugged in later for
narrative generation — see README → Roadmap. Every agent returns:
  agent, findings, evidence, score (0–100), confidence, missing_data, risks
"""
from __future__ import annotations

from typing import Dict, List, Optional

from . import data_loader, economics, scoring


def _result(agent: str, findings: List[str], evidence: List[str], score: float,
            confidence: float, missing: List[str], risks: List[str]) -> Dict:
    return {
        "agent": agent,
        "findings": findings,
        "evidence": evidence,
        "score": round(max(0.0, min(100.0, float(score))), 1),
        "confidence": round(max(0.0, min(100.0, float(confidence))), 1),
        "missing_data": missing,
        "risks": risks,
    }


class ImportAgent:
    """Analyses import pool size and growth for the product."""
    name = "Import agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        score = scoring.import_opportunity_score(product)
        flows = [t for t in trade if t["product_id"] == product["id"]]
        evidence = [f"Imports ${product['import_value_usd_m']:.0f}m, growth "
                    f"{product['import_growth_pct']:+.1f}% (seed data)"]
        evidence += [f"{t['partner']}: ${t['value_usd_m']:.0f}m" for t in flows[:4]]
        missing = [] if flows else ["No partner-level trade flows in seed data"]
        findings = [
            f"Import pool is ${product['import_value_usd_m']:.0f}m with "
            f"{product['import_growth_pct']:+.1f}% growth.",
            f"India's own exports of this product are ${product['export_value_usd_m']:.0f}m "
            f"({product['export_growth_pct']:+.1f}%) — proven supply base.",
        ]
        risks = ["Import data is illustrative in the MVP — verify in TradeStat."] if not flows else []
        return _result(self.name, findings, evidence, score, 85 if flows else 55, missing, risks)


class ExportAgent:
    """Checks India's existing export footprint and destination markets."""
    name = "Export agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        flows = [t for t in trade if t["product_id"] == product["id"]]
        score = min(100, 40 + len(flows) * 12 + product.get("export_growth_pct", 0) * 2)
        partners = ", ".join(t["partner"] for t in flows[:5]) or "no mapped partners"
        evidence = [f"Export value ${product['export_value_usd_m']:.0f}m",
                    f"Mapped destinations: {partners}"]
        missing = [] if flows else ["Destination mapping incomplete — add TradeStat rows"]
        findings = [
            f"India already exports ${product['export_value_usd_m']:.0f}m of this product.",
            f"Established destinations include {partners}.",
        ]
        return _result(self.name, findings, evidence, score, 80 if flows else 50, missing, [])


class PriceAgent:
    """Compares domestic vs export prices and tracks market quotations."""
    name = "Price agent"

    def run(self, product: Dict, markets: List[Dict], prices: List[Dict]) -> Dict:
        quotes = [p for p in prices if p["product_id"] == product["id"]]
        premium = ((product["export_price_inr"] - product["domestic_price_inr"])
                   / product["domestic_price_inr"] * 100) if product["domestic_price_inr"] else 0
        score = scoring.cost_competitiveness_score(product)
        evidence = [f"Domestic ₹{product['domestic_price_inr']:.0f} vs export "
                    f"₹{product['export_price_inr']:.0f} ({premium:+.0f}%)"]
        for q in quotes:
            tag = "UNVERIFIED illustrative example"
            evidence.append(f"{q['product_name']} ({q['grade']}): "
                            f"{q['price_low']:.0f}–{q['price_high']:.0f} {q['currency']}/{q['unit']} "
                            f"[{tag}, {q['quote_type']}, {q['date']}]")
        missing = [] if quotes else ["No market quotation — price is modelled, not quoted"]
        findings = [
            f"Export premium over domestic price: {premium:+.0f}%.",
            "Price types (FOB/CIF/CFR) must not be mixed — compare like with like.",
        ]
        risks = ["Unverified quotes must not be presented as market prices."] if any(
            not q["verified"] for q in quotes) else []
        return _result(self.name, findings, evidence, score, 75 if quotes else 45, missing, risks)


class DemandAgent:
    """Estimates demand in candidate destination markets."""
    name = "Demand agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        score = scoring.market_demand_score(product, markets)
        evidence = [f"Product demand index {product['demand_index']:.0f}/100"]
        evidence += [f"{m['name']}: demand {m['demand_index']:.0f}, premium "
                     f"{m['price_premium_pct']:+.0f}%" for m in markets[:5]]
        findings = [
            f"Blended demand score {score:.0f}/100 across {len(markets)} market(s).",
            "Best destination = demand + net margin + compliance + competition + risk.",
        ]
        missing = [] if markets else ["No destination markets selected"]
        return _result(self.name, findings, evidence, score, 70, missing, [])


class CostAgent:
    """Builds the full cost stack and net contribution estimate."""
    name = "Cost agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        econ = economics.product_economics(product, quantity=10000,
                                           market=markets[0] if markets else None)
        score = min(100, max(0, 50 + econ["contribution_margin_pct"] * 2))
        evidence = [
            f"Selling ₹{econ['selling_price']:.0f} − purchase ₹{econ['purchase_cost']:.0f} "
            f"− freight ₹{econ['freight']:.0f} − other ₹{econ['other_expenses']:.0f} "
            f"= ₹{econ['contribution_per_unit']:.0f}/unit",
            f"Margin {econ['contribution_margin_pct']:.1f}% · "
            f"10,000 units → ₹{econ['shipment_contribution']:,.0f}",
        ]
        findings = [econ["verdict"]]
        return _result(self.name, findings, evidence, score, 80, [], [])


class LogisticsAgent:
    """Checks freight cost and corridor feasibility."""
    name = "Logistics agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        base = product.get("logistics_cost_inr", 0)
        worst = max((m.get("freight_index", 100) for m in markets), default=100)
        score = max(0, 100 - (base / 5) - (worst - 50) * 0.4)
        evidence = [f"Base logistics ₹{base:.0f}/unit",
                    f"Worst freight index in selection: {worst:.0f}"]
        findings = [
            f"Logistics cost is {base / max(product['export_price_inr'], 1) * 100:.1f}% "
            f"of export price.",
        ]
        risks = ["Freight index is indicative — get a forwarder quote before committing."] \
            if worst > 75 else []
        return _result(self.name, findings, evidence, score, 65, [], risks)


class PolicyAgent:
    """Flags certification and compliance requirements per market."""
    name = "Policy agent"

    def run(self, product: Dict, markets: List[Dict], policies: List[Dict]) -> Dict:
        relevant = [p for p in policies
                    if p["product_id"] == product["id"]
                    and (not markets or p["market_id"] in {m["id"] for m in markets})]
        score = max(0, 100 - product.get("compliance_risk", 0) - len(relevant) * 5)
        evidence = [f"{p['policy']}: {p['detail']}" for p in relevant] or \
                   ["No specific policy mapped — verify with DGFT / destination rules"]
        findings = [
            f"{len(relevant)} compliance requirement(s) mapped for this selection.",
            "Budget certification lead time into the shipment plan.",
        ]
        missing = [] if relevant else ["Policy mapping incomplete for this product/market"]
        risks = [f"High-impact requirement: {p['policy']}" for p in relevant
                 if p["impact"] == "high"]
        return _result(self.name, findings, evidence, score, 70, missing, risks)


class FeasibilityAgent:
    """Assesses whether India can make this at scale, competitively."""
    name = "Feasibility agent"

    def run(self, product: Dict, markets: List[Dict], trade: List[Dict]) -> Dict:
        score = scoring.manufacturing_feasibility_score(product)
        evidence = [
            f"Feasibility {product['feasibility']:.0f}/100 · "
            f"competition {product['competition']:.0f}/100 · "
            f"compliance risk {product['compliance_risk']:.0f}/100",
            f"Production cost ₹{product['production_cost_inr']:.0f} vs export "
            f"₹{product['export_price_inr']:.0f}",
        ]
        findings = [
            f"Manufacturing feasibility score {score:.0f}/100.",
            f"Sector: {product['sector']} — {product['description']}",
        ]
        risks = ["Verify cluster capacity (ASI) before scaling orders."] \
            if score < 60 else []
        return _result(self.name, findings, evidence, score, 70, [], risks)


AGENTS = [ImportAgent(), ExportAgent(), PriceAgent(), DemandAgent(),
          CostAgent(), LogisticsAgent(), PolicyAgent(), FeasibilityAgent()]


class Orchestrator:
    """Coordinates the eight agents and produces the strategy report.

    Validates evidence, surfaces missing data, and refuses to hide weak
    confidence behind a single score (guardrails — Slide 12).
    """

    def __init__(self, data: Optional[Dict] = None):
        self.data = data or data_loader.load_all()

    def analyse(self, product_id: str, market_ids: Optional[List[str]] = None,
                weights: Optional[Dict] = None) -> Dict:
        product = next((p for p in self.data["products"] if p["id"] == product_id), None)
        if not product:
            raise KeyError(f"Product {product_id!r} not found")
        markets = [m for m in self.data["markets"]
                   if market_ids is None or m["id"] in market_ids]
        if market_ids is not None and len(markets) != len(set(market_ids)):
            raise KeyError("One or more market_ids not found")

        reports = []
        for agent in AGENTS:
            if isinstance(agent, PriceAgent):
                reports.append(agent.run(product, markets, self.data["prices"]))
            elif isinstance(agent, PolicyAgent):
                reports.append(agent.run(product, markets, self.data["policies"]))
            else:
                reports.append(agent.run(product, markets, self.data["trade"]))

        score = scoring.score_opportunity(product, markets, weights)
        econ = economics.product_economics(
            product, quantity=10000, market=markets[0] if markets else None)

        avg_confidence = round(sum(r["confidence"] for r in reports) / len(reports), 1)
        all_missing = sorted({m for r in reports for m in r["missing_data"]})
        all_risks = sorted({r for rep in reports for r in rep["risks"]})
        for r in score["risks"]:
            if r not in all_risks:
                all_risks.append(r)

        # Market ranking: demand + premium − competition − risk
        market_ranking = []
        for m in markets:
            rank_score = round(m["demand_index"] + m["price_premium_pct"]
                               - m["competition"] * 0.5 - m["risk_index"] * 0.5, 1)
            market_ranking.append({"market": m["name"], "rank_score": rank_score,
                                   "demand": m["demand_index"],
                                   "premium_pct": m["price_premium_pct"]})
        market_ranking.sort(key=lambda x: x["rank_score"], reverse=True)

        return {
            "product": {"id": product["id"], "name": product["name"],
                        "sector": product["sector"], "hs_code": product["hs_code"],
                        "description": product["description"]},
            "markets": [m["name"] for m in markets],
            "opportunity_score": score["opportunity_score"],
            "factors": score["factors"],
            "weights": score["weights"],
            "verdict": score["verdict"],
            "agent_reports": reports,
            "economics": econ,
            "market_ranking": market_ranking,
            "evidence_confidence": avg_confidence,
            "missing_data": all_missing,
            "risks": all_risks,
            "guardrails": [
                "All bundled data is synthetic and is not verified evidence.",
                "Check missing-data flags and verify all assumptions with primary sources.",
                "Scoring weights are configurable and reproducible.",
                "Human review required before investment or shipment decisions.",
            ],
            "disclaimer": score["disclaimer"],
        }

    def rank_all(self, market_ids: Optional[List[str]] = None,
                 weights: Optional[Dict] = None) -> List[Dict]:
        markets = [m for m in self.data["markets"]
                   if market_ids is None or m["id"] in market_ids]
        if market_ids is not None and len(markets) != len(set(market_ids)):
            raise KeyError("One or more market_ids not found")
        return scoring.rank_products(self.data["products"], markets, weights)
