"""Validate and present the Ontario truck-entry comparisons produced by DuckDB."""
from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


PROVINCE = "Ontario"
REST = "Ontario excluding Windsor"
PORTS = ("Windsor", "Sarnia", "Fort Erie", "Queenston Bridge")


def group_by_month(records, windsor):
    """Require the same reporting periods, counts and comparison history in both reports."""
    groups = {}
    for row in records:
        month, name = row["month"], row["location"]
        group = groups.setdefault(month, {})
        if name in group or not row["entries"] or int(row["entries"]) < 0:
            raise ValueError(f"Invalid entry count or duplicate for {name} in {month}")
        if not row["prior_year_entries"] or not row["yoy_change_pct"]:
            raise ValueError(f"Missing annual comparison for {name} in {month}")
        group[name] = row

    if sorted(groups) != [r["month"] for r in windsor]:
        raise ValueError("The Windsor and Ontario reporting periods differ.")
    for row in windsor:
        month = row["month"]
        group = groups[month]
        if set(group) != set(PORTS) | {PROVINCE, REST}:
            raise ValueError(f"Incomplete Ontario geography for {month}")
        for field, source in (("entries", "windsor_total_entries"),
                              ("prior_year_entries", "prior_year_windsor_total")):
            counts = {name: int(record[field]) for name, record in group.items()}
            if counts["Windsor"] != int(row[source]):
                raise ValueError(f"Windsor counts disagree for {month} ({field})")
            if counts["Windsor"] + counts[REST] != counts[PROVINCE]:
                raise ValueError(f"Ontario counts do not reconcile for {month} ({field})")
            if sum(counts[name] for name in PORTS) > counts[PROVINCE]:
                raise ValueError(f"Selected ports exceed the Ontario total in {month}")
    return groups


def summary(groups):
    month = max(groups)
    group = groups[month]
    period = datetime.strptime(month, "%Y-%m")
    windsor, rest = group["Windsor"], group[REST]
    growth = float(windsor["yoy_change_pct"])
    reference = float(rest["yoy_change_pct"])
    change = float(windsor["ontario_share_yoy_pp"])
    lines = [
        f"## Windsor and the rest of Ontario in {period:%B %Y}",
        "",
        f"Compared with {period:%B} {period.year - 1}, truck entries changed by "
        f"**{growth:+.2f}% in Windsor** and **{reference:+.2f}% elsewhere in Ontario**. "
        f"Windsor accounted for **{float(windsor['ontario_share_pct']):.2f}%** of Ontario entries "
        f"({change:+.2f} percentage points year over year).",
        "",
        "![Year-over-year change in monthly truck entries in Windsor and the rest of Ontario](benchmark.png)",
        "",
        "| Rank | Location | Entries | Entry change vs. last year | YoY growth | Share of Ontario |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    locations = sorted(PORTS, key=lambda name: int(group[name]["rank_among_four"]))
    for name in [*locations, REST, PROVINCE]:
        row = group[name]
        lines.append(
            f"| {row['rank_among_four'] or '—'} | {name} | {int(row['entries']):,} "
            f"| {int(row['yoy_change_entries']):+,} | {float(row['yoy_change_pct']):+.2f}% "
            f"| {float(row['ontario_share_pct']):.2f}% |"
        )
    lines += ["", "Ranks cover the four selected locations. The last two rows are benchmarks "
              "and overlap with the locations above."]
    if any(row["preliminary"] == "true" for row in group.values()):
        lines.append("The table includes preliminary counts. See the CSV for individual flags.")
    return "\n".join(lines)


def chart(groups, target):
    months = sorted(groups)[-12:]
    dates = [datetime.strptime(month, "%Y-%m") for month in months]
    x = list(range(len(months)))
    ink, grey = "#142F44", "#516777"
    fig, ax = plt.subplots(figsize=(12, 5.5))
    fig.subplots_adjust(left=.082, right=.962, top=.72, bottom=.20)
    fig.text(.06, .90, "How does Windsor compare with the rest of Ontario?",
             weight="bold", size=21, color=ink)
    fig.text(.06, .83, "Truck entries into Canada vs. the same month a year earlier",
             size=12, color=grey)
    ax.axhline(0, color="#8196A5", lw=1.2)
    for name, color, marker, style in [
        ("Windsor", "#007F78", "o", "-"), (REST, "#91451B", "s", "--")
    ]:
        values = [float(groups[m][name]["yoy_change_pct"]) for m in months]
        ax.plot(x, values, color=color, marker=marker, lw=2.6, ms=6, linestyle=style,
                label=f"{name}  ({values[-1]:+.1f}% in {dates[-1]:%b})")
    ax.legend(loc="lower left", bbox_to_anchor=(-.02, 1.0), frameon=False, ncol=2,
              fontsize=11, labelcolor=ink)
    ax.set_xticks(x, [d.strftime("%b\n%Y" if i == 0 or d.month == 1 else "%b")
                       for i, d in enumerate(dates)])
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DFE7ED")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8, labelsize=11, colors=grey)
    ax.margins(x=.02, y=.12)
    note = "Source: Statistics Canada, Table 24-10-0052-01."
    if "2026-07" in months:
        note += "   Gordie Howe opened July 27, 2026."
    if any(groups[m][REST]["preliminary"] == "true" for m in months):
        note += "   Includes preliminary counts."
    fig.text(.06, .045, note, size=10, color=grey)
    fig.savefig(target, dpi=135, facecolor="white")
    plt.close(fig)
