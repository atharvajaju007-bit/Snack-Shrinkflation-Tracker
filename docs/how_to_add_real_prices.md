# How to add real price and pack-size records

Everything the timeline shows comes from `data/evidence.csv`. One row = one dated record. Then run `make run` (or `.\run_all.ps1 -Task all`).

Columns: `product_id, date, price_inr, pack_size, unit, source, region, source_name, source_url, note`
- `date` is YYYY-MM-DD, the date the price and pack were in force.
- `pack_size` and `unit` (g or ml) must match `units.csv`.
- A product needs **two or more** records, on different dates, before the page can say anything about it.

Columns also include `date_label` (optional): how the source words the date, for example `c. 1995` or `before Jul 2026`. `date` must still be a full ISO date; use the nearest sensible stand-in.

`source` is one of `real` (you checked a pack or shelf), `reported` (dated news or official notice), `openprices`, or `unverified` (a blog, forum post or aggregator list that quotes before and after numbers). Unverified records are welcome when nothing better exists: the page labels them and calls their events "possible".

## Four ways to get records
1. **Pack photos (best for snacks).** Every pack prints the net quantity, the MRP and a packing or manufacturing date. Photograph the same product from two different batches (an older one from a kirana shop, a pantry or an older delivery, and a new one). Each photo is one dated record: date = packing date, price = printed MRP, pack_size = net quantity. Use `source=real` and put the photo file name in `source_url` (keep photos in a shared folder). This is the only method that can catch a snack shrinking at the same MRP.
2. **Dated news or official notices.** Price revisions of milk, soft drinks and packaged foods are reported with the old and new price and an effective date. Use `source=reported`, paste the link, and write the region. Record the price before the change on the day before it took effect, and the new price on the effective date.
3. **Open Prices.** `python fetch_open_prices.py` (from `data/`) lists crowdsourced Indian prices for every barcode in the catalog and saves them to `open_prices_raw.csv`. `--append-evidence` adds them to evidence.csv as `source=openprices`. These carry no pack size at the time, so they can show price hikes but never a "confirmed" shrink. Not yet run against the live service.
4. **Weekly log.** Note the shelf price and pack size of the products you care about from the same shop each week. Use `source=real`. It takes weeks before a change shows up, so start early.

## Rules the build enforces
`build_history.py` rejects a row with an unknown product, a non-positive price or size, two records on one date, a unit that differs from `units.csv`, or `reported`/`real` without a source. It never fills in or estimates anything.

## Not used on purpose
Amazon and Flipkart price-tracker pages show the discounted selling price, not the MRP, so a sale looks like a price change. Do not copy those into evidence.csv.

## Demo records
Products without real records show a **Demo data** timeline made from `data/synthetic_evidence.csv` (see `data/make_synthetic_evidence.py`). When you add two or more real rows for a product to `evidence.csv`, the generator skips that product the next time you build, so the demo records disappear and the real timeline replaces them. `build_history.py --real-only` builds without any demo rows.
