-- =============================================================================
-- 01_clean.sql
-- Zippto Night Owl: raw CSV ingestion, data cleaning, and unit-economics base
-- Run with DuckDB from inside the `data/` directory.
-- =============================================================================

CREATE OR REPLACE TABLE raw AS
SELECT * FROM read_csv('orders.csv', header=true, types={'created_at': 'VARCHAR'});

CREATE OR REPLACE TABLE customers AS
SELECT * FROM read_csv('customers.csv', header=true);

CREATE OR REPLACE TABLE stores AS
SELECT * FROM read_csv('stores.csv', header=true);

CREATE OR REPLACE TABLE riders AS
SELECT * FROM read_csv('riders.csv', header=true);

CREATE OR REPLACE TABLE experiment AS
SELECT * FROM read_csv('experiment_assignment.csv', header=true);

CREATE OR REPLACE TABLE rider_cost AS
SELECT * FROM read_csv('cost_rider_by_hour.csv', header=true);

-- Step 1: Fix timestamps and city spellings BEFORE deduplicating so that
-- identical orders ingested by both `app` (IST) and `legacy_pos` (UTC) collapse.
--   - `legacy_pos` rows end in 'Z' (UTC): shift +5h30m to IST.
--   - `app` rows are already in IST (no timezone suffix).
--   - 13 raw city spellings collapse into 4 canonical city names.
CREATE OR REPLACE TABLE std AS
SELECT
  * EXCLUDE (created_at, city),
  CASE
    WHEN created_at LIKE '%Z'
      THEN replace(replace(created_at, 'T', ' '), 'Z', '')::TIMESTAMP + INTERVAL '330 minutes'
    ELSE created_at::TIMESTAMP
  END AS ts,
  created_at AS raw_created_at,
  city AS raw_city,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bangalore' THEN 'Bengaluru'
    WHEN 'blr'       THEN 'Bengaluru'
    WHEN 'mumbai'    THEN 'Mumbai'
    WHEN 'bombay'    THEN 'Mumbai'
    WHEN 'gurugram'  THEN 'Gurugram'
    WHEN 'gurgaon'   THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad'
    WHEN 'hyd'       THEN 'Hyderabad'
  END AS city
FROM raw;

-- Step 2: Deduplicate on (order_id, status).
-- Ordering by source_system keeps 'app' ahead of 'legacy_pos' (primary source).
CREATE OR REPLACE TABLE dedup AS
SELECT *
FROM std
QUALIFY row_number() OVER (
  PARTITION BY order_id, status
  ORDER BY source_system, raw_created_at
) = 1;

-- Step 3: Remove internal test orders.
CREATE OR REPLACE TABLE clean AS
SELECT *
FROM dedup
WHERE NOT is_test;

-- Step 4: Delivered orders with refund amounts attached via base order_id.
-- Refund rows are stored as separate negative-GMV rows with '-R' suffix.
-- Night window = 00:00 to 04:00 IST. Launch = 28 Sep 2026 00:00 IST (week 9).
CREATE OR REPLACE TABLE orders AS
WITH ref AS (
  SELECT
    replace(order_id, '-R', '') AS order_id,
    -sum(gmv) AS refund
  FROM clean
  WHERE status = 'REFUNDED'
  GROUP BY 1
)
SELECT
  c.* EXCLUDE (raw_created_at, raw_city),
  coalesce(ref.refund, 0.0) AS refund,
  hour(c.ts) < 4 AS is_night,
  c.ts >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
  c.ts::DATE AS order_date,
  date_diff('day', DATE '2026-08-03', c.ts::DATE) // 7 + 1 AS week,
  CASE
    WHEN hour(c.ts) < 4  THEN '00-04'
    WHEN hour(c.ts) < 12 THEN '04-12'
    WHEN hour(c.ts) < 18 THEN '12-18'
    ELSE '18-24'
  END AS hour_band
FROM clean c
LEFT JOIN ref USING (order_id)
WHERE c.status = 'DELIVERED';

-- Step 5: Fixed night store cost spine — every night-enabled store, every night
-- from launch through the last day in the dataset (even if a store had 0 orders).
CREATE OR REPLACE TABLE store_nights AS
SELECT
  s.store_id,
  s.city,
  d::DATE AS night_date,
  date_diff('day', DATE '2026-08-03', d::DATE) // 7 + 1 AS week,
  2300.0 AS store_cost
FROM stores s,
     range(
       TIMESTAMP '2026-09-28',
       (SELECT date_trunc('day', max(ts)) + INTERVAL 1 DAY FROM orders),
       INTERVAL 1 DAY
     ) t(d)
WHERE s.night_enabled;

-- Step 6: Per-order variable unit economics (before fixed night store cost).
-- Follows cost_sheet.json:
--   Net revenue = 22% * (GMV - discount) + delivery_fee
--   CM before store = Net revenue - rider_cost - Rs 7 packaging
CREATE OR REPLACE TABLE econ AS
SELECT
  o.*,
  0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
  r.rider_cost_per_order AS rider_cost,
  7.0 AS packaging,
  0.22 * (o.gmv - o.discount) + o.delivery_fee - r.rider_cost_per_order - 7.0 AS cm_before_store
FROM orders o
JOIN rider_cost r ON r.hour = hour(o.ts);
