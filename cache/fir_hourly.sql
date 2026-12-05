WITH top AS (
  SELECT fir_id FROM firs_actual
  WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
  GROUP BY fir_id ORDER BY count(DISTINCT ectrl_id) DESC LIMIT 15
)
SELECT fir_id, hour(entry_time) AS hour, count(*) AS flights
FROM firs_actual JOIN top USING (fir_id)
GROUP BY ALL
ORDER BY fir_id, hour