"""Build the small files the dashboard reads. Run once: python export_data.py"""
import os
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT / "data")
con = duckdb.connect()
for q in (ROOT / "sql" / "01_clean.sql").read_text(encoding="utf-8").split(";"):
    if q.strip():
        con.execute(q)

# Save a small, cleaned file for the dashboard
(ROOT / "app_data").mkdir(exist_ok=True)

# Every night-enabled store-night should have orders, else per-order store cost would miss some
empty = con.execute("""
    SELECT count(*) FROM store_nights s
    WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.store_id = s.store_id
                      AND o.is_night AND o.ts::DATE = s.night_date)
""").fetchone()[0]
assert empty == 0, f"{empty} store-nights have no orders"

con.execute(f"""
  COPY (
    SELECT e.customer_id, e.store_id, e.city, x.experiment_group AS grp,
      date_diff('day', DATE '2026-08-03', e.ts::DATE)//7 + 1 AS week,
      hour(e.ts)::INT AS hour, e.gmv, e.refund,
      (e.delivered_minutes <= e.promised_minutes) AS on_time,
      e.cm_before_store
        - CASE WHEN e.is_night AND e.since_launch
               THEN 2300.0 / count(*) OVER (PARTITION BY e.store_id, e.ts::DATE, e.is_night)
               ELSE 0 END AS margin
    FROM econ e JOIN experiment x USING (customer_id)
  ) TO '{(ROOT / "app_data" / "orders.parquet").as_posix()}' (FORMAT parquet, COMPRESSION zstd)
""")
print("Saved app_data/orders.parquet")

# Users ASSIGNED to each group, including those who never ordered
con.execute("SELECT experiment_group AS grp, count(*) AS users FROM experiment GROUP BY 1") \
   .df().to_csv(ROOT / "app_data" / "groups.csv", index=False)
print("Saved app_data/groups.csv")
