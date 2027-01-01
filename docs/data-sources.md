# External data source catalogue

Ticket: GRC-5. Owner: IO. Last checked: 2026-12-25.

This catalogue lists every external feed EverFresh Store uses, as documented on each provider's official page. Internal store data (sales, stock, shrink, returns) is simulated and is documented separately. Re-check URLs, limits and licences before each sprint that changes an ingestion job.

| # | Feed | Provider | Refresh | Used by |
|---|---|---|---|---|
| 1 | Weather (forecast and history) | Open-Meteo | Hourly model updates; history daily | INV-2 demand forecast, simulator weather effects |
| 2 | Retail fuel prices | Ontario Ministry of Energy and Electrification | Weekly (Mondays) | Delivery cost, shopper trip cost |
| 3 | Border wait times | Canada Border Services Agency (CBSA) | About hourly | Not used in version 1 (see the border section) |
| 4 | Electricity price and demand | IESO | Daily (price), hourly (demand) | Store energy cost, heat-wave signal |
| 5 | Retail holidays and closed days | Government of Ontario (e-Laws) | Changes only when the law changes | Store calendar, closed-day flags |
| 6 | Food price inflation (extra feed) | Statistics Canada | Monthly | Simulated price levels, revenue-model inflation factor |

---

## 1. Weather: Open-Meteo

| Field | Detail |
|---|---|
| URL | Forecast: `https://api.open-meteo.com/v1/forecast`. History: `https://archive-api.open-meteo.com/v1/archive`. Docs: https://open-meteo.com/en/docs and https://open-meteo.com/en/docs/historical-weather-api |
| Format | JSON over HTTPS |
| Refresh | Forecast up to 16 days ahead (default 7). History (ERA5 model) is daily with about a 5-day delay |
| Fields | Request by name. Daily: `temperature_2m_max`, `temperature_2m_min`, `precipitation_sum`, `rain_sum`, `snowfall_sum`, `precipitation_hours`, `weather_code`, `wind_speed_10m_max`. Each response also returns the grid `latitude`, `longitude` and `timezone` |
| Licence | CC BY 4.0. Attribution required. The free API is for non-commercial use only |
| Authentication | None. No API key on the free tier |
| Quirks | Free tier limits: under 10,000 calls a day, 5,000 an hour, 600 a minute. Daily variables require a `timezone` parameter (use `America/Toronto`), otherwise days are cut on GMT. Coordinates snap to the nearest model grid cell, so nearby stores may return identical values. History has a 5-day gap at the recent end, so join the forecast's `past_days` to cover it. EverFresh qualifies as non-commercial because it is a portfolio project; a real chain would need a paid plan |

## 2. Retail fuel prices: Ontario fuels price survey

| Field | Detail |
|---|---|
| URL | Data: `https://ontario.ca/v1/files/fuel-prices/fueltypesall.csv`. Catalogue page: https://data.ontario.ca/dataset/fuels-price-survey-information. Data dictionary: https://files.ontario.ca/fuelsdatadictionary_0.xlsx |
| Format | CSV (one wide file covering every week since 1990-01-03) |
| Refresh | Weekly, published before end of business on Monday. Moves to the next working day after a holiday |
| Fields | Date, fuel type (three grades of gasoline, diesel, auto propane, compressed natural gas) and price by market. Check the exact column layout on the first ingestion run. The survey covers 10 Ontario markets: Ottawa, Toronto West, Toronto East, Windsor, London, Sudbury, Sault Ste. Marie, Thunder Bay, North Bay and Timmins, plus an Ontario average |
| Licence | Open Government Licence – Ontario. Free to use, share and use commercially, with attribution |
| Authentication | None |
| Quirks | Prices are in cents per litre and include taxes. Prices are collected by Kalibrate. There is no surveyed market for Hamilton, Niagara or Kitchener, so those stores use the nearest market (see the mapping table). The market list above comes from the dataset description and the ministry's weekly reports; confirm the exact column names against the CSV header in the first ingestion run. The data dictionary was last updated in 2016 |

## 3. Border wait times: CBSA

| Field | Detail |
|---|---|
| URL | Current: `https://www.cbsa-asfc.gc.ca/bwt-taf/bwt-eng.csv`. Page: https://www.cbsa-asfc.gc.ca/bwt-taf. Historical (monthly, land): https://open.canada.ca/data/en/dataset/000fe5aa-1d77-42d1-bfe7-458c51dacfef |
| Format | CSV (semicolon-separated in current files; check the delimiter in code) |
| Refresh | About hourly. Each crossing carries its own `Last updated` time, so rows in one file can be different ages |
| Fields | `Customs Office`, `Location`, `Last updated`, `Commercial Flow - Canada bound`, `Commercial Flow - U.S. bound`, `Travellers Flow - Canada bound`, `Travellers Flow - U.S. bound` |
| Licence | Open Government Licence – Canada |
| Authentication | None |
| Quirks | Covers the 28 busiest land crossings. Wait values are text, not numbers: `No Delay`, `Not Applicable`, `--` or `N minutes`, so they need parsing. The U.S.-bound columns are `--`: CBSA only measures traffic entering Canada, and U.S.-bound waits come from U.S. Customs and Border Protection. The current file holds only the latest snapshot, so history must be built by polling or taken from the monthly historical dataset. Relevant crossings: Queenston-Lewiston Bridge, Rainbow Bridge and Peace Bridge (Niagara), Blue Water Bridge (Sarnia) |

## 4. Electricity: IESO

| Field | Detail |
|---|---|
| URL | Price: `https://reports-public.ieso.ca/public/DAHourlyOntarioZonalPrice/PUB_DAHourlyOntarioZonalPrice.xml` (daily files: `..._YYYYMMDD.xml`). Demand: `https://reports-public.ieso.ca/public/Demand/PUB_Demand.csv`. Directory: https://www.ieso.ca/power-data/data-directory |
| Format | Price in XML. Demand in CSV |
| Refresh | Price: one file per day with 24 hourly values, published day-ahead. Demand: hourly values from 2002 to the present |
| Fields | Price: delivery date, hour, Day-Ahead Ontario Zonal Price ($/MWh). Demand: date, hour, Ontario demand, market demand |
| Licence | IESO website terms of use (copyright IESO). Fine for analysis; confirm the terms before republishing raw files |
| Authentication | None for the public reports site |
| Quirks | Ontario's renewed electricity market went live on May 1, 2025. The Hourly Ontario Energy Price (HOEP) was retired on April 30, 2025 and replaced by the Ontario Price, which is the Day-Ahead Ontario Zonal Price plus a forecast-deviation adjustment. Any series spanning that date has a break: use HOEP before and the zonal price after, and flag the switch. The IESO sometimes administers prices and republishes files after a review, so reload recent days rather than appending once. Hours are numbered 1 to 24 (hour ending) in Eastern Standard Time |

## 5. Retail holidays and closed days: Government of Ontario

| Field | Detail |
|---|---|
| URL | Law: https://www.ontario.ca/laws/statute/90r30 (Retail Business Holidays Act). Guidance: https://www.ontario.ca/page/retail-business-holidays |
| Format | Legal text (HTML). No API |
| Refresh | Only when the law changes. Review each January |
| Fields | Holiday name and rule (fixed date or moving rule). Implemented in code as a calendar table: `date`, `holiday_name`, `is_retail_closure`, `store_id`, `is_closed` |
| Licence | Crown copyright, Government of Ontario. The holiday rules are public law and are used here as facts |
| Authentication | None |
| Quirks | The Act changed on April 24, 2026. Family Day and Victoria Day are no longer mandatory closures, leaving seven: New Year's Day, Good Friday, Easter Sunday, Canada Day, Labour Day, Thanksgiving Day and Christmas Day. Years 2021 to 2025 used the old list of nine. The ontario.ca guidance page may still show nine; the e-Laws text is the authority. Boxing Day is not a retail closure under the Act. Municipalities can pass tourism by-laws that exempt areas (check Niagara Falls in particular). The small-store exemption (under 2,400 sq ft, foodstuffs, three staff or fewer) does not apply to EverFresh, whose smallest store is 4,000 sq ft. Dates for moving holidays are computed by rule (for example with the Python `holidays` package) and checked against the Act |

## 6. Extra feed: Statistics Canada food prices

**Why this feed.** The revenue model inflates Ontario food spending with the food-purchased-from-stores CPI, and the simulator needs realistic price levels that move with inflation. Statistics Canada is the official source for both.

| Field | Detail |
|---|---|
| URL | CPI (price change): table 18-10-0004-01, https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401. Average prices (price levels): table 18-10-0245-01, https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810024501. API: `https://www150.statcan.gc.ca/t1/wds/rest/` |
| Format | CSV (full-table zip through `getFullTableDownloadCSV/{pid}/en`) or JSON through the Web Data Service |
| Refresh | Monthly. New data appears at 8:30 a.m. Eastern on release days |
| Fields | CPI: `REF_DATE`, `GEO` (use Ontario), `Products and product groups` (use "Food purchased from stores"), `VALUE` (index, 2002=100). Average prices: `REF_DATE`, `GEO`, `Products`, `VALUE` (dollars) |
| Licence | Statistics Canada Open Licence |
| Authentication | None. Limits: 25 requests per second per IP address |
| Quirks | Use the CPI for price change and the average-prices table only for price levels. Statistics Canada warns that average prices should not be used to measure change over time, because products and sizes rotate. The average-prices table is built from retailer scanner data and more retailers were added from January 2024, which creates a step in some series. Some API methods return no data, or HTTP 409, between midnight and 8:30 a.m. Eastern |

---

## Store-to-feed mapping

Weather uses each store's own coordinates from `Data/seeds/dim_store.xlsx`. The fuel market is the nearest of the 10 surveyed markets.

| store_id | Town | Latitude | Longitude | Weather point | Fuel market | Nearest border crossing (reference only) |
|---|---|---|---|---|---|---|
| EF-001 | St. Catharines | 43.1731 | -79.2392 | Store coordinates | Toronto West | Queenston-Lewiston Bridge |
| EF-002 | St. Catharines | 43.1376 | -79.2225 | Store coordinates | Toronto West | Queenston-Lewiston Bridge |
| EF-003 | Niagara Falls | 43.0896 | -79.0849 | Store coordinates | Toronto West | Rainbow Bridge |
| EF-004 | Hamilton | 43.2185 | -79.8615 | Store coordinates | Toronto West | Peace Bridge |
| EF-005 | Hamilton | 43.2584 | -79.8726 | Store coordinates | Toronto West | Peace Bridge |
| EF-006 | Hamilton | 43.2181 | -79.7568 | Store coordinates | Toronto West | Peace Bridge |
| EF-007 | Kitchener | 43.4253 | -80.4408 | Store coordinates | Toronto West | None within 100 km |
| EF-008 | Kitchener | 43.4503 | -80.4890 | Store coordinates | Toronto West | None within 100 km |
| EF-009 | London | 42.9308 | -81.2244 | Store coordinates | London | Blue Water Bridge |
| EF-010 | London | 43.0258 | -81.2818 | Store coordinates | London | Blue Water Bridge |
| EF-011 | London | 42.9849 | -81.2453 | Store coordinates | London | Blue Water Bridge |

**Fuel market choice.** Hamilton, Niagara and Kitchener have no surveyed market. Toronto West is the closest and shares the same wholesale benchmark (New York Harbor), so its weekly movement is a fair proxy. If the CSV turns out to include a Southern Ontario average column, that is the alternative; record the choice in the decision log.

---

## Does EverFresh need border wait data?

**No, not in version 1.** The CBSA feed measures traffic *entering* Canada; its U.S.-bound columns are empty. The cross-border effect that matters most to a Niagara grocer is Canadians driving *to* the U.S. to shop, which this feed cannot see. U.S. visitors coming north do appear in the data, but they mainly buy fuel, food service and tourism, not weekly groceries. Only three of eleven stores (EF-001 to EF-003) are within easy reach of a crossing, so even a strong signal would move a small share of network demand. The one real link is commercial delays slowing produce trucks from the U.S. into the distribution centre. Version 1 assumes the distribution centre always has stock, and supply shortages are phase 2 (inventory allocation, question G). Border wait times are therefore out of scope now and are revisited when phase 2 models supplier lead times, using the Canada-bound commercial column.
