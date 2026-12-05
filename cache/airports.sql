WITH dep AS (
  SELECT adep AS icao, any_value(adep_lat) AS lat, any_value(adep_lon) AS lon,
         count(*) AS departures
  FROM flights WHERE adep_lat IS NOT NULL GROUP BY adep
), arr AS (
  SELECT ades AS icao, any_value(ades_lat) AS lat, any_value(ades_lon) AS lon,
         count(*) AS arrivals
  FROM flights WHERE ades_lat IS NOT NULL GROUP BY ades
)
SELECT icao, coalesce(dep.lat, arr.lat) AS lat, coalesce(dep.lon, arr.lon) AS lon,
       coalesce(departures, 0) AS departures, coalesce(arrivals, 0) AS arrivals
FROM dep FULL JOIN arr USING (icao)
ORDER BY departures + arrivals DESC