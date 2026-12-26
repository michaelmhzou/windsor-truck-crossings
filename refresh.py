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

ROOT = Path(__file__).resolve().parent
URL = "https://www150.statcan.gc.ca/n1/tbl/csv/24100052-eng.zip"
DATA = "24100052.csv"
API = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"
HEADERS = {"User-Agent": "WindsorTruckCrossings/1.0 (+https://github.com/michaelmhzou/windsor-truck-crossings-2026)"}
SNAPSHOT = ROOT / "windsor_source.csv"


def download(folder):
    payload = [{"vectorId": v, "latestN": 36} for v in (1296947283, 1951226056)]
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
        print("Downloaded Windsor series from Statistics Canada.")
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


def query(folder):
    cli = shutil.which("duckdb") or shutil.which("duckdb", path=sysconfig.get_path("scripts"))
    if not cli:
        raise RuntimeError("Install the packages listed in requirements.txt.")
    result = subprocess.run(
        [cli, "-no-agent", "-batch", "-bail", "-csv", "-nullvalue", "",
         "-c", (ROOT / "analysis.sql").read_text(encoding="utf-8")],
        cwd=folder, text=True, capture_output=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    rows = list(csv.DictReader(StringIO(result.stdout)))
    if len(rows) != 24 or any(not r["windsor_total_entries"] for r in rows):
        raise ValueError("Missing or duplicate monthly records. Review the two source series.")
    if not rows[-1]["gordie_howe_share_pct"] or not rows[-1]["total_yoy_change_pct"]:
        raise ValueError("Latest month lacks a share or year-over-year comparison.")
    existing = ROOT / "monthly.csv"
    if existing.exists():
        old = list(csv.DictReader(existing.read_text(encoding="utf-8").splitlines()))
        if old and rows[-1]["month"] < old[-1]["month"]:
            raise ValueError("The source is older than the published results.")
    # Retain enough observations to reproduce every prior-year comparison.
    source_sql = f"""
        SELECT REF_DATE, VECTOR, "VALUE", SYMBOL
        FROM read_csv('24100052.csv', all_varchar = true)
        WHERE VECTOR IN ('v1951226056', 'v1296947283')
          AND strptime(REF_DATE, '%Y-%m') >=
              strptime('{date(rows[-1]):%Y-%m}', '%Y-%m') - INTERVAL '35 months'
        ORDER BY REF_DATE, VECTOR
    """
    extract = subprocess.run(
        [cli, "-no-agent", "-batch", "-bail", "-csv", "-nullvalue", "", "-c", source_sql],
        cwd=folder, text=True, capture_output=True, check=True,
    )
    return rows, result.stdout, extract.stdout


def date(row):
    return datetime.strptime(row["month"], "%Y-%m")


def summary(rows):
    current = rows[-1]
    previous = rows[-2]
    share = float(current["gordie_howe_share_pct"])
    yoy = float(current["total_yoy_change_pct"])
    status = " (preliminary)" if current["preliminary"] == "true" else ""
    text = (f"**{date(current):%B %Y}{status}** · The Gordie Howe International Bridge "
            f"accounted for **{share:.2f}%** of truck entries into Canada at Windsor "
            f"({int(current['gordie_howe_entries']):,} of "
            f"{int(current['windsor_total_entries']):,}). "
            f"Total entries changed by **{yoy:+.2f}%** from {date(current):%B} "
            f"{date(current).year - 1}.")
    if previous["month"] > "2026-07" and previous["gordie_howe_share_pct"]:
        prior = float(previous["gordie_howe_share_pct"])
        text += (f"\n\nThe bridge's share was {prior:.2f}% in {date(previous):%B %Y}, "
                 f"a month-to-month change of **{share - prior:+.2f} percentage points**.")
    return text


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
            label = f"{float(r['gordie_howe_share_pct']):.1f}%"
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
        rows, output, extract = query(ROOT if args.local else folder)
        report = (ROOT / "README.md").read_text(encoding="utf-8")
        before, section = report.split("<!-- snapshot -->")
        _, after = section.split("<!-- /snapshot -->")
        headline = summary(rows)
        report = before + "<!-- snapshot -->\n" + headline + "\n<!-- /snapshot -->" + after
        chart(rows, folder / "chart.png")
        shutil.copyfile(folder / "chart.png", ROOT / "chart.png")
        SNAPSHOT.write_text(extract, encoding="utf-8", newline="\n")
        (ROOT / "monthly.csv").write_text(output, encoding="utf-8", newline="\n")
        (ROOT / "README.md").write_text(report, encoding="utf-8", newline="\n")
        print(headline)


if __name__ == "__main__":
    main()
