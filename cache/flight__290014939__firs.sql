SELECT 'filed' AS kind, seq, fir_id, entry_time, exit_time FROM firs_filed WHERE ectrl_id = 290014939
UNION ALL
SELECT 'actual' AS kind, seq, fir_id, entry_time, exit_time FROM firs_actual WHERE ectrl_id = 290014939
ORDER BY kind, seq