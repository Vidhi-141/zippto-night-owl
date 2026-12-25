# Zippto Night Owl — Late-Night Delivery Analysis

Eight weeks ago (28 Sep 2026), Zippto launched 00:00–04:00 IST delivery across 16 stores in 4 cities and waived the ₹25 delivery fee for half of users. This repo settles whether Night Owl makes or loses money using DuckDB SQL, a documented Python notebook, an interactive Streamlit dashboard, and a 1-page CFO memo.

## Key finding
- **Status quo (8 weeks):** Night Owl loses **₹6.32 lakh (−₹21.52/order)** after fixed store rent (`₹2,300/store-night`). Pre-store variable margin is actually **positive (+₹48.71/order)** — the loss comes from low order density + the ₹25 fee waiver.
- **Free delivery experiment:** +14.85% headline lift in night orders/user, **zero conversion lift** (`p = 0.377`), **zero AOV lift**, **−₹12.48 margin/user**, and the lift **vanished by Week 8 (−0.03%)**.
- **Recommendation:** End free delivery everywhere, pause Gurugram & Hyderabad nights, keep Bengaluru running (+₹72.6k / 8 wk projected at ₹25 fee), and consolidate Mumbai from 4 stores to 3.

## Repo layout
```
├── app.py                     # Interactive Streamlit dashboard (6 tabs + drill-down + simulator + Q&A)
├── .streamlit/config.toml     # Clean light executive theme
├── export_data.py             # Builds compact app_data/ files from SQL with parity assertions
├── analysis.ipynb             # Full executed walkthrough (cleaning, Q1–Q12, unit economics, experiment, bonus)
├── REPORT.md                  # 1-page CFO memo, M1–M7 documentation, and 12-question answer table
├── sql/
│   ├── 01_clean.sql           # Raw load, UTC->IST, city normalization, dedup, test drop, refunds, cost spine
│   ├── 02_questions.sql       # Exact SQL for all 12 business questions
│   ├── 03_quality.sql         # Data quality audit, duplicate anatomy, and integrity checks
│   ├── 04_unit_economics.sql  # City x hour band P&L, 16-store break-even, no-free-delivery counterfactual
│   └── 05_experiment_and_bonus.sql  # Novelty curve, city lift, promos, and daytime halo query
├── app_data/                  # Pre-cleaned parquet/CSV files consumed by the live Streamlit app
└── requirements.txt
```

> Raw CSV files (`data/`) are gitignored per best practice; download the dataset separately to re-run `sql/` or `export_data.py`.

## Run locally
```bash
pip install -r requirements.txt
# Optional: rebuild app_data/ (requires data/ folder + duckdb)
python export_data.py
# Launch dashboard
streamlit run app.py
```

## Dashboard features
1. **Overview:** 6 headline KPIs, hour-band margin chart & table, weekly order/margin trends, Night vs Day split.
2. **Unit Economics:** Dynamic P&L waterfall, City × Hour Band heatmap, hourly profile (showing 04:00–06:00 shutdown), promo code impact.
3. **City → Store → Hour Drill-Down:** Interactive hierarchy with store orders/night vs break-even chart.
4. **Experiment Readout:** Live ITT metrics, SRM/balance checks, weekly novelty decay chart.
5. **What-If & Forecast:** Interactive CFO simulator (toggle free delivery, pause cities, consolidate stores, adjust fixed rent) + 4-week demand forecast.
6. **Ask the Data & Quality:** Zero-key deterministic Q&A chat + full M1 data quality audit trail.
