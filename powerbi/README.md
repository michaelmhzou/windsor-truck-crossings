# Windsor freight report

[Download Windsor.pbix](https://raw.githubusercontent.com/michaelmhzou/windsor-truck-crossings/main/powerbi/Windsor.pbix) · [Inspect the DAX and Power Query code](Windsor.SemanticModel/model.bim) · [Read the methodology](../README.md#data-and-method)

![October 2026 Power BI report for Windsor truck entries](preview.png)

## A question for freight planners

How much of the change in Windsor traffic can a province-wide trend explain? In October 2026, Windsor recorded **30,161 more entries** than a year earlier. The rest of Ontario recorded **31,572 fewer**. Together those changes imply a decline of just **1,411** across Ontario. The provincial total masks two large changes in opposite directions.

Check Windsor's capacity assumptions separately from the province-wide forecast. Before adjusting staffing, compare hourly arrivals and wait times. These monthly counts cannot identify a truck switching routes or establish the effect of the bridge.

## Explore the report

1. Open **Windsor.pbix** in Power BI Desktop. The saved data and the preview cover the 24 months ending in October 2026. The October figures are preliminary.
2. Pick **June 2026** to see the baseline before the bridge opened. Clear June and pick **July** to see the first five days of bridge traffic. Compare **August** with **October**, when the share rose from 28.31% to 35.24%.
3. Hover over the stacked columns for counts or the lines for annual growth. The cards and table use the latest selected month. Both charts show up to 12 months ending then. Clear all selections to return to the latest available month.
4. Choose **Home → Refresh** to import the latest [Windsor](../monthly.csv) and [Ontario](../benchmark.csv) results from GitHub. If prompted, choose **Anonymous** for the public CSVs. The monthly GitHub job updates these sources. The saved PBIX and preview are dated examples and require a new save and export to change.

The October PBIX still uses the previous repository address. Both CSVs returned identical data at the old and current addresses on December 26, 2026. If the download stops refreshing, open the [editable project](Windsor.pbip) from a copy of this repository, choose **Refresh**, then use **Save As** to create a new PBIX. The project uses the current addresses.

## How the model works

The [Power BI project](Windsor.pbip) is the editable source. Download the repository and keep the report and semantic model folders adjacent to the project file. Open it and choose **Refresh** to populate the local model. No local CSV paths, credentials or data cache are included in the project source.

| Table | Grain | Role |
|---|---|---|
| Windsor | One row per month | Supplies the reporting month, traffic counts, daily averages and bridge share |
| Ports | One row per month and geography | Supplies the trend axis, prior-year counts, rankings and provincial totals |

The two tables are intentionally disconnected. The slicer filters Windsor. The DAX measures use the most recent selected month as a cutoff and the independent Ports axis for history. This keeps earlier months visible even when the reader selects one month.

- **Bridge share** divides bridge entries by all Windsor entries. Pre-opening months display a label. July 2026 includes only five operating days.
- **Ontario share** uses the published Ontario row as its denominator. The provincial total and Ontario excluding Windsor overlap with the selected locations, so adding all six rows would double count entries.
- **Annual growth** compares each location with its own prior-year value. The table uses DuckDB's rank among the four selected locations and omits aggregate rows. The first card rounds large counts to thousands. The table shows exact counts.

## Reconciliation checks

These values were checked in Power BI Desktop against the October 2026 extract. Statistics Canada may revise them.

| Selected month | Windsor entries | Gordie Howe share | Windsor YoY |
|---|---:|---:|---:|
| June 2026 | 116,504 | Pre-opening | +34.81% |
| July 2026 | 112,675 | 3.65% | +25.82% |
| October 2026 | 131,870 | 35.24% | +29.65% |

Source adapted from Statistics Canada, [Table 24-10-0052-01](https://doi.org/10.25318/2410005201-eng). Counts measure truck entry events into Canada.
