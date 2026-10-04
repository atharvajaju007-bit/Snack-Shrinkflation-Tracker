"""Checks CSVs against contract v1. Usage: python validate.py"""
import csv, datetime, sys
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8')))
P, N, H = rd("products.csv"), rd("nutrition.csv"), rd("price_history.csv")
ids, err = {r["product_id"] for r in P}, []
if len(ids) != len(P): err.append("duplicate product_id")
for r in N + H:
    if r["product_id"] not in ids: err.append(f"unknown id {r['product_id']}")
for r in H:
    try: datetime.date.fromisoformat(r["date"])
    except ValueError: err.append(f"bad date {r['product_id']} {r['date']}")
    if float(r["price_inr"]) <= 0 or float(r["pack_size_g"]) <= 0: err.append(f"non-positive {r['product_id']} {r['date']}")
    if r["source"] not in ("real", "synthetic"): err.append(f"bad source {r['product_id']}")
for r in N:
    if r["is_complete"] not in ("0", "1"): err.append(f"bad is_complete {r['product_id']}")
print("OK" if not err else "\n".join(err), f"| products={len(P)} nutrition={len(N)} history={len(H)}")
sys.exit(1 if err else 0)
