WITH legs AS (
  SELECT 'filed' AS kind, ectrl_id, lat, lon,
         lag(lat) OVER w AS prev_lat, lag(lon) OVER w AS prev_lon
  FROM points_filed WINDOW w AS (PARTITION BY ectrl_id ORDER BY seq)
  UNION ALL
  SELECT 'actual', ectrl_id, lat, lon,
         lag(lat) OVER w, lag(lon) OVER w
  FROM points_actual WINDOW w AS (PARTITION BY ectrl_id ORDER BY seq)
), lengths AS (
  SELECT ectrl_id,
         sum(nm) FILTER (WHERE kind = 'filed') AS filed_nm,
         sum(nm) FILTER (WHERE kind = 'actual') AS actual_nm
  FROM (SELECT kind, ectrl_id, 2 * 3440.065 * asin(sqrt(pow(sin(radians(lat - prev_lat) / 2), 2) + cos(radians(prev_lat)) * cos(radians(lat)) * pow(sin(radians(lon - prev_lon) / 2), 2))) AS nm
        FROM legs WHERE prev_lat IS NOT NULL)
  GROUP BY ectrl_id
), ratio AS (
  SELECT ectrl_id, 100 * (actual_nm / filed_nm - 1) AS pct
  FROM lengths WHERE filed_nm > 0 AND actual_nm > 0
)
SELECT avg(CAST(abs(pct) <= 1 AS DOUBLE)) AS within_1pct,
       avg(CAST(pct < 0 AS DOUBLE)) AS shorter,
       median(pct) AS median_pct
FROM ratio