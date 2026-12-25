-- Every issue: rows affected and the fix
SELECT 'UTC timestamps (legacy_pos)' AS issue, count(*) AS rows_affected, 'add 5h30m to get IST' AS fix FROM raw WHERE created_at LIKE '%Z'
UNION ALL SELECT 'Non-standard city spelling', count(*), 'map to 4 city names' FROM raw
  WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')
UNION ALL SELECT 'Duplicate (order_id, status)', (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup), 'keep one row'
UNION ALL SELECT 'Test orders (after dedup)', count(*), 'remove' FROM dedup WHERE is_test
UNION ALL SELECT 'Refunds as negative rows', count(*), 'attach to the original order' FROM clean WHERE status='REFUNDED'
UNION ALL SELECT 'Cancelled orders', count(*), 'exclude' FROM clean WHERE status='CANCELLED';

-- Row counts at each stage
SELECT '1 raw' AS stage, count(*) AS total_rows FROM raw
UNION ALL SELECT '2 after dedup', count(*) FROM dedup
UNION ALL SELECT '3 after removing test', count(*) FROM clean
UNION ALL SELECT '4 delivered orders', count(*) FROM orders
ORDER BY stage;
