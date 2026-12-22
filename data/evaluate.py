"""Evaluates both engines. Run from anywhere: python data/evaluate.py
1) Event detection against data/labelled_events.csv. Each label was written from what a cited news report says happened
   (Amul cut the price, KMF withdrew 50 ml, ...), not from the detector's own rule. Every event the engine finds must match a
   label, and every label must be found. This is a check on a small set of real cases, not an accuracy figure for the catalog.
2) Health labels vs Open Food Facts Nutri-Score, when data/off_nutriscore.csv exists."""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, O = os.path.join(ROOT, "data"), os.path.join(ROOT, "out")
def load(name):
    x = json.load(open(os.path.join(O, name), encoding="utf-8"))
    return x["products"] if isinstance(x, dict) else x

shrink = load("shrink_results.json")
# products whose records are synthetic demo data are not real events, so they are left out of this check
real_only = [p for p in shrink if not any(h.get("source") == "synthetic" for h in p.get("history", []))]
found = {(p["product_id"], e["date"]): e["type"] for p in real_only for e in p.get("events", [])}
with open(os.path.join(D, "labelled_events.csv"), newline="", encoding="utf-8") as fh:
    labels = {(r["product_id"], r["date"]): r["expected_type"] for r in csv.DictReader(fh)}
hit = {k for k, t in labels.items() if found.get(k) == t}
wrong_type = {k for k in labels if k in found and found[k] != labels[k]}
missed = set(labels) - set(found)
extra = set(found) - set(labels)
print(f"Event detection on {len(labels)} labelled real events: {len(hit)} correct, {len(wrong_type)} wrong type, {len(missed)} missed, {len(extra)} not labelled")
for k in sorted(wrong_type): print(f"  wrong type {k}: expected {labels[k]}, got {found[k]}")
for k in sorted(missed): print(f"  missed {k}: expected {labels[k]}")
for k in sorted(extra): print(f"  unlabelled {k}: engine says {found[k]}")
bad = bool(wrong_type or missed or extra)

ns = os.path.join(D, "off_nutriscore.csv")
if os.path.exists(ns):
    with open(ns, newline="", encoding="utf-8") as fh:
        grade = {r["product_id"]: r["grade"].strip().upper() for r in csv.DictReader(fh) if r["grade"].strip()}
    off = {"A": "healthy", "B": "healthy", "C": "ok", "D": "think_twice", "E": "think_twice"}
    rows = [(h["label"], off[grade[h["product_id"]]]) for h in load("health_results.json")
            if h["product_id"] in grade and grade[h["product_id"]] in off and h["label"] != "not_enough_data"]
    ok = sum(a == b for a, b in rows)
    print(f"Health vs Open Food Facts Nutri-Score: agree on {ok}/{len(rows)} labels ({ok/max(1,len(rows)):.0%})")
else:
    print("Health vs Nutri-Score: skipped (no data/off_nutriscore.csv; it comes from fetch_off.py on real data)")
sys.exit(1 if bad else 0)
