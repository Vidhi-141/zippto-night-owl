-- =============================================================================
-- 03_quality.sql
-- Full data quality audit: issue counts, fixes, stage funnel, and integrity.
-- =============================================================================

-- 1. Issue-by-issue summary (rows affected and remediation)
SELECT 'UTC timestamps (legacy_pos)' AS issue,
       count(*) AS rows_affected,
       'Shift +5h30m to IST before deduplication' AS fix
FROM raw WHERE created_at LIKE '%Z'
UNION ALL
SELECT 'Non-standard city spelling',
       count(*),
       'Normalize 13 raw variants to 4 canonical cities'
FROM raw WHERE city NOT IN ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad')
UNION ALL
SELECT 'Duplicate (order_id, status)',
       (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup),
       'Keep 1 row after normalizing time & city (app preferred)'
FROM (SELECT 1)
UNION ALL
SELECT 'Test orders (after dedup)',
       count(*),
       'Drop rows where is_test = true (917 raw, 17 were dupes)'
FROM dedup WHERE is_test
UNION ALL
SELECT 'Refunds as negative rows',
       count(*),
       'Strip -R suffix and attach refunded GMV to parent order'
FROM clean WHERE status = 'REFUNDED'
UNION ALL
SELECT 'Cancelled orders',
       count(*),
       'Exclude from delivered order metrics'
FROM clean WHERE status = 'CANCELLED';

-- 2. Row-count funnel across cleaning stages
SELECT '1 Raw orders.csv'       AS stage, count(*) AS total_rows FROM raw
UNION ALL SELECT '2 After deduplication', count(*) FROM dedup
UNION ALL SELECT '3 After dropping tests', count(*) FROM clean
UNION ALL SELECT '4 Delivered orders',     count(*) FROM orders
ORDER BY stage;

-- 3. Non-standard city spelling breakdown in raw data
SELECT
  city AS raw_city,
  count(*) AS raw_rows,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai'    THEN 'Mumbai'    WHEN 'bombay'    THEN 'Mumbai'
    WHEN 'gurugram'  THEN 'Gurugram'  WHEN 'gurgaon'   THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd'       THEN 'Hyderabad'
  END AS mapped_city
FROM raw
GROUP BY 1, 3
ORDER BY 3, 2 DESC;

-- 4. Duplicate composition (why normalizing before dedup matters)
SELECT
  count(*) AS total_duplicate_groups,
  count(*) FILTER (WHERE n_sources > 1) AS cross_system_utc_ist_dupes,
  count(*) FILTER (WHERE n_sources = 1 AND n_cities > 1) AS city_spelling_dupes,
  count(*) FILTER (WHERE n_sources = 1 AND n_cities = 1) AS exact_dupes
FROM (
  SELECT
    order_id, status,
    count(DISTINCT source_system) AS n_sources,
    count(DISTINCT raw_city) AS n_cities
  FROM std
  GROUP BY 1, 2
  HAVING count(*) > 1
);

-- 5. Referential integrity & post-clean sanity checks
SELECT
  (SELECT count(*) FROM std WHERE city IS NULL) AS unmapped_cities,
  (SELECT count(*) FROM orders o LEFT JOIN customers c USING (customer_id) WHERE c.customer_id IS NULL) AS orphan_customers,
  (SELECT count(*) FROM orders o LEFT JOIN stores s USING (store_id) WHERE s.store_id IS NULL) AS orphan_stores,
  (SELECT count(*) FROM orders o LEFT JOIN riders r USING (rider_id) WHERE r.rider_id IS NULL) AS orphan_riders,
  (SELECT count(*) FROM orders WHERE gmv <= 0) AS non_positive_gmv,
  (SELECT count(*) FROM orders WHERE delivered_minutes IS NULL) AS null_delivery_time,
  (SELECT count(*) FROM store_nights sn
    WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.store_id = sn.store_id AND o.is_night AND o.order_date = sn.night_date)
  ) AS empty_store_nights;
