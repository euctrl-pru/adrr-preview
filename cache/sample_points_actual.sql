WITH ids AS (
  SELECT ectrl_id, count(*) AS n FROM points_actual GROUP BY ectrl_id
), pick AS (
  SELECT ectrl_id,
         sum(n) OVER (ORDER BY hash(ectrl_id), ectrl_id ROWS UNBOUNDED PRECEDING) - n AS before
  FROM ids
)
SELECT t.* FROM points_actual t JOIN pick USING (ectrl_id)
WHERE pick.before < 200
ORDER BY t.ectrl_id, t.seq