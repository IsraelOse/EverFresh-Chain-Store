# EverFresh Store: project charter (GRC-1)

| | |
|---|---|
| Status | Draft for sign-off |
| Updated | 2027-01-02 |
| Lead analyst | Israel Obokohwo |
| Reviewer | Head analyst |
| Ticket | GRC-1 |

EverFresh is a fictional company. Its internal data (sales, baskets, stock, shrink, returns, loyalty, flyers, pickup orders, deliveries and energy use) is simulated. The external feeds are real public data, listed in `docs/data-sources.md`. Every accuracy figure in this project is measured on simulated data, and the README says so.

## Contents

1. Background and goal
2. Approved decisions
3. Business questions
4. KPIs
5. Stakeholders
6. Product categories
7. Sales channels
8. Scope
9. Simulator requirements
10. Success criteria
11. Open items and sign-off
12. Change log

## 1. Background and goal

EverFresh runs 11 grocery stores in one Southern Ontario corridor, from Niagara Falls to London, served by one distribution centre (DC). The business wants to stay price-competitive with nearby grocers, cut the stock it throws away, and keep shelves full.

The project builds a daily ELT pipeline from source data to mart tables, then answers twelve business questions for four departments: Inventory, Marketing, Finance and Operations. The pipeline loads data and does not produce reports. Reports and dashboards are built from the mart tables.

## 2. Approved decisions

### Footprint

- 11 stores in one corridor, from Niagara Falls to London.
- One corridor keeps a single DC credible, and gives each store its own weather and fuel market.

### Store master (dim_store)

Source of truth: `Data/seeds/dim_store.csv`, sheet `dim_store`.

| store_id | Store | Format | Opened | Sq ft |
|---|---|---|---|---|
| EF-001 | St. Catharines (Fairview Mall) | Full | 2021-07-09 | 35,000 |
| EF-002 | St. Catharines (Pen Centre) | Compact | 2024-05-24 | 15,000 |
| EF-003 | Niagara (Niagara Falls) | Full | 2021-03-21 | 35,000 |
| EF-004 | Hamilton (Lime Ridge) | Full | 2024-10-30 | 35,000 |
| EF-005 | Hamilton (Downtown / Jackson Square) | Express | 2025-07-17 | 4,000 |
| EF-006 | Hamilton (Stoney Creek) | Compact | 2025-05-01 | 15,000 |
| EF-007 | Kitchener (Fairview Park) | Compact | 2021-01-29 | 15,000 |
| EF-008 | Kitchener (Downtown / King St) | Full | 2025-03-07 | 35,000 |
| EF-009 | London (White Oaks) | Full | 2023-01-21 | 35,000 |
| EF-010 | London (Masonville) | Compact | 2021-02-18 | 15,000 |
| EF-011 | London (Downtown / Wellington) | Express | 2024-09-10 | 4,000 |

- Square footage is an assumption, set at the midpoint of each format's range.
- The format mix is 5 Full, 4 Compact and 2 Express. EF-009 as the fifth Full store is still to be confirmed (section 11).

### Revenue, fiscal 2026

| Format | Stores | Basket | Baskets per day | Revenue per store per year | Format revenue |
|---|---|---|---|---|---|
| Full | 5 | $60.00 | 1,200 | $26,280,000 | $131,400,000 |
| Compact | 4 | $32.50 | 650 | $7,710,625 | $30,842,500 |
| Express | 2 | $16.00 | 350 | $2,044,000 | $4,088,000 |
| Total | 11 | $49.00 avg | 9,300 | | $166,330,500 |

Fiscal 2026 is the first full year with all 11 stores open. Earlier years use the real opening dates:

| Fiscal year | Stores open by 31 Dec | Store-days | Revenue |
|---|---|---|---|
| 2021 | 4 | 1,116 | $47,079,750 |
| 2022 | 4 | 1,460 | $67,981,250 |
| 2023 | 5 | 1,805 | $92,821,250 |
| 2024 | 8 | 2,228 | $104,378,050 |
| 2025 | 11 | 3,633 | $158,012,300 |
| 2026 | 11 | 4,015 | $166,330,500 |

Store-days include the opening day. These figures assume no ramp-up. The simulator adds a new-store ramp (section 9), so simulated sales in a store's first months will run below this plan. Full working is in `EverFresh_Revenue_Buildup_v2.pdf`. This plan is the baseline for FIN-1.

### Distribution centre

- West Hamilton / Ancaster, on the Hwy 403 and QEW corridor.
- Based on the volume-weighted demand centroid at 43.2016, -79.9628.

### Core tables

| Table | Script | One row per | Linked to |
|---|---|---|---|
| dim_store | `001` | store | |
| dim_subcategory | `003` | subcategory (50) | |
| dim_product | `004` | product | dim_subcategory |
| fct_price_history | `005` | product, store and price period | dim_product, dim_store |
| fct_basket | `006` | basket | dim_store |
| fct_basket_line | `007` | item in a basket | fct_basket, dim_product |
| store_product | `008` | product a store sells | dim_store, dim_product |

- `store_product` records each store's range: Full stores carry 100% of products, Compact 65% and Express 40%. Without it, the simulator could sell any product in any store.
- Product and price sources are in ADR-005. Basket detail starts on 15 July 2024. Earlier sales are daily totals per store and subcategory.

### Technology

- Local SQL Server first, Azure SQL as the target (ADR-004, provisional).
- Python 3.12 managed with uv; ruff and pre-commit; `main` protected by a pull-request rule.

## 3. Business questions

Tags follow the four types of analytics: Descriptive (what happened), Diagnostic (why it happened), Predictive (what will happen) and Prescriptive (what to do).

| ID | Department | Question in short | Tag |
|---|---|---|---|
| INV-1 | Inventory | Where are we losing stock? | Descriptive |
| INV-2 | Inventory | What will we sell over the next two weeks? | Predictive |
| INV-3 | Inventory | How much should each store order? | Prescriptive |
| MKT-1 | Marketing | Why do customers return products? | Descriptive |
| MKT-2 | Marketing | Do flyer promotions pay for themselves? | Diagnostic |
| MKT-3 | Marketing | Which loyalty members are about to leave? | Predictive |
| FIN-1 | Finance | Are stores on plan? | Descriptive |
| FIN-2 | Finance | Are our prices competitive? | Diagnostic |
| FIN-3 | Finance | How deep should markdowns on ageing stock be? | Prescriptive |
| OPS-1 | Operations | How busy will each store be, hour by hour? | Predictive |
| OPS-2 | Operations | Why are pickup orders late? | Diagnostic |
| OPS-3 | Operations | What does each store cost to serve? | Descriptive |

### Inventory

#### INV-1: Where are we losing stock?

Status: accepted.

- **Question:** Over the last 13 weeks, which store and subcategory pairs lost the most to known shrink, in dollars?
- **Known shrink:** spoilage, damage and written-off returns. Theft and count errors (unknown shrink) are out of scope (section 8).
- **Tag:** Descriptive
- **Owner:** Inventory Manager
- **Decision:** Which pairs get their ordering rules reviewed first.
- **Grain:** store x subcategory x week, rolling 13 weeks, refreshed weekly.
- **Data:** fct_sales, fct_shrink (cause code: spoilage, damage, return write-off), fct_returns, dim_store, dim_product.
- **Outputs:**
  - Ranked table of the top 20 pairs by shrink $, with shrink as a % of sales and the split by cause.
  - Heatmap of shrink % by store x subcategory.
  - Trend for each pair: the last 13 weeks against the 13 weeks before.

#### INV-2: What will we sell over the next two weeks?

Status: accepted. The independence statement below is a sign-off item.

- **Question:** What will daily unit sales be for each store and subcategory over the next 14 days, given day of week, closed days and holidays, the weather forecast, planned prices and flyer promotions?
- **Tag:** Predictive
- **Owner:** Inventory Planner
- **Decision:** The demand number that INV-3 sets order quantities from, plus an early warning of pairs at risk of a stockout.
- **Grain:** store x subcategory x day, 14-day horizon, refreshed daily.
- **Data:** fct_sales (history), dim_date, dim_store_calendar, weather forecast feed, price history, flyer calendar, StatCan CPI.
- **Holidays and closed days:**
  - `dim_store_calendar` holds one row per store per day, with `is_closed`.
  - Closed days follow the Retail Business Holidays Act list in force on each date. Family Day and Victoria Day left the list on 24 April 2026 (2026, c. 2, Sched. 14), so Family Day 2026 was still a closed day and Victoria Day 2026 was not.
  - Closed days have no sales and are left out of the WAPE score. The days just before and after a holiday get their own calendar effect, because shoppers stock up.
  - Any tourism exemption for EF-003 in Niagara Falls is still to be checked (section 11).
- **Outputs:**
  - Forecast per store x subcategory x day, with an 80% range (low and high).
  - Stockout-risk flag (definition below).
  - Accuracy as WAPE on the 8-week held-back period.
- **Stockout-risk flag:** fires when the top of the 80% range, summed over the next two days, is greater than stock on hand plus the order already placed. Two days matches INV-3's lead time plus review period. The flag is a warning for the planner. It does not set orders, which is INV-3's job.
- **Quality bar:** WAPE at least 15% lower than the baseline (same weekday last week), on the 8-week held-back period.
- **Where the bar comes from:** informed by the M5 Accuracy competition, not drawn from it. M5 forecasts item by store by day and is scored on WRMSSE. EverFresh forecasts subcategory by store by day and is scored on WAPE, so M5 results do not carry across directly.
- **Reference:** Makridakis, S., Spiliotis, E., and Assimakopoulos, V. (2022). The M5 Accuracy competition: Results, findings and conclusions. International Journal of Forecasting, 38(4), 1346 to 1364.

**Independence statement (sign-off item).** The forecast must not be scored on how well it recovers the simulator's own rules. Three safeguards keep the two apart:

1. **Hidden shocks.** The simulator adds random demand shocks drawn from their own random seed. The shock log is sealed: it is written to a folder no model code reads, and the models see only what a real planner would see.
2. **Shifted holdout.** The 8 held-back weeks are generated with one simulator setting changed, such as weather sensitivity or price response. The setting and its new value are fixed before modelling starts and recorded in the sealed log. The model never sees that setting during training. The baseline faces the same shift, so the comparison stays fair.
3. **Disclosure.** The README states that accuracy is measured on simulated data and names the two safeguards above.

#### INV-3: How much should each store order?

Status: accepted.

- **Question:** What daily order quantity for each store and subcategory achieves at least a 97% fill rate at the lowest expected spoilage cost?
- **Tag:** Prescriptive
- **Owner:** Store managers (place orders); Inventory Planner (sets the rules)
- **Decision:** The order each store sends to the West Hamilton DC each day.
- **Service measure:** Fill rate = units sold / units demanded. Chosen over days-in-stock because it weights shortages by volume, which drives lost margin.
- **Timing:** Order at the start of day t; delivery at the start of day t+1 (lead time 1 day, review period 1 day). The order-up-to level covers forecast demand for days t and t+1.
- **Method:** Multi-day simulation with stock tracked by age, sold oldest first, written off at shelf life (counted from delivery). For each pair, choose the lowest order-up-to level that holds a 97% fill rate.
- **Baseline:** order up to 110% of same-weekday-last-week sales for the two-day window, minus stock on hand. Compare spoilage $ and fill rate for both rules, and test buffers of 0%, 10% and 20%.
- **Depends on:** INV-2. If INV-2 misses its 15% bar, INV-3 runs on the baseline forecast instead, with wider error, so more stock and more spoilage. Report both.
- **Simplifications:** no switching to substitutes; oldest stock sold first; the DC always has stock (supply shortages are phase 2).

### Marketing

EverFresh has a loyalty program (EverFresh Rewards) and a weekly flyer. Both are fictional and simulated (section 9).

#### MKT-1: Why do customers return products?

- **Question:** Over the last 13 weeks, which return reasons account for the most returned value, by subcategory and store?
- **Tag:** Descriptive
- **Owner:** Marketing Manager, with the Customer Experience lead
- **Decision:** Which product lines or suppliers get a quality, labelling or supplier review.
- **Grain:** store x subcategory x return reason x week, rolling 13 weeks, refreshed weekly.
- **Data:** fct_returns (reason code, disposition: restocked or written off), fct_sales, dim_product, dim_store.
- **Outputs:**
  - Pareto chart of returned value by reason.
  - Return rate (returned units / units sold) by subcategory, with the top 10 subcategories flagged.
  - Share of returns written off. These feed INV-1's known shrink, so both questions use the same returns table.

#### MKT-2: Do flyer promotions pay for themselves?

- **Question:** For each flyer promotion in the last 52 weeks, how many extra units and how much extra gross margin did it bring, after taking out the sales it pulled forward from the weeks after?
- **Tag:** Diagnostic
- **Owner:** Marketing Manager
- **Decision:** Which subcategories go in the flyer, and at what discount depth.
- **Grain:** promotion x store x subcategory, with 4 weeks before, the promo week and 2 weeks after.
- **Data:** flyer calendar (promoted subcategory, discount %, week), fct_sales, price history, dim_product.
- **Method:** compare actual sales with an expected-without-promo line built from the weeks around the promotion and from stores where the subcategory was not promoted. Cross-subcategory effects (cannibalisation) are out of scope, matching INV-3's no-substitution rule.
- **Outputs:**
  - Lift %, extra units and extra gross margin per promotion.
  - Lift by discount band (for example 10%, 20%, 30%).
  - List of promotions that lost margin.

#### MKT-3: Which loyalty members are about to leave?

- **Question:** Which active loyalty members are likely to stop shopping with EverFresh in the next 8 weeks?
- **Tag:** Predictive
- **Owner:** Marketing Manager (loyalty)
- **Decision:** Who receives a win-back offer, and how many offers to send within budget.
- **Lapsed:** an active member who makes no purchase in the next 8 weeks.
- **Grain:** member x scoring date, scored every 4 weeks.
- **Data:** fct_basket (basket header: loyalty_id, store, channel, timestamp, value), dim_customer (synthetic member records, no personal details).
- **Outputs:**
  - Lapse probability per member and a ranked target list.
  - Accuracy as AUC and the precision of the top 10% of the list, on held-back members.
  - Segment summary by recency, frequency and spend.
- **Quality bar:** the top 10% of the list must hold at least twice the average lapse rate (lift of 2 or more).

### Finance

#### FIN-1: Are stores on plan?

- **Question:** Each month, how far is each store above or below its sales plan, and how does its sales per square foot and gross margin compare with its format?
- **Tag:** Descriptive
- **Owner:** Finance Manager (FP&A)
- **Decision:** Which stores get a performance review, and whether the plan needs re-forecasting.
- **Grain:** store x month.
- **Data:** fct_sales, fct_basket, the revenue plan (section 2), dim_store.
- **Outputs:**
  - Variance table: actual against plan, in $ and %.
  - Sales per square foot and gross margin %, by store and format.
  - Ramp tracking for stores open less than 12 months: actual against the plan's full run-rate.

#### FIN-2: Are our prices competitive?

- **Question:** For products that match Statistics Canada's monthly Ontario average retail prices, how far are EverFresh's shelf prices above or below that average, and do pairs priced further above it sell fewer units?
- **Tag:** Diagnostic
- **Owner:** Finance Manager, with the Category Manager
- **Decision:** Which products go on a price-match list, in line with the goal of staying competitive with nearby grocers.
- **Grain:** price-tracked item x store x month.
- **Data:** StatCan table 18-10-0245-01 (Ontario), EverFresh price history for price-tracked items, fct_sales.
- **Limitation:** StatCan publishes a provincial average built from retailers' scanner data, not the prices of the stores near each EverFresh. The price gap is measured against the Ontario market, not against local competitors. StatCan also advises using the CPI, not average prices, to measure inflation, so this question uses the averages for price levels only.
- **Outputs:**
  - Price index per item: EverFresh price / Ontario average x 100.
  - Scatter of price index against unit sales change, by subcategory.
  - Draft price-match list with the margin cost of matching.

#### FIN-3: How deep should markdowns on ageing stock be?

- **Question:** For each perishable subcategory, what markdown on stock in its last day of shelf life recovers the most margin, compared with writing it off?
- **Tag:** Prescriptive
- **Owner:** Finance Manager, with the Inventory Manager
- **Decision:** The markdown rule for each perishable subcategory (for example 0%, 25%, 50% off).
- **Method:** uses INV-3's age-tracked stock simulation. For each markdown depth, simulate extra sales of the marked-down stock, lost full-price sales of fresher stock, and the stock still written off. Choose the depth with the highest net margin.
- **Grain:** subcategory (High and Medium-High perishability only) x store format.
- **Data:** INV-3 simulation output, fct_shrink, price history, dim_product.
- **Outputs:**
  - Net margin by markdown depth, per subcategory.
  - Recommended depth, and the expected drop in spoilage $ against no markdown.

### Operations

#### OPS-1: How busy will each store be, hour by hour?

- **Question:** How many in-store baskets and pickup orders will each store handle in each hour of the next 7 days?
- **Tag:** Predictive
- **Owner:** Store Operations Manager
- **Decision:** Cashier and picker rosters for the next week. Building the roster itself is out of scope (section 8).
- **Grain:** store x channel x hour, 7-day horizon, refreshed weekly.
- **Data:** fct_basket (timestamp, channel), fct_pickup_order, dim_store_calendar, weather forecast feed, flyer calendar.
- **Outputs:**
  - Hourly forecast per store and channel, with an 80% range.
  - Peak hours per store and day.
  - Accuracy as WAPE on held-back weeks, against the baseline of the same hour last week.

#### OPS-2: Why are pickup orders late?

- **Question:** Over the last 13 weeks, which stores miss the promised pickup-ready time most often, and how is lateness linked to order size, time slot, day of week and store load?
- **Tag:** Diagnostic
- **Owner:** Store Operations Manager
- **Decision:** Which stores get more picker hours or fewer pickup slots, and at which times.
- **Grain:** pickup order.
- **Data:** fct_pickup_order (slot, promised time, ready time, items, picker), fct_basket (in-store load in the same hour), dim_store.
- **Outputs:**
  - On-time rate by store, slot and day.
  - Model of the drivers of lateness, with the size of each effect.
  - Short list of store x slot combinations to fix.

#### OPS-3: What does each store cost to serve?

- **Question:** Each month, what does it cost to deliver to and power each store, and how much of the change from the month before comes from diesel and electricity prices rather than from volume?
- **Tag:** Descriptive
- **Owner:** Operations Manager (DC and transport), with the Facilities Manager
- **Decision:** Where to look for savings, and how much of a cost change to put down to prices outside the company's control.
- **Grain:** store x month.
- **Data:**
  - fct_delivery (DC to store trips, km, loads).
  - Ontario fuel price survey (diesel, weekly).
  - fct_store_energy (simulated kWh, driven by weather and floor area).
  - IESO Ontario electricity price.
  - Open-Meteo weather.
- **Outputs:**
  - Cost to serve per store, in $ and as a % of sales.
  - Month-on-month change split into price effect and volume effect.

## 4. KPIs

Each department tracks 3 or 4 KPIs. The definitions below are fixed for every report.

### Inventory

| KPI | Formula | Target |
|---|---|---|
| Fill rate | units sold / units demanded | at least 97% |
| Known shrink % | known shrink $ / sales $ | lower than the baseline rule |
| Days of supply | stock on hand (units) / average daily units sold over the last 28 days | set per subcategory |
| Forecast WAPE | sum of absolute errors / sum of actual units | at least 15% below the baseline |

Units demanded includes sales lost to empty shelves. Only the simulator knows lost sales, so fill rate is an evaluation measure for the project, not a figure a real store could read off its tills.

### Marketing

| KPI | Formula |
|---|---|
| Return rate | returned units / units sold |
| Promotion incremental margin | gross margin in promo week - expected margin without the promo - margin lost in the 2 weeks after |
| Loyalty sales share | sales $ in baskets with a loyalty_id / total sales $ |
| Member retention (8 weeks) | members active in two consecutive 8-week windows / members active in the first window |

### Finance

| KPI | Formula |
|---|---|
| Sales against plan | (actual sales - plan sales) / plan sales |
| Gross margin % | (sales $ - cost of goods sold $) / sales $ |
| Sales per square foot | annualised sales $ / store sq ft |
| Markdown recovery | sales $ from marked-down stock / cost $ of that stock |

### Operations

| KPI | Formula |
|---|---|
| Pickup on-time rate | pickup orders ready by the promised time / all pickup orders |
| Cost to serve % | (delivery cost $ + electricity cost $) / sales $ |
| Hourly forecast WAPE | as Inventory, at store x channel x hour |

## 5. Stakeholders

All roles are fictional. The lead analyst plays the data team; the reviewer plays the business sign-off.

| Role | Owns | Receives | How often |
|---|---|---|---|
| Project sponsor (VP Operations) | Charter sign-off, priorities | Monthly summary | Monthly |
| Inventory Manager | INV-1, FIN-3 (shared) | Shrink ranking, markdown rule | Weekly |
| Inventory Planner | INV-2, INV-3 rules | Forecast, stockout flags, order rule | Daily |
| Store managers (11) | Placing daily orders | Suggested order, stockout flags | Daily |
| Marketing Manager | MKT-1, MKT-2, MKT-3 | Returns Pareto, promo lift, win-back list | Weekly / every 4 weeks |
| Customer Experience lead | MKT-1 actions | Return reasons by store | Weekly |
| Finance Manager (FP&A) | FIN-1, FIN-2, FIN-3 | Plan variance, price index, markdown results | Monthly |
| Category Manager | FIN-2 actions | Price-match list | Monthly |
| Store Operations Manager | OPS-1, OPS-2 | Hourly forecast, pickup lateness | Weekly |
| Operations Manager (DC and transport) | OPS-3 | Cost to serve | Monthly |
| Facilities Manager | OPS-3 (energy) | Energy cost by store | Monthly |
| Lead analyst (data team) | Pipeline, models, mart tables | Reviewer feedback | Each ticket |
| Head analyst (reviewer) | Review and sign-off | Pull requests, charter | Each ticket |

## 6. Product categories

Source: `Data/seeds/everfresh_category_schema.csv`. 13 departments, 50 subcategories. Analysis runs at subcategory level, not item (SKU) level.

| Department | Subcategories | Perishability |
|---|---|---|
| Fresh Produce | Fruits; Vegetables; Organic & Specialty | High |
| Meat, Poultry & Seafood | Beef & Veal; Poultry; Pork; Lamb & Specialty; Seafood | High |
| Dairy, Eggs & Refrigerated | Milk & Cream; Cheese; Yogurt & Cultured; Butter & Spreads; Eggs & Refrigerated Dough | High to Medium |
| Bakery & Deli | Packaged & In-Store Bread; Pastries, Cakes & Treats; Deli Meats & Prepared | High |
| Frozen Foods | Frozen Meals & Entrées; Frozen Proteins; Frozen Fruits & Vegetables; Ice Cream & Desserts | Frozen |
| Pantry & Dry Goods | Pasta, Rice & Grains; Canned & Jarred Goods; Oils, Vinegars & Condiments; Spices, Baking & Mixes; Breakfast & Cereal; International & Specialty | Non-perishable |
| Snacks & Confectionery | Savoury Snacks; Crackers & Nuts; Cookies & Biscuits; Candy & Chocolate | Non-perishable |
| Beverages | Carbonated Soft Drinks; Water & Functional Drinks; Juices & Plant Beverages; Coffee & Tea; Alcohol (Select/Regulated Stores) | Mostly non-perishable |
| Household, Cleaning & Paper | Paper Products; Laundry & Dish Care; Surface & Air Care; Food Storage & Utilities | Non-perishable |
| Health, Beauty & Pharmacy | Personal Care & Bath; Skin Care & Cosmetics; Over-the-Counter & Vitamins; Feminine & Incontinence Care | Non-perishable |
| Baby & Kids | Feeding; Diapering & Care | Non-perishable |
| Pet Supplies | Pet Food; Pet Care | Non-perishable |
| General Merchandise & Seasonal | Kitchen & Homeware; Apparel & Footwear (Select); Seasonal & Party | Non-perishable |

- Perishability has five fixed tiers: High, Medium-High, Medium, Frozen and Non-Perishable. Script `003` rejects anything else.
- 15 subcategories are High or Medium-High perishability. These drive INV-1, INV-3 and FIN-3.
- Alcohol and Apparel & Footwear are sold in Full stores only.

## 7. Sales channels

| Channel | Stores | How it works |
|---|---|---|
| In-store | All 11 | Customer shops and pays at the till. |
| Online order, in-store pickup | Full and Compact (9 stores) | Customer orders online and picks a time slot. Staff pick the order from the store's own shelves, so pickup draws on the same stock as in-store sales. |

- Express stores (EF-005, EF-011) do not offer pickup. They are too small to hold a picking area.
- Home delivery is out of scope (section 8).
- Every basket carries a `channel` field, so all questions can be split by channel.
- The pickup share of sales is a simulator assumption, set in config and listed in the README.

## 8. Scope

### In scope

- 11 stores and the West Hamilton DC, from each store's opening date to today.
- Simulated internal data, as listed in section 9.
- Real external feeds: Open-Meteo weather, the Ontario fuel price survey, IESO electricity prices, the Ontario holiday calendar, and StatCan CPI and average retail prices.
- A daily ELT pipeline into a local SQL Server, moving to Azure SQL (ADR-004).
- The twelve business questions in section 3, answered from mart tables.

### Out of scope

| Item | Why | Where it goes |
|---|---|---|
| Self-checkout | Not part of the 12 questions | Backlog, GRC-8 |
| Unknown shrink (theft, count errors) | Not simulated, so it would always show zero | Not planned |
| Home delivery | Needs drivers, zones and fees to simulate | Not planned |
| DC supply shortages and allocation | INV-3 assumes the DC always has stock | Phase 2 |
| Direct-to-store supplier deliveries | All stock flows through the DC | Not planned |
| Substitution between products | INV-3 and MKT-2 assume none | Phase 2 |
| Border crossing wait times | Catalogued, but no v1 question uses them | Phase 2 |
| Item (SKU) level forecasting | The grain is subcategory | Not planned |
| Local competitor shelf prices | No public source; FIN-2 uses the Ontario average | Not planned |
| Building staff rosters | OPS-1 forecasts demand only | Phase 2 |
| Real customer personal data | Loyalty members are synthetic, with no names or addresses | Not planned |

## 9. Simulator requirements

The simulator must produce data that every question in section 3 can use. Each row below names the question that needs it.

| Requirement | Needed by |
|---|---|
| A ramp-up curve for new stores, set in config | FIN-1, INV-2 |
| Closed days per store from `dim_store_calendar`, with stock-up effects either side of holidays | INV-2, OPS-1 |
| Hidden demand shocks from a separate random seed, with a sealed shock log | INV-2 |
| One setting changed for the final 8 weeks (shifted holdout), recorded in the sealed log | INV-2 |
| Stock tracked by age, with a shelf life per subcategory; sold oldest first | INV-3, FIN-3 |
| A shrink log with cause codes: spoilage, damage, return write-off | INV-1 |
| Lost sales recorded in an evaluation-only table, so fill rate can be computed | INV-3 |
| Returns with a reason code and a disposition (restocked or written off) | MKT-1, INV-1 |
| A weekly flyer calendar, with promotion lift and a dip in the weeks after | MKT-2, INV-2 |
| Basket headers with timestamp, store, channel, value and loyalty_id (blank for non-members) | MKT-3, FIN-1, OPS-1 |
| Line values rounded half up on exact decimals, so they pass the `line_value` check in script `007` | FIN-1 |
| Basket totals that reconcile to subcategory sales for each store and day | FIN-1 |
| Loyalty members with their own visit rhythm, and some who lapse | MKT-3 |
| Pickup orders at the 9 Full and Compact stores, with slot, promised time and ready time | OPS-1, OPS-2 |
| Price-tracked items matched to StatCan's product list, with their own shelf prices | FIN-2 |
| Sales that respond to price gaps and to weather | FIN-2, INV-2 |
| DC-to-store deliveries with km and loads | OPS-3 |
| Store electricity use driven by temperature and floor area | OPS-3 |

Removed: the gap between book stock and counted stock. It was only needed for unknown shrink, which is now out of scope.

## 10. Success criteria

The project is done when all of these hold:

1. **Questions answered:** each of the 12 questions has its listed outputs, built from mart tables and accepted by the reviewer.
2. **Forecast bar:** INV-2 beats the baseline by at least 15% WAPE on the shifted 8-week holdout.
3. **Ordering rule:** INV-3 holds a network fill rate of at least 97%, with lower spoilage $ than the baseline rule at the same fill rate.
4. **Churn bar:** MKT-3's top 10% of members shows a lift of 2 or more.
5. **Pipeline:** the daily run completes end to end without manual steps. A failed validation stops the load. Each run writes a manifest.
6. **Reproducible:** a fresh clone, `uv sync` and a pipeline run with a fixed seed produce the same mart row counts and checksums.
7. **Quality gates:** tests and pre-commit checks pass on every pull request to `main`.
8. **Cost:** cloud spend stays under the ADR-004 monthly cap.
9. **Documentation:** charter, data sources, ADRs, a data dictionary for every mart table, and the README disclosure are in the repo.

## 11. Open items and sign-off

### Open items

| Item | Owner | Status |
|---|---|---|
| Confirm EF-009 (London White Oaks) as the fifth Full store | Lead analyst | Open |
| Check whether EF-003 (Niagara Falls) has a tourism exemption from holiday closing | Lead analyst | Open |
| Confirm the ADR-004 cost cap (CAD $15 per month proposed) and its review date | Lead analyst | Open |
| Set the pickup share of sales and the loyalty member share of baskets in config | Lead analyst | Open |

### Sign-off

| Item | Signed off by | Date |
|---|---|---|
| Business questions and owners (section 3) | | |
| INV-2 independence statement | | |
| KPIs and targets (section 4) | | |
| Scope (section 8) | | |
| Success criteria (section 10) | | |

## 12. Change log

| Date | Change |
|---|---|
| 2026-12-24 | Sections 1 and 2 (footprint, store master, revenue, DC, INV-1 to INV-3) drafted in `EverFresh.md`. |
| 2026-12-31 | Moved to `docs/CHARTER.md`. Removed legacy_store_id. INV-1 cut to known shrink, one-sentence question, 13 vs 13 week trend. INV-2: closed days defined, stockout flag defined, independence statement added. Added MKT, FIN and OPS questions, KPIs, stakeholders, categories, channels, scope, simulator requirements and success criteria. |
| 2027-01-02 | Added the core tables, including store_product. Perishability fixed to five tiers. Alcohol and apparel limited to Full stores. Added the rounding rule for line values. |
