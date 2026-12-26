-- Statistics Canada 24-10-0052-01: truck entries into Canada, all plates.
-- Work at the level of four selected locations, plus two provincial benchmarks.
WITH observations AS (
    SELECT strptime(REF_DATE, '%Y-%m')::DATE AS month_start,
           VECTOR AS series,
           CASE VECTOR
               WHEN 'v1296946473' THEN 'Ontario'
               WHEN 'v1296947208' THEN 'Sarnia'
               WHEN 'v1296946653' THEN 'Fort Erie'
               WHEN 'v1296946668' THEN 'Queenston Bridge'
               WHEN 'v1296947283' THEN 'Windsor'
               WHEN 'v1951226056' THEN 'Windsor'
           END AS location,
           try_cast("VALUE" AS BIGINT) AS entries,
           coalesce(SYMBOL = 'p', false) AS preliminary
    FROM read_csv('24100052.csv', all_varchar = true)
    WHERE VECTOR IN ('v1296946473', 'v1296947208', 'v1296946653',
                     'v1296946668', 'v1296947283', 'v1951226056')
      -- The web service can return blank bridge rows before it opened.
      AND (VECTOR <> 'v1951226056' OR REF_DATE >= '2026-07')
), by_location AS (
    SELECT month_start, location, bool_or(preliminary) AS preliminary,
           CASE WHEN count(*) = count(DISTINCT series)
                 AND count(entries) = count(*)
                 AND count(*) = CASE WHEN location = 'Windsor'
                                    AND month_start >= DATE '2026-07-01' THEN 2 ELSE 1 END
                THEN sum(entries) END AS entries
    FROM observations
    GROUP BY month_start, location
), geography AS (
    SELECT * FROM by_location
    UNION ALL
    -- The reference group includes every other Ontario port, even those outside the ranking.
    SELECT o.month_start, 'Ontario excluding Windsor', o.preliminary OR w.preliminary,
           o.entries - w.entries
    FROM by_location o
    JOIN by_location w USING (month_start)
    WHERE o.location = 'Ontario' AND w.location = 'Windsor'
), measures AS (
    SELECT g.*, g.entries / day(last_day(g.month_start)) AS daily,
           100.0 * g.entries / nullif(o.entries, 0) AS share,
           g.location NOT IN ('Ontario', 'Ontario excluding Windsor') AS ranked_location,
           o.preliminary AS province_preliminary
    FROM geography g
    JOIN by_location o ON g.month_start = o.month_start AND o.location = 'Ontario'
), trends AS (
    -- Calculate lags before limiting the published window to 24 months.
    SELECT *,
           lag(entries) OVER history AS previous_entries,
           lag(month_start) OVER history AS previous_month,
           lag(entries, 12) OVER history AS year_ago,
           lag(month_start, 12) OVER history AS year_ago_month,
           lag(share, 12) OVER history AS year_ago_share,
           CASE WHEN ranked_location THEN
               rank() OVER (PARTITION BY month_start, ranked_location ORDER BY entries DESC)
           END AS volume_rank
    FROM measures
    WINDOW history AS (PARTITION BY location ORDER BY month_start)
)
SELECT strftime(month_start, '%Y-%m') AS month, location, entries,
       round(daily, 2) AS avg_daily_entries, volume_rank AS rank_among_four,
       round(share, 2) AS ontario_share_pct,
       CASE WHEN previous_month = month_start - INTERVAL '1 month'
            THEN round(100.0 * (entries - previous_entries) / nullif(previous_entries, 0), 2)
       END AS mom_change_pct,
       CASE WHEN year_ago_month = month_start - INTERVAL '1 year' THEN year_ago END AS prior_year_entries,
       CASE WHEN year_ago_month = month_start - INTERVAL '1 year'
            THEN entries - year_ago END AS yoy_change_entries,
       CASE WHEN year_ago_month = month_start - INTERVAL '1 year'
            THEN round(100.0 * (entries - year_ago) / nullif(year_ago, 0), 2) END AS yoy_change_pct,
       CASE WHEN year_ago_month = month_start - INTERVAL '1 year'
            THEN round(share - year_ago_share, 2) END AS ontario_share_yoy_pp,
       preliminary, province_preliminary
FROM trends
WHERE month_start >= (SELECT max(month_start) FROM observations) - INTERVAL '23 months'
ORDER BY month_start, rank_among_four NULLS LAST, location;
