"""BharatTrade AI — Streamlit dashboard (Slide 12: Streamlit or React).

Run:  streamlit run bharattrade/dashboard.py
"""
from __future__ import annotations

import streamlit as st

from bharattrade import data_loader, economics
from bharattrade.agents import Orchestrator
from bharattrade.report import to_markdown

st.set_page_config(page_title="BharatTrade AI", page_icon="🇮🇳", layout="wide")

st.markdown("""
<style>
.stApp {background: #0c1729; color: #e8eef6;}
.block-container {max-width: 1280px; padding-top: 2.5rem;}
h1, h2, h3 {color: #f5f7fb !important;}
[data-testid="stMetric"] {background: #17283d; border: 1px solid #283d53; border-radius: 10px; padding: 18px;}
[data-testid="stMetricValue"] {color: #67d8a8;}
.stTabs [data-baseweb="tab-list"] {gap: 1.2rem; border-bottom: 1px solid #2d4054;}
.stTabs [data-baseweb="tab"] {color: #acbdcf; padding-bottom: 12px;}
.stTabs [aria-selected="true"] {color: #6ddbb0 !important;}
.hero-kicker {color: #73dcb0; letter-spacing: .18em; font-size: .75rem; font-weight: 700;}
.hero-title {font-size: 3rem; line-height: 1.1; font-weight: 750; color: #f5f7fb; margin: .5rem 0;}
.hero-title span {color: #f4b665;}
.hero-sub {color: #b2c2d1; font-size: 1.05rem; margin-bottom: 1.5rem;}
</style>
<div class="hero-kicker">AI FOR BHARAT / INDUSTRY &amp; INNOVATION</div>
<div class="hero-title">BharatTrade <span>AI</span></div>
<div class="hero-sub">Make in India. Sell to the World. &nbsp; · &nbsp; From trade data to better decisions.</div>
""", unsafe_allow_html=True)
st.warning("DEMO DATA ONLY · All figures, prices and policy examples are synthetic and unverified. Scores are illustrative, not investment or compliance advice.")

data = data_loader.load_all()
products = data["products"]
markets = data["markets"]

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Opportunity explorer", "Product rankings", "Export economics", "Market signals", "Strategy report"])

with tab1:
    st.subheader("Discover your next opportunity")
    st.caption("Select a product and markets to run the eight rule-based specialist modules.")
    product = st.selectbox("Product", products, format_func=lambda p: p["name"])
    chosen = st.multiselect("Destination markets", markets,
                            format_func=lambda m: m["name"],
                            default=markets[:3])
    if st.button("Run 8-agent analysis", type="primary"):
        result = Orchestrator(data).analyse(product["id"], [m["id"] for m in chosen])
        c1, c2, c3 = st.columns(3)
        c1.metric("Opportunity score", f"{result['opportunity_score']}/100")
        c2.metric("Heuristic confidence (not verification)", f"{result['evidence_confidence']}%")
        c3.metric("Contribution margin",
                  f"{result['economics']['contribution_margin_pct']:.1f}%")
        st.success(result["verdict"])
        st.write("**Factor breakdown**")
        st.table([{"Factor": k.replace("_", " ").title(), "Score": v,
                   "Weight": f"{result['weights'][k]:.0%}"}
                  for k, v in result["factors"].items()])
        st.write("**Agent reports**")
        for r in result["agent_reports"]:
            with st.expander(f"{r['agent']} — {r['score']}/100"):
                for f in r["findings"]:
                    st.write(f"- {f}")
                for e in r["evidence"]:
                    st.caption(f"Evidence: {e}")
                if r["missing_data"]:
                    st.warning("Missing: " + "; ".join(r["missing_data"]))
        st.write("**Risks**")
        for r in result["risks"]:
            st.write(f"- {r}")
        st.session_state["last_result"] = result

with tab2:
    st.write("All products ranked by explainable opportunity score "
             "(Import 30% · Demand 25% · Cost 25% · Feasibility 20%)")
    ranked = Orchestrator(data).rank_all()
    st.table([{"Rank": i + 1, "Product": r["product_name"], "Sector": r["sector"],
               "Score": r["opportunity_score"], "Confidence": f"{r['evidence_confidence']}%",
               "Verdict": r["verdict"]} for i, r in enumerate(ranked)])

with tab3:
    st.write("Estimate net contribution before exporting. "
             "Formula: selling − purchase − freight − other variable expenses.")
    col1, col2 = st.columns(2)
    with col1:
        selling = st.number_input("Selling price (₹/unit)", min_value=0.0, value=110.0)
        purchase = st.number_input("Purchase / production cost (₹/unit)", min_value=0.0, value=65.0)
    with col2:
        freight = st.number_input("Freight (₹/unit)", min_value=0.0, value=12.0)
        other = st.number_input("Other expenses (₹/unit)", min_value=0.0, value=8.0)
    qty = st.number_input("Shipment quantity", min_value=0.01, value=10000.0)
    if st.button("Calculate", type="primary"):
        e = economics.estimate_contribution(selling, purchase, freight, other, qty)
        st.metric("Contribution / unit", f"₹{e['contribution_per_unit']:,.0f}")
        st.metric("Shipment contribution", f"₹{e['shipment_contribution']:,.0f}")
        st.metric("Contribution margin", f"{e['contribution_margin_pct']:.1f}%")
        st.info(e["verdict"])

with tab4:
    st.subheader("Illustrative market signals")
    st.caption("Synthetic sample quotes, not current market prices. Never compare unlike grades, units or quote types.")
    st.dataframe([{"Product": q["product_name"], "Grade": q["grade"],
                   "Range": f"{q['price_low']:,.2f}–{q['price_high']:,.2f} {q['currency']}/{q['unit']}",
                   "Type": q["quote_type"], "Example date": q["date"], "Status": "Unverified example"}
                  for q in data["prices"]], hide_index=True, use_container_width=True)
    st.subheader("Compare destinations")
    st.dataframe([{"Market": m["name"], "Region": m["region"], "Demand index": m["demand_index"],
                   "Illustrative premium %": m["price_premium_pct"], "Risk index": m["risk_index"],
                   "Notes (unverified)": m["notes"]} for m in markets], hide_index=True, use_container_width=True)

with tab5:
    result = st.session_state.get("last_result")
    if result:
        st.markdown(to_markdown(result))
        st.download_button("Download report (.md)", to_markdown(result),
                           file_name="bharattrade_report.md", mime="text/markdown")
    else:
        st.info("Run an analysis in the Opportunity Explorer tab first.")
