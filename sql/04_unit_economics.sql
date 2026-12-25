-- =============================================================================
-- 04_unit_economics.sql
-- Contribution margin build-up by city, hour band, store, and fee scenario.
-- =============================================================================

-- A. Full P&L build-up by city and hour band (since launch)
-- Fixed night store cost (Rs 2,300/store-night) is charged to the 00-04 band.
WITH o AS (
  SELECT
    city,
    hour_band,
    count(*) AS orders,
    sum(gmv) AS gmv,
    sum(discount) AS discount,
    sum(delivery_fee) AS delivery_fee,
    sum(net_revenue) AS net_revenue,
    sum(rider_cost) AS rider_cost,
    sum(packaging) AS packaging,
    sum(cm_before_store) AS cm_before_store,
    sum(refund) AS refund
  FROM econ
  WHERE since_launch
  GROUP BY 1, 2
),
s AS (
  SELECT city, sum(store_cost) AS store_cost
  FROM store_nights
  GROUP BY 1
)
SELECT
  o.city,
  o.hour_band,
  o.orders,
  round(o.gmv / o.orders, 2) AS aov,
  round(o.net_revenue / o.orders, 2) AS net_rev_per_order,
  round(o.rider_cost / o.orders, 2) AS rider_per_order,
  round(o.cm_before_store / o.orders, 2) AS cm_pre_store_per_order,
  CASE WHEN o.hour_band = '00-04' THEN s.store_cost ELSE 0.0 END AS store_cost,
  round(
    (o.cm_before_store - CASE WHEN o.hour_band = '00-04' THEN s.store_cost ELSE 0.0 END) / o.orders,
    2
  ) AS cm_per_order,
  round(
    (o.cm_before_store - 0.22 * o.refund - CASE WHEN o.hour_band = '00-04' THEN s.store_cost ELSE 0.0 END) / o.orders,
    2
  ) AS cm_per_order_refund_adjusted
FROM o
JOIN s USING (city)
ORDER BY o.city, o.hour_band;

-- B. Store-level night economics (16 night-enabled stores)
WITH o AS (
  SELECT
    store_id,
    count(*) AS orders,
    sum(cm_before_store) AS cm_pre_store
  FROM econ
  WHERE since_launch AND is_night
  GROUP BY 1
),
s AS (
  SELECT
    store_id,
    city,
    count(*) AS nights,
    sum(store_cost) AS store_cost
  FROM store_nights
  GROUP BY 1, 2
)
SELECT
  s.city,
  s.store_id,
  coalesce(o.orders, 0) AS orders,
  round(coalesce(o.orders, 0) / s.nights, 1) AS orders_per_night,
  round(o.cm_pre_store / o.orders, 2) AS cm_pre_store_per_order,
  round(2300.0 / (o.cm_pre_store / o.orders), 1) AS breakeven_orders_per_night,
  round(coalesce(o.cm_pre_store, 0) - s.store_cost, 0) AS profit_8wk,
  round((coalesce(o.cm_pre_store, 0) - s.store_cost) / (s.nights / 7.0), 0) AS weekly_profit,
  round((coalesce(o.cm_pre_store, 0) - s.store_cost) / o.orders, 2) AS cm_per_order
FROM s
LEFT JOIN o USING (store_id)
ORDER BY weekly_profit;

-- C. Counterfactual: what if free delivery ended (all users charged Rs 25 at control order rate)?
WITH ctrl AS (
  SELECT
    e.city,
    count(*) AS ctrl_orders,
    sum(e.cm_before_store) AS ctrl_cm_pre_store
  FROM econ e
  JOIN experiment x USING (customer_id)
  WHERE e.since_launch AND e.is_night AND x.experiment_group = 'control'
  GROUP BY 1
),
scale_factor AS (
  SELECT
    count(*)::DOUBLE / count(*) FILTER (WHERE experiment_group = 'control') AS mult
  FROM experiment
),
s AS (
  SELECT city, count(DISTINCT store_id) AS stores, sum(store_cost) AS store_cost
  FROM store_nights
  GROUP BY 1
)
SELECT
  c.city,
  s.stores,
  round(c.ctrl_orders * sf.mult, 0) AS projected_orders_8wk,
  round(c.ctrl_orders * sf.mult / (s.stores * 56.0), 1) AS projected_orders_per_store_night,
  round(c.ctrl_cm_pre_store / c.ctrl_orders, 2) AS ctrl_cm_pre_store,
  round(2300.0 / (c.ctrl_cm_pre_store / c.ctrl_orders), 1) AS new_breakeven_orders,
  round(c.ctrl_cm_pre_store * sf.mult - s.store_cost, 0) AS projected_profit_8wk,
  round((c.ctrl_cm_pre_store * sf.mult - s.store_cost) / 8.0, 0) AS projected_weekly_profit
FROM ctrl c
JOIN s USING (city)
CROSS JOIN scale_factor sf
ORDER BY projected_profit_8wk DESC;
