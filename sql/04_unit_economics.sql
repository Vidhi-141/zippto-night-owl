-- A. Margin per order by city and hour band (night store cost charged to the 00-04 band)
WITH o AS (
  SELECT city,
    CASE WHEN hour(ts) < 4 THEN '00-04' WHEN hour(ts) < 12 THEN '04-12'
         WHEN hour(ts) < 18 THEN '12-18' ELSE '18-24' END AS hour_band,
    count(*) AS orders, sum(cm_before_store) AS cm
  FROM econ WHERE since_launch GROUP BY 1, 2),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT o.city, o.hour_band, o.orders,
  round((o.cm - CASE WHEN o.hour_band = '00-04' THEN s.store_cost ELSE 0 END) / o.orders, 2) AS cm_per_order
FROM o JOIN s USING (city) ORDER BY 1, 2;

-- B. Each night store: actual orders per night vs the number needed to break even
WITH o AS (SELECT store_id, count(*) AS orders, sum(cm_before_store) AS cm
           FROM econ WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT store_id, city, count(*) AS nights, sum(store_cost) AS store_cost
      FROM store_nights GROUP BY 1, 2)
SELECT s.city, s.store_id,
  round(o.orders / s.nights, 1) AS orders_per_night,
  round(2300 / (o.cm / o.orders), 1) AS breakeven_orders,
  round((o.cm - s.store_cost) / (s.nights / 7), 0) AS weekly_profit
FROM s JOIN o USING (store_id) ORDER BY weekly_profit;