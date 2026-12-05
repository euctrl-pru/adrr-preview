SELECT count(DISTINCT ectrl_id) FILTER (WHERE aua_id = 'ATC_UNK')
       / count(DISTINCT ectrl_id) AS share
FROM auas_actual