"""BharatTrade AI — FastAPI backend (Slide 12: Python + FastAPI).

Run:  uvicorn bharattrade.api:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

from typing import List, Optional

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
except ImportError:  # pragma: no cover
    raise SystemExit("FastAPI is required: pip install fastapi uvicorn")

from . import data_loader, economics, scoring
from .agents import Orchestrator

app = FastAPI(title="BharatTrade AI", version="1.0.0",
              description="Make in India. Sell to the World. "
                          "Agentic AI for manufacturing, exports and global market intelligence.")
orchestrator = Orchestrator()


class EconomicsRequest(BaseModel):
    selling_price: float
    purchase_cost: float
    freight: float
    other_expenses: float
    quantity: float = 10000


@app.get("/")
def root():
    return {"name": "BharatTrade AI", "tagline": "Make in India. Sell to the World.",
            "docs": "/docs", "endpoints": ["/products", "/markets", "/prices",
                                           "/rankings", "/analyse/{product_id}",
                                           "/economics"]}


@app.get("/products")
def list_products():
    return data_loader.load_products()


@app.get("/products/{product_id}")
def get_product(product_id: str):
    try:
        return data_loader.get_product(product_id)
    except KeyError:
        raise HTTPException(404, "Product not found")


@app.get("/markets")
def list_markets():
    return data_loader.load_markets()


@app.get("/prices")
def list_prices(product_id: Optional[str] = None):
    prices = data_loader.load_prices()
    return [p for p in prices if p["product_id"] == product_id] if product_id else prices


@app.get("/rankings")
def rankings(market_ids: Optional[str] = None):
    ids = market_ids.split(",") if market_ids else None
    try:
        return orchestrator.rank_all(ids)
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.get("/analyse/{product_id}")
def analyse(product_id: str, market_ids: Optional[str] = None):
    ids = market_ids.split(",") if market_ids else None
    try:
        return orchestrator.analyse(product_id, ids)
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.post("/economics")
def calc_economics(req: EconomicsRequest):
    try:
        return economics.estimate_contribution(
            req.selling_price, req.purchase_cost, req.freight,
            req.other_expenses, req.quantity)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.get("/health")
def health():
    return {"status": "ok", "products": len(data_loader.load_products()),
            "markets": len(data_loader.load_markets())}
