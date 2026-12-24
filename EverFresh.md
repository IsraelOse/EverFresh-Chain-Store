**EVERFRESH GROCERY CHAIN**



EverFresh is a grocery store located in Southern Ontario with multiple retail outlets in (Hamilton = 3, Kitchener = 2, London = 3, St. Catharine = 2, Niagara = 1)

![img.png](img.png)

Our Goal

EverFresh would match and compete on local prices of stores within 100km radius 

To make our decision for this project, i considered the three following questions:
 1.What is the average basket value of of a canadian shopper? 
2. 

---

# Project charter (GRC-1), in progress

Updated 2026-12-24. EverFresh is a fictional company and its internal data is simulated.

## 1. Approved decisions

### Footprint

- 11 stores in one corridor, from Niagara Falls to London.
- One corridor keeps a single distribution centre credible, and gives each store its own weather and fuel market.

### Store master (becomes dim_store)

| store_id | Store | Format | Opened | Sq ft | legacy_store_id |
|---|---|---|---|---|---|
| EF-001 | St. Catharines (Fairview Mall) | Full | 2021-07-09 | 35,000 | EF-001 |
| EF-002 | St. Catharines (Pen Centre) | Compact | 2024-05-24 | 15,000 | EF-002 |
| EF-003 | Niagara (Niagara Falls) | Full | 2021-03-21 | 35,000 | EF-003 |
| EF-004 | Hamilton (Lime Ridge) | Full | 2024-10-30 | 35,000 | EF-010 |
| EF-005 | Hamilton (Downtown / Jackson Square) | Express | 2025-07-17 | 4,000 | EF-011 |
| EF-006 | Hamilton (Stoney Creek) | Compact | 2025-05-01 | 15,000 | EF-012 |
| EF-007 | Kitchener (Fairview Park) | Compact | 2021-01-29 | 15,000 | EF-013 |
| EF-008 | Kitchener (Downtown / King St) | Full | 2025-03-07 | 35,000 | EF-014 |
| EF-009 | London (White Oaks) | Full | 2023-01-21 | 35,000 | EF-015 |
| EF-010 | London (Masonville) | Compact | 2021-02-18 | 15,000 | EF-016 |
| EF-011 | London (Downtown / Wellington) | Express | 2024-09-10 | 4,000 | EF-017 |

- Square footage is an assumption, set at the midpoint of each format's range.
- EF-010 and EF-011 meant different stores in the earlier ID set. Any file built on the old IDs must go through the crosswalk, never a direct join.

### Revenue, fiscal 2026

| Format | Stores | Basket | Baskets per day | Revenue per store per year | Format revenue |
|---|---|---|---|---|---|
| Full | 5 | $60.00 | 1,200 | $26,280,000 | $131,400,000 |
| Compact | 4 | $32.50 | 650 | $7,710,625 | $30,842,500 |
| Express | 2 | $16.00 | 350 | $2,044,000 | $4,088,000 |
| Total | 11 | $49.00 avg | 9,300 | | $166,330,500 |

Fiscal 2026 is the first full year with all 11 stores open. Earlier years use real opening dates:

| Fiscal year | Stores open by 31 Dec | Store-days | Revenue |
|---|---|---|---|
| 2021 | 4 | 1,116 | $47,079,750 |
| 2022 | 4 | 1,460 | $67,981,250 |
| 2023 | 5 | 1,805 | $92,821,250 |
| 2024 | 8 | 2,228 | $104,378,050 |
| 2025 | 11 | 3,633 | $158,012,300 |
| 2026 | 11 | 4,015 | $166,330,500 |

Store-days are counted inclusive of the opening day. Full working is in `Claude outputs/EverFresh_Revenue_Buildup_v2.pdf`.

### Distribution centre

- West Hamilton / Ancaster, on the Hwy 403 and QEW corridor.
- Based on the volume-weighted demand centroid at 43.2016, -79.9628.

### Out of scope so far

- Self-checkout. It sits in the backlog as GRC-8.

## 2. Inventory business questions

### INV-1: Where are we losing stock?

Status: accepted, with one wording change open (see section 3).

- **Question:** Over the last 13 weeks, which store and subcategory combinations lost the most to shrink, in dollars and as a % of sales, split into known shrink (spoilage, damage, written-off returns) and unknown shrink (theft and count errors)?
- **Tag:** Descriptive
- **Owner:** Inventory Manager (known shrink); Loss Prevention lead (unknown shrink)
- **Decision:** Which subcategories and stores get reviewed first: ordering rules for high known shrink, security measures for high unknown shrink
- **Grain:** store x subcategory x week, rolling 13 weeks, refreshed weekly
- **Data:** fct_sales, shrink log (with cause code), returns (written-off only), cycle counts (book vs counted stock), dim_store, dim_product
- **Output:** Ranked table of the top 20 store-subcategory pairs by shrink $, with known/unknown split and % of sales; heatmap of shrink % by store x subcategory; trend vs prior 12 weeks

### INV-2: What will we sell over the next two weeks?

Status: accepted, with open items (see section 3).

- **Question:** What will daily unit sales be for each store and subcategory over the next 14 days, given day of week, holidays, the weather forecast and current prices?
- **Tag:** Predictive
- **Owner:** Inventory Planner
- **Decision:** The demand number that order quantities are set from; flags pairs at risk of stocking out next week
- **Grain:** store x subcategory x day, 14-day horizon, refreshed daily
- **Data:** fct_sales (history), dim_date with Ontario holidays, weather forecast feed, price history, StatCan food price index
- **Output:** Forecast per store x subcategory x day with an 80% range (low/high); stockout-risk flag where forecast high > expected stock on hand; accuracy reported as WAPE on an 8-week held-back period
- **Quality bar:** must beat a simple baseline ("same weekday last week") on WAPE, by at least 15%
- **Where the bar comes from:** informed by the M5 Accuracy competition, not drawn from it. M5 forecasts item by store by day and is scored on WRMSSE. EverFresh forecasts subcategory by store by day and is scored on WAPE, so M5 results do not carry across directly.
- **Reference:** Makridakis, S., Spiliotis, E., and Assimakopoulos, V. (2022). The M5 Accuracy competition: Results, findings and conclusions. International Journal of Forecasting, 38(4), 1346 to 1364.

### INV-3: How much should each store order?

Status: accepted.

- **Question:** What daily order quantity for each store and subcategory achieves at least a 97% fill rate at the lowest expected spoilage cost?
- **Tag:** Prescriptive
- **Owner:** Store managers (place orders); Inventory Planner (sets the rules)
- **Decision:** The order each store sends to the West Hamilton DC each day
- **Service:** Fill rate = units sold / units demanded. Chosen over days-in-stock because it weights shortages by volume, which drives lost margin.
- **Timing:** Order at the start of day t; delivery at the start of day t+1 (lead time 1 day, review period 1 day). The order-up-to level covers forecast demand for days t and t+1.
- **Method:** Multi-day simulation with stock tracked by age, sold oldest first, written off at shelf life (counted from delivery). For each pair, choose the lowest order-up-to level that holds a 97% fill rate.
- **Baseline:** baseline_rule = order up to 110% of same-weekday-last-week sales for the two-day window, minus stock on hand. Compare spoilage $ and fill rate for both rules; test buffers of 0%, 10% and 20%.
- **Depends:** INV-2. If INV-2 misses its 15% bar, INV-3 runs on the baseline forecast instead, with wider error, so more stock and more spoilage. Report both.
- **Simplifications:** no switching to substitutes; oldest stock sold first; the DC always has stock (supply shortages are phase 2)

## 3. Open items

- **INV-1 wording:** cut the question to one sentence with the other outputs listed underneath, and use the same window length on both sides of the trend (it now compares 13 weeks with 12).
- **INV-2 independence:** one or two sentences on how the forecast stays separate from the simulator. Without this, the accuracy score measures recovery of the simulator's own rules, not forecasting skill.
- **INV-2 holidays:** say whether holidays means closed days.
- **INV-2 stockout flag:** confirm the flag fires on the top of the forecast range, as the output line says.
- **Simulator requirements so far:**
  - A ramp-up curve for new stores.
  - A deliberate gap between book stock and counted stock. Without it, unknown shrink comes out as zero.

## 4. Still to write

- Nine more business questions: three each for Marketing, Finance and Operations
- KPIs
- Stakeholders by role
- Product categories
- Sales channels
- In scope and out of scope lists
- Success criteria
