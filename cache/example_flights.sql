WITH n AS (
  SELECT ectrl_id, count(*) AS n_firs
  FROM firs_actual
  WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
  GROUP BY ectrl_id
), candidates AS (
  SELECT f.*, n.n_firs,
         row_number() OVER (PARTITION BY market_segment
                            ORDER BY n.n_firs DESC, f.ectrl_id) AS rank
  FROM flights f JOIN n USING (ectrl_id)
  WHERE adep <> ades AND ac_operator <> 'ZZZ'
    AND market_segment <> 'Other Types'
    AND adep_lat BETWEEN 34 AND 72
    AND adep_lon BETWEEN -25 AND 45
    AND ades_lat BETWEEN 34 AND 72
    AND ades_lon BETWEEN -25 AND 45
)
SELECT ectrl_id, adep, ades, ac_type, ac_operator, market_segment,
       distance_nm, n_firs,
       adep || ' → ' || ades || ' · ' || ac_operator || ' ' || ac_type
         || ' (' || market_segment || ')' AS label
FROM candidates
WHERE rank = 1
ORDER BY n_firs DESC, ectrl_id