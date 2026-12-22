"""Builds data/price_history.csv from data/evidence.csv, the only source of price and pack-size records.
Every row must be a dated record backed by a source: a news report, an official notice, a pack or receipt the team photographed,
or an Open Food Facts Open Prices entry. Nothing is generated or filled in.

  source = real         a pack, shelf tag or receipt checked by the team (keep the photo; put its file name in source_url)
  source = reported     a dated news report or official notice (source_url is required)
  source = openprices   a crowdsourced Open Prices entry; the pack size is assumed from the Open Food Facts label
  source = unverified   a blog, aggregator list or other secondary source that quotes before/after numbers; kept because it is
                        useful, shown as "unverified" on the page
  The engine only calls a shrink "confirmed" when both records are real or reported.
  date_label (optional) is the date as the source gives it ("c. 1995", "before Jul 2026"); date is then a sortable stand-in.

  source = synthetic    DEMO ONLY. Made-up rows from synthetic_evidence.csv (written by make_synthetic_evidence.py), added for products with no real
                        timeline. Never confirmed, shown as "Demo data" on the page. Leave them out with:  python build_history.py --real-only

Run from the data/ folder:  python build_history.py [--real-only]"""
import csv, datetime, os, sys
ALLOWED = {"real", "reported", "openprices", "unverified", "synthetic"}
REAL_ONLY = "--real-only" in sys.argv
def rd(f):
    with open(f, newline="", encoding="utf-8") as fh: return list(csv.DictReader(fh))
prods = {r["product_id"] for r in rd("products.csv")}
units = {r["product_id"]: r["unit"] for r in rd("units.csv")}
errors, out, seen = [], [], set()
rows = [("evidence.csv", n, r) for n, r in enumerate(rd("evidence.csv"), start=2)]
if not REAL_ONLY and os.path.exists("synthetic_evidence.csv"):
    rows += [("synthetic_evidence.csv", n, r) for n, r in enumerate(rd("synthetic_evidence.csv"), start=2)]
for fname, n, r in rows:
    tag = f"{fname} line {n} ({r.get('product_id')} {r.get('date')})"
    if (fname == "evidence.csv") == (r["source"] == "synthetic"): errors.append(f"{tag}: synthetic rows belong in synthetic_evidence.csv only, and real evidence must not use source=synthetic")
    try:
        datetime.date.fromisoformat(r["date"]); price, size = float(r["price_inr"]), float(r["pack_size"])
    except Exception: errors.append(f"{tag}: bad date, price or pack_size"); continue
    if r["product_id"] not in prods: errors.append(f"{tag}: unknown product_id")
    if price <= 0 or size <= 0: errors.append(f"{tag}: price and pack_size must be positive")
    if r["source"] not in ALLOWED: errors.append(f"{tag}: source must be one of {sorted(ALLOWED)}")
    if r["source"] in ("reported", "real", "unverified") and not r["source_url"].strip(): errors.append(f"{tag}: source_url is required (link for reported, photo file name for real)")
    if r["unit"] != units.get(r["product_id"]): errors.append(f"{tag}: unit {r['unit']!r} differs from units.csv ({units.get(r['product_id'])!r})")
    if (r["product_id"], r["date"]) in seen: errors.append(f"{tag}: two records on the same date")
    seen.add((r["product_id"], r["date"]))
    out.append((r["product_id"], r["date"], f"{price:g}", f"{size:g}", r["source"]))
if errors:
    print("\n".join(errors)); sys.exit(1)
out.sort()
with open("price_history.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\r\n"); w.writerow(["product_id", "date", "price_inr", "pack_size_g", "source"]); w.writerows(out)
per = {}
for r in out: per[r[0]] = per.get(r[0], 0) + 1
tracked = sum(1 for c in per.values() if c >= 2)
demo = len({r[0] for r in out if r[4] == "synthetic"})
print(f"price_history.csv: {len(out)} dated records for {len(per)} products ({tracked} with 2+ records, so a timeline) from evidence.csv" + (f" + synthetic_evidence.csv ({demo} products are DEMO data)" if demo else ""))
