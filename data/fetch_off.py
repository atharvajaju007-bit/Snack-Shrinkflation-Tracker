"""Pulls real snack products from Open Food Facts (OFF) and writes contract-v1 CSVs.
Run on your own machine (needs internet):  python fetch_off.py [--target 60] [--country india]
Writes: products.csv, nutrition.csv, price_anchors.csv (prices BLANK, fill by hand), off_nutriscore.csv
Keeps only products with a parseable pack size (5-2000 g) and a name. Incomplete nutrition is kept, is_complete=0."""
import argparse, csv, datetime, json, sys, time, urllib.parse, urllib.request
API = "https://world.openfoodfacts.org/api/v2/search"
CATS = [("en:chips-and-crisps", "chips"), ("en:salty-snacks", "snacks"), ("en:extruded-snacks", "snacks"), ("en:namkeen", "namkeen")]
FIELDS = "code,product_name,brands,product_quantity,nutriments,nutriscore_grade,image_front_small_url"
UA = "FODS-CP-ShrinkflationChecker/1.0 (student course project)"

def fetch(tag, country, page):
    q = {"categories_tags_en": tag.split(":")[1], "fields": FIELDS, "page_size": 100, "page": page}
    if country: q["countries_tags_en"] = country
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers={"User-Agent": UA})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r: return json.load(r).get("products", [])
        except Exception as e:
            print(f"  retry {tag}: {e}", file=sys.stderr); time.sleep(6)
    return []

def num(n, *keys):
    for k in keys:
        v = n.get(k)
        try:
            if v not in (None, ""): return float(v)
        except (TypeError, ValueError): pass
    return None

def nutrition(n):
    kj = num(n, "energy-kj_100g", "energy_100g")
    if kj is None and num(n, "energy-kcal_100g") is not None: kj = num(n, "energy-kcal_100g") * 4.184
    salt = num(n, "salt_100g")
    if salt is None and num(n, "sodium_100g") is not None: salt = num(n, "sodium_100g") * 2.5
    vals = [kj, num(n, "saturated-fat_100g"), num(n, "sugars_100g"), salt, num(n, "fiber_100g"), num(n, "proteins_100g")]
    return vals, all(v is not None for v in vals)

def main(argv=None, fetcher=fetch, pause=6):
    ap = argparse.ArgumentParser(); ap.add_argument("--target", type=int, default=60); ap.add_argument("--country", default="india")
    a = ap.parse_args(argv)
    seen, rows = set(), []
    for country in (a.country, ""):          # fall back to worldwide if too few local products
        for tag, cat in CATS:
            for page in (1, 2):
                if len(rows) >= a.target: break
                print(f"fetching {tag} country={country or 'any'} page {page}")
                for p in fetcher(tag, country, page):
                    code, name = str(p.get("code", "")).strip(), (p.get("product_name") or "").strip()
                    try: size = float(p.get("product_quantity"))
                    except (TypeError, ValueError): continue
                    if not code or code in seen or not name or not 5 <= size <= 2000: continue
                    seen.add(code); rows.append((p, cat, size))
                time.sleep(pause)
        if len(rows) >= a.target: break
    rows = rows[:a.target]
    today = datetime.date.today(); y, m = today.year, today.month - 11
    while m < 1: m += 12; y -= 1
    valid_from = f"{y}-{m:02d}-01"
    out = {"products.csv": [["product_id", "name", "brand", "category", "barcode"]],
           "nutrition.csv": [["product_id", "valid_from", "energy_kj", "sat_fat_g", "sugars_g", "salt_g", "fibre_g", "protein_g", "is_complete"]],
           "price_anchors.csv": [["product_id", "date", "price_inr", "pack_size_g", "source"]],
           "off_nutriscore.csv": [["product_id", "grade"]], "images.csv": [["product_id", "image_url"]]}
    for i, (p, cat, size) in enumerate(rows, 1):
        pid = f"P{i:03d}"; vals, ok = nutrition(p.get("nutriments") or {})
        out["products.csv"].append([pid, p["product_name"].strip().replace(",", " "), (p.get("brands") or "unknown").split(",")[0].strip().replace(",", " "), cat, p["code"]])
        out["nutrition.csv"].append([pid, valid_from] + [("" if v is None else round(v, 2)) for v in vals] + [int(ok)])
        out["price_anchors.csv"].append([pid, "", "", int(size), ""])
        out["images.csv"].append([pid, p.get("image_front_small_url") or ""])
        out["off_nutriscore.csv"].append([pid, (p.get("nutriscore_grade") or "").upper()])
    for f, data in out.items():
        with open(f, "w", newline="") as fh: csv.writer(fh, lineterminator="\n").writerows(data)
    inc = sum(1 for r in out["nutrition.csv"][1:] if r[-1] == 0)
    print(f"\n{len(rows)} products written ({inc} with incomplete nutrition).")
    if len(rows) < 40: print("WARNING: fewer than 40 products. Re-run with another --country '' or add categories.")
    print("NEXT: open price_anchors.csv, fill date, price_inr, source=real for ~20 products you checked yourself. Then run make_history.py.")

if __name__ == "__main__": main()
