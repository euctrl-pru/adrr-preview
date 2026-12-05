-- needs DuckDB's community h3 extension: INSTALL h3 FROM community; LOAD h3;
WITH cells AS (
  SELECT h3_latlng_to_cell(lat, lon, 5) AS h3, count(*) AS points
  FROM points_actual
  WHERE fl >= 100 AND lat BETWEEN 25 AND 72 AND lon BETWEEN -30 AND 45
  GROUP BY h3
)
SELECT h3_h3_to_string(h3) AS cell, points, h3_cell_to_boundary_wkt(h3) AS boundary
FROM cells
ORDER BY points DESC