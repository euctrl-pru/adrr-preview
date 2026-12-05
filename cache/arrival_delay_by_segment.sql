SELECT market_segment,
       quantile_cont(delay, 0.25) AS p25,
       median(delay) AS median,
       quantile_cont(delay, 0.75) AS p75
FROM (SELECT market_segment, epoch(actual_arr - filed_arr) / 60 AS delay FROM flights)
GROUP BY market_segment
ORDER BY median DESC