SELECT airspace_id,
       CASE WHEN airspace_id LIKE '%FIR' THEN 'FIR'
            WHEN airspace_id LIKE '%UIR' THEN 'UIR' ELSE 'other' END AS kind,
       min(min_fl) AS min_fl, max(max_fl) AS max_fl,
       count(DISTINCT (min_fl, max_fl)) AS layers, count(*) AS vertices
FROM fir
GROUP BY airspace_id
ORDER BY airspace_id