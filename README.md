# Shrinkflation and Nutrition Checker

Course project for Fundamentals of Data Structures (C++17). A shopper searches a snack category and gets, for every product, a plain-language report: how healthy it is and why, whether the pack quietly shrank, and how price per 100 g moved.

```
data/*.csv -> engine_shrink (C++) -> out/shrink_results.json --\
           -> engine_health (C++) -> out/health_results.json ---+-> web/ page -> report
```

## Run it (needs g++ with C++17, make, Python 3)
```
make sample-data   # placeholder products and synthetic history (fictional brands)
make test          # unit tests for both engines
make run           # build, run both engines, publish JSON to web/
make eval          # shrink precision/recall (and Nutri-Score agreement on real data)
make serve         # open http://localhost:8000 (search box starts on "Chips")
```
Real data: `cd data && python3 fetch_off.py --target 60`, fill prices in `price_anchors.csv` (source=real), then `python3 make_history.py && python3 validate.py && cd .. && make run`.

## The page
Search shows product cards with a photo and an A to E grade (A = healthiest). Click a card for the full report: grade scale, why that grade, shrinkflation and nutrition alerts, price per 100 g chart, and a link that searches Blinkit. Photos need real data from `fetch_off.py`; placeholder data shows an emoji instead.

Each report has labelled sections: Why this grade, Compared with a healthy benchmark (toggle: FDA daily value or Grade A limit), Shrinkflation check, Price per 100 g, Nutrition changes. Tick Compare on two cards to see them side by side with a verdict.

## Layout
`data/` scripts and CSVs (Member 1) | `engine_shrink/` (Member 2) | `engine_health/` (Member 3) | `web/` page (Member 1) | `out/` engine output | `docs/` contract, data dictionary, references, India note | `scripts/publish_web.py` glue.

## Honest limits
- Price history is synthetic, built around a few hand-logged real prices. The page says so.
- Shipped data is placeholder (fictional brands). Real Open Food Facts data needs `fetch_off.py` on a machine with internet.
- A shrink is "confirmed" only when both dated records are `real`; otherwise the page says "possibly smaller".
- The page and engines never judge taste and do not scrape retailers.
