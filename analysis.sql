-- Statistics Canada table 24-10-0052-01, trucks entering Canada.
-- Each vector should have one observation per reporting month.
WITH observations AS (
    SELECT
        strptime(REF_DATE, '%Y-%m')::DATE AS month_start,
        VECTOR AS series,
        try_cast("VALUE" AS BIGINT) AS entries,
        SYMBOL AS flag
    FROM read_csv('24100052.csv', all_varchar = true)
    WHERE VECTOR IN ('v1951226056', 'v1296947283')
), monthly AS (
    SELECT
        month_start,
        CASE WHEN count(*) FILTER (WHERE series = 'v1951226056') = 1
             THEN max(entries) FILTER (WHERE series = 'v1951226056') END AS bridge,
        CASE WHEN count(*) FILTER (WHERE series = 'v1296947283') = 1
             THEN max(entries) FILTER (WHERE series = 'v1296947283') END AS other_ports,
        coalesce(bool_or(flag = 'p'), false) AS preliminary
    FROM observations
    GROUP BY month_start
), totals AS (
    SELECT *,
        day(last_day(month_start)) AS days_in_month,
        -- Only the pre-opening months have a known zero contribution.
        CASE WHEN month_start < DATE '2026-07-01' THEN 0 ELSE bridge END AS bridge_volume,
        other_ports + bridge_volume AS total
    FROM monthly
), rates AS (
    SELECT *,
        total / days_in_month AS daily_entries,
        100.0 * bridge / nullif(total, 0) AS bridge_share
    FROM totals
), trends AS (
    -- Use all 36 months for the lookback, including the year before the report.
    SELECT *,
        lag(month_start) OVER chronological AS prev_month,
        lag(total) OVER chronological AS prev_total,
        lag(bridge) OVER chronological AS prev_bridge,
        lag(other_ports) OVER chronological AS prev_other,
        lag(bridge_share) OVER chronological AS prev_share,
        lag(daily_entries) OVER chronological AS prev_daily,
        CASE WHEN count(total) OVER three_months = 3
             THEN avg(total) OVER three_months END AS rolling_monthly,
        CASE WHEN count(total) OVER three_months = 3
             THEN sum(total) OVER three_months / sum(days_in_month) OVER three_months END AS rolling_daily
    FROM rates
    WINDOW chronological AS (ORDER BY month_start),
           three_months AS (ORDER BY month_start RANGE BETWEEN INTERVAL '2 months' PRECEDING AND CURRENT ROW)
), recent AS (
    SELECT *,
        prev_month = month_start - INTERVAL '1 month' AS consecutive,
        -- July 2026 had only five days of bridge operations.
        consecutive AND prev_month > DATE '2026-07-01' AS full_bridge_months
    FROM trends
    WHERE month_start >= (SELECT max(month_start) FROM totals) - INTERVAL '23 months'
)
SELECT
    strftime(c.month_start, '%Y-%m') AS month,
    c.other_ports AS other_port_entries,
    c.bridge AS gordie_howe_entries,
    c.total AS windsor_total_entries,
    round(c.bridge_share, 2) AS gordie_howe_share_pct,
    c.preliminary,
    p.total AS prior_year_windsor_total,
    round(100.0 * (c.total - p.total) / nullif(p.total, 0), 2) AS total_yoy_change_pct,
    p.other_ports AS prior_year_other_port_entries,
    round(100.0 * (c.other_ports - p.other_ports) / nullif(p.other_ports, 0), 2)
        AS other_ports_yoy_change_pct,

    -- Compare monthly workload with traffic per calendar day.
    c.days_in_month,
    round(c.daily_entries, 2) AS avg_daily_entries,
    CASE WHEN c.consecutive THEN
        round(100.0 * (c.total - c.prev_total) / nullif(c.prev_total, 0), 2)
    END AS total_mom_change_pct,
    CASE WHEN c.consecutive THEN
        round(100.0 * (c.daily_entries - c.prev_daily) / nullif(c.prev_daily, 0), 2)
    END AS daily_mom_change_pct,
    round(c.rolling_monthly, 2) AS avg_monthly_entries_3m,
    round(c.rolling_daily, 2) AS avg_daily_entries_3m,
    rank() OVER (ORDER BY c.daily_entries DESC NULLS LAST) AS daily_rank_24m,

    -- Changes in traffic mix are in percentage points, calculated before rounding.
    CASE WHEN c.full_bridge_months THEN
        round(c.bridge_share - c.prev_share, 2)
    END AS gordie_howe_share_change_pp,
    CASE WHEN c.full_bridge_months THEN
        round(100.0 * (c.bridge - c.prev_bridge) / nullif(c.prev_bridge, 0), 2)
    END AS gordie_howe_mom_change_pct,
    CASE WHEN c.consecutive THEN
        round(100.0 * (c.other_ports - c.prev_other) / nullif(c.prev_other, 0), 2)
    END AS other_ports_mom_change_pct,

    -- The two route changes add up to Windsor's net change in entry events.
    c.bridge_volume - p.bridge_volume AS gordie_howe_yoy_delta,
    c.other_ports - p.other_ports AS other_ports_yoy_delta,
    c.total - p.total AS total_yoy_delta
FROM recent AS c
LEFT JOIN totals AS p ON p.month_start = c.month_start - INTERVAL '1 year'
ORDER BY c.month_start;
