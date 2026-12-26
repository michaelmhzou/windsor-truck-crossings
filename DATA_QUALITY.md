# Data quality for Windsor truck crossings

[Project overview](README.md#how-the-analysis-works) · [Source series](README.md#data-and-method) · [Refresh history](https://github.com/michaelmhzou/windsor-truck-crossings-2026/actions/workflows/refresh.yml)

**Publication rule.** A new release must reconcile with Statistics Canada's source counts and pass both test suites. GitHub Actions runs these checks before committing the extract, two result tables, two charts and monthly summary together. A failed check leaves the previous published results in place.

## A worked example

The preliminary October 2026 release illustrates why the checks use counts as well as percentages.

| Question | Calculation | Result |
|---|---|---:|
| Do the two Windsor series add up? | 46,474 Gordie Howe entries + 85,396 other entries | 131,870 |
| Does the bridge share use the local denominator? | 46,474 ÷ 131,870 | 35.24% |
| Do local changes explain the Ontario change? | +30,161 Windsor entries − 31,572 elsewhere | −1,411 |
| Does the published Ontario series agree? | 299,544 entries in October 2026 − 300,955 in October 2025 | −1,411 |

The two annual changes reconcile in **entries**. Adding the local growth rates would be misleading because each has a different starting volume. The [saved Windsor](docs/monthly.csv) and [Ontario](docs/benchmark.csv) tables preserve this example even when the current release changes.

## What runs automatically

The [refresh script](refresh.py) runs both DuckDB queries. [Python validation](quality.py) reads the original count strings from the extract and recomputes the measures independently of SQL. Counts, dates and flags must match exactly. A two-decimal rate can differ from its unrounded value by at most 0.005 in the displayed units, with a small allowance for floating-point arithmetic.

| Risk | Check | Example of a rejected result |
|---|---|---|
| Missing or duplicate observations | Require one count per active vector per calendar month across 36 months. Accept only finite, non-negative whole numbers. | A duplicate Sarnia row, a missing month in the prior year or a count of 40.1 |
| Incorrect bridge history | Allow absent or blank bridge observations before July 2026. Require a count from July onward. Leave the share blank before opening. | A missing July count or an August change calculated against July's five operating days |
| Incomplete reporting period | Require 24 consecutive Windsor months and six distinct geographies per month in the comparison file. Match their periods and reject a latest month older than the published one. | A September extract replacing an October release |
| Incorrect comparisons | Match each location to its own source count 12 calendar months earlier. Recalculate annual differences, growth rates and Ontario shares. | Both tables agree on the same incorrect Windsor growth rate |
| Misleading daily volume | Check calendar days, daily averages, three-month rates and daily ranks. Divide three months of entries by the total days in those months. | Giving February and March equal weight in a daily rate |
| Double counting | [Reconcile both years](benchmark.py) against Ontario. The four ranked locations cannot exceed the provincial count. Windsor and all other Ontario ports must sum to the province. | Adding Ontario to its component locations |
| Unmarked revisions | Compare the source `p` symbol with the current location and provincial flags. Windsor inherits either crossing's flag. The rest of Ontario inherits either Windsor's or Ontario's flag. | Reporting a preliminary denominator as final |
| Unusable outputs | Rebuild both CSVs from the saved extract, compare every parsed row, check Power BI import columns and verify the dashboard's four-location export. | A missing model column, mismatched month or exported provincial total |

**Bridge comparisons.** July 2026 counts towards Windsor's total and has a reported share. August was the first full month. September versus August was the first valid monthly comparison for bridge volume and share. Changes in share use unrounded percentages and are reported in percentage points.

**Revisions.** A corrected count for the same reporting month is allowed. The workflow saves changed results in Git. Compare the [extract history](https://github.com/michaelmhzou/windsor-truck-crossings-2026/commits/main/windsor_source.csv) to distinguish a revised observation from a new month. A successful run can also leave the release unchanged.

## Run the checks locally

Use Python 3.12 and Node.js 22 or newer from the repository root. After installing dependencies, both suites run offline. The download test simulates a timeout and a ZIP response.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node --test tests/dashboard.test.mjs
```

The [Python suite](tests/test_quality.py) uses temporary files for invalid inputs. The [dashboard suite](tests/dashboard.test.mjs) checks the current CSV pair and the dated web backup separately. For a complete local rebuild, run `python refresh.py --snapshot` and then repeat both suites. A rebuild writes the local report files.

## Check Power BI

The automated tests check the editable model's CSV sources and column names. They also compare the saved CSV figures with [three documented Power BI Desktop selections](powerbi/README.md#reconciliation-checks). They do not execute DAX or inspect the rendered report.

After a model or visual change, open the [saved report](powerbi/Windsor.pbix) in Power BI Desktop. Before refreshing, select each month separately and compare the exact Windsor count, bridge share and annual growth with the reference table. After **Home → Refresh**, compare the latest month with [monthly.csv](monthly.csv) and the four ranked rows with [benchmark.csv](benchmark.csv). Revisions can change the refreshed figures. Record the reporting period when replacing a preview or reference value.

## If a refresh fails

1. Open the [failed run](https://github.com/michaelmhzou/windsor-truck-crossings-2026/actions/workflows/refresh.yml) and identify the first failing step. Note the month, location, vector or field in the error.
2. For a download failure, check whether the bulk ZIP fallback succeeded. For a count discrepancy, compare the affected series with [Statistics Canada table 24-10-0052-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2410005201). Keep missing counts blank while investigating.
3. Run the saved extract through the checks to isolate input changes from code changes. If the saved data passes and the new release is incomplete, retry when the source is complete. If both fail, correct the query, validation or model and rerun both suites.
4. Run **Refresh Windsor crossings** on `main` with the saved-extract option cleared to fetch current data. Verify the reporting month and preliminary status in the README and dashboard.

The [web dashboard](docs/app.js) also checks both published files when it opens. If the pair is inconsistent or unavailable, the app labels its dated backup. If neither pair passes, it displays an error. Power BI reads GitHub when refreshed and does not use this web fallback.
