-- total spent in month YYYY-MM
SELECT SUM(amount) AS total FROM expenses WHERE substr(date,1,7) = '2025-12';

-- sum per category in a given month
SELECT category, SUM(amount) AS spent
FROM expenses
WHERE substr(date,1,7) = '2025-12'
GROUP BY category;
