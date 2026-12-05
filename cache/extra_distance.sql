WITH gc AS (
  SELECT market_segment, distance_nm,
         2 * 3440.065 * asin(sqrt(pow(sin(radians(ades_lat - adep_lat) / 2), 2) + cos(radians(adep_lat)) * cos(radians(ades_lat)) * pow(sin(radians(ades_lon - adep_lon) / 2), 2))) AS great_circle_nm
  FROM flights
  WHERE adep_lat IS NOT NULL AND ades_lat IS NOT NULL
)
SELECT market_segment, count(*) AS flights,
       median(100 * (distance_nm / great_circle_nm - 1)) AS median_extra_pct
FROM gc
WHERE great_circle_nm >= 50
GROUP BY market_segment
ORDER BY median_extra_pct DESC