"""Checks the data files against contract v1 and the evidence rules. Run from anywhere: python data/validate.py
Exit code 1 if any check fails. Products without price records are reported, not failed: most of the catalog has none yet."""
import csv, datetime, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "data")
def rd(name):
    f = os.path.join(D, name)
    if not os.path.exists(f): return []
    with open(f, newline="", encoding="utf-8") as fh: return list(csv.DictReader(fh))
P, H, EV, L, U = rd("products.csv"), rd("price_history.csv"), rd("evidence.csv"), rd("labelled_events.csv"), rd("units.csv")
SY = rd("synthetic_evidence.csv")   # demo rows, kept apart from the real evidence
ids = {r["product_id"] for r in P}
def ok_date(d):
    try: datetime.date.fromisoformat(d); return True
    except ValueError: return False
by = {}
for r in H: by.setdefault(r["product_id"], []).append(r)
ev_keys = {(r["product_id"], r["date"], r["price_inr"], r["pack_size"]) for r in EV + SY}
checks = {
 "history_id_not_in_products": sum(r["product_id"] not in ids for r in H),
 "non_positive_price_or_size": sum(float(r["price_inr"]) <= 0 or float(r["pack_size_g"]) <= 0 for r in H),
 "bad_date_format": sum(not ok_date(r["date"]) for r in H + EV + L),
 "history_row_without_evidence": sum((r["product_id"], r["date"], r["price_inr"], r["pack_size_g"]) not in ev_keys for r in H),
 "history_source_not_allowed": sum(r["source"] not in ("real", "reported", "openprices", "unverified", "synthetic") for r in H),
 "synthetic_row_on_a_product_with_real_timeline": len({r["product_id"] for r in SY} & {r["product_id"] for r in EV}),
 "synthetic_source_in_real_evidence": sum(r["source"] == "synthetic" for r in EV),
 "evidence_row_without_source_url": sum(r["source"] in ("reported", "real", "unverified") and not r["source_url"].strip() for r in EV),
 "history_dates_out_of_order_or_duplicate": sum(any(a["date"] >= b["date"] for a, b in zip(sorted(v, key=lambda x: x["date"]), sorted(v, key=lambda x: x["date"])[1:])) for v in by.values()),
 "labelled_event_id_not_in_products": sum(r["product_id"] not in ids for r in L),
 "product_without_unit": len(ids - {r["unit"] and r["product_id"] for r in U}),
}
failed = False
for k, v in checks.items():
    print(f"{k}: {v} ({'FAIL' if v else 'PASS'})"); failed |= v > 0
tracked = sum(1 for v in by.values() if len(v) >= 2)
demo = len({r["product_id"] for r in H if r["source"] == "synthetic"})
print(f"\ncoverage: {len(ids)} products | {len(by)} with price records | {tracked} with a timeline (2+ dated records) | {len(ids) - len(by)} nutrition and pack size only | {demo} products use synthetic DEMO records")
sys.exit(1 if failed else 0)
