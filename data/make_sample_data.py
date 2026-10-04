"""Writes PLACEHOLDER products.csv, nutrition.csv, price_anchors.csv (fictional brands, seed 42).
Replace with real Open Food Facts rows + hand-logged anchors (source=real) when available."""
import csv, random
random.seed(42)
CATS = {"chips": dict(kj=2250, sat=11, sug=2, salt=1.5, fib=4, pro=6, packs=[(52, 20), (90, 40), (60, 20), (30, 10)]),
        "namkeen": dict(kj=2300, sat=9, sug=3, salt=2.0, fib=5, pro=12, packs=[(50, 10), (150, 40), (200, 60), (80, 20)])}
BR = ["Sample Brand A", "Sample Brand B", "Sample Brand C"]
prods, nut, anc = [], [], []
n = 0
for cat, c in CATS.items():
    for i in range(10):
        n += 1; pid = f"P{n:03d}"; size, price = c["packs"][i % 4]
        prods.append([pid, f"{cat.title()} Sample {i+1}", BR[i % 3], cat, f"89000000{n:05d}"])
        j = lambda v, s: round(max(0, v * random.uniform(1 - s, 1 + s)), 1)
        c = dict(c)   # three recipes per category so the demo shows healthy, OK and think-twice products
        if i % 3 == 0: c.update(kj=1700, sat=2, sug=3, salt=0.8, fib=8, pro=12)    # baked or roasted
        elif i % 3 == 1: c.update(kj=1950, sat=5, sug=3, salt=1.0, fib=4, pro=8)   # regular
        row = [pid, "2026-01-01", round(j(c["kj"], .1)), j(c["sat"], .4), j(c["sug"], .5), j(c["salt"], .3), j(c["fib"], .4), j(c["pro"], .3), 1]
        nut.append(row)
        if n % 5 == 0:  # nutrition got worse: saltier, new snapshot
            nut.append([pid, "2026-06-01", row[2], row[3], row[4], round(row[5] * 1.15, 1), row[6], row[7], 1])
        anc.append([pid, "2026-09-01", price, size, "synthetic"])
nut[3][8] = 0; nut[3][7] = ""  # one incomplete record (missing protein)
def w(f, h, rows):
    with open(f, "w", newline="") as fh: cw = csv.writer(fh, lineterminator="\n"); cw.writerow(h); cw.writerows(rows)
w("products.csv", "product_id,name,brand,category,barcode".split(","), prods)
w("nutrition.csv", "product_id,valid_from,energy_kj,sat_fat_g,sugars_g,salt_g,fibre_g,protein_g,is_complete".split(","), nut)
w("price_anchors.csv", "product_id,date,price_inr,pack_size_g,source".split(","), anc)
