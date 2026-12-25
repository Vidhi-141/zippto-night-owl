"""Build compact, pre-cleaned datasets for the Streamlit dashboard.

Run once (or whenever SQL changes):
    python export_data.py
"""
import os
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent
APP_DATA = ROOT / "app_data"
APP_DATA.mkdir(exist_ok=True)

os.chdir(ROOT / "data")
con = duckdb.connect()

for q in (ROOT / "sql" / "01_clean.sql").read_text(encoding="utf-8").split(";"):
    if q.strip():
        con.execute(q)

# 1. Cleaned order-level parquet (all 316,981 delivered orders)
#    Fixed night store cost (Rs 2,300/store-night) is allocated across the
#    store's night orders in that week, charging all 7 nights even if any
#    individual night had zero orders.
orders_out = (APP_DATA / "orders.parquet").as_posix()
con.execute(f"""
  COPY (
    SELECT
      e.order_id,
      e.customer_id,
      e.store_id,
      e.city,
      x.experiment_group AS grp,
      e.order_date,
      e.week::INT AS week,
      hour(e.ts)::INT AS hour,
      e.hour_band,
      e.is_night,
      e.since_launch,
      coalesce(e.promo_code, 'NONE') AS promo_code,
      e.gmv,
      e.discount,
      e.delivery_fee,
      e.refund,
      e.net_revenue,
      e.rider_cost,
      e.packaging,
      e.promised_minutes::INT AS promised_minutes,
      e.delivered_minutes::FLOAT AS delivered_minutes,
      (e.delivered_minutes <= e.promised_minutes) AS on_time,
      e.cm_before_store,
      CASE
        WHEN e.is_night AND e.since_launch
          THEN 2300.0 * 7.0 / count(*) OVER (
            PARTITION BY e.store_id, e.week, e.is_night
          )
        ELSE 0.0
      END AS store_cost_alloc,
      e.cm_before_store - CASE
        WHEN e.is_night AND e.since_launch
          THEN 2300.0 * 7.0 / count(*) OVER (
            PARTITION BY e.store_id, e.week, e.is_night
          )
        ELSE 0.0
      END AS margin
    FROM econ e
    JOIN experiment x USING (customer_id)
  ) TO '{orders_out}' (FORMAT parquet, COMPRESSION zstd)
""")
print(f"Saved {orders_out}")

# 2. Assigned users by city & group (including zero-order users for ITT)
con.execute("""
  WITH pre AS (
    SELECT
      customer_id,
      count(*) AS pre_orders,
      sum(gmv) AS pre_gmv
    FROM orders
    WHERE NOT since_launch
    GROUP BY 1
  )
  SELECT
    c.city,
    x.experiment_group AS grp,
    count(*) AS users,
    sum(coalesce(p.pre_orders, 0)) AS pre_orders,
    round(sum(coalesce(p.pre_gmv, 0)), 2) AS pre_gmv
  FROM experiment x
  JOIN customers c USING (customer_id)
  LEFT JOIN pre p USING (customer_id)
  GROUP BY 1, 2
  ORDER BY 1, 2
""").df().to_csv(APP_DATA / "groups.csv", index=False)
print("Saved app_data/groups.csv")

# 3. Store-week night fixed cost spine (16 night-enabled stores x 8 launch weeks)
con.execute("""
  SELECT
    store_id,
    city,
    week::INT AS week,
    count(*) AS nights,
    sum(store_cost) AS store_cost
  FROM store_nights
  GROUP BY 1, 2, 3
  ORDER BY 1, 3
""").df().to_csv(APP_DATA / "store_weeks.csv", index=False)
print("Saved app_data/store_weeks.csv")

# 4. Data quality summary table (from sql/03_quality.sql)
q3 = [q.strip() for q in (ROOT / "sql" / "03_quality.sql").read_text(encoding="utf-8").split(";") if q.strip()]
con.execute(q3[0]).df().to_csv(APP_DATA / "quality_issues.csv", index=False)
con.execute(q3[1]).df().to_csv(APP_DATA / "quality_stages.csv", index=False)
print("Saved app_data/quality_issues.csv and app_data/quality_stages.csv")

# 5. Experiment user-level summary (for live significance tests in dashboard)
con.execute("""
  WITH u AS (
    SELECT
      customer_id,
      count(*) FILTER (NOT since_launch) AS pre_orders,
      sum(gmv) FILTER (NOT since_launch) AS pre_gmv,
      count(*) FILTER (since_launch AND NOT is_night) AS post_day_orders,
      sum(gmv) FILTER (since_launch AND NOT is_night) AS post_day_gmv,
      count(*) FILTER (since_launch AND is_night) AS night_orders,
      sum(gmv) FILTER (since_launch AND is_night) AS night_gmv,
      sum(cm_before_store) FILTER (since_launch AND is_night) AS night_cm_pre_store,
      sum(cm_before_store - 0.22 * refund) FILTER (since_launch AND is_night) AS night_cm_ref_adj
    FROM econ
    GROUP BY 1
  )
  SELECT
    c.city,
    x.experiment_group AS grp,
    coalesce(u.pre_orders, 0)::INT AS pre_orders,
    coalesce(u.pre_gmv, 0.0) AS pre_gmv,
    coalesce(u.post_day_orders, 0)::INT AS post_day_orders,
    coalesce(u.post_day_gmv, 0.0) AS post_day_gmv,
    coalesce(u.night_orders, 0)::INT AS night_orders,
    coalesce(u.night_gmv, 0.0) AS night_gmv,
    coalesce(u.night_cm_pre_store, 0.0) AS night_cm_pre_store,
    coalesce(u.night_cm_ref_adj, 0.0) AS night_cm_ref_adj
  FROM experiment x
  JOIN customers c USING (customer_id)
  LEFT JOIN u USING (customer_id)
""").df().to_parquet(APP_DATA / "experiment_users.parquet", index=False, compression="zstd")
print("Saved app_data/experiment_users.parquet")

# Quick parity assertions
pq_rows = con.execute(f"SELECT count(*) FROM read_parquet('{orders_out}')").fetchone()[0]
sql_rows = con.execute("SELECT count(*) FROM econ").fetchone()[0]
assert pq_rows == sql_rows, f"Row mismatch: {pq_rows} vs {sql_rows}"

night_diff = con.execute(f"""
  SELECT abs(
    (SELECT sum(margin) FROM read_parquet('{orders_out}') WHERE is_night AND since_launch) -
    ((SELECT sum(cm_before_store) FROM econ WHERE is_night AND since_launch) - (SELECT sum(store_cost) FROM store_nights))
  )
""").fetchone()[0]
assert night_diff < 0.01, f"Night margin mismatch: {night_diff}"
print(f"Parity verified: {pq_rows:,} rows | night margin diff = Rs {night_diff:.6f}")
