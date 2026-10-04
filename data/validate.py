"""Checks CSVs against contract v1. Usage: python validate.py"""
import csv, datetime, sys, os

def rd(f):
    if not os.path.exists(f): return []
    return list(csv.DictReader(open(f, encoding='utf-8')))

P = rd("data/products.csv")
H = rd("data/price_history.csv")
E = rd("data/events_truth.csv")
A = rd("data/price_anchors.csv")
R = rd("data/id_registry.csv")

prod_ids = {r["product_id"] for r in P}
reg_ids = {r["product_id"] for r in R}

history_by_id = {}
for r in H:
    history_by_id.setdefault(r["product_id"], []).append(r)

anchors_by_id = {r["product_id"]: r for r in A}

checks = {
    "history_id_not_in_products": 0,
    "product_no_history": 0,
    "newest_history_size_mismatch": 0,
    "events_id_not_in_products": 0,
    "anchor_id_not_in_registry": 0,
    "non_positive_price_or_size": 0,
    "bad_date_format": 0
}

# price_history.csv has an id not in products.csv
for r in H:
    if r["product_id"] not in prod_ids:
        checks["history_id_not_in_products"] += 1

# any product in products.csv has no history rows
for pid in prod_ids:
    if pid not in history_by_id:
        checks["product_no_history"] += 1

# the newest history row's pack size differs from the anchor pack_size_g
for pid, rows in history_by_id.items():
    if not rows: continue
    newest = max(rows, key=lambda x: x["date"])
    anchor = anchors_by_id.get(pid)
    if anchor:
        if float(newest["pack_size_g"]) != float(anchor["pack_size_g"]):
            checks["newest_history_size_mismatch"] += 1

# events_truth.csv has an id not in products.csv
for r in E:
    if r["product_id"] not in prod_ids:
        checks["events_id_not_in_products"] += 1

# price_anchors.csv has an id not in the registry
for r in A:
    if r["product_id"] not in reg_ids:
        checks["anchor_id_not_in_registry"] += 1

# any history row has a non-positive price or size
for r in H:
    if float(r["price_inr"]) <= 0 or float(r["pack_size_g"]) <= 0:
        checks["non_positive_price_or_size"] += 1

# any date is not YYYY-MM-DD
def check_date(d):
    try:
        datetime.date.fromisoformat(d)
        return True
    except:
        return False

for r in H + E + A:
    if "date" in r and r["date"].strip():
        if not check_date(r["date"]):
            checks["bad_date_format"] += 1

failed = False
for k, v in checks.items():
    status = "FAIL" if v > 0 else "PASS"
    print(f"{k}: {v} ({status})")
    if v > 0: failed = True

if failed:
    sys.exit(1)
sys.exit(0)
