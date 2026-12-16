-- IP addresses used by more than one customer (supporting evidence for Part 1).
SELECT
    ip,
    COUNT(DISTINCT customer)        AS n_customers,
    GROUP_CONCAT(DISTINCT customer) AS customers,
    GROUP_CONCAT(id)                AS transaction_ids
FROM transactions
GROUP BY ip
HAVING COUNT(DISTINCT customer) > 1;