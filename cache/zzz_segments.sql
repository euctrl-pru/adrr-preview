SELECT market_segment, count(*) AS flights
FROM flights
WHERE ac_operator = 'ZZZ'
GROUP BY market_segment
ORDER BY flights DESC