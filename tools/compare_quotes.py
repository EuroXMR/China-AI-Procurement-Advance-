#!/usr/bin/env python3
"""Rank supplier quotes in projects/<slug>/quotes.csv by landed cost.

Prints the comparison table from CLAUDE.md section 10, sorted by landed cost per unit,
followed by the best offer, the lowest sample outlay and any caveats.

quotes.csv columns (header row required; leave unknown cells empty):
  supplier, spec, matches_spec (yes/no/partial), incoterm, currency, sample_price,
  unit_price, qty, freight, moq, lead_time, conditions, status, source, date

Rules (fx, duty, VAT/GST, threshold, broker fees) come from projects/<slug>/project.json
"rules" if present, else from the Australian defaults in landed_cost.py.

Usage: python3 tools/compare_quotes.py projects/<slug>
"""
from __future__ import annotations

import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from landed_cost import Offer, Rules, landed_cost  # noqa: E402


def num(v, default=None):
    try:
        return float(str(v).replace(",", "").replace("$", "").strip())
    except (TypeError, ValueError):
        return default


CURRENCY = {"AU": "AUD", "NZ": "NZD", "US": "USD", "GB": "GBP", "EU": "EUR", "CA": "CAD"}


def load_rules(project_dir: str):
    pj = os.path.join(project_dir, "project.json")
    if os.path.exists(pj):
        meta = json.load(open(pj))
        cfg = meta.get("rules", {})
        cur = meta.get("currency") or CURRENCY.get(meta.get("destination", ""), "dest")
        return Rules(**{k: v for k, v in cfg.items() if k in Rules.__dataclass_fields__}), cur
    return Rules(), "AUD"


def main(project_dir: str) -> None:
    path = os.path.join(project_dir, "quotes.csv")
    if not os.path.exists(path):
        sys.exit(f"No quotes.csv in {project_dir}. Run tools/new_project.py first.")
    rules, cur = load_rules(project_dir)
    rows = []
    for q in csv.DictReader(open(path, newline="")):
        if not (q.get("supplier") or "").strip():
            continue
        unit = num(q.get("unit_price")) or num(q.get("sample_price"))
        if unit is None:
            rows.append((float("inf"), q, None))
            continue
        qty = int(num(q.get("qty"), 1) or 1)
        res = landed_cost(Offer(unit, qty, q.get("incoterm") or "FOB", num(q.get("freight"), 0.0)), rules)
        rows.append((res.landed_per_unit, q, res))
    rows.sort(key=lambda r: r[0])

    print("| Supplier | Product/specification | Sample price | Freight | MOQ | Production unit price | Lead time | Key conditions | Landed/unit |")
    print("|---|---|---:|---:|---:|---:|---|---|---:|")
    for lpu, q, res in rows:
        spec = q.get("spec", "")
        if (q.get("matches_spec") or "").lower() not in ("yes", ""):
            spec += f" ⚠ {q.get('matches_spec')}"
        landed = f"{lpu:,.0f} {cur}" if res else "n/a"
        print(f"| {q.get('supplier')} | {spec} | {q.get('sample_price','')} | {q.get('freight','')} | {q.get('moq','')} | "
              f"{q.get('unit_price','')} {q.get('incoterm','')} | {q.get('lead_time','')} | {q.get('conditions','')} | {landed} |")

    priced = [r for r in rows if r[2]]
    exact = [r for r in priced if (r[1].get("matches_spec") or "yes").lower() == "yes"]
    print()
    if exact:
        best = exact[0]
        print(f"- **Best offer so far (equivalent spec):** {best[1]['supplier']}, {best[0]:,.0f} {cur} landed per unit")
    def sample_cost(q):
        sp = num(q.get("sample_price"))
        if sp is None and (num(q.get("moq"), 1) or 1) <= 1:
            sp = num(q.get("unit_price"))
        return sp
    samples = [(sample_cost(r[1]), r[1]) for r in rows if sample_cost(r[1]) is not None]
    if samples:
        s = min(samples, key=lambda x: x[0])
        fr = s[1].get("freight") or "not quoted"
        print(f"- **Lowest sample outlay:** {s[1]['supplier']}, {s[0]:,.0f} {s[1].get('currency','')} + freight {fr}")
    cheaper_off_spec = [r for r in priced if r not in exact and exact and r[0] < exact[0][0]]
    for r in cheaper_off_spec:
        print(f"- **Caveat:** {r[1]['supplier']} is cheaper but spec is '{r[1].get('matches_spec')}'")
    notes = {n for r in priced for n in r[2].notes}
    for n in sorted(notes):
        print(f"- note: {n}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
