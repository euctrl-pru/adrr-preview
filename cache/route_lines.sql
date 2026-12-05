SELECT route_id, seq, lat, lon
FROM route
WHERE route_id IN (
  SELECT route_id FROM route GROUP BY route_id
  HAVING min(lat) >= 25 AND max(lat) <= 72 AND min(lon) >= -30 AND max(lon) <= 45
)
ORDER BY route_id, seq