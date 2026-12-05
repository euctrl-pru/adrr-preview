SELECT 'filed' AS kind, seq, time_over, fl, lat, lon FROM points_filed WHERE ectrl_id = 290006169
UNION ALL
SELECT 'actual' AS kind, seq, time_over, fl, lat, lon FROM points_actual WHERE ectrl_id = 290006169
ORDER BY kind, seq