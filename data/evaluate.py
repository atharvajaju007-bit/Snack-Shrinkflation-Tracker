"""Evaluates both engines. Run from anywhere: python data/evaluate.py
1) Shrink detection precision/recall against data/events_truth.csv (synthetic ground truth).
2) Health labels vs Open Food Facts Nutri-Score, only if data/off_nutriscore.csv exists (real-data run)."""
import csv, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, O = os.path.join(ROOT, "data"), os.path.join(ROOT, "out")

def load(name):
    x = json.load(open(os.path.join(O, name)))
    return x["products"] if isinstance(x, dict) else x   # engine_shrink wraps the array with brand_ranking

# Ground truth is synthetic and generated with the same rule the detector uses, so this checks the code, not accuracy on real data.
shrink = load("shrink_results.json")
pred = {r["product_id"] for r in shrink if r["shrink"]["detected"]}
truth = {r["product_id"]: r["date"] for r in csv.DictReader(open(os.path.join(D, "events_truth.csv")))}
tp, fp, fn = len(pred & set(truth)), len(pred - set(truth)), len(set(truth) - pred)
dates = sum(1 for r in shrink if r["product_id"] in truth and r["shrink"]["detected"] and r["shrink"]["date"] == truth[r["product_id"]])
print(f"Shrink detection: TP={tp} FP={fp} FN={fn} precision={tp/max(1,tp+fp):.2f} recall={tp/max(1,tp+fn):.2f} date_match={dates}/{tp}")
if fp or fn: print("  missed:", sorted(set(truth) - pred), "| false alarms:", sorted(pred - set(truth)))

ns = os.path.join(D, "off_nutriscore.csv")
if os.path.exists(ns):
    grade = {r["product_id"]: r["grade"] for r in csv.DictReader(open(ns)) if r["grade"]}
    off = {"A": "healthy", "B": "healthy", "C": "ok", "D": "think_twice", "E": "think_twice"}
    health = load("health_results.json")
    rows = [(h["label"], off[grade[h["product_id"]]]) for h in health if h["product_id"] in grade and grade[h["product_id"]] in off and h["label"] != "not_enough_data"]
    ok = sum(a == b for a, b in rows)
    print(f"Health vs Open Food Facts Nutri-Score: agree on {ok}/{len(rows)} labels ({ok/max(1,len(rows)):.0%})")
else:
    print("Health vs Nutri-Score: skipped (no data/off_nutriscore.csv; it comes from fetch_off.py on real data)")
