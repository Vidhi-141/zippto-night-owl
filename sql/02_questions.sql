-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*count(*) FILTER (is_night)/count(*),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1;
-- Q5
SELECT is_night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1;
-- Q6
SELECT is_night, count(*) AS orders, round(sum(cm_before_store),0) AS cm_before_store,
  CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END AS store_cost,
  round((sum(cm_before_store) - CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order,
  round((sum(cm_before_store - 0.22*refund) - CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order_refund_adjusted
FROM econ WHERE since_launch GROUP BY is_night;
-- Q7
WITH o AS (SELECT city, count(*) n, sum(cm_before_store) cm FROM econ WHERE since_launch AND is_night GROUP BY 1),
     s AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY 1)
SELECT city, n, round((cm-sc)/n,2) AS night_cm_per_order FROM o JOIN s USING(city) ORDER BY 3;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, round(100.0*count(*) FILTER (n>=2)/count(*),2) AS repeat_pct FROM c;
-- Q9
SELECT is_night, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1;
-- Q10
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicates_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH n AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT experiment_group, count(*) AS users, sum(coalesce(n,0)) AS night_orders,
       round(avg(coalesce(n,0)),4) AS night_orders_per_user
FROM experiment e LEFT JOIN n USING (customer_id) GROUP BY 1 ORDER BY 1;
