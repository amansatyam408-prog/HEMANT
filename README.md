# BharatTrade AI

A prototype opportunity explorer for Indian manufacturing and exports, based on the supplied concept deck. It ranks products using configurable, explainable heuristics and assembles a report from eight deterministic specialist modules. **This is not an LLM-powered agent system.**

## Important: demo data only

All bundled product, trade, price, policy and market figures are **synthetic, illustrative examples**, not verified observations or live data. Source-like names in trade rows describe intended future sources, not citations. No policy mapping is legal advice. Scores, confidence percentages and market estimates are heuristic, not validated probabilities. Do not use this prototype for investment, compliance or shipment decisions without independently checking current primary sources and consulting qualified professionals.

## Run locally

Requires Python 3.10+.

```sh
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run bharattrade/dashboard.py
```

For the API, run `uvicorn bharattrade.api:app --reload` and visit `/docs`. The CLI works without third-party packages:

```sh
python -m bharattrade.cli rank
python -m bharattrade.cli analyse P01 --markets M01,M04
python -m bharattrade.cli economics --selling 110 --purchase 65 --freight 12 --other 8
python -m bharattrade.cli report P02 --out report.md
```

Run tests with `python -m pytest -q` after installing dependencies.

## How it works

* `data/` contains small CSV fixtures. The loader preserves HS codes as text.
* `bharattrade/scoring.py` combines import opportunity (30%), demand (25%), cost competitiveness (25%) and feasibility (20%). These are proposed weights, not a validated economic model.
* `bharattrade/agents.py` coordinates eight rule-based modules: import, export, price, demand, cost, logistics, policy and feasibility. Their confidence values are hand-assigned heuristics, **not** measures of source reliability.
* `bharattrade/economics.py` calculates contribution = selling price − purchase/production cost − freight − other variable expenses. It excludes taxes, duties, fixed costs, FX and other costs unless entered by the user.
* `bharattrade/api.py` exposes products, markets, prices, rankings, analysis and economics; `bharattrade/dashboard.py` provides an interactive UI; `bharattrade/cli.py` offers terminal access.

## Next steps for production

Replace the synthetic fixtures with dated, licensed and traceable source records from appropriate official sources (such as Department of Commerce TradeStat, the Trade Intelligence & Analytics Portal and MoSPI's Annual Survey of Industries). Validate HS classifications, units, periods, quote types and destination rules. Add missing-data handling and provenance per field, calibrated models, FX/duty handling, user authentication and access controls, scheduled ingestion, and expert review. Never treat a missing policy record as proof of compliance.

## Deploy to Streamlit Community Cloud

The dashboard needs a persistent Python server; it cannot run on Vercel's serverless platform as-is. To publish it on Streamlit Community Cloud:

1. Sign in at https://share.streamlit.io/ with a GitHub account that can access this repository.
2. Choose **Create app** and select `amansatyam408-prog/HEMANT`, branch `arena/83e09e8b-hemant`, and main file path `app.py`.
3. Click **Deploy**. The service installs `requirements.txt`; no secrets are required. Share the URL provided by Streamlit after the app is ready.

The app uses only synthetic demonstration data. Review the hosting provider's sharing and privacy settings before publishing.

## Vercel version

The `web/` folder provides a static Vercel-compatible dashboard with precomputed single-market analyses generated from the same Python engine and synthetic data. It does not run Streamlit or the FastAPI server on Vercel. Regenerate the fixture after changing the engine or CSVs with `python scripts/build_web_data.py`. Deploy the repository on Vercel using `vercel.json` (output directory `web`).
