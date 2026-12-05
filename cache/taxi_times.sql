SELECT CASE fir_id WHEN 'TAXI_OUT' THEN 'out' ELSE 'in' END AS kind,
       median(epoch(exit_time - entry_time) / 60) AS median_min,
       quantile_cont(epoch(exit_time - entry_time) / 60, 0.9) AS p90_min
FROM firs_actual
WHERE fir_id IN ('TAXI_OUT', 'TAXI_IN')
GROUP BY kind
ORDER BY kind DESC