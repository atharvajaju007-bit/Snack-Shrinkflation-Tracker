# Real data sources used (collected 12 Nov 2026)

All prices are MRP for the region named, as reported. Every record is in `data/evidence.csv` with its link. Trust: **reported** = dated news or official notice; **unverified** = blog, older secondary article or aggregator list. Dates with a label (for example "c. 1995") are as loosely as the source gives them.

| Product | Trust | What the sources report |
|---|---|---|
| P041 Amul Taaza 1 L (Gujarat) | reported | Re 1 cut 24 Jan 2025 (Rs 54 to 53); Rs 2 hike 1 May 2025 (to 55); Rs 2 hike 14 May 2026 (to 57). Business Today, IANS via Morung Express. |
| P137 Nandini toned milk (Bengaluru) | reported | 26 Jun 2024: Rs 42 for 1,000 ml became Rs 44 for 1,050 ml. 1 Apr 2025: back to 1,000 ml at Rs 46 (extra 50 ml withdrawn, price up). 1 Nov 2026: Rs 54. Deccan Herald, Business Today, News Arena, ETV Bharat, Business Standard. |
| P138 Mother Dairy toned milk (Delhi-NCR) | reported | Rs 58 to 60 on 14 May 2026; Rs 60 to 62 effective 12 Nov 2026. Outlook Money, Business Standard. |
| P139 Verka full cream 500 ml | reported | Rs 34 to 35 on 30 Apr 2025; Rs 35 to 36 on 14 May 2026. The Tribune, Babushahi. |
| P140 to P142 Maggi Rs 7, 10, 15 packs | reported | Nestle India cut packs at the same MRP, reported 1 Jul 2026: 35 to 32 g, 52 to 48 g, 75 to 70 g. Angel One, Free Press Journal. Exact effective date not reported. |
| P143, P144 Maggi Rs 30, 60 packs | unverified | 150 to 140 g and 300 to 280 g in the same cut. Sizes only from the ShrinkRadar aggregator; Angel One says larger packs were resized without numbers. |
| P145 Parle-G Rs 5 pack | reported | 100 g at Rs 4 in 1994; 55 g by 2022, price Rs 4 until 2021 then Rs 5. Outlook Business, 20 Oct 2026. Year-level dates. (A 2022 FactChecker piece says 80 g to 76 g in 2018 at Rs 5, which conflicts, so it is not used.) |
| P146 Parle-G Rs 10 pack | unverified | 140 g to 110 g at the same price since Q4 FY 2021-22. DailyO citing Indian Express; repeated by a 2026 Substack. |
| P147 Haldiram's aloo bhujia Rs 10 | reported | 55 g to 42 g at the same price. Business Standard citing Bloomberg, 18 May 2022. The earlier date is not reported, so it is placed one year before the report and labelled. |
| P148 Lay's Rs 10 pack | unverified | Said to have started at 40 g (1995) and be 30 g c. Nov 2022. A LinkedIn article; in-between sizes are undated and left out. |
| P149 Pepsi Rs 40 PET | reported | 600 ml to 740 ml at the same price, Business Standard 19 Aug 2025 (Coca-Cola made similar moves, sizes not given). The only "bigger pack" case: price per ml fell. |
| P150 Amul Butter 100 g | reported | Rs 62 to 58 on 22 Sep 2025 (GST cut passed on); Rs 66 on 4 Nov 2026. A Rs 58 to 63 step in between is reported as "earlier" but undated, so the 2026 hike shown covers both. PTI, Business Today. |

P137 onward are products with no Open Food Facts entry, added through `data/case_study_products.csv`. Only P041 was already in the catalog.

## Leads that are not records
- Uncle Chipps Rs 20 pouches: BigBasket and Blinkit show weights from 48 g to 53 g, and Open Food Facts has 52 g (P020), but nothing dates the change and the listing titles disagree with each other. Verify with two dated packs.
- Kurkure Rs 10 pack: a Substack says 55 g to 50 g over 3 to 4 years. No date for the post, so it is not a record.
- Cadbury Dairy Milk Rs 10 bar: blogs claim 15 g down to 7 g since 2008; the figures look implausible and are not used.
- Coca-Cola India (Thums Up, Sprite) raised volume at the same price in 2025; sizes not given.

## Looked at and not used
Amazon and Flipkart price-tracker pages (discounted selling price, not MRP). Open Prices could not be queried from the build environment (run `fetch_open_prices.py` yourself).
