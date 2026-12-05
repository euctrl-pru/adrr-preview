SELECT 'flights' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM flights
UNION ALL
SELECT 'points_filed' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM points_filed
UNION ALL
SELECT 'points_actual' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM points_actual
UNION ALL
SELECT 'firs_filed' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM firs_filed
UNION ALL
SELECT 'firs_actual' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM firs_actual
UNION ALL
SELECT 'auas_filed' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM auas_filed
UNION ALL
SELECT 'auas_actual' AS dataset, count(*) AS rows, count(DISTINCT ectrl_id) AS flights FROM auas_actual
UNION ALL
SELECT 'fir' AS dataset, count(*) AS rows, NULL AS flights FROM fir
UNION ALL
SELECT 'route' AS dataset, count(*) AS rows, NULL AS flights FROM route
UNION ALL
SELECT 'airac' AS dataset, count(*) AS rows, NULL AS flights FROM airac