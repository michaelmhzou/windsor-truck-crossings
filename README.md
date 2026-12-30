# Windsor Truck Border Crossings

**[Open the interactive dashboard](https://michaelmhzou.github.io/windsor-truck-crossings/)** · [Tableau Public](https://public.tableau.com/app/profile/michael.zou5283/viz/Windsor-Trucks-Portfolio/Borderworkloadbymonth) · [Download Power BI](https://raw.githubusercontent.com/michaelmhzou/windsor-truck-crossings/main/powerbi/Windsor.pbix) · [Explore the DAX model](powerbi/) · [View the SQL](analysis.sql)

**Can freight planners use Ontario's truck traffic trend to plan for Windsor?** This monthly analysis compares Canada-bound truck entries at Windsor with the rest of Ontario, adjusts for month length and tracks the share crossing the Gordie Howe International Bridge.

**[Read the October 2026 executive briefing (PDF, 2 pages)](Windsor-Freight-Briefing-2026-10.pdf)** for a snapshot of daily demand, Ontario comparisons and staffing considerations. The briefing uses preliminary figures and stays fixed as the dashboard updates.

### Tableau Public · Truck workload through October 2026

[Open both Tableau dashboards](https://public.tableau.com/app/profile/michael.zou5283/viz/Windsor-Trucks-Portfolio/Borderworkloadbymonth) · [View the year-over-year chart](tableau/Truck-Change.png)

Windsor recorded **131,870 entries in October**, up 4.39% from September. October had one more day, so average daily workload rose only **1.02%** to 4,253.87 entries. For daily staffing, the calendar-adjusted comparison gives a clearer picture of demand.

[![Monthly and daily truck entries at Windsor and elsewhere in Ontario, November 2024 to October 2026](tableau/Truck-Workload.png)](https://public.tableau.com/app/profile/michael.zou5283/viz/Windsor-Trucks-Portfolio/Borderworkloadbymonth)

**Try it.** Filter **Area** to Windsor and hover over a point to compare the two charts. Select September 2026 to see 126,327 entries on the card. Click blank chart space and set **Area** and **Period** to **(All)** to reset.

**How the measures work.** Daily entries divide monthly counts by calendar days. The second tab compares each month with the same month a year earlier, in entries and as a percentage of the prior count. The KPI uses `{ EXCLUDE [Area] : MAX([Period]) }` to find the latest selected month, then displays each area's value for that month. Ontario's overall change uses combined counts. Windsor's 29.65% increase and the 15.85% decline elsewhere left Ontario down 0.47% year over year.

*Tableau uses a fixed extract from [Statistics Canada table 24-10-0052-01](https://doi.org/10.25318/2410005201-eng). August–October 2026 figures are preliminary. The repository refresh does not update Tableau Public.*

<!-- snapshot -->
## October 2026 (preliminary)

Compared with October 2025, Windsor recorded **30,161 more entries (+29.65%)**. The rest of Ontario had **31,572 fewer entries (-15.85%)**, leaving the province with **1,411 fewer entries (-0.47%)** overall.

- **Workload.** Windsor handled **131,870 truck entries** (+4.39% from September). With 31 days in October and 30 in September, the daily average changed by **+1.02%**, from 4,211 to 4,254.
- **Bridge use.** The Gordie Howe International Bridge accounted for **35.24%** of Windsor entries (+2.90 percentage points from September). That represents 46,474 truck entries.

<details>
<summary>Windsor crossing volumes and 12-month chart</summary>

The daily average ranked **1 of 24** months by volume. The three-month average was **4,143 entries per day**.

| Crossing | Sep 2026 | Oct 2026 | Monthly change | Change in entries vs. Oct 2025 |
|---|---:|---:|---:|---:|
| Gordie Howe Bridge | 40,851 | 46,474 | +13.76% | +46,474 |
| Other Windsor ports | 85,476 | 85,396 | -0.09% | -16,313 |
| **Windsor total** | 126,327 | 131,870 | +4.39% | +30,161 |

![Monthly truck entries at Windsor by crossing, with prior-year totals](chart.png)

</details>

<details>
<summary>Ontario rankings and year-over-year trends</summary>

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

</details>
<!-- /snapshot -->

## What this means for freight planners

Use Windsor's daily average to set a local baseline for staffing. Compare it with the rest of Ontario to see whether a change extends beyond Windsor. Before changing shifts, check hourly arrivals and wait times at each crossing. A monthly average can hide a morning queue.

The bridge's share shows how traffic is distributed across Windsor. These counts cannot tell us which drivers switched routes or how much traffic the opening caused.

[![Power BI report for October 2026 showing Windsor traffic, bridge share, annual trends and four Ontario locations](powerbi/preview.png)](https://michaelmhzou.github.io/windsor-truck-crossings/)

*Power BI preview and download, October 2026 (preliminary). Choose **Home → Refresh** in Power BI Desktop to load the latest published results.*

**Try the [web dashboard](https://michaelmhzou.github.io/windsor-truck-crossings/).** Select **Sarnia** as the comparison and switch from **YoY change** to **Entries**. Compare the growth rates with the actual number of crossings, then export the four ranked locations for the selected month. No sign-in is required.

## How the analysis works

GitHub Actions runs the monthly refresh. Both dashboards use the same checked results. If a check fails, the workflow stops before publishing a new release.

```mermaid
flowchart TD
    A["Statistics Canada API or bulk CSV"] --> B["Python extracts 36 months"]
    S["Saved extract for offline runs"] --> B
    B --> C["DuckDB calculates 24 months of results"]
    C --> D{"Python and dashboard checks pass?"}
    D -->|No| E["Keep previous release"]
    D -->|Yes| F["Publish CSVs, charts and README on GitHub"]
    F --> G["Web dashboard on page load"]
    F --> H["Power BI on refresh"]
    style D fill:#fff4d8,stroke:#a46912,color:#432900
    style E fill:#fae9e4,stroke:#a74935,color:#682817
    style F fill:#dcf4ee,stroke:#007f78,color:#123e3b
```

[Data quality checks and recovery steps](DATA_QUALITY.md) · [Latest workflow runs](https://github.com/michaelmhzou/windsor-truck-crossings/actions/workflows/refresh.yml)

| Stage | What happens | Files |
|---|---|---|
| Collect | Python requests 36 months of Statistics Canada data. The extra year supports annual comparisons for all 24 reported months. | [Refresh script](refresh.py) · [Saved extract](windsor_source.csv) |
| Analyse | DuckDB calculates daily and rolling averages, year-over-year changes, bridge shares and location rankings. | [Windsor SQL](analysis.sql) · [Ontario SQL](benchmark.sql) |
| Check | Python independently recalculates growth, shares and daily volumes from source counts. Dashboard tests check the reporting months, rankings, shares and exports. | [Source checks](quality.py) · [Python tests](tests/test_quality.py) · [Dashboard tests](tests/dashboard.test.mjs) |
| Publish | GitHub Actions updates the tables, charts and figures above. The browser dashboard and Power BI model read the same two tables. | [Windsor CSV](monthly.csv) · [Ontario CSV](benchmark.csv) · [Workflow](.github/workflows/refresh.yml) |

## Data and method

Adapted from Statistics Canada, [Vehicles entering Canada by land, by vehicle type and licence plate, Table 24-10-0052-01](https://doi.org/10.25318/2410005201-eng). Each observation counts **truck entries into Canada** across all licence plates. A truck that crosses twice contributes two entries. Statistics Canada may revise preliminary counts.

<details>
<summary>Geography, source series and the bridge opening</summary>

| Geography | Statistics Canada vector |
|---|---|
| Windsor, Gordie Howe International Bridge | `v1951226056` |
| Windsor, all other ports combined | `v1296947283` |
| Ontario, all ports | `v1296946473` |
| Sarnia | `v1296947208` |
| Fort Erie | `v1296946653` |
| Niagara Falls – Queenston Bridge | `v1296946668` |

Windsor combines the first two series. Other Windsor ports include more than the Ambassador Bridge. Subtracting Windsor from the published provincial total gives the rest of Ontario, including ports outside the four ranked locations.

The bridge [opened July 27, 2026](https://www150.statcan.gc.ca/n1/daily-quotidien/260922/dq260922a-eng.htm). Before then it contributed zero entries, and its share was undefined. July includes five operating days. September versus August is the first comparison between two full months. A missing bridge count after opening prevents publication of an incomplete Windsor total.

</details>

<details>
<summary>Calculations, quality checks and CSV fields</summary>

- **Daily volume.** Divide entries by calendar days. The three-month daily rate divides total entries by total days across those months. The monthly average gives each month equal weight. Daily rates adjust for month length but still reflect holidays, weekday mix and seasonality.
- **Change over time.** The Windsor query uses `LAG` for the previous month and joins the same month a year earlier. The two crossing groups' annual changes must sum to Windsor's net change. The benchmark query uses `LAG` by location and checks the calendar interval. Blanks flag unavailable comparisons, partial bridge months or zero denominators.
- **Shares and ranks.** Bridge share uses Windsor as its denominator. Ontario share uses all provincial entries. Changes in share use unrounded values and are expressed in percentage points. `RANK` compares daily Windsor volumes over 24 months and separately ranks four locations by monthly entries.
- **Using the CSVs.** Windsor has one row per month. The comparison file has six. Filter to rows with a rank for the four locations or use the Ontario row alone for provincial totals. Summing all six rows double counts entries.
- **Revisions.** A source `p` flag marks preliminary data. The Windsor flag covers either crossing group. In the comparison file, `preliminary` refers to the location count and `province_preliminary` to the Ontario denominator.

</details>

## Reproduce the report

With Python 3.12, run these commands from the repository root to rebuild the tables, charts and monthly summary from the saved extract.

```sh
python -m pip install -r requirements.txt
python refresh.py --snapshot
```

For new observations, run `python refresh.py`. To use a full `24100052.csv` already in the repository root, run `python refresh.py --local`. To run either SQL query independently, load that CSV with `.pick` in the [DuckDB Web Shell](https://shell.duckdb.org/).

<details>
<summary>Cloud refresh and manual runs</summary>

[GitHub Actions](https://github.com/michaelmhzou/windsor-truck-crossings/actions/workflows/refresh.yml) checks for new data on the **26th of each month at 9:30 a.m. Windsor time** (America/Toronto) and when analysis code changes on `main`. It uses [Statistics Canada's Web Data Service](https://www.statcan.gc.ca/en/developers/wds) and falls back to the [full table](https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip). Failed checks leave the published results intact.

To start a manual run, select **Run workflow** on **main**. Choose **Rebuild using the saved extract** to keep the published reporting period and skip the download.

</details>

<details>
<summary>Dashboard testing and deployment</summary>

With Node.js 22 or newer, run `node --test tests/dashboard.test.mjs` to check both the current data and the bundled backup. Run `python -m http.server 8000 --directory docs` to preview the [web app](docs/) locally.

The dashboard checks both CSVs on `main` when it opens. If the files are unavailable or inconsistent, a banner identifies the dated backup. Trend windows of 6, 12 or 24 months end at the selected month and shorten when less history is available. The small charts show up to 12 months.

GitHub Pages serves the contents of `docs/` from the root of the [gh-pages branch](https://github.com/michaelmhzou/windsor-truck-crossings/tree/gh-pages). Republish that directory after web code changes. Monthly data updates require no deployment.

</details>
