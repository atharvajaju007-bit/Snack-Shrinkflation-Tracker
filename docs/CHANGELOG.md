# Changelog: real-data pass (12 Nov 2026)

**Data**
- Price history is now built only from `data/evidence.csv` (14 dated, cited records). The synthetic generator and its fabricated per-product prices and "shrink events" moved to `data/demo/` and are no longer used.
- Added 3 case-study milk products with documented histories (P137 to P139); P041 Amul Taaza gained a real timeline.
- `catalog_fixes.csv` + `apply_catalog_fixes.py`: 22 corrections (e.g. peanut spreads were listed as chocolate, butter chakli as dairy, NIC ice cream as chips, brand fields holding import prefixes, a Chinese-character product name, 9-decimal pack sizes, Amul milk unit g to ml).
- `fetch_open_prices.py` added (tested offline only), `how_to_add_real_prices.md`, `real_data_sources.md`.
- `validate.py` rewritten: every history row must trace to an evidence row with a source.

**Engine**
- Detector now classifies every change (shrinkflation, stealth_shrink, price_hike, price_cut, bigger_pack, resize) instead of one shrink pattern. Before, a price hike on an unchanged pack was never flagged and a shrink with a small price cut was missed; `detect_shrink` also kept the last shrink, not the biggest.
- JSON adds `events`, `price_summary`, and `price_inr`, `pack_size`, `source` on every history point; no history now gives null instead of 0.
- New tests for each event type, multi-event timelines, confirmed rules and the JSON fields.

**Evaluation**
- `evaluate.py` now checks the 10 labelled real events. The old check measured the detector against shrinks its own generator planted (circular). The Nutri-Score agreement check was silently reporting 0/0 because grades in the CSV are lowercase; fixed (now 77 of 102 labels agree).

**Page**
- Timeline plots the real dated records on a time axis (price held until the next record), a pack-size chart, colour-coded events, a "what changed" list in plain language, and a sources panel with the link behind each record.
- Opens on price-tracked products with an All products switch; cards without a price say so instead of showing a made-up one; "Biggest price rise" sort.
- Compare adds price for the same amount, price change since the first record, the changes found, an overlay timeline, and handles g vs ml and missing prices.
- Banner and footer no longer claim synthetic or sample data.

**Not refreshed:** `data/coverage_report.md` and `data/known_issues.md` predate the catalog fixes, so category counts in them are out of date.

# Second pass: more data, category browsing, product page redesign (12 Nov 2026)

**Data**
- 23 more dated records across 11 new case-study products (Maggi Rs 7/10/15/30/60, Parle-G Rs 5 and Rs 10, Haldiram's aloo bhujia, Lay's Rs 10, Pepsi Rs 40 PET, Amul Butter 100 g). Now 15 products have a timeline and 10 show shrinkflation.
- New evidence tier `unverified` for blog and aggregator sources (shown as Unverified, events called "possible"), and an optional `date_label` column for loose dates such as "c. 1995" or "before Jul 2026".
- Finer categories by product type (chips, namkeen, biscuits, instant noodles, chocolate, ice cream, dairy, drinks, spreads, cereal, cooking, protein bars, protein powder) replace the old catch-all "other".
- `labelled_events.csv` grew from 10 to 22 events.

**Page**
- Category-first browsing with chips and per-category sections; health grade is no longer the default sort or a badge on the photo.
- "Shrinkflation spotted" strip on the home page.
- Product page rebuilt for reading: verdict sentence, stat tiles, then-and-now bars, a chart with a price/pack-size switch, a vertical "what changed" timeline, a sources table with trust labels, nutrition in a collapsed section, and one-click comparison with similar products.
- Compare now leads with price and shrinkflation, health second.

# Third pass: landing page and page structure (16 Nov 2026)

**Page** (`web/index.html` only, no data or engine changes)
- New landing page on `#`: search box with quick brand links, counts (products, with price history, shrinks found, categories), how it works, browse by category, what the labels mean, about the data. Counts are computed from the data.
- Product list moved to `#browse` and now starts with a "Products" heading; the Categories chips and each category section have a sub heading.
- Removed the "Shrinkflation spotted" strip from the list page.
- Product page: a one-line summary under the title and a sub heading under every section (Key numbers, then and now, Over time, What changed, Where this data comes from, Health, Compare with other).
- Fixed an empty dark bar that showed at the bottom of every page (the hidden compare bar was still displayed).

**Demo data** (same pass)
- `data/make_synthetic_evidence.py` writes `data/synthetic_evidence.csv`: 346 seeded, made-up records (2 to 4 per product, 2016 to 2026) for the 129 products that have no real timeline, so every product now shows a timeline. They use `source=synthetic`, are never called confirmed, and are kept out of `evidence.csv`.
- `build_history.py` merges them unless run with `--real-only`; `validate.py` checks they never sit on a product with real records; `evaluate.py` skips them (the 22 labelled real events still all match); `publish_web.py` adds them to `evidence.json`. `make data HISTORY_FLAGS=--real-only` and `run_all.ps1 -RealOnly` leave them out.
- Page: Demo data tag on cards and product pages, a note above the verdict, a Demo label in the timeline and the sources table, an Include demo data switch on the product list, real products listed before demo ones, and the landing page counts real and demo products separately.
- No engine code changed.

