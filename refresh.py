"""Refresh the published table, figure and summary with DuckDB."""
import argparse
import csv
import json
from datetime import datetime
from io import StringIO
from pathlib import Path
import shutil
import subprocess
import sysconfig
import tempfile
import urllib.request
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

import benchmark
import quality

# Trucks entering Canada, all licence plates. See benchmark.sql for location names.
VECTORS = tuple(int(v[1:]) for v in quality.VECTORS)
ROOT = Path(__file__).resolve().parent
URL = "https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip"
DATA = "24100052.csv"
API = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"
HEADERS = {"User-Agent": "WindsorTruckCrossings/1.0 (+https://github.com/michaelmhzou/windsor-truck-crossings-2026)"}
SNAPSHOT = ROOT / "windsor_source.csv"


def download(folder):
    payload = [{"vectorId": v, "latestN": 36} for v in VECTORS]
    request = urllib.request.Request(API, data=json.dumps(payload).encode(),
                                     headers={**HEADERS, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as src:
            series = json.load(src)
        with (folder / DATA).open("w", newline="", encoding="utf-8") as dest:
            writer = csv.writer(dest, lineterminator="\n")
            writer.writerow(["REF_DATE", "VECTOR", "VALUE", "SYMBOL"])
            for result in series:
                obj = result["object"]
                for point in obj["vectorDataPoint"]:
                    writer.writerow([point["refPer"][:7], f"v{obj['vectorId']}",
                                     point["value"], "p" if point["symbolCode"] == 1 else ""])
        print("Downloaded Ontario and port series from Statistics Canada.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Web Data Service unavailable ({exc}). Trying the full table.")
        request = urllib.request.Request(URL, headers=HEADERS)
        archive = folder / "source.zip"
        with urllib.request.urlopen(request, timeout=120) as src, archive.open("wb") as dest:
            shutil.copyfileobj(src, dest)
        with zipfile.ZipFile(archive) as z:
            with z.open(DATA) as src, (folder / DATA).open("wb") as dest:
                shutil.copyfileobj(src, dest)
        print("Downloaded full table from Statistics Canada.")


def run_sql(folder, sql):
    cli = shutil.which("duckdb") or shutil.which("duckdb", path=sysconfig.get_path("scripts"))
    if not cli:
        raise RuntimeError("Install the packages listed in requirements.txt.")
    result = subprocess.run(
        [cli, "-no-agent", "-batch", "-bail", "-csv", "-nullvalue", "", "-c", sql],
        cwd=folder, text=True, capture_output=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout


def query(folder):
    output = run_sql(folder, (ROOT / "analysis.sql").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(StringIO(output)))
    if len(rows) != 24 or any(not r["windsor_total_entries"] for r in rows):
        raise ValueError("Missing or duplicate monthly records. Review the two source series.")
    for row in rows:
        if not row["prior_year_windsor_total"] or not row["avg_daily_entries_3m"]:
            raise ValueError(f"Incomplete comparison history for {row['month']}.")
        if int(row["gordie_howe_yoy_delta"]) + int(row["other_ports_yoy_delta"]) != int(row["total_yoy_delta"]):
            raise ValueError(f"Route changes do not reconcile for {row['month']}.")
    required = ("gordie_howe_share_pct", "total_yoy_change_pct", "total_mom_change_pct",
                "daily_mom_change_pct", "other_ports_mom_change_pct")
    if any(not rows[-1][key] for key in required):
        raise ValueError("Latest month lacks a share or comparison.")
    existing = ROOT / "monthly.csv"
    if existing.exists():
        old = list(csv.DictReader(existing.read_text(encoding="utf-8").splitlines()))
        if old and rows[-1]["month"] < old[-1]["month"]:
            raise ValueError("The source is older than the published results.")
    # Retain enough observations to reproduce every prior-year comparison.
    selected = ", ".join(f"'v{vector}'" for vector in VECTORS)
    source_sql = f"""
        SELECT REF_DATE, VECTOR, "VALUE", SYMBOL
        FROM read_csv('24100052.csv', all_varchar = true)
        WHERE VECTOR IN ({selected})
          AND strptime(REF_DATE, '%Y-%m') >=
              strptime('{date(rows[-1]):%Y-%m}', '%Y-%m') - INTERVAL '35 months'
        ORDER BY REF_DATE, VECTOR
    """
    extract = run_sql(folder, source_sql)
    comparisons = run_sql(folder, (ROOT / "benchmark.sql").read_text(encoding="utf-8"))
    groups = benchmark.group_by_month(csv.DictReader(StringIO(comparisons)), rows)
    quality.validate(csv.DictReader(StringIO(extract)), rows, groups)
    return rows, output, extract, comparisons, groups


def date(row):
    return datetime.strptime(row["month"], "%Y-%m")


def annual_change(record):
    """Describe a change in entry counts without assuming the direction of growth."""
    delta = int(record["yoy_change_entries"])
    if not delta:
        return "the same number of entries"
    direction = "more" if delta > 0 else "fewer"
    return f"{abs(delta):,} {direction} entries ({float(record['yoy_change_pct']):+.2f}%)"


def summary(rows, group):
    current, previous = rows[-1], rows[-2]
    period = date(current)
    prior_month = date(previous)
    preliminary = any(r["preliminary"] == "true" for r in group.values())
    status = " (preliminary)" if preliminary else ""

    def change(key):
        value = current[key]
        return f"{float(value):+.2f}%" if value else "—"

    rank = int(current["daily_rank_24m"])
    share = f"**{float(current['gordie_howe_share_pct']):.2f}%** of Windsor entries"
    if current["gordie_howe_share_change_pp"]:
        delta = float(current["gordie_howe_share_change_pp"])
        share += f" ({delta:+.2f} percentage points from {prior_month:%B})"
    lines = [
        f"## {period:%B %Y}{status}",
        "",
        f"Compared with {period:%B} {period.year - 1}, Windsor recorded **{annual_change(group['Windsor'])}**. "
        f"The rest of Ontario had **{annual_change(group[benchmark.REST])}**, "
        f"leaving the province with **{annual_change(group[benchmark.PROVINCE])}** overall.",
        "",
        f"- **Workload.** Windsor handled **{int(current['windsor_total_entries']):,} truck entries** "
        f"({change('total_mom_change_pct')} from {prior_month:%B}). "
        f"With {current['days_in_month']} days in {period:%B} and {previous['days_in_month']} "
        f"in {prior_month:%B}, the daily average changed by **{change('daily_mom_change_pct')}**, "
        f"from {float(previous['avg_daily_entries']):,.0f} to {float(current['avg_daily_entries']):,.0f}.",
        f"- **Bridge use.** The Gordie Howe International Bridge accounted for {share}. "
        f"That represents {int(current['gordie_howe_entries']):,} truck entries.",
        "",
        "<details>",
        "<summary>Windsor crossing volumes and 12-month chart</summary>",
        "",
        f"The daily average ranked **{rank} of 24** months by volume. "
        f"The three-month average was **{float(current['avg_daily_entries_3m']):,.0f} entries per day**.",
        "",
        f"| Crossing | {prior_month:%b %Y} | {period:%b %Y} | Monthly change | "
        f"Change in entries vs. {period:%b} {period.year - 1} |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, prefix, count in [
        ("Gordie Howe Bridge", "gordie_howe", "gordie_howe_entries"),
        ("Other Windsor ports", "other_ports", "other_port_entries"),
        ("**Windsor total**", "total", "windsor_total_entries"),
    ]:
        prior = f"{int(previous[count]):,}" if previous[count] else "—"
        lines.append(f"| {label} | {prior} | {int(current[count]):,} | "
                     f"{change(prefix + '_mom_change_pct')} | "
                     f"{int(current[prefix + '_yoy_delta']):+,} |")

    lines.extend(["", "![Monthly truck entries at Windsor by crossing, with prior-year totals](chart.png)",
                  "", "</details>"])
    return "\n".join(lines)


def chart(rows, target):
    data = rows[-12:]
    x = list(range(len(data)))
    other = [int(r["other_port_entries"]) for r in data]
    bridge = [int(r["gordie_howe_entries"] or 0) for r in data]
    prior = [int(r["prior_year_windsor_total"] or 0) for r in data]
    ink, teal, grey = "#142F44", "#007F78", "#516777"
    fig, ax = plt.subplots(figsize=(12, 6.1))
    fig.subplots_adjust(left=.078, right=.98, top=.745, bottom=.18)
    fig.text(.06, .9, "Truck entries into Canada at Windsor", weight="bold", size=23, color=ink)
    fig.text(.06, .839, f"{date(data[0]):%B %Y} – {date(data[-1]):%B %Y}    /    "
             "Percentages show Gordie Howe's share of all Windsor entries", size=12, color=grey)
    ax.bar(x, other, .65, color="#BFD4E4", label="Other Windsor ports")
    ax.bar(x, bridge, .65, bottom=other, color=teal, label="Gordie Howe Bridge")
    ax.scatter(x, [v if v else float("nan") for v in prior], color=ink, s=180,
               marker="_", linewidths=2.5, zorder=4, label="Windsor total one year earlier")
    ax.legend(loc="lower left", bbox_to_anchor=(-.015, .985), ncol=3, frameon=False,
              fontsize=11, labelcolor=ink)
    for i, r in enumerate(data):
        if r["gordie_howe_share_pct"]:
            label = f"{float(r['gordie_howe_share_pct']):.2f}%"
            if r["month"] == "2026-07":
                label += "*"
            ax.annotate(label, (i, max(other[i]+bridge[i], prior[i])),
                        xytext=(0, 8), textcoords="offset points", ha="center",
                        fontsize=11, weight="bold", color=teal)
    ax.set_ylim(0, 1.17 * max(prior + [a+b for a, b in zip(other, bridge)]))
    ax.set_xticks(x, [date(r).strftime("%b\n%Y" if i == 0 or date(r).month == 1 else "%b")
                     for i, r in enumerate(data)])
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DFE7ED")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y/1000:g}k" if y else "0"))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8, labelsize=11, colors=grey)
    ax.margins(x=.018)
    note = "Source: Statistics Canada, Table 24-10-0052-01."
    if any(r["month"] == "2026-07" for r in data):
        note += "   * Bridge opened July 27, 2026."
    if any(r["preliminary"] == "true" for r in data):
        note += "   Includes preliminary counts."
    fig.text(.06, .048, note, size=10, color=grey)
    fig.savefig(target, dpi=135, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Use an existing 24100052.csv")
    parser.add_argument("--snapshot", action="store_true", help="Rebuild from the saved Windsor extract")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if args.snapshot:
            shutil.copyfile(SNAPSHOT, folder / DATA)
        elif not args.local:
            download(folder)
        rows, output, extract, comparisons, groups = query(ROOT if args.local else folder)
        report = (ROOT / "README.md").read_text(encoding="utf-8")
        before, section = report.split("<!-- snapshot -->")
        _, after = section.split("<!-- /snapshot -->")
        headline = "\n\n".join([
            summary(rows, groups[rows[-1]["month"]]),
            "<details>\n<summary>Ontario rankings and year-over-year trends</summary>",
            benchmark.summary(groups),
            "</details>",
        ])
        report = before + "<!-- snapshot -->\n" + headline + "\n<!-- /snapshot -->" + after
        chart(rows, folder / "chart.png")
        benchmark.chart(groups, folder / "benchmark.png")
        shutil.copyfile(folder / "chart.png", ROOT / "chart.png")
        shutil.copyfile(folder / "benchmark.png", ROOT / "benchmark.png")
        (ROOT / "benchmark.csv").write_text(comparisons, encoding="utf-8", newline="\n")
        SNAPSHOT.write_text(extract, encoding="utf-8", newline="\n")
        (ROOT / "monthly.csv").write_text(output, encoding="utf-8", newline="\n")
        (ROOT / "README.md").write_text(report, encoding="utf-8", newline="\n")
        print(headline)


if __name__ == "__main__":
    main()
