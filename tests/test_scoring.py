import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bharattrade import data_loader, scoring


def test_all_products_score_in_range():
    for p in data_loader.load_products():
        s = scoring.score_opportunity(p)
        assert 0 <= s["opportunity_score"] <= 100
        assert 0 <= s["evidence_confidence"] <= 100
        assert s["risks"], "every score must carry risks"
        assert abs(sum(s["weights"].values()) - 1.0) < 0.01


def test_weights_are_configurable():
    p = data_loader.load_products()[0]
    s = scoring.score_opportunity(p, weights={"import_opportunity": 1.0,
                                              "market_demand": 0,
                                              "cost_competitiveness": 0,
                                              "manufacturing_feasibility": 0})
    assert abs(s["opportunity_score"] - s["factors"]["import_opportunity"]) < 0.2


def test_ranking_is_sorted_descending():
    ranked = scoring.rank_products(data_loader.load_products())
    scores = [r["opportunity_score"] for r in ranked]
    assert scores == sorted(scores, reverse=True)
    assert len(ranked) == len(data_loader.load_products())


def test_industrial_pumps_rank_reasonably():
    ranked = scoring.rank_products(data_loader.load_products())
    names = [r["product_name"] for r in ranked]
    # Slide 07 demo product should be a credible top-half opportunity
    assert names.index("Industrial pump components") < len(names) // 2 + 2
