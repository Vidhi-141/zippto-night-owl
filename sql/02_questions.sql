-- =============================================================================
-- 02_questions.sql
-- Answers to the 12 mandatory business questions (Zippto Night Owl v1.1).
-- Definitions:
--   Night = 00:00 to 04:00 IST | Day = all other hours
--   Since launch = >= 2026-09-28 00:00 IST (weeks 9-16)
--   Cleaned, delivered orders only (refunds joined from negative rows).
-- =============================================================================

-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS delivered_orders
FROM orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
SELECT
  city,
  round(sum(gmv - refund), 2) AS net_gmv,
  rank() OVER (ORDER BY sum(gmv - refund) DESC) AS city_rank
FROM orders
WHERE since_launch
GROUP BY 1
ORDER BY 2 DESC;

-- Q3: Share of orders since launch that are night orders (%)
SELECT
  count(*) FILTER (is_night) AS night_orders,
  count(*) AS total_orders,
  round(100.0 * count(*) FILTER (is_night) / count(*), 2) AS night_share_pct
FROM orders
WHERE since_launch;

-- Q4: Average order value (GMV) of night and day orders since launch
SELECT
  CASE WHEN is_night THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS period,
  count(*) AS orders,
  round(avg(gmv), 2) AS aov
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5: On-time % (delivered within promised minutes) since launch
-- Note: night orders carry a 15-min promise vs 10-min during the day.
SELECT
  CASE WHEN is_night THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS period,
  avg(promised_minutes) AS promised_min,
  round(avg(delivered_minutes), 2) AS avg_delivered_min,
  round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6: Contribution margin per order for night and day since launch
-- Includes night store cost across all 896 night-enabled store-nights.
-- Also reports the stricter refund-adjusted variant (deducting 22% of refunded GMV).
SELECT
  CASE WHEN is_night THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS period,
  count(*) AS orders,
  round(sum(cm_before_store), 2) AS cm_before_store,
  CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0.0 END AS store_cost,
  round(
    (sum(cm_before_store) - CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0.0 END)
    / count(*), 2
  ) AS cm_per_order,
  round(
    (sum(cm_before_store - 0.22 * refund) - CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0.0 END)
    / count(*), 2
  ) AS cm_per_order_refund_adjusted
FROM econ
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;

-- Q7: Which city has the most negative contribution margin per night order?
WITH o AS (
  SELECT city, count(*) AS orders, sum(cm_before_store) AS cm_pre_store
  FROM econ
  WHERE since_launch AND is_night
  GROUP BY 1
),
s AS (
  SELECT city, sum(store_cost) AS store_cost
  FROM store_nights
  GROUP BY 1
)
SELECT
  o.city,
  o.orders,
  round(o.cm_pre_store - s.store_cost, 2) AS night_profit_8wk,
  round((o.cm_pre_store - s.store_cost) / o.orders, 2) AS night_cm_per_order
FROM o
JOIN s USING (city)
ORDER BY night_cm_per_order ASC;

-- Q8: Night repeat rate (customers with 2+ night orders since launch)
WITH c AS (
  SELECT customer_id, count(*) AS night_orders
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY 1
)
SELECT
  count(*) AS night_customers,
  count(*) FILTER (night_orders >= 2) AS repeat_customers,
  round(100.0 * count(*) FILTER (night_orders >= 2) / count(*), 2) AS repeat_pct
FROM c;

-- Q9: Refund rate (refunded GMV as % of GMV) since launch
SELECT
  CASE WHEN is_night THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS period,
  round(sum(refund), 2) AS refunded_gmv,
  round(sum(gmv), 2) AS gross_gmv,
  round(100.0 * sum(refund) / sum(gmv), 3) AS refund_rate_pct
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;

-- Q10: How many duplicate order rows were removed?
SELECT
  (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicates_removed;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT count(*) AS utc_rows
FROM raw
WHERE created_at LIKE '%Z';

-- Q12: Experiment — night orders per assigned user (free delivery vs control) & % lift
WITH n AS (
  SELECT customer_id, count(*) AS night_orders
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY 1
),
g AS (
  SELECT
    e.experiment_group,
    count(*) AS assigned_users,
    sum(coalesce(n.night_orders, 0)) AS night_orders,
    avg(coalesce(n.night_orders, 0)) AS orders_per_user
  FROM experiment e
  LEFT JOIN n USING (customer_id)
  GROUP BY 1
)
SELECT
  experiment_group,
  assigned_users,
  night_orders,
  round(orders_per_user, 4) AS night_orders_per_user,
  round(
    100.0 * (orders_per_user / (SELECT orders_per_user FROM g WHERE experiment_group = 'control') - 1),
    2
  ) AS lift_vs_control_pct
FROM g
ORDER BY experiment_group;
