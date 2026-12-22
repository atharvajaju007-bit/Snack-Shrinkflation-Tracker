"""Copies engine output into web/data/ so the page uses it instead of the sample_* files.
engine_shrink writes {"products": [...], "brand_ranking": {...}}; the page reads the plain array, so unwrap it here.
Also writes web/data/evidence.json: the citation behind every dated price record, plus the pack size printed on each label
(from Open Food Facts) so products with no price record can still show their pack size."""
import csv, json, os, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "web", "data"); os.makedirs(W, exist_ok=True)
rd = lambda n: list(csv.DictReader(open(os.path.join(ROOT, "data", n), newline="", encoding="utf-8")))
s = json.load(open(os.path.join(ROOT, "out", "shrink_results.json")))
json.dump(s["products"] if isinstance(s, dict) else s, open(os.path.join(W, "shrink_results.json"), "w"))
shutil.copy(os.path.join(ROOT, "out", "health_results.json"), W)
shutil.copy(os.path.join(ROOT, "data", "products.csv"), W)
img = os.path.join(ROOT, "data", "images.csv")
if os.path.exists(img): shutil.copy(img, W)
units = os.path.join(ROOT, "data", "units.csv")
if os.path.exists(units): shutil.copy(units, W)

unit = {r["product_id"]: r["unit"] for r in rd("units.csv")}
packs = {r["product_id"]: {"size": float(r["pack_size_g"]), "unit": unit.get(r["product_id"], "g")} for r in rd("price_anchors.csv") if r["pack_size_g"].strip()}
evidence = {}
for r in rd("evidence.csv") + (rd("synthetic_evidence.csv") if os.path.exists(os.path.join(ROOT, "data", "synthetic_evidence.csv")) else []):
    evidence.setdefault(r["product_id"], []).append({
        "date": r["date"], "label": r.get("date_label", ""), "price_inr": float(r["price_inr"]), "pack_size": float(r["pack_size"]), "source": r["source"], "region": r["region"],
        "source_name": r["source_name"], "links": [u.strip() for u in r["source_url"].split("|") if u.strip().startswith("http")],
        "proof": "" if r["source_url"].startswith("http") else r["source_url"], "note": r["note"]})
for rows in evidence.values(): rows.sort(key=lambda x: x["date"])
json.dump({"packs": packs, "evidence": evidence}, open(os.path.join(W, "evidence.json"), "w"), ensure_ascii=False)
print(f"published to web/data/: shrink_results.json, health_results.json, products.csv, images.csv, units.csv, evidence.json ({sum(map(len, evidence.values()))} cited records)")
