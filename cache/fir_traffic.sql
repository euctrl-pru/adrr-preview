SELECT fir_id, count(DISTINCT ectrl_id) AS flights,
       sum(epoch(exit_time - entry_time)) / 3600 AS hours
FROM firs_actual
WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
GROUP BY fir_id
ORDER BY flights DESC