SELECT aua_id, count(DISTINCT ectrl_id) AS flights,
       sum(epoch(exit_time - entry_time)) / 3600 AS hours
FROM auas_actual
WHERE aua_id <> 'ATC_UNK'
GROUP BY aua_id
ORDER BY flights DESC
LIMIT 20