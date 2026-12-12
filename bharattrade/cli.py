"""Command-line interface.

Usage:
  python -m bharattrade.cli rank
  python -m bharattrade.cli analyse P01 --markets M01,M04
  python -m bharattrade.cli economics --selling 110 --purchase 65 --freight 12 --other 8
  python -m bharattrade.cli report P02 --out report.md
"""
from __future__ import annotations

import argparse
import sys

from . import economics
from .agents import Orchestrator
from .report import to_markdown


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="bharattrade", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("rank", help="Rank all products by opportunity score")

    a = sub.add_parser("analyse", help="Run the 8-agent analysis for a product")
    a.add_argument("product_id")
    a.add_argument("--markets", default=None, help="Comma-separated market ids, e.g. M01,M04")

    e = sub.add_parser("economics", help="Estimate net contribution")
    e.add_argument("--selling", type=float, required=True)
    e.add_argument("--purchase", type=float, required=True)
    e.add_argument("--freight", type=float, required=True)
    e.add_argument("--other", type=float, required=True)
    e.add_argument("--quantity", type=float, default=10000)

    r = sub.add_parser("report", help="Write a markdown strategy report")
    r.add_argument("product_id")
    r.add_argument("--markets", default=None)
    r.add_argument("--out", default="report.md")

    args = parser.parse_args(argv)
    orch = Orchestrator()

    if args.cmd == "rank":
        for i, row in enumerate(orch.rank_all(), 1):
            print(f"{i:2d}. {row['product_name']:<32} {row['opportunity_score']:5.1f}/100 "
                  f"({row['sector']}) — {row['verdict']}")
    elif args.cmd == "analyse":
        ids = args.markets.split(",") if args.markets else None
        print(to_markdown(orch.analyse(args.product_id, ids)))
    elif args.cmd == "economics":
        result = economics.estimate_contribution(
            args.selling, args.purchase, args.freight, args.other, args.quantity)
        print(f"Contribution/unit : ₹{result['contribution_per_unit']:,.2f}")
        print(f"Shipment total    : ₹{result['shipment_contribution']:,.2f}")
        print(f"Margin            : {result['contribution_margin_pct']:.1f}%")
        print(f"Break-even price  : ₹{result['break_even_selling_price']:,.2f}")
        print(f"Verdict           : {result['verdict']}")
    elif args.cmd == "report":
        ids = args.markets.split(",") if args.markets else None
        md = to_markdown(orch.analyse(args.product_id, ids))
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Report written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
