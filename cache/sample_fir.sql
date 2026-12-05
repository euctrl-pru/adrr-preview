SELECT * FROM fir
WHERE airspace_id IN (SELECT airspace_id FROM fir GROUP BY airspace_id
                      HAVING avg(lat) BETWEEN 34 AND 72 AND avg(lon) BETWEEN -25 AND 45)
ORDER BY airspace_id, seq
LIMIT 200