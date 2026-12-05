SELECT CAST(floor(least(greatest(epoch(aobt - fobt) / 60, -30), 120) / 5) * 5 AS INTEGER) AS minutes,
       count(*) AS flights
FROM flights
GROUP BY minutes
ORDER BY minutes