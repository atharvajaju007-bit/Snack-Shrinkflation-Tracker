# Shrinkflation and Nutrition Checker

Course project for Fundamentals of Data Structures (C++17). A shopper searches a snack category and gets, for every product, a plain-language report: how healthy it is and why, whether the pack quietly shrank, and how price per 100 g moved.

```
data/*.csv -> engine_shrink (C++) -> out/shrink_results.json --\
           -> engine_health (C++) -> out/health_results.json ---+-> web/ page -> report
```

## Run it (needs g++ with C++17, make, Python 3)
Linux or macOS: make run. Windows: .\run_all.ps1 -Task all
```
make data          # apply catalog fixes, build price_history.csv from evidence.csv, validate everything
make test          # unit tests for both engines
make run           # data + build + run both engines + publish JSON to web/
make eval          # check detected events against the hand-labelled real events (and Nutri-Score agreement)
make serve         # open http://localhost:8000
```
**Where the numbers come from.** Nutrition, brands, barcodes, photos and label pack sizes come from Open Food Facts (`fetch_off.py`).
Price and pack-size history comes only from `data/evidence.csv`: one row per dated record, each with a source link (news report, official notice, a pack the team photographed, an Open Prices entry, or an `unverified` secondary source). `build_history.py` turns that file into `price_history.csv`. Nothing in `evidence.csv` is generated or filled in. To add data, see `docs/how_to_add_real_prices.md`; sources used so far are in `docs/real_data_sources.md`.

**Demo data.** So every product can show a timeline, `data/make_synthetic_evidence.py` writes `data/synthetic_evidence.csv`: made-up, seeded records (`source = synthetic`) for the products that have no real timeline. They are kept in their own file, never mixed into `evidence.csv`, never called "confirmed", tagged **Demo data** on the page, and skipped by `make eval`. `make data` includes them; `make data HISTORY_FLAGS=--real-only` (Windows: `.\run_all.ps1 -Task all -RealOnly`) leaves them out, and the page has an "Include demo data" switch. Do not quote demo events as findings.

## The page
Opens on a **landing page** (search box, a few counts, how it works, browse by category, what the labels mean, about the data). **Products** (`#browse`) has the category chips (chips, namkeen, biscuits, instant noodles, chocolate, dairy, drinks, spreads and so on). Products are grouped by what they are, not by health grade; "Only products with price history" and a sort menu sit above the list. Each product page reads top to bottom, with a short sub heading under every section: a one-sentence verdict, three stat tiles (latest price, price per 100, pack size then and now), a then-and-now bar for the pack, a chart you can switch between price per 100 and pack size, a plain-language "what changed" timeline, a table of every record with its source and trust label, nutrition in a collapsed section (secondary), and one-click comparison with other products of the same kind. Tick Compare on two cards for a side-by-side that puts price and shrinkflation first and health second, with a "price for the same amount" row and an overlay chart.

## What the shrink engine detects
For every pair of consecutive dated records it compares pack size and price per 100 g/ml and labels the change:

| Type | Meaning |
|---|---|
| shrinkflation | pack got smaller, price same or higher |
| stealth_shrink | pack got smaller, price fell by less than the pack did (e.g. 100 g at 20 to 90 g at 19) |
| price_hike | price per 100 rose and the pack did not shrink (the "same amount, higher price" case) |
| price_cut | price per 100 fell without a bigger pack |
| bigger_pack | pack got bigger and price per 100 fell |
| resize | pack size changed, price per 100 about the same (within 0.5%) |

An event is **confirmed** only when both records are `real` or `reported`. A record from Open Prices (pack size assumed) or an `unverified` source (blog, aggregator list) gives "possibly", and the page labels it Unverified. Dates the source gives loosely ("c. 1995", "before Jul 2026") are kept as a label next to a sortable stand-in date.

## Layout
`data/` scripts and CSVs (Member 1; `evidence.csv` is the price source of truth, `demo/` is the old synthetic generator) | `engine_shrink/` (Member 2) | `engine_health/` (Member 3) | `web/` page (Member 1) | `out/` engine output | `docs/` contract, data dictionary, references, India note | `scripts/publish_web.py` glue.

## Honest limits
- Only products with 2+ dated **real** records have a real timeline: 15 of 144 today (5 Maggi packs, 2 Parle-G packs, Haldiram's aloo bhujia, Lay's, Pepsi, Amul butter, Amul Taaza, and three milks). Most of these are packs added as case studies because their histories are documented; the other 129 products have only demo timelines (see Demo data above) unless you add real records. Adding more is a data-collection job (docs/how_to_add_real_prices.md).
- Trust varies. `reported` records come from dated news or official notices. `unverified` records (Lay's, Parle-G Rs 10, Maggi Rs 30 and Rs 60) come from a blog, an older secondary article or an aggregator list; the page labels them and calls their events "possible". Some dates are year-level or approximate and carry a label.
- Prices are the MRP in the region named on each record; a shop or app may differ. Marketplace price trackers were not used (they show discounted selling prices).
- `make eval` checks the detector on 22 labelled events taken from what the cited reports say happened; it is a check on a small set, not an accuracy figure for the market.
- Case-study products are not Open Food Facts items, so they have no nutrition grade or photo.
- The page and engines never judge taste and do not scrape retailers. Data provided by Open Food Facts contributors (ODbL), photos by contributors (CC BY-SA).

## Team
- **Member 1** (`data/`, `web/`): `[Member 1 Name]`
- **Member 2** (`engine_shrink/`): `[Member 2 Name]`
- **Member 3** (`engine_health/`): `[Member 3 Name]`

## Screenshots
TODO: Add screenshots of the landing page, product detail timeline, and side-by-side comparison view.
