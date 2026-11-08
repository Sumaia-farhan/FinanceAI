"""Monthly category spending uses the same posted ledger as dashboard analytics."""

BUDGET_USAGE_SQL = """
WITH requested AS (
    SELECT CAST(:org_id AS uuid) AS org_id,
           CAST(:month AS date) AS month,
           CAST(:budget_id AS uuid) AS budget_id
), totals AS (
    SELECT b.id, b.category_id, c.name AS category_name, b.month,
           o.currency, b.limit_amount, COALESCE(SUM(t.amount), 0.00) AS spent
    FROM requested AS r
    JOIN finance.budgets AS b ON b.org_id = r.org_id AND b.month = r.month
    JOIN finance.categories AS c ON c.org_id = b.org_id AND c.id = b.category_id
    JOIN finance.organizations AS o ON o.id = b.org_id
    LEFT JOIN finance.transactions AS t
        ON t.org_id = b.org_id AND t.category_id = b.category_id
        AND t.type = 'expense' AND t.status = 'posted'
        AND t.occurred_on >= GREATEST(b.month, o.opening_date)
        AND t.occurred_on < b.month + INTERVAL '1 month'
    WHERE r.budget_id IS NULL OR b.id = r.budget_id
    GROUP BY b.id, c.name, o.currency
)
SELECT totals.*, limit_amount - spent AS remaining,
       trunc(100 * spent / limit_amount, 2) AS usage_percent,
       CASE WHEN spent >= limit_amount THEN 'reached'
            WHEN 5 * spent >= 4 * limit_amount THEN 'warning'
            ELSE 'on_track' END AS threshold
FROM totals
ORDER BY category_name, id
"""
