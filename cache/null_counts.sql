SELECT 'requested_fl' AS "column", count(*) FILTER (WHERE requested_fl IS NULL) AS nulls FROM flights
UNION ALL
SELECT 'ac_registration', count(*) FILTER (WHERE ac_registration IS NULL) FROM flights
UNION ALL
SELECT 'adep_lat', count(*) FILTER (WHERE adep_lat IS NULL) FROM flights
UNION ALL
SELECT 'zzz_operator', count(*) FILTER (WHERE ac_operator = 'ZZZ') FROM flights
UNION ALL
SELECT 'zzzz_aerodrome', count(*) FILTER (WHERE adep = 'ZZZZ' OR ades = 'ZZZZ') FROM flights