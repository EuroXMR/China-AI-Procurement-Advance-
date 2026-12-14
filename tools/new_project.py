#!/usr/bin/env python3
"""Scaffold a sourcing project: projects/<slug>/ with brief, quotes ledger and rules.

Usage: python3 tools/new_project.py <slug> "<product description>" [--destination AU]
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date

ROOT = os.path.join(os.path.dirname(__file__), "..")
QUOTE_COLS = ["supplier", "spec", "matches_spec", "incoterm", "currency", "sample_price", "unit_price", "qty",
              "freight", "moq", "lead_time", "conditions", "status", "source", "date"]
RULES = {
    "AU": {"fx": 1.55, "fx_by_currency": {"USD": 1.55, "CNY": 0.21, "AUD": 1.0}, "duty_rate": 0.0, "vat_rate": 0.10, "threshold": 1000.0, "broker_fee": 0.0, "processing_charge": 0.0},
}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("slug")
    p.add_argument("product")
    p.add_argument("--destination", default="AU")
    a = p.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,48}", a.slug):
        raise SystemExit("slug must be lowercase letters, digits and hyphens")
    d = os.path.join(ROOT, "projects", a.slug)
    if os.path.exists(d):
        raise SystemExit(f"{d} already exists")
    os.makedirs(d)
    json.dump({
        "slug": a.slug, "product": a.product, "destination": a.destination, "created": date.today().isoformat(),
        "rules": RULES.get(a.destination.upper()) or {"fx": None, "fx_by_currency": {}, "duty_rate": None, "vat_rate": None,
                                                     "threshold": None, "broker_fee": 0.0, "processing_charge": 0.0},
        "_rules_note": "fx = destination currency per 1 USD (or fx_by_currency per currency); refresh before comparing. duty_rate depends on the HS code.",
    }, open(os.path.join(d, "project.json"), "w"), indent=2)
    with open(os.path.join(d, "quotes.csv"), "w", newline="") as f:
        f.write(",".join(QUOTE_COLS) + "\n")
    open(os.path.join(d, "brief.md"), "w").write(
        f"# {a.product}\n\n"
        "## Requirement\n- Specification:\n- Accept / reject (e.g. cosmetic grades):\n- Quantity (sample first?):\n"
        f"- Destination: {a.destination}\n- Compliance notes:\n\n"
        "## Approved supplier scope\n(list the suppliers the user approved for contact)\n\n"
        "## Log\n| Date | Supplier | Channel | What happened | Next move |\n|---|---|---|---|---|\n")
    print(f"Created {os.path.relpath(d, ROOT)}/ with project.json, brief.md and quotes.csv")
    if a.destination.upper() not in RULES:
        print(f"WARNING: no built-in tax rules for {a.destination}. Fill project.json rules (fx, vat_rate, threshold, duty_rate) before comparing quotes.")


if __name__ == "__main__":
    main()
