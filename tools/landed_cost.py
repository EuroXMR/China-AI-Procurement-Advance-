#!/usr/bin/env python3
"""Landed-cost calculator for imports (default rules: Australia).

Compares supplier offers on *total* cost, not headline unit price.

Australian rules modelled (simplified, check current ABF rules for your case):
  * Customs value = goods value on FOB terms (EXW quotes: add origin charges).
  * Duty        = duty_rate x customs value.
  * GST (10%)   = on VoTI = customs value + duty + international freight + insurance.
  * Low-value threshold: consignments with customs value <= AUD 1,000 skip duty and
    border GST and need no formal entry (the seller may charge GST at checkout instead).
  * Above the threshold: formal import declaration, broker fee and import processing
    charge (both configurable, because amounts vary by broker and mode).

Other countries: pass --duty-rate, --vat-rate, --threshold, --broker-fee and so on.

Usage:
  python3 tools/landed_cost.py --unit 1300 --qty 1 --freight 85 --fx 1.55
  python3 tools/landed_cost.py --unit 1300 --qty 1 --freight 85 --fx 1.55 --json
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass


@dataclass
class Offer:
    unit_price: float          # supplier currency (usually USD)
    qty: int = 1
    incoterm: str = "FOB"      # EXW, FOB, CIF, DAP, DDP
    freight: float = 0.0       # international freight to destination, supplier currency
    insurance: float = 0.0
    origin_charges: float = 0.0  # EXW only: export clearance, trucking to port
    extras: float = 0.0        # tooling, packaging, accessories, sample handling
    payment_fee_pct: float = 0.0  # e.g. 0.03 for card/Trade Assurance/FX spread


@dataclass
class Rules:
    fx: float = 1.0               # destination currency per 1 supplier currency
    duty_rate: float = 0.0        # 0.0 for HS 9005.80 into Australia (check yours)
    vat_rate: float = 0.10        # Australian GST
    threshold: float = 1000.0     # low-value threshold, destination currency
    broker_fee: float = 0.0       # formal entry only, destination currency
    processing_charge: float = 0.0  # ABF import processing charge, formal entry only
    vat_reclaimable: bool = False   # GST-registered business claims GST back


@dataclass
class Result:
    goods: float
    customs_value: float
    freight_insurance: float
    duty: float
    vat: float
    broker_and_charges: float
    payment_fees: float
    formal_entry: bool
    landed_total: float
    landed_per_unit: float
    landed_total_ex_vat: float
    notes: list


KNOWN_TERMS = {"EXW", "FCA", "FAS", "FOB", "CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"}
FREIGHT_INCLUDED = {"CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"}


def landed_cost(o: Offer, r: Rules) -> Result:
    """For C and D terms the price already includes freight. Enter the included freight and
    insurance (if known) in `freight`/`insurance`: they are taken out of the customs value
    (Australia values goods FOB) and not added a second time."""
    notes = []
    inc = (o.incoterm or "FOB").strip().upper()
    if inc not in KNOWN_TERMS:
        notes.append(f"Unknown incoterm '{o.incoterm}': treated as FOB.")
        inc = "FOB"
    price = o.unit_price * o.qty + o.extras
    freight_ins = o.freight + o.insurance
    if inc == "EXW":
        price += o.origin_charges
        if not o.origin_charges:
            notes.append("EXW quote with no origin charges entered: real cost is higher.")
    elif inc in ("FCA", "FAS"):
        notes.append(f"{inc}: origin port charges may still apply.")

    if inc in FREIGHT_INCLUDED:
        goods = price - freight_ins          # FOB-equivalent goods value
        paid = price                         # freight already inside the price
        if freight_ins == 0:
            notes.append(f"{inc}: enter the included freight to exclude it from customs value; customs value is overstated.")
    else:
        goods = price
        paid = price + freight_ins
        if freight_ins == 0:
            notes.append("No international freight entered: landed cost excludes freight.")

    customs_value = goods * r.fx
    fi = freight_ins * r.fx
    formal = customs_value > r.threshold
    if inc == "DDP":
        duty = vat = charges = 0.0
        notes.append("DDP: supplier claims to pay duty/GST. Confirm they lodge the declaration correctly, because the importer stays liable.")
    elif formal:
        duty = customs_value * r.duty_rate
        vat = (customs_value + duty + fi) * r.vat_rate
        charges = r.broker_fee + r.processing_charge
        if not (r.broker_fee or r.processing_charge):
            notes.append("Formal entry needed (above threshold): add broker fee and processing charge for a true figure.")
    else:
        duty = vat = charges = 0.0
        notes.append("At or below the low-value threshold: no border duty/GST, but the seller may charge GST.")

    pay = paid * r.fx * o.payment_fee_pct
    total = paid * r.fx + duty + vat + charges + pay
    ex_vat = total - (vat if r.vat_reclaimable else 0.0)
    return Result(
        goods=round(goods, 2), customs_value=round(customs_value, 2), freight_insurance=round(fi, 2),
        duty=round(duty, 2), vat=round(vat, 2), broker_and_charges=round(charges, 2),
        payment_fees=round(pay, 2), formal_entry=formal, landed_total=round(total, 2),
        landed_per_unit=round(total / max(o.qty, 1), 2), landed_total_ex_vat=round(ex_vat, 2), notes=notes,
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--unit", type=float, required=True, help="unit price (supplier currency)")
    p.add_argument("--qty", type=int, default=1)
    p.add_argument("--incoterm", default="FOB")
    p.add_argument("--freight", type=float, default=0.0)
    p.add_argument("--insurance", type=float, default=0.0)
    p.add_argument("--origin-charges", type=float, default=0.0)
    p.add_argument("--extras", type=float, default=0.0)
    p.add_argument("--payment-fee-pct", type=float, default=0.0)
    p.add_argument("--fx", type=float, default=1.0, help="destination currency per supplier currency unit")
    p.add_argument("--duty-rate", type=float, default=0.0)
    p.add_argument("--vat-rate", type=float, default=0.10)
    p.add_argument("--threshold", type=float, default=1000.0)
    p.add_argument("--broker-fee", type=float, default=0.0)
    p.add_argument("--processing-charge", type=float, default=0.0)
    p.add_argument("--vat-reclaimable", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    o = Offer(a.unit, a.qty, a.incoterm, a.freight, a.insurance, a.origin_charges, a.extras, a.payment_fee_pct)
    r = Rules(a.fx, a.duty_rate, a.vat_rate, a.threshold, a.broker_fee, a.processing_charge, a.vat_reclaimable)
    res = landed_cost(o, r)
    if a.json:
        print(json.dumps(asdict(res), indent=2))
        return
    for k, v in asdict(res).items():
        if k != "notes":
            print(f"{k:>22}: {v}")
    for n in res.notes:
        print(f"  note: {n}")


if __name__ == "__main__":
    main()
