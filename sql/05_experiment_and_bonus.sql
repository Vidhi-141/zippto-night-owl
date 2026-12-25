-- =============================================================================
-- 05_experiment_and_bonus.sql
-- Experiment cuts, novelty trend, promo impact, and day-order halo checks.
-- =============================================================================

-- A. Weekly night orders per assigned user (novelty check)
WITH assigned AS (
  SELECT experiment_group AS grp, count(*) AS users
  FROM experiment
  GROUP BY 1
),
wk AS (
  SELECT
    date_diff('day', DATE '2026-09-28', e.order_date) // 7 + 1 AS post_week,
    x.experiment_group AS grp,
    count(*) AS night_orders
  FROM orders e
  JOIN experiment x USING (customer_id)
  WHERE e.since_launch AND e.is_night
  GROUP BY 1, 2
)
SELECT
  w.post_week,
  w.grp,
  w.night_orders,
  a.users,
  round(w.night_orders::DOUBLE / a.users, 4) AS orders_per_user
FROM wk w
JOIN assigned a USING (grp)
ORDER BY 1, 2;

-- B. Experiment lift by city
WITH assigned AS (
  SELECT c.city, x.experiment_group AS grp, count(*) AS users
  FROM experiment x
  JOIN customers c USING (customer_id)
  GROUP BY 1, 2
),
ord AS (
  SELECT
    e.city,
    x.experiment_group AS grp,
    count(*) AS night_orders,
    sum(e.cm_before_store) AS cm_pre_store
  FROM econ e
  JOIN experiment x USING (customer_id)
  WHERE e.since_launch AND e.is_night
  GROUP BY 1, 2
)
SELECT
  a.city,
  a.grp,
  a.users,
  ord.night_orders,
  round(ord.night_orders::DOUBLE / a.users, 4) AS orders_per_user,
  round(ord.cm_pre_store / ord.night_orders, 2) AS cm_pre_store_per_order
FROM assigned a
JOIN ord USING (city, grp)
ORDER BY 1, 2;

-- C. Promo code impact on unit economics (since launch)
SELECT
  CASE WHEN is_night THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS period,
  coalesce(promo_code, 'NONE') AS promo_code,
  count(*) AS orders,
  round(avg(gmv), 2) AS aov,
  round(avg(discount), 2) AS avg_discount,
  round(avg(cm_before_store), 2) AS avg_cm_pre_store
FROM econ
WHERE since_launch
GROUP BY 1, 2
ORDER BY 1, 3 DESC;

-- D. Bonus: Day-order halo check (pre vs post by night-user status)
WITH u AS (
  SELECT
    x.customer_id,
    x.experiment_group,
    count(*) FILTER (NOT o.since_launch) AS pre_day_orders,
    count(*) FILTER (o.since_launch AND NOT o.is_night) AS post_day_orders,
    count(*) FILTER (o.since_launch AND o.is_night) AS post_night_orders
  FROM experiment x
  LEFT JOIN orders o USING (customer_id)
  GROUP BY 1, 2
)
SELECT
  (post_night_orders > 0) AS placed_night_order,
  count(*) AS users,
  round(avg(pre_day_orders), 4) AS avg_pre_day,
  round(avg(post_day_orders), 4) AS avg_post_day,
  round(avg(post_day_orders - pre_day_orders), 4) AS avg_delta_day
FROM u
GROUP BY 1
ORDER BY 1;

