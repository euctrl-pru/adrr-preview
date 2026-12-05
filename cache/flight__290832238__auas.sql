SELECT 'filed' AS kind, seq, aua_id, entry_time, exit_time FROM auas_filed WHERE ectrl_id = 290832238
UNION ALL
SELECT 'actual' AS kind, seq, aua_id, entry_time, exit_time FROM auas_actual WHERE ectrl_id = 290832238
ORDER BY kind, seq