#!/usr/bin/env python3
"""Rank supplier quotes in projects/<slug>/quotes.csv by landed cost.

Prints the comparison table from CLAUDE.md section 10, followed by the best production offer,
the lowest sample outlay (ranked separately: sample pricing is not production pricing),
spec caveats and data problems.

quotes.csv columns (header row required; leave unknown cells empty):
  supplier, spec, matches_spec (yes/no/partial), incoterm, currency, sample_price,
  unit_price, qty, freight, moq, lead_time, conditions, status, source, date
  status: listing (public listing price) | drafted | sent | quoted (a real quote) | ...

project.json "rules" sets the landed-cost rules. Currency conversion uses
rules.fx_by_currency {"USD": 1.55, "CNY": 0.21, "AUD": 1}, or rules.fx for USD.
Rows in a currency with no rate are flagged and skipped.

Usage: python3 tools/compare_quotes.py projects/<slug>
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from landed_cost import Offer, Rules, landed_cost  # noqa: E402

REQUIRED = {"supplier", "unit_price", "sample_price"}
CURRENCY = {"AU": "AUD", "NZ": "NZD", "US": "USD", "GB": "GBP", "EU": "EUR", "CA": "CAD"}
CUR_ALIASES = {"RMB": "CNY", "¥": "CNY", "US$": "USD", "$": "USD", "€": "EUR", "A$": "AUD"}


def num(v):
    """Parse '1,300', 'US$1,300', '¥700', '100.00 USD'. Return None if empty or non-numeric."""
    if v is None:
        return None
    m = re.search(r"-?\d[\d,]*\.?\d*", str(v))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except ValueError:
        return None


def cell(q, k):
    return (q.get(k) or "").strip()


def load_project(project_dir: str):
    pj = os.path.join(project_dir, "project.json")
    if not os.path.exists(pj):
        sys.exit(f"No project.json in {project_dir}: landed cost needs FX and tax rules. Run tools/new_project.py.")
    with open(pj, encoding="utf-8") as f:
        meta = json.load(f)
    cfg = meta.get("rules") or {}
    if any(cfg.get(k) is None for k in ("vat_rate", "threshold")) or (cfg.get("fx") is None and not cfg.get("fx_by_currency")):
        sys.exit("project.json rules are incomplete (fx / vat_rate / threshold). Research and fill them in first.")
    kw = {}
    for k, f in Rules.__dataclass_fields__.items():
        if k in cfg and cfg[k] is not None:
            try:
                kw[k] = bool(cfg[k]) if f.type in ("bool", bool) else float(cfg[k])
            except (TypeError, ValueError):
                sys.exit(f"project.json rules.{k} must be a number, got {cfg[k]!r}")
    rates = {k.upper(): float(v) for k, v in (cfg.get("fx_by_currency") or {}).items()}
    dest_cur = meta.get("currency") or CURRENCY.get(meta.get("destination", ""), "dest")
    rates.setdefault(dest_cur, 1.0)
    if "fx" in kw:
        rates.setdefault("USD", kw["fx"])
    return Rules(**kw), rates, dest_cur, int(num(meta.get("compare_qty")) or 1)


def norm_cur(c: str) -> str:
    c = (c or "USD").strip().upper()
    return CUR_ALIASES.get(c, c)


def main(project_dir: str) -> None:
    path = os.path.join(project_dir, "quotes.csv")
    if not os.path.exists(path):
        sys.exit(f"No quotes.csv in {project_dir}. Run tools/new_project.py first.")
    base_rules, rates, dest, cmp_qty = load_project(project_dir)
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED - set(h.strip() for h in (reader.fieldnames or []))
        if missing:
            sys.exit(f"quotes.csv is missing columns: {', '.join(sorted(missing))}")
        quotes = [{(k or "").strip(): v for k, v in q.items()} for q in reader if cell(q, "supplier")]

    problems, prod, samples = [], [], []
    for q in quotes:
        cur = norm_cur(cell(q, "currency"))
        if cur not in rates:
            problems.append(f"{q['supplier']}: no FX rate for {cur} (add rules.fx_by_currency.{cur})")
            continue
        r = Rules(**{**base_rules.__dict__, "fx": rates[cur]})
        freight = num(q.get("freight"))
        if cell(q, "freight") and freight is None:
            problems.append(f"{q['supplier']}: freight '{cell(q, 'freight')}' is not a number, so it was treated as not quoted")
        unit = num(q.get("unit_price"))
        if cell(q, "unit_price") and unit is None:
            problems.append(f"{q['supplier']}: unit_price '{cell(q, 'unit_price')}' is not a number")
        if unit is not None:
            moq = int(num(q.get("moq")) or 1)
            qty = max(int(num(q.get("qty")) or 1), moq, cmp_qty)
            res = landed_cost(Offer(unit, qty, cell(q, "incoterm") or "FOB", freight or 0.0), r)
            prod.append((res.landed_per_unit, q, res, freight is None, qty))
        sp = num(q.get("sample_price"))
        if sp is not None:
            res = landed_cost(Offer(sp, 1, cell(q, "incoterm") or "FOB", freight or 0.0), r)
            samples.append((res.landed_total, q, res, freight is None))
    prod.sort(key=lambda x: x[0])
    samples.sort(key=lambda x: x[0])

    print(f"| Supplier | Product/specification | Sample price | Freight | MOQ | Production unit price | Lead time | Key conditions | Status | Landed/unit ({dest}) |")
    print("|---|---|---:|---:|---:|---:|---|---|---|---:|")
    listed = set()
    for lpu, q, res, nofreight, qty in prod:
        listed.add(id(q))
        spec = cell(q, "spec")
        if cell(q, "matches_spec").lower() not in ("yes", ""):
            spec += f" ⚠ {cell(q, 'matches_spec')}"
        fr = cell(q, "freight") or "not quoted"
        landed = f"{lpu:,.0f}" + (" + freight" if nofreight else "") + (f" @ {qty} units" if qty > 1 else "")
        print(f"| {q['supplier']} | {spec} | {cell(q, 'sample_price')} | {fr} | {cell(q, 'moq')} | "
              f"{cell(q, 'unit_price')} {cell(q, 'currency')} {cell(q, 'incoterm')} | {cell(q, 'lead_time')} | "
              f"{cell(q, 'conditions')} | {cell(q, 'status')} | {landed} |")
    for q in quotes:
        if id(q) not in listed:
            print(f"| {q['supplier']} | {cell(q, 'spec')} | {cell(q, 'sample_price')} | {cell(q, 'freight')} | {cell(q, 'moq')} | "
                  f"{cell(q, 'unit_price')} | {cell(q, 'lead_time')} | {cell(q, 'conditions')} | {cell(q, 'status')} | n/a |")

    print()
    exact = [p for p in prod if cell(p[1], "matches_spec").lower() in ("yes", "")]
    if exact:
        lpu, q, res, nofreight, qty = exact[0]
        kind = "Best quote" if cell(q, "status").lower() == "quoted" else "Best listing price (not a quote)"
        print(f"- **{kind}, equivalent spec:** {q['supplier']}, {lpu:,.0f} {dest} landed per unit"
              + (" + freight (not quoted)" if nofreight else "") + (f" at {qty} units" if qty > 1 else ""))
        for p in prod:
            if p not in exact and p[0] < lpu:
                print(f"- **Caveat:** {p[1]['supplier']} is cheaper but spec is '{cell(p[1], 'matches_spec')}'")
    if samples:
        tot, q, res, nofreight = samples[0]
        print(f"- **Lowest sample outlay:** {q['supplier']}, {tot:,.0f} {dest} landed"
              + (" + freight (not quoted)" if nofreight else ""))
    else:
        print("- **Lowest sample outlay:** no sample prices recorded yet")
    for n in sorted({n for p in prod for n in p[2].notes}):
        print(f"- note: {n}")
    for p in problems:
        print(f"- ⚠ data: {p}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
