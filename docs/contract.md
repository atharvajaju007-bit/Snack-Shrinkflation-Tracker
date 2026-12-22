# File contracts (version 1, with the changes the team actually uses)

Inputs, all dates `YYYY-MM-DD`:
- `products.csv`: product_id, name, brand, category, barcode
- `nutrition.csv`: product_id, valid_from, energy_kj, sat_fat_g, sugars_g, salt_g, fibre_g, protein_g, is_complete
- `price_history.csv`: product_id, date, price_inr, pack_size_g, source (`real`, `reported`, `openprices`, `unverified`, or `synthetic` for demo rows). Built by `data/build_history.py` from `data/evidence.csv` (plus `data/synthetic_evidence.csv` unless `--real-only`); pack_size_g is in the unit given by `units.csv` (g or ml).
- `evidence.csv` (price source of truth): product_id, date, date_label, price_inr, pack_size, unit, source, region, source_name, source_url, note. Several links in `source_url` are separated by ` | `.
- `labelled_events.csv` (testing only): product_id, date, expected_type, why

Outputs:
- `out/shrink_results.json` (engine_shrink): `{"products": [ ...one entry per product... ], "brand_ranking": {category: [{brand, score}]}}`.
  Each product entry has product_id, pack_now_g, price_now, price_per_100g_now, history[{date, price_per_100g, price_inr, pack_size, source}], events[{type, date, size_before_g, size_after_g, price_before, price_after, unit_before, unit_after, size_change_pct, unit_price_change_pct, severity, confirmed}], price_summary{records, verified_records, first_date, last_date, unit_price_change_pct}, shrink{detected, size_before_g, size_after_g, price_before, price_after, size_change_pct, unit_price_change_pct, date, severity, confirmed} and value_score.
  `shrink` is the biggest shrink in the history (kept from v1); `events` lists every classified change. When no shrink is detected every field inside `shrink` except `detected` is null. For a product with no price record `pack_now_g`, `price_now`, `price_per_100g_now` and `price_summary` are null (not 0) and `history` and `events` are empty. `scripts/publish_web.py` unwraps `products` into the plain array the web page reads.
- `out/health_results.json` (engine_health): one array entry per product with product_id, health_score, label, reasons[{nutrient, value, level}], nutrition_changes[{nutrient, from, to, change_pct}], data_complete, category_rank, category_size.
  Incomplete products get health_score null, label `not_enough_data`, category_rank null.

Changes from the original README contract (agree these in the group chat and keep this file as the record):
1. `shrink_results.json` is an object with a `brand_ranking` section, not a bare array.
2. `engine_shrink` also writes `data_sufficient` and a category-aware `value_score` (null when a product has no price history).
3. `grade` (A to E, Nutri-Score bands on the raw points; null when not enough data) is added to each `health_results.json` entry. The page ranks by grade. `health_score` and `label` stay.
4. `nutrition` (object of the six per-100 g values that were scored; null when not enough data) is added to each `health_results.json` entry so the page can compare against FDA Daily Values and Grade A limits.
5. `data/images.csv` (product_id, image_url) is an optional extra file from `fetch_off.py`. `publish_web.py` copies it to `web/data/`.
6. `label` can be `not_enough_data` in addition to healthy, ok, think_twice.
7. `events`, `price_summary` and the extra `history` fields are added to each `shrink_results.json` entry. Event types: shrinkflation, stealth_shrink, price_hike, price_cut, bigger_pack, resize. Pack size and price per 100 are compared with a 0.5% tolerance. `confirmed` is true only when both records are `real` or `reported`; `openprices` and `unverified` records give confirmed=false.
8. `price_history.csv` no longer carries `synthetic` rows. `evidence.csv` replaces `price_anchors.csv` as the home of hand-logged prices; `price_anchors.csv` now only holds the Open Food Facts label pack size per product. `events_truth.csv` is replaced by `labelled_events.csv`.
9. `web/data/evidence.json` (written by `publish_web.py`) holds the citation behind each record and the label pack size per product.
10. Demo data (16 Nov 2026): `data/synthetic_evidence.csv` has the same columns as `evidence.csv`, every row `source=synthetic`, and only for products with fewer than 2 real records. It is written by `data/make_synthetic_evidence.py` (seeded, so it is the same each run). `build_history.py` merges it into `price_history.csv` unless run with `--real-only`. The engine treats `synthetic` like any unverified source (`confirmed=false`). `validate.py` fails if a synthetic row sits on a product that has real records. `evaluate.py` ignores products with synthetic history. `publish_web.py` adds the synthetic rows to `evidence.json`; the page marks those products as Demo data and has an Include demo data switch. This replaces the point-8 rule that `price_history.csv` carries no `synthetic` rows, for demo builds only; a `--real-only` build still follows point 8.
