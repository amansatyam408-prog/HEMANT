import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from bharattrade.agents import AGENTS, Orchestrator


def test_eight_specialist_agents():
    assert len(AGENTS) == 8
    names = [a.name for a in AGENTS]
    for expected in ["Import agent", "Export agent", "Price agent", "Demand agent",
                     "Cost agent", "Logistics agent", "Policy agent", "Feasibility agent"]:
        assert expected in names


def test_orchestrator_produces_full_report():
    result = Orchestrator().analyse("P01", ["M01", "M04"])
    assert result["product"]["name"] == "Industrial pump components"
    assert len(result["agent_reports"]) == 8
    for r in result["agent_reports"]:
        assert 0 <= r["score"] <= 100
        assert 0 <= r["confidence"] <= 100
        assert "findings" in r and "evidence" in r
    assert result["market_ranking"], "market ranking must not be empty"
    assert result["guardrails"], "guardrails must be present"
    assert result["economics"]["contribution_per_unit"] is not None


def test_unknown_product_raises():
    with pytest.raises(KeyError):
        Orchestrator().analyse("P99")


def test_unknown_market_raises():
    with pytest.raises(KeyError):
        Orchestrator().analyse("P01", ["M99"])


def test_rank_all_covers_every_product():
    ranked = Orchestrator().rank_all()
    assert len(ranked) == 15
