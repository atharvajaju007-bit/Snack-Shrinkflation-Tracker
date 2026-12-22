# Data dictionary

| File | Column | Meaning |
|---|---|---|
| products.csv | product_id | Unique id, P001 style. Joins every file. |
| | name, brand, category | Display text. Category is what the shopper searches (chips, namkeen, snacks). |
| | barcode | Open Food Facts code. Fake `890...` numbers in placeholder data. |
| nutrition.csv | valid_from | Date this nutrition snapshot applies from. More than one row per product means the recipe changed. |
| | energy_kj, sat_fat_g, sugars_g, salt_g, fibre_g, protein_g | Per 100 g. Empty means missing. |
| | is_complete | 1 if all six values are present, else 0. |
| price_history.csv | date, price_inr, pack_size_g | Price in rupees and pack size (g or ml, see units.csv) on that date. Built from evidence.csv, never edited by hand. |
| | source | `real` = pack, shelf tag or receipt the team checked; `reported` = dated news report or official notice; `openprices` = crowdsourced Open Prices entry (pack size assumed from the label); `unverified` = blog, aggregator or other secondary source; `synthetic` = made-up demo row from synthetic_evidence.csv (never real, never confirmed). |
| evidence.csv | date_label | Optional date as the source words it ("c. 1995"); `date` is then a sortable stand-in. |
| evidence.csv | all columns | One row per dated record with region, source name, link (or photo file name for `real`) and a note. The only place prices are entered. |
| price_anchors.csv | pack_size_g | Pack size printed on the label (Open Food Facts). Price columns are unused. |
| units.csv | unit | g or ml. Price per 100 means per 100 of this unit. |
| catalog_fixes.csv | field, new_value, reason | Corrections applied by apply_catalog_fixes.py (category, brand, name, unit, pack size). |
| case_study_products.csv | all columns | Products with a documented price history that are not on Open Food Facts (no barcode). |
| off_nutriscore.csv | grade | Open Food Facts Nutri-Score letter, used only by evaluate.py. |
| labelled_events.csv | expected_type, why | A change that a cited report says happened, used by evaluate.py to check the detector. |

Rules: price per 100 g = price_inr / pack_size_g x 100. Rows with a non-positive price or size are skipped. Two records for one product on the same date are rejected by build_history.py.
| synthetic_evidence.csv | all columns | Same columns as evidence.csv, every row `source=synthetic`. Demo records for products with no real timeline, written by make_synthetic_evidence.py. Not real prices. |
