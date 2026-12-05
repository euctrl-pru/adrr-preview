SELECT isodow(aobt) - 1 AS weekday, hour(aobt) AS hour, count(*) AS flights
FROM flights
GROUP BY ALL
ORDER BY weekday, hour