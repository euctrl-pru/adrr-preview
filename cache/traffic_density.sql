SELECT floor(lat * 2) / 2 AS lat_bin, floor(lon * 2) / 2 AS lon_bin, count(*) AS points
FROM points_actual
WHERE fl >= 100 AND lat BETWEEN 25 AND 72 AND lon BETWEEN -30 AND 45
GROUP BY ALL