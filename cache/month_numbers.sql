SELECT
  (SELECT count(*) FROM flights) AS flights,
  (SELECT count(DISTINCT a) FROM (SELECT adep AS a FROM flights
                                  UNION SELECT ades FROM flights)
   WHERE a <> 'ZZZZ') AS airports,
  (SELECT count(DISTINCT ac_operator) FROM flights WHERE ac_operator <> 'ZZZ') AS operators,
  (SELECT count(DISTINCT ac_type) FROM flights) AS aircraft_types,
  (SELECT count(DISTINCT ac_registration) FROM flights) AS registrations,
  (SELECT count(DISTINCT fir_id) FROM firs_actual
   WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')) AS airspaces_crossed