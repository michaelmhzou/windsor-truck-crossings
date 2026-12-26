# Windsor Truck Border Crossings

**[Open the interactive dashboard](https://michaelmhzou.github.io/windsor-truck-crossings-2026/)** · [Download Power BI](https://raw.githubusercontent.com/michaelmhzou/windsor-truck-crossings-2026/main/powerbi/Windsor.pbix) · [Explore the model and DAX](powerbi/)

Is Windsor's truck traffic growing faster than traffic elsewhere in Ontario? How much of Windsor's volume uses the Gordie Howe International Bridge?

For freight planners, monthly totals measure workload. Average entries per calendar day make months of different lengths comparable. Comparing Windsor with the rest of the province helps distinguish local changes from broader trends.

In the [web dashboard](https://michaelmhzou.github.io/windsor-truck-crossings-2026/), compare Windsor with Sarnia. Switch between **YoY change** and **Entries** to see how the growth rates translate into truck volumes. Select a month to export its four ranked locations as CSV. No sign-in or installation is required.

[![Power BI report showing Windsor volume, bridge share, year-over-year trends and four Ontario locations in October 2026](powerbi/preview.png)](powerbi/preview.png)

The Power BI preview and download include the October 2026 snapshot. Choose **Home → Refresh** in Power BI Desktop to load the latest GitHub results. The web dashboard checks the published results each time it opens.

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

![Monthly truck entries at Windsor by crossing, with prior-year totals](chart.png)

## Windsor and the rest of Ontario in October 2026

Compared with October 2025, truck entries changed by **+29.65% in Windsor** and **-15.85% elsewhere in Ontario**. Windsor accounted for **44.02%** of Ontario entries (+10.23 percentage points year over year).

![Year-over-year change in monthly truck entries in Windsor and the rest of Ontario](benchmark.png)

| Rank | Location | Entries | Entry change vs. last year | YoY growth | Share of Ontario |
|---:|---|---:|---:|---:|---:|
| 1 | Windsor | 131,870 | +30,161 | +29.65% | 44.02% |
| 2 | Sarnia | 64,492 | -28,214 | -30.43% | 21.53% |
| 3 | Fort Erie | 42,783 | -2,805 | -6.15% | 14.28% |
| 4 | Queenston Bridge | 39,754 | +2,573 | +6.92% | 13.27% |
| — | Ontario excluding Windsor | 167,674 | -31,572 | -15.85% | 55.98% |
| — | Ontario | 299,544 | -1,411 | -0.47% | 100.00% |

Ranks cover the four selected locations. The last two rows are benchmarks and overlap with the locations above.
The table includes preliminary counts. See the CSV for individual flags.
<!-- /snapshot -->

[Windsor results](monthly.csv) · [Ontario comparisons](benchmark.csv) · [Windsor SQL](analysis.sql) · [Benchmark SQL](benchmark.sql) · [Statistics Canada table](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2410005201)

## How to use the numbers

| Planning question | Measure | How to interpret it |
|---|---|---|
| Did daily demand change? | Monthly and daily growth | Compare the latest month with the previous one. Daily averages adjust for month length. Weekdays, holidays and seasonality can still affect the comparison. |
| How busy was this month? | Daily rank and three-month trend | Rank 1 is the highest daily average in the 24-month window. The rolling daily rate divides three months of entries by all calendar days in those months. The rolling monthly figure averages the three monthly totals. |
| Which crossings account for the annual change? | Change in entries by port group | Add the two differences from the same month a year ago to get Windsor's net change. The counts do not identify trucks that switched routes. |
| Is the bridge gaining share? | Share change in percentage points | Compare unrounded shares for consecutive full months. July 2026 is partial, so the first full comparison is September versus August. |
| Is Windsor following a province-wide trend? | Year-over-year growth and Ontario share | Compare Windsor with Ontario excluding Windsor. A higher share shows a change in the distribution of entries. It cannot tell us whether drivers changed routes. |

For staffing decisions, check hourly volumes and wait times before changing shift coverage. Monthly averages can hide peak periods.

## Data and method

- Statistics Canada table **24-10-0052-01** counts truck entry events into Canada. A truck that crosses twice contributes two entries.
- The Windsor total combines Gordie Howe (`v1951226056`) and all other Windsor locations (`v1296947283`). The second series includes more than the Ambassador Bridge.
- The bridge share divides bridge entries by the Windsor total. The bridge [opened July 27, 2026](https://www150.statcan.gc.ca/n1/daily-quotidien/260922/dq260922a-eng.htm), so July covers only five days of bridge traffic. Earlier shares are blank. A missing observation after opening prevents publication of an incomplete total.
- The SQL joins each month to the same calendar month a year earlier. The chart shows the latest 12 months. The CSV flags a month as preliminary when either source observation has a `p` symbol. Statistics Canada may revise the counts.
- The [SQL](analysis.sql) calculates previous-month values with `LAG` and three-month averages with calendar windows before filtering to 24 months. It ranks daily volumes within those 24 months. The two port groups must reconcile to the annual change before publication.
- Blank comparisons indicate missing or inapplicable data, partial bridge months or a zero denominator. Before opening, the bridge contributes zero to Windsor's total and year-over-year change. Its share is undefined. These figures alone cannot establish the effect of the bridge opening.

### Ontario benchmarks

The comparison uses the same vehicle type, direction and licence-plate coverage for every location. Statistics Canada identifies Sarnia and Fort Erie as locations and Queenston as a bridge. Windsor combines two series.

| Geography | Statistics Canada vector |
|---|---|
| Ontario, including all ports | `v1296946473` |
| Sarnia | `v1296947208` |
| Fort Erie | `v1296946653` |
| Niagara Falls – Queenston Bridge | `v1296946668` |

[Benchmark SQL](benchmark.sql) uses `LAG` with `PARTITION BY location` to compare each location with its own history. `RANK` compares the four selected locations within each month. Ontario shares use the published provincial total, which includes additional ports. Subtracting Windsor from that total gives the comparison group outside Windsor. Share changes use unrounded values and are expressed in percentage points.

[The comparison CSV](benchmark.csv) has six rows per month for 24 months. Filter to rows with a rank to compare the four locations. Use the Ontario row alone for provincial totals. The `preliminary` flag applies to the current count and `province_preliminary` flags a preliminary share denominator.

## Refresh in the cloud

GitHub Actions checks for new data on the **26th of each month at 9:30 a.m. Windsor time** (America/Toronto). It also runs when the analysis code changes on main.

To refresh manually, open [Refresh Windsor crossings](https://github.com/michaelmhzou/windsor-truck-crossings-2026/actions/workflows/refresh.yml), select **Run workflow** on **main** and confirm. The runner requests the latest 36 months from [Statistics Canada's Web Data Service](https://www.statcan.gc.ca/en/developers/wds), with the [full table](https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip) as a backup. DuckDB uses the extra year for prior-year comparisons. GitHub saves the extract, both results tables, charts and summary when they change. A failed run leaves the published results intact.

To rerun the analysis without contacting Statistics Canada, check **Rebuild using the saved extract** when starting the workflow. This uses [the archived Ontario and Windsor observations](windsor_source.csv) and keeps the same reporting period.

## Web dashboard

The [browser app](docs/) uses HTML, CSS, JavaScript and SVG. It reads the two CSVs on the main branch and verifies their month coverage, Windsor totals and provincial breakdown before displaying them. If the published pair is unavailable or inconsistent, a banner identifies the dated backup bundled with the app. No API keys or local database are required.

The 6, 12 and 24 month windows end at the selected month and shorten at the start of the dataset. The small charts above them show up to 12 months. Changes in shares are measured in percentage points (pp).

Run `node --test tests/dashboard.test.mjs` with Node.js 22 or newer to check the current results and the backup. Run `python -m http.server 8000 --directory docs` to preview the app locally. GitHub Pages serves the contents of `docs/` from the root of the [gh-pages branch](https://github.com/michaelmhzou/windsor-truck-crossings-2026/tree/gh-pages). Publish that directory again after web code changes. Monthly data updates require no website deployment.

## Reproduce

Use Python 3.12 and run `python -m pip install -r requirements.txt` followed by `python refresh.py`. To reproduce the published report from the compact extract, run `python refresh.py --snapshot`. To reuse a previously extracted `24100052.csv` in this folder, run `python refresh.py --local`. To inspect the SQL alone, load the main CSV with `.pick` in [DuckDB Web Shell](https://shell.duckdb.org/) and run either SQL file.

Source: Adapted from Statistics Canada, [Vehicles entering Canada by land, by vehicle type and licence plate](https://doi.org/10.25318/2410005201-eng). Calculations and chart by the project author.
