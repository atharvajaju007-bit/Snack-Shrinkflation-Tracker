"""Pulls crowdsourced prices from Open Food Facts "Open Prices" for every barcode in products.csv.
Run on a machine with internet, from the data/ folder:
    python fetch_open_prices.py                    # writes open_prices_raw.csv so you can look at what exists
    python fetch_open_prices.py --append-evidence  # also adds INR prices to evidence.csv as source=openprices
    python build_history.py                        # then rebuild price_history.csv

Notes
- Open Prices has a price and a date per entry but not the pack size at that time. Rows are added with the CURRENT Open Food Facts
  pack size, source=openprices, and the engine therefore never calls a shrink "confirmed" from them. Check the proof photo
  before you rely on one.
- Coverage for Indian barcodes is unknown until you run this. If it returns little, use the pack-photo method in docs/how_to_add_real_prices.md.
- This script was written from the Open Prices API documentation and tested offline with a stub; it has not been run against the live API."""
import csv, json, sys, time, urllib.parse, urllib.request
API = "https://prices.openfoodfacts.org/api/v1/prices"

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FODS-shrinkflation-student-project"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

def prices_for(barcode, fetch=fetch_json):
    """All INR price entries for one barcode, newest first."""
    out, page = [], 1
    while True:
        url = f"{API}?{urllib.parse.urlencode({'product_code': barcode, 'currency': 'INR', 'size': 100, 'page': page, 'order_by': '-date'})}"
        data = fetch(url)
        out += [x for x in data.get("items", []) if x.get("currency", "INR") == "INR" and x.get("price") and x.get("date")]
        if page >= int(data.get("pages", 1) or 1): return out, url
        page += 1

def rd(f):
    with open(f, newline="", encoding="utf-8") as fh: return list(csv.DictReader(fh))

def main(fetch=fetch_json, pause=0.5):
    prods = [p for p in rd("products.csv") if p["barcode"].strip()]
    pack = {r["product_id"]: r["pack_size_g"] for r in rd("price_anchors.csv")}
    unit = {r["product_id"]: r["unit"] for r in rd("units.csv")}
    have = {(r["product_id"], r["date"]) for r in rd("evidence.csv")}
    raw, new_ev = [], []
    for p in prods:
        try: items, url = prices_for(p["barcode"], fetch)
        except Exception as e: print(f"{p['product_id']} {p['barcode']}: {e}"); continue
        by_date = {}
        for x in items: by_date.setdefault(x["date"][:10], x)       # newest entry wins per day
        for d, x in sorted(by_date.items()):
            raw.append([p["product_id"], p["barcode"], d, x["price"], x.get("currency", "INR"), x.get("id", ""), x.get("proof_id", ""), x.get("location_id", "")])
            if (p["product_id"], d) not in have and p["product_id"] in pack:
                new_ev.append({"product_id": p["product_id"], "date": d, "date_label": "", "price_inr": f"{float(x['price']):g}", "pack_size": pack[p["product_id"]],
                               "unit": unit[p["product_id"]], "source": "openprices", "region": "India (crowdsourced)", "source_name": "Open Food Facts Open Prices",
                               "source_url": url, "note": "Price from Open Prices; pack size assumed from the Open Food Facts label. Check the proof photo."})
        time.sleep(pause)
    with open("open_prices_raw.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\r\n"); w.writerow(["product_id", "barcode", "date", "price_inr", "currency", "price_id", "proof_id", "location_id"]); w.writerows(raw)
    print(f"{len(raw)} dated INR prices for {len({r[0] for r in raw})} of {len(prods)} barcodes -> open_prices_raw.csv")
    if "--append-evidence" in sys.argv and new_ev:
        with open("evidence.csv", newline="", encoding="utf-8") as fh: header = next(csv.reader(fh))
        with open("evidence.csv", "a", newline="", encoding="utf-8") as fh: csv.DictWriter(fh, fieldnames=header, lineterminator="\r\n", extrasaction="ignore").writerows(new_ev)
        print(f"{len(new_ev)} rows appended to evidence.csv. Run: python build_history.py")
    return raw, new_ev

if __name__ == "__main__": main()
