SELECT airspace_id,
       CASE WHEN airspace_id LIKE '%FIR' THEN 'FIR'
            WHEN airspace_id LIKE '%UIR' THEN 'UIR' ELSE 'other' END AS kind,
       any_value(min_fl) AS min_fl, any_value(max_fl) AS max_fl, count(*) AS vertices
FROM fir
GROUP BY airspace_id
ORDER BY airspace_id