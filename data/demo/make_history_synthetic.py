"""DEMO ONLY. The page and engines no longer use this. Output goes to data/demo/, never to data/price_history.csv.
Builds 12 monthly price/size records per product around anchors. Fixed seed.
~35% of products get a shrink event (size drops 5-20%, price stays flat) -> events_truth.csv."""
import csv, random, statistics, sys, hashlib, datetime
random.seed(7)
DEMO_MODE = "--demo-prices" in sys.argv
def month_start(anchor, back):
    y, m = int(anchor[:4]), int(anchor[5:7]) - back
    while m < 1: m += 12; y -= 1
    return f"{y}-{m:02d}-01"
import statistics, sys
cat = {r["product_id"]: r["category"] for r in csv.DictReader(open("products.csv", encoding="utf-8"))}
rows = list(csv.DictReader(open("price_anchors.csv", encoding="utf-8")))
done = [r for r in rows if r.get("price_inr", "").strip()]
if not done and not DEMO_MODE: sys.exit("No prices in price_anchors.csv. Fill price_inr, date, source=real for ~20 products first.")

# ASSUMPTION, demo only, replace with hand-logged real prices
DEMO_RANGES = {
    "chips": (30, 45), "namkeen": (25, 40), "drinks": (4, 15),
    "ice cream": (25, 60), "dairy": (8, 45), "chocolate": (45, 110),
    "protein bars": (70, 250), "protein powder": (200, 450), "other": (15, 40)
}

if DEMO_MODE:
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    for r in rows:
        if not r.get("price_inr", "").strip():
            c = cat[r["product_id"]]
            low, high = DEMO_RANGES.get(c, (15, 40))
            h = int(hashlib.md5(r["barcode"].encode()).hexdigest(), 16)
            per_100 = low + (h % (high - low + 1))
            price = max(1, round(per_100 * float(r["pack_size_g"]) / 100))
            r.update(price_inr=price, date=today_str, source="synthetic")
else:
    pp = lambda r: float(r["price_inr"]) / float(r["pack_size_g"]) * 100
    med = {c: statistics.median(pp(r) for r in done if cat[r["product_id"]] == c) for c in {cat[r["product_id"]] for r in done}}
    allmed, last = statistics.median(pp(r) for r in done), max(r["date"] for r in done)
    for r in rows:
        if not r["price_inr"].strip():
            r.update(price_inr=max(1, round(med.get(cat[r["product_id"]], allmed) * float(r["pack_size_g"]) / 100)), date=last, source="synthetic")

anchors = {r["product_id"]: r for r in rows}
hist, truth = [], []
SHRINK_SHARE = 0.35  # demo only; deliberately high so the detector is exercised; real shrinkflation affects a minority of products
for pid, a in anchors.items():
    price, size = float(a["price_inr"]), float(a["pack_size_g"])
    shrink = random.random() < SHRINK_SHARE
    k = random.randint(2, 9) if shrink else None   # months back: event happened k months ago
    pct = random.choice([5, 10, 15, 20]) if shrink else 0
    old_size = round(size / (1 - pct / 100)) if shrink else size
    for m in range(12):  # m=0 is the anchor month (newest)
        if shrink: p, s = price, (size if m < k else old_size)
        else: p, s = max(1, round(price * (1 - 0.006 * m))), size
        src = a["source"] if m == 0 else "synthetic"
        hist.append([pid, month_start(a["date"], m), int(p), s, src])
    if shrink:
        truth.append([pid, month_start(a["date"], k - 1), "shrink", round((size - old_size) / old_size * 100, 1)])
hist.sort(key=lambda r: (r[0], r[1]))
for f, h, rows in [("demo/price_history_demo.csv", "product_id,date,price_inr,pack_size_g,source", hist),
                   ("demo/events_truth_demo.csv", "product_id,date,type,size_change_pct", truth)]:
    with open(f, "w", newline="") as fh: cw = csv.writer(fh, lineterminator="\n"); cw.writerow(h.split(",")); cw.writerows(rows)
print(len(hist), "history rows,", len(truth), "shrink events")
if DEMO_MODE:
    print("Price-based results are placeholders until real prices are logged.")
