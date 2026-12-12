import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from bharattrade import economics


def test_slide_10_worked_example():
    """₹110 − ₹65 − ₹12 − ₹8 = ₹25/kg; 10,000 kg → ₹2.50 lakh; 22.7%."""
    e = economics.estimate_contribution(110, 65, 12, 8, 10000)
    assert e["contribution_per_unit"] == 25
    assert e["shipment_contribution"] == 250000
    assert e["contribution_margin_pct"] == 22.7
    assert e["break_even_selling_price"] == 85


def test_loss_making_shipment_is_flagged():
    e = economics.estimate_contribution(50, 65, 12, 8)
    assert e["contribution_per_unit"] < 0
    assert "Loss-making" in e["verdict"]


def test_negative_inputs_rejected():
    with pytest.raises(ValueError):
        economics.estimate_contribution(-1, 65, 12, 8)
    with pytest.raises(ValueError):
        economics.estimate_contribution(110, 65, 12, 8, quantity=0)
