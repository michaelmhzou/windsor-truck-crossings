# Windsor Truck Border Crossings

How much of Windsor's truck traffic into Canada uses the Gordie Howe International Bridge? How does total traffic compare with the same month a year earlier?

<!-- snapshot -->
**October 2026 (preliminary)** · The Gordie Howe International Bridge accounted for **35.24%** of truck entries into Canada at Windsor (46,474 of 131,870). Total entries changed by **+29.65%** from October 2025.

The bridge's share was 32.34% in September 2026, a month-to-month change of **+2.90 percentage points**.
<!-- /snapshot -->

![Monthly truck entries at Windsor by crossing, with prior-year totals](chart.png)

[Monthly results · 24 months](monthly.csv) · [DuckDB query](analysis.sql) · [Statistics Canada table](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2410005201)

## Refresh in the cloud

GitHub Actions checks for new data on the **26th of each month at 9:30 a.m. Windsor time** (America/Toronto). It also runs when the analysis code changes on main.

To refresh manually, open [Refresh Windsor crossings](https://github.com/michaelmhzou/windsor-truck-crossings-2026/actions/workflows/refresh.yml), select **Run workflow** on **main** and confirm. The runner requests the latest 36 months from [Statistics Canada's Web Data Service](https://www.statcan.gc.ca/en/developers/wds), with the [full table](https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip) as a backup. DuckDB uses the extra year for prior-year comparisons. GitHub saves the extract, monthly results, chart and summary when they change. A failed run leaves the published results intact.

To rerun the analysis without contacting Statistics Canada, check **Rebuild using the saved extract** when starting the workflow. This uses [the archived Windsor observations](windsor_source.csv) and keeps the same reporting period.

## How to read the results

- Statistics Canada table **24-10-0052-01** counts truck entry events into Canada. A truck that crosses twice contributes two entries.
- The Windsor total combines Gordie Howe (`v1951226056`) and all other Windsor locations (`v1296947283`). The second series includes more than the Ambassador Bridge.
- The bridge share divides bridge entries by the Windsor total. The bridge [opened July 27, 2026](https://www150.statcan.gc.ca/n1/daily-quotidien/260922/dq260922a-eng.htm), so July covers only five days of bridge traffic. Earlier shares are blank. A missing observation after opening prevents publication of an incomplete total.
- The SQL joins each month to the same calendar month a year earlier. The chart shows the latest 12 months. The CSV flags a month as preliminary when either source observation has a `p` symbol. Statistics Canada may revise the counts.
- Changes in volume and route share alone cannot establish why traffic changed or which trucks switched routes.

## Reproduce

Use Python 3.12 and run `python -m pip install -r requirements.txt` followed by `python refresh.py`. To reuse a previously extracted `24100052.csv` in this folder, run `python refresh.py --local`. To inspect the SQL alone, load the main CSV with `.pick` in [DuckDB Web Shell](https://shell.duckdb.org/) and paste the query.

Source: Adapted from Statistics Canada, [Vehicles entering Canada by land, by vehicle type and licence plate](https://doi.org/10.25318/2410005201-eng). Calculations and chart by the project author.
