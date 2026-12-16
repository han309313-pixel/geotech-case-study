-- Devices used by more than one customer.
SELECT
    device_id,
    COUNT(DISTINCT customer)                 AS n_customers,
    GROUP_CONCAT(DISTINCT customer)          AS customers,
    COUNT(*)                                 AS n_transactions,
    MIN(time_gmt7)                           AS first_seen,
    MAX(time_gmt7)                           AS last_seen
FROM transactions
GROUP BY device_id
HAVING COUNT(DISTINCT customer) > 1
ORDER BY n_customers DESC, n_transactions DESC;