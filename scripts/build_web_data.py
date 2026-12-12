"""Regenerate the Vercel dashboard's illustrative offline data."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from bharattrade.agents import Orchestrator
from bharattrade.data_loader import load_all

o = Orchestrator()
data = load_all()
data["rankings"] = o.rank_all()
data["reports"] = {
    p["id"]: {m["id"]: o.analyse(p["id"], [m["id"]]) for m in data["markets"]}
    for p in data["products"]
}
(root / "web" / "data.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
