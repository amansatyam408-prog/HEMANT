"""Generate a human-readable manufacturing + export strategy report."""
from __future__ import annotations

import json
from typing import Dict


def to_markdown(analysis: Dict) -> str:
    p = analysis["product"]
    lines = [
        f"# BharatTrade AI — Opportunity Report",
        "",
        f"## {p['name']}  ({p['sector']}, HS {p['hs_code']})",
        "",
        p["description"],
        "",
        f"**Opportunity score: {analysis['opportunity_score']}/100**  ·  "
        f"Evidence confidence: {analysis['evidence_confidence']}%  ·  "
        f"Verdict: {analysis['verdict']}",
        "",
        "### Factor breakdown",
        "",
        "| Factor | Score | Weight | Contribution |",
        "|---|---|---|---|",
    ]
    for k, v in analysis["factors"].items():
        w = analysis["weights"][k]
        lines.append(f"| {k.replace('_', ' ').title()} | {v:.0f} | {w:.0%} | {v * w:.1f} |")
    lines += ["", "### Agent findings", ""]
    for r in analysis["agent_reports"]:
        lines.append(f"#### {r['agent']} — score {r['score']}/100 "
                     f"(confidence {r['confidence']}%)")
        for f in r["findings"]:
            lines.append(f"- {f}")
        for e in r["evidence"]:
            lines.append(f"  - Evidence: {e}")
        if r["missing_data"]:
            lines.append(f"  - Missing data: {'; '.join(r['missing_data'])}")
        if r["risks"]:
            lines.append(f"  - Risks: {'; '.join(r['risks'])}")
        lines.append("")
    e = analysis["economics"]
    lines += [
        "### Export economics (10,000 units)",
        "",
        f"- Selling ₹{e['selling_price']:.0f} − purchase ₹{e['purchase_cost']:.0f} "
        f"− freight ₹{e['freight']:.0f} − other ₹{e['other_expenses']:.0f} "
        f"= **₹{e['contribution_per_unit']:.0f}/unit**",
        f"- Contribution margin: {e['contribution_margin_pct']:.1f}% · "
        f"Shipment contribution: ₹{e['shipment_contribution']:,.0f}",
        f"- Break-even selling price: ₹{e['break_even_selling_price']:.0f}",
        "",
        "### Market ranking",
        "",
    ]
    for i, m in enumerate(analysis["market_ranking"], 1):
        lines.append(f"{i}. {m['market']} — rank {m['rank_score']} "
                     f"(demand {m['demand']:.0f}, premium {m['premium_pct']:+.0f}%)")
    lines += ["", "### Unresolved risks", ""]
    for r in analysis["risks"]:
        lines.append(f"- {r}")
    if analysis["missing_data"]:
        lines += ["", "### Missing data (verify before acting)", ""]
        for m in analysis["missing_data"]:
            lines.append(f"- {m}")
    lines += ["", "### Guardrails", ""]
    for g in analysis["guardrails"]:
        lines.append(f"- {g}")
    lines += ["", f"_{analysis['disclaimer']}_", ""]
    return "\n".join(lines)


def to_json(analysis: Dict) -> str:
    return json.dumps(analysis, indent=2, ensure_ascii=False)
