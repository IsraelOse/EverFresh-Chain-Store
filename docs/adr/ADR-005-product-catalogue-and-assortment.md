# ADR-005: Product catalogue from real prices, with a range per store format

- **Status:** Proposed
- **Date:** 2026-12-31

## Context

EverFresh needs products and prices for `dim_product`, `fct_price_history` and the sales simulator. Invented prices would make the pricing questions (FIN-2, MKT-2) meaningless. The stores opened from 2021, but public item-level prices only start in 2024.

## Decision

1. **Source.** Use Project Hammer, a public dataset of Canadian grocery website prices, instead of scraping a retailer. It already holds daily history, which a scrape started today could not recover.
2. **Food** comes from No Frills: 23,231 products with a category. Another 2,081 had no category and are left out.
3. **Non-food** comes from Voila (2,420 products), because the No Frills extract is almost all food. Voila prices are multiplied by 0.80.
4. **All categorised products are used.** Storage depends on the number of baskets, not the number of products.
5. **`dim_product.price_source`** records where each price came from: `hammer_primary` (No Frills) or `hammer_fill` (Voila). The chains are named here and not in the database, because EverFresh is a fictional company and would not hold competitor names in its product table.
6. **Range per store format.** Full stores carry 100% of products, Compact 65% and Express 40%, applied inside every subcategory. Ranges are nested. A new table, `store_product`, records this. Alcohol and apparel are sold in Full stores only.
7. **Opening dates stay as they are, and history is split at 15 July 2024.**

| Period | Prices | Sales detail |
|---|---|---|
| Store opening to 14 July 2024 | Estimated backwards from real prices with StatCan CPI, flagged `is_estimated` | Daily totals per store and subcategory |
| From 15 July 2024 | Observed prices | Every basket and basket line |

## Evidence

- **Price factor 0.80:** the median price ratio of No Frills to Voila was 0.80 on 1,326 food products matched by name and size, and 0.80 on 713 matched by barcode.
- **Split date:** the No Frills data holds about 300 products before 11 June 2024 and about 10,000 after it.

## Alternatives considered

| Option | Why not chosen |
|---|---|
| Scrape nofrills.ca | No price history, and permission could not be confirmed |
| Move opening dates to 2024 | Breaks the revenue plan and the new-store ramp |
| Simulate every basket back to 2021 | About 127 million lines instead of 76 million, and no charter question needs them |
| Invent non-food products | Real ones were available in the same dataset |
| Drop the non-food departments | Changes the charter and removes part of a normal grocery basket |

## Consequences

**Easier**

- Price questions run on real price levels and real promotions.
- One command rebuilds the catalogue, and product IDs stay the same between runs.

**Harder or risky**

- **Non-food prices do not move.** Voila's non-food was recorded for only four weeks, from 12 February to 11 March 2025. Those products keep their last price (`price_basis` = carried forward) until CPI is applied. Non-food promotions have to be simulated.
- **The 0.80 factor is measured on food** and assumed for non-food.
- **Categories come from keyword rules.** About 1 in 6 may be wrong, so the best sellers are checked by hand.
- **One location.** Prices are from one Toronto neighbourhood. Differences between stores are simulated.
- **No stated licence.** The data stays in `Data/staging/`, which git ignores. It is not published in this repository.
- **Express at 40%** is about 7,000 products in 4,000 sq ft, which is high for a store that size.

## Reversal triggers

1. The dataset is withdrawn or its owner sets terms that rule out this use.
2. The hand check finds more than 1 in 10 best sellers in the wrong category after correction.
3. Simulated Express sales are spread so thin that forecasts by subcategory fail the INV-2 bar.
