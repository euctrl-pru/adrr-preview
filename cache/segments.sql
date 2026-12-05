SELECT market_segment, count(*) AS flights,
       count(*) / sum(count(*)) OVER () AS share
FROM flights
GROUP BY market_segment
ORDER BY flights DESC