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
        -- Before opening there was no bridge traffic. Later gaps remain unknown.
        CASE WHEN month_start < DATE '2026-07-01' THEN other_ports
             ELSE other_ports + bridge END AS total
    FROM monthly
), recent AS (
    SELECT * FROM totals
    WHERE month_start >= (SELECT max(month_start) FROM totals) - INTERVAL '23 months'
)
SELECT
    strftime(c.month_start, '%Y-%m') AS month,
    c.other_ports AS other_port_entries,
    c.bridge AS gordie_howe_entries,
    c.total AS windsor_total_entries,
    round(100.0 * c.bridge / nullif(c.total, 0), 2) AS gordie_howe_share_pct,
    c.preliminary,
    p.total AS prior_year_windsor_total,
    round(100.0 * (c.total - p.total) / nullif(p.total, 0), 2) AS total_yoy_change_pct,
    p.other_ports AS prior_year_other_port_entries,
    round(100.0 * (c.other_ports - p.other_ports) / nullif(p.other_ports, 0), 2)
        AS other_ports_yoy_change_pct
FROM recent AS c
LEFT JOIN totals AS p ON p.month_start = c.month_start - INTERVAL '1 year'
ORDER BY c.month_start;
