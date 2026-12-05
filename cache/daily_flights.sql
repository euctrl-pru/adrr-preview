SELECT CAST(fobt AS DATE) AS day, market_segment, count(*) AS flights
FROM flights
GROUP BY ALL
ORDER BY day, market_segment