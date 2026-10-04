"""Copies engine output into web/data/ so the page uses it instead of the sample_* files.
engine_shrink writes {"products": [...], "brand_ranking": {...}}; the page reads the plain array, so unwrap it here."""
import json, os, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, "web", "data"); os.makedirs(W, exist_ok=True)
s = json.load(open(os.path.join(ROOT, "out", "shrink_results.json")))
json.dump(s["products"] if isinstance(s, dict) else s, open(os.path.join(W, "shrink_results.json"), "w"))
shutil.copy(os.path.join(ROOT, "out", "health_results.json"), W)
shutil.copy(os.path.join(ROOT, "data", "products.csv"), W)
img = os.path.join(ROOT, "data", "images.csv")
if os.path.exists(img): shutil.copy(img, W)
units = os.path.join(ROOT, "data", "units.csv")
if os.path.exists(units): shutil.copy(units, W)
print("published to web/data/: shrink_results.json, health_results.json, products.csv, images.csv, units.csv")
