WITH filed AS (
  SELECT ectrl_id, string_agg(fir_id, ' > ' ORDER BY seq) AS path
  FROM firs_filed WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN') GROUP BY ectrl_id
), actual AS (
  SELECT ectrl_id, string_agg(fir_id, ' > ' ORDER BY seq) AS path
  FROM firs_actual WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN') GROUP BY ectrl_id
)
SELECT CASE WHEN filed.path IS NOT DISTINCT FROM actual.path THEN 'same' ELSE 'different' END AS outcome,
       count(*) AS flights
FROM filed FULL JOIN actual USING (ectrl_id)
GROUP BY outcome
ORDER BY outcome DESC