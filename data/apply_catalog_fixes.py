"""Applies data/catalog_fixes.csv and adds data/case_study_products.csv to the catalog. Safe to run many times.
 fields: category, brand, name  -> products.csv     unit -> units.csv     pack_size_g -> price_anchors.csv
Case-study products are items with a documented price history (see evidence.csv) that are not on Open Food Facts.
Run from the data/ folder:  python apply_catalog_fixes.py"""
import csv, os
def read(f):
    with open(f, newline="", encoding="utf-8") as fh: r = list(csv.DictReader(fh)); return r, list(r[0].keys()) if r else []
def write(f, rows, cols):
    with open(f, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\r\n", extrasaction="ignore"); w.writeheader(); w.writerows(rows)

P, pc = read("products.csv"); U, uc = read("units.csv"); A, ac = read("price_anchors.csv")
byp = {r["product_id"]: r for r in P}; byu = {r["product_id"]: r for r in U}; bya = {r["product_id"]: r for r in A}
added = 0
if os.path.exists("case_study_products.csv"):
    C, _ = read("case_study_products.csv")
    for c in C:
        pid = c["product_id"]
        if pid in byp: continue
        P.append({k: c[k] for k in pc}); byp[pid] = P[-1]
        U.append({"product_id": pid, "unit": c["unit"]}); byu[pid] = U[-1]
        A.append({"barcode": c["barcode"], "product_id": pid, "date": "", "price_inr": "", "pack_size_g": c["pack_size"], "source": ""}); bya[pid] = A[-1]
        added += 1
changed = 0
tables = {"category": byp, "brand": byp, "name": byp, "unit": byu, "pack_size_g": bya}
for fx in read("catalog_fixes.csv")[0]:
    row = tables[fx["field"]].get(fx["product_id"])
    if row is None: print("skip, unknown product", fx["product_id"]); continue
    if row[fx["field"]] != fx["new_value"]: row[fx["field"]] = fx["new_value"]; changed += 1
P.sort(key=lambda r: int(r["product_id"][1:])); U.sort(key=lambda r: int(r["product_id"][1:])); A.sort(key=lambda r: int(r["product_id"][1:]))
write("products.csv", P, pc); write("units.csv", U, uc); write("price_anchors.csv", A, ac)
print(f"catalog: {len(P)} products ({added} case-study added), {changed} field fixes applied")
