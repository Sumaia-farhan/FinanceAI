"""Shared dashboard query. Money in nested JSON is emitted as decimal text."""

DASHBOARD_SQL = """
WITH requested AS (
    SELECT CAST(:org_id AS uuid) AS org_id,
           CAST(:from_date AS date) AS from_on,
           CAST(:to_date AS date) AS to_on,
           CAST(:bucket AS text) AS bucket,
           CAST(:category_type AS text) AS category_type
), workspace AS (
    SELECT o.id, o.currency, o.opening_balance, o.opening_date
    FROM finance.organizations AS o
    JOIN requested AS r ON o.id = r.org_id
), period_rows AS (
    SELECT t.type, t.amount, t.occurred_on, t.category_id
    FROM requested AS r
    JOIN workspace AS w ON w.id = r.org_id
    JOIN finance.transactions AS t ON t.org_id = w.id
    WHERE t.status = 'posted'
      AND t.occurred_on BETWEEN GREATEST(r.from_on, w.opening_date) AND r.to_on
), period_totals AS (
    SELECT COALESCE(SUM(amount) FILTER (WHERE type = 'income'), 0.00) AS income,
           COALESCE(SUM(amount) FILTER (WHERE type = 'expense'), 0.00) AS expenses
    FROM period_rows
), prior_movements AS (
    SELECT COALESCE(SUM(CASE t.type WHEN 'income' THEN t.amount ELSE -t.amount END), 0.00)
               AS net_cash
    FROM requested AS r
    JOIN workspace AS w ON w.id = r.org_id
    JOIN finance.transactions AS t ON t.org_id = w.id
    WHERE t.status = 'posted'
      AND t.occurred_on >= w.opening_date
      AND t.occurred_on < r.from_on
), trend_totals AS (
    SELECT CAST(date_trunc(r.bucket, CAST(p.occurred_on AS timestamp)) AS date) AS period_start,
           SUM(p.amount) FILTER (WHERE p.type = 'income') AS income,
           SUM(p.amount) FILTER (WHERE p.type = 'expense') AS expenses
    FROM period_rows AS p CROSS JOIN requested AS r
    GROUP BY 1
), trend_periods AS (
    SELECT CAST(series.start_at AS date) AS period_start
    FROM requested AS r
    CROSS JOIN LATERAL generate_series(
        date_trunc(r.bucket, CAST(r.from_on AS timestamp)),
        date_trunc(r.bucket, CAST(r.to_on AS timestamp)),
        CASE r.bucket WHEN 'day' THEN INTERVAL '1 day' ELSE INTERVAL '1 month' END
    ) AS series(start_at)
), outstanding_invoices AS (
    SELECT COALESCE(SUM(i.total - COALESCE(p.amount, 0.00)),0.00) AS outstanding
    FROM requested r
    JOIN finance.invoices i ON i.org_id=r.org_id AND i.status='issued' AND i.issued_on<=r.to_on
    LEFT JOIN LATERAL (
        SELECT sum(p.amount) AS amount FROM finance.invoice_payments p
        JOIN finance.transactions t ON t.org_id=p.org_id AND t.id=p.transaction_id
        WHERE p.org_id=i.org_id AND p.invoice_id=i.id AND p.paid_on<=r.to_on AND t.status='posted'
    ) p ON true
), trends AS (
    SELECT jsonb_agg(jsonb_build_object(
        'period_start', p.period_start,
        'income', CAST(COALESCE(t.income, 0.00) AS text),
        'expenses', CAST(COALESCE(t.expenses, 0.00) AS text)
    ) ORDER BY p.period_start) AS points
    FROM trend_periods AS p LEFT JOIN trend_totals AS t USING (period_start)
), category_totals AS (
    SELECT p.category_id, COALESCE(c.name, 'Uncategorized') AS name, SUM(p.amount) AS amount
    FROM period_rows AS p CROSS JOIN requested AS r
    LEFT JOIN finance.categories AS c ON c.org_id = r.org_id AND c.id = p.category_id
    WHERE p.type = r.category_type
    GROUP BY p.category_id, c.name
), categories AS (
    SELECT COALESCE(jsonb_agg(jsonb_build_object(
        'category_id', category_id, 'name', name, 'amount', CAST(amount AS text)
    ) ORDER BY amount DESC, name, category_id), '[]'::jsonb) AS items
    FROM category_totals
)
SELECT w.currency,
       t.income, t.expenses, t.income - t.expenses AS net_cash,
       CASE WHEN r.to_on >= w.opening_date
           THEN w.opening_balance + prior.net_cash + t.income - t.expenses
       END AS closing_cash,
       trends.points AS trends, categories.items AS categories, oi.outstanding
FROM requested AS r
JOIN workspace AS w ON w.id = r.org_id
CROSS JOIN period_totals AS t
CROSS JOIN prior_movements AS prior
CROSS JOIN outstanding_invoices AS oi
CROSS JOIN trends
CROSS JOIN categories
"""
