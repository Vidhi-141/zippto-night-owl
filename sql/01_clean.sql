-- Run from the folder that holds the CSVs (DuckDB)
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('stores.csv', header=true);
CREATE OR REPLACE TABLE experiment AS SELECT * FROM read_csv('experiment_assignment.csv', header=true);
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('cost_rider_by_hour.csv', header=true);

-- 1. legacy_pos stamps are UTC (end in Z): shift to IST. 2. one spelling per city.
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (created_at, city),
  CASE WHEN created_at LIKE '%Z'
       THEN replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP + INTERVAL '330 minutes'
       ELSE created_at::TIMESTAMP END AS ts,
  CASE lower(trim(city))
       WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
       WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
       WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
       WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city
FROM raw;

-- 3. one row per (order_id, status)   4. drop test orders
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system) = 1;
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

-- 5. delivered orders, with each refund attached to its original order
CREATE OR REPLACE TABLE orders AS
WITH ref AS (SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund
             FROM clean WHERE status='REFUNDED' GROUP BY 1)
SELECT c.*, coalesce(ref.refund,0) AS refund,
  hour(c.ts) < 4 AS is_night,
  c.ts >= TIMESTAMP '2026-09-28' AS since_launch
FROM clean c LEFT JOIN ref USING (order_id)
WHERE c.status='DELIVERED';

-- 6. night store cost: every night-enabled store, every night since launch
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night_date, 2300.0 AS store_cost
FROM stores s, range(TIMESTAMP '2026-09-28',
     (SELECT date_trunc('day',max(ts)) + INTERVAL 1 DAY FROM orders), INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;

-- 7. margin per order BEFORE the night store cost
--    Base rule follows cost_sheet.json, refunds are also shown as a stricter variant
CREATE OR REPLACE TABLE econ AS
SELECT o.*, 0.22*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  r.rider_cost_per_order AS rider_cost, 7.0 AS packaging,
  0.22*(o.gmv-o.discount) + o.delivery_fee - r.rider_cost_per_order - 7.0 AS cm_before_store
FROM orders o JOIN rider_cost r ON r.hour = hour(o.ts);
