# File contracts (version 1, with the changes the team actually uses)

Inputs, all dates `YYYY-MM-DD`:
- `products.csv`: product_id, name, brand, category, barcode
- `nutrition.csv`: product_id, valid_from, energy_kj, sat_fat_g, sugars_g, salt_g, fibre_g, protein_g, is_complete
- `price_history.csv`: product_id, date, price_inr, pack_size_g, source (`real` or `synthetic`)
- `events_truth.csv` (testing only): product_id, date, type, size_change_pct

Outputs:
- `out/shrink_results.json` (engine_shrink): `{"products": [ ...one entry per product... ], "brand_ranking": {category: [{brand, score}]}}`.
  Each product entry has product_id, pack_now_g, price_now, price_per_100g_now, history[{date, price_per_100g}], shrink{detected, size_before_g, size_after_g, price_before, price_after, size_change_pct, unit_price_change_pct, date, severity, confirmed} and value_score.
  When no shrink is detected every field inside `shrink` except `detected` is null. `scripts/publish_web.py` unwraps `products` into the plain array the web page reads.
- `out/health_results.json` (engine_health): one array entry per product with product_id, health_score, label, reasons[{nutrient, value, level}], nutrition_changes[{nutrient, from, to, change_pct}], data_complete, category_rank, category_size.
  Incomplete products get health_score null, label `not_enough_data`, category_rank null.

Changes from the original README contract (agree these in the group chat and keep this file as the record):
1. `shrink_results.json` is an object with a `brand_ranking` section, not a bare array.
2. `engine_shrink` also writes `data_sufficient` and a category-aware `value_score` (null when a product has no price history).
3. `grade` (A to E, Nutri-Score bands on the raw points; null when not enough data) is added to each `health_results.json` entry. The page ranks by grade. `health_score` and `label` stay.
4. `nutrition` (object of the six per-100 g values that were scored; null when not enough data) is added to each `health_results.json` entry so the page can compare against FDA Daily Values and Grade A limits.
5. `data/images.csv` (product_id, image_url) is an optional extra file from `fetch_off.py`. `publish_web.py` copies it to `web/data/`.
6. `label` can be `not_enough_data` in addition to healthy, ok, think_twice.
