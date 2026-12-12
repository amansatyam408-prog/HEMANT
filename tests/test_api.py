import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

pytest = __import__("pytest")
fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from bharattrade.api import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_products_and_markets():
    assert len(client.get("/products").json()) == 15
    assert len(client.get("/markets").json()) == 14


def test_analyse_endpoint():
    r = client.get("/analyse/P02", params={"market_ids": "M04,M01"})
    assert r.status_code == 200
    body = r.json()
    assert body["product"]["name"] == "Basmati rice (premium)"
    assert len(body["agent_reports"]) == 8


def test_analyse_unknown_product_404():
    assert client.get("/analyse/P99").status_code == 404


def test_economics_endpoint():
    r = client.post("/economics", json={"selling_price": 110, "purchase_cost": 65,
                                        "freight": 12, "other_expenses": 8,
                                        "quantity": 10000})
    assert r.status_code == 200
    assert r.json()["contribution_per_unit"] == 25
