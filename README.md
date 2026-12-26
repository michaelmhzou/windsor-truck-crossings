# Windsor Truck Border Crossings

How fast is truck traffic into Canada growing at Windsor, and how is that traffic split between the Gordie Howe International Bridge and other ports?

For freight planners, monthly totals measure workload. Average entries per calendar day make months of different lengths comparable. The split by crossing shows where to investigate changes in demand.

<!-- snapshot -->
## October 2026 (preliminary)

Windsor recorded **131,870 truck entries** (+4.39% from September, +29.65% year over year). Average traffic per calendar day **rose 1.02%**, from 4,211 to 4,254.

This was the highest daily average in the past 24 months. The three-month average was **4,143 entries per day**.

| Crossing | Sep 2026 | Oct 2026 | Monthly change | Change in entries vs. Oct 2025 |
|---|---:|---:|---:|---:|
| Gordie Howe Bridge | 40,851 | 46,474 | +13.76% | +46,474 |
| Other Windsor ports | 85,476 | 85,396 | -0.09% | -16,313 |
| **Windsor total** | 126,327 | 131,870 | +4.39% | +30,161 |

Gordie Howe handled **35.24%** of Windsor entries (+2.90 percentage points from September).
<!-- /snapshot -->

![Monthly truck entries at Windsor by crossing, with prior-year totals](chart.png)

[Monthly results · 24 months](monthly.csv) · [DuckDB query](analysis.sql) · [Statistics Canada table](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2410005201)

## How to use the numbers

| Planning question | Measure | How to interpret it |
|---|---|---|
| Did daily demand change? | Monthly and daily growth | Compare the latest month with the previous one. Daily averages adjust for month length. Weekdays, holidays and seasonality can still affect the comparison. |
| How busy was this month? | Daily rank and three-month trend | Rank 1 is the highest daily average in the 24-month window. The rolling daily rate divides three months of entries by all calendar days in those months. The rolling monthly figure averages the three monthly totals. |
| Which crossings account for the annual change? | Change in entries by port group | Add the two differences from the same month a year ago to get Windsor's net change. The counts do not identify trucks that switched routes. |
| Is the bridge gaining share? | Share change in percentage points | Compare unrounded shares for consecutive full months. July 2026 is partial, so the first full comparison is September versus August. |

For staffing decisions, check hourly volumes and wait times before changing shift coverage. Monthly averages can hide peak periods.

## Data and method

- Statistics Canada table **24-10-0052-01** counts truck entry events into Canada. A truck that crosses twice contributes two entries.
- The Windsor total combines Gordie Howe (`v1951226056`) and all other Windsor locations (`v1296947283`). The second series includes more than the Ambassador Bridge.
- The bridge share divides bridge entries by the Windsor total. The bridge [opened July 27, 2026](https://www150.statcan.gc.ca/n1/daily-quotidien/260922/dq260922a-eng.htm), so July covers only five days of bridge traffic. Earlier shares are blank. A missing observation after opening prevents publication of an incomplete total.
- The SQL joins each month to the same calendar month a year earlier. The chart shows the latest 12 months. The CSV flags a month as preliminary when either source observation has a `p` symbol. Statistics Canada may revise the counts.
- The [SQL](analysis.sql) calculates previous-month values with `LAG` and three-month averages with calendar windows before filtering to 24 months. It ranks daily volumes within those 24 months. The two port groups must reconcile to the annual change before publication.
- Blank comparisons indicate missing or inapplicable data, partial bridge months or a zero denominator. Before opening, the bridge contributes zero to Windsor's total and year-over-year change. Its share is undefined. These figures alone cannot establish the effect of the bridge opening.

## Refresh in the cloud

GitHub Actions checks for new data on the **26th of each month at 9:30 a.m. Windsor time** (America/Toronto). It also runs when the analysis code changes on main.

To refresh manually, open [Refresh Windsor crossings](https://github.com/michaelmhzou/windsor-truck-crossings-2026/actions/workflows/refresh.yml), select **Run workflow** on **main** and confirm. The runner requests the latest 36 months from [Statistics Canada's Web Data Service](https://www.statcan.gc.ca/en/developers/wds), with the [full table](https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip) as a backup. DuckDB uses the extra year for prior-year comparisons. GitHub saves the extract, monthly results, chart and summary when they change. A failed run leaves the published results intact.

To rerun the analysis without contacting Statistics Canada, check **Rebuild using the saved extract** when starting the workflow. This uses [the archived Windsor observations](windsor_source.csv) and keeps the same reporting period.

## Reproduce

Use Python 3.12 and run `python -m pip install -r requirements.txt` followed by `python refresh.py`. To reproduce the published report from the compact extract, run `python refresh.py --snapshot`. To reuse a previously extracted `24100052.csv` in this folder, run `python refresh.py --local`. To inspect the SQL alone, load the main CSV with `.pick` in [DuckDB Web Shell](https://shell.duckdb.org/) and paste the query.

Source: Adapted from Statistics Canada, [Vehicles entering Canada by land, by vehicle type and licence plate](https://doi.org/10.25318/2410005201-eng). Calculations and chart by the project author.
