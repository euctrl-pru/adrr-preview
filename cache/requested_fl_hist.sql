SELECT requested_fl // 20 * 20 AS fl, market_segment, count(*) AS flights
FROM flights
WHERE requested_fl > 0
GROUP BY ALL
ORDER BY fl, market_segment