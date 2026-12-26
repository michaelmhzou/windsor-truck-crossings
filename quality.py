"""Check the two DuckDB reports against the original 36 months of observations."""
from calendar import monthrange
from decimal import Decimal, InvalidOperation
from math import isclose


OTHER = "v1296947283"
BRIDGE = "v1951226056"
ONTARIO = "v1296946473"
PEERS = {"Sarnia": "v1296947208", "Fort Erie": "v1296946653", "Queenston Bridge": "v1296946668"}
VECTORS = (OTHER, BRIDGE, *PEERS.values(), ONTARIO)
OPENING = "2026-07"


def history(end):
    """Generate calendar keys independently of the rows returned by SQL."""
    year, month = map(int, end.split("-"))
    last = year * 12 + month - 1
    return [f"{i // 12:04d}-{i % 12 + 1:02d}" for i in range(last - 35, last + 1)]


def observations(records, end):
    months = {month: {} for month in history(end)}
    flagged = set()
    for record in records:
        month, vector = record["REF_DATE"], record["VECTOR"]
        label = f"{month} {vector}"
        if month not in months or vector not in VECTORS:
            raise ValueError(f"Unexpected observation: {label}")
        if vector in months[month]:
            raise ValueError(f"Duplicate observation: {label}")
        raw = record["VALUE"]
        # The API sometimes supplies empty bridge rows where the bulk file omits them.
        if vector == BRIDGE and month < OPENING:
            if raw:
                raise ValueError(f"Bridge count before opening: {label}")
            months[month][vector] = None
            continue
        try:
            value = Decimal(raw)
        except (InvalidOperation, TypeError) as exc:
            raise ValueError(f"Missing or invalid count: {label}") from exc
        if not value.is_finite() or value < 0 or value != value.to_integral_value():
            raise ValueError(f"Expected a non-negative whole count: {label}")
        months[month][vector] = int(value)
        if record["SYMBOL"] == "p":
            flagged.add((month, vector))
    for month, counts in months.items():
        if month < OPENING:
            counts.setdefault(BRIDGE, None)
        missing = set(VECTORS) - counts.keys()
        if missing:
            raise ValueError(f"Missing observations for {month}: {sorted(missing)}")
    return months, flagged


def check(row, field, expected):
    """Allow half a unit in the last published decimal place for rounded rates."""
    actual = row[field]
    if isinstance(expected, float):
        valid = actual != "" and isclose(float(actual), expected, rel_tol=0, abs_tol=0.005000001)
    else:
        valid = actual == ("" if expected is None else str(expected).lower())
    if not valid:
        place = row.get("location", "Windsor")
        raise ValueError(f"{row['month']} {place} {field}: expected {expected}, got {actual!r}")


def growth(current, prior):
    return 100 * (current - prior) / prior if prior else None


def validate(records, rows, groups):
    source, flags = observations(records, rows[-1]["month"])
    months = list(source)
    if [row["month"] for row in rows] != months[12:]:
        raise ValueError("Expected 24 consecutive reporting months")

    days = [monthrange(*map(int, month.split("-")))[1] for month in months]
    totals = [r[OTHER] + (r[BRIDGE] or 0) for r in source.values()]
    daily = [n / d for n, d in zip(totals, days)]
    for i, row in enumerate(rows, 12):
        month, prior = months[i], months[i - 12]
        now, old = source[month], source[prior]
        bridge = now[BRIDGE]
        preliminary = (month, OTHER) in flags or (month, BRIDGE) in flags
        province_flag = (month, ONTARIO) in flags
        check(row, "preliminary", preliminary)
        check(row, "other_port_entries", now[OTHER])
        check(row, "gordie_howe_entries", bridge)
        check(row, "days_in_month", days[i])
        check(row, "avg_daily_entries", daily[i])
        check(row, "daily_rank_24m", 1 + sum(d > daily[i] for d in daily[12:]))
        check(row, "avg_daily_entries_3m", sum(totals[i-2:i+1]) / sum(days[i-2:i+1]))
        check(row, "avg_monthly_entries_3m", sum(totals[i-2:i+1]) / 3)
        check(row, "total_yoy_change_pct", growth(totals[i], totals[i-12]))
        check(row, "total_mom_change_pct", growth(totals[i], totals[i-1]))
        check(row, "daily_mom_change_pct", growth(daily[i], daily[i-1]))
        check(row, "gordie_howe_yoy_delta", (bridge or 0) - (old[BRIDGE] or 0))
        check(row, "prior_year_other_port_entries", old[OTHER])
        check(row, "other_ports_yoy_change_pct", growth(now[OTHER], old[OTHER]))
        check(row, "other_ports_mom_change_pct", growth(now[OTHER], source[months[i-1]][OTHER]))
        check(row, "other_ports_yoy_delta", now[OTHER] - old[OTHER])
        share = 100 * bridge / totals[i] if bridge is not None and totals[i] else None
        check(row, "gordie_howe_share_pct", share)
        previous = source[months[i-1]][BRIDGE]
        full = months[i-1] > OPENING
        change = None
        if full and share is not None and totals[i-1]:
            change = share - 100 * previous / totals[i-1]
        check(row, "gordie_howe_share_change_pp", change)
        check(row, "gordie_howe_mom_change_pct", growth(bridge, previous) if full else None)

        for location, result in groups[month].items():
            if location == "Windsor":
                n, base, flag = totals[i], totals[i-12], preliminary
            elif location == "Ontario excluding Windsor":
                n, base = now[ONTARIO] - totals[i], old[ONTARIO] - totals[i-12]
                flag = province_flag or preliminary
            else:
                vector = ONTARIO if location == "Ontario" else PEERS[location]
                n, base, flag = now[vector], old[vector], (month, vector) in flags
            check(result, "entries", n)
            check(result, "avg_daily_entries", n / days[i])
            check(result, "prior_year_entries", base)
            check(result, "yoy_change_entries", n - base)
            check(result, "yoy_change_pct", growth(n, base))
            check(result, "ontario_share_pct", 100 * n / now[ONTARIO] if now[ONTARIO] else None)
            share_change = None
            if now[ONTARIO] and old[ONTARIO]:
                share_change = 100 * (n / now[ONTARIO] - base / old[ONTARIO])
            check(result, "ontario_share_yoy_pp", share_change)
            check(result, "preliminary", flag)
            check(result, "province_preliminary", province_flag)
