# Zippto Night Owl — Late-Night Delivery Analysis

Eight weeks ago (28 Sep 2026), Zippto launched 00:00–04:00 IST delivery across 16 stores in 4 cities and waived the ₹25 delivery fee for half of users. This repo investigates whether Night Owl is economically viable using DuckDB SQL, an executed Python notebook, a dual-mode Streamlit dashboard, a full M1–M7 report, and a standalone 1-page CFO memo PDF.

- **Live dashboard:** https://zippto-night-owl-9zetwaffa6cefl7ok63jzy.streamlit.app/
- **Full report (M1–M7 & 12 questions):** [`REPORT.md`](REPORT.md)
- **Standalone 1-page CFO memo:** [`Zippto_Night_Owl_CFO_Memo.pdf`](Zippto_Night_Owl_CFO_Memo.pdf)

## Key findings
- **Modeled contribution margin (8 weeks, status quo):** **−₹6.32 lakh (−₹21.52/order)** after `₹2,300/store-night` fixed store costs. Variable CM before store costs averages **+₹48.71/order** (though **13.6% — 3,992 orders**, 89% on free delivery — have negative variable CM even before store costs).
- **Free-delivery experiment (ITT):** +14.85% headline lift in night orders/user, **no significant conversion lift** (`p = 0.377`), **no AOV lift** (`+₹0.99`, 95% CI `[−₹3.98, +₹6.02]`), **−₹12.48 variable CM/user**, and the lift vanished by **Week 8 (−0.03%, 95% CI `[−0.0063, +0.0063]`, Welch `p = 0.9940`)**.
- **Recommended staged plan:** End free delivery everywhere, continue Bengaluru under monitoring (`+₹75,430` / 8 wk modeled CM at ₹25 fee using city-specific scaling), run a controlled pause/reduction pilot in Gurugram & Hyderabad, and pilot consolidating Mumbai from 4 stores to 3 for 2 weeks while monitoring the 15-min SLA.

## Repo layout
```
├── app.py                           # Dual-mode Streamlit app (Executive View default + Analyst Workbench)
├── .streamlit/config.toml           # Clean Light base config (with live Dark / Light toggle in sidebar)
├── export_data.py                   # Builds app_data/ from DuckDB SQL with parity assertions
├── analysis.ipynb                   # Executed notebook (cleaning, Q1–Q12, unit economics, experiment, bonus)
├── REPORT.md                        # Full M1–M7 documentation and 12-question answer table
├── Zippto_Night_Owl_CFO_Memo.pdf    # Standalone 1-page executive CFO memo
├── sql/
│   ├── 01_clean.sql                 # Raw load, UTC->IST, city normalization, dedup, test drop, refunds, cost spine
│   ├── 02_questions.sql             # Exact SQL for all 12 business questions
│   ├── 03_quality.sql               # Data quality audit, duplicate anatomy, integrity checks
│   ├── 04_unit_economics.sql        # City x hour-band CM, 16-store break-even, city-scaled counterfactual
│   └── 05_experiment_and_bonus.sql  # Weekly novelty, city lift, promos, daytime halo check
├── app_data/                        # Pre-cleaned parquet/CSV layer consumed by app.py
└── requirements.txt                 # Includes streamlit, plotly, scipy, matplotlib, duckdb, statsmodels
```

> Raw CSV files (`data/`) are gitignored; download the dataset to re-run `sql/` or `export_data.py`.

## Run locally
```bash
pip install -r requirements.txt
# Optional: rebuild app_data/ (requires data/ folder)
python export_data.py
# Run dashboard
streamlit run app.py
```

## Dashboard views (1 link, 2 modes, Light & Dark themes)
Use the top-left **Dark theme** toggle to switch between crisp Light (default) and Midnight Slate Dark themes, and **Dashboard view** to switch modes:
- **Executive View (default — 6 focused tabs):**
  - `Day vs Night` — 6 clickable Night-vs-Day KPI cards (hover & click anywhere for a blurred calculation modal + chart), Day vs Night modeled CM comparison, and weekly night contribution trend.
  - `Where Money Goes` — Direct click-to-highlight **BFS Sankey diagrams** (*Where night orders go* and *Goods margin + fee vs costs* — clicking any node or link traces the full upstream & downstream path), city CM bars, and collapsed City → Store → Hour drill-down.
  - `Growth Signals` — Daytime habit check (`39.3%` night buyers increased day orders vs `42.6%` non-night), peak night hours (`71.8%` in `00:00–02:00`), basket size × fee tier (`<₹250` Free = `100%` negative pre-store), `NIGHT15` + Free ₹0 double-stacking (`33.3%` negative pre-store), Week 1 cohort retention (`Paid ₹25` `33.5%` vs `Free ₹0` `30.5%` at Wk 8), buyer frequency tiers, and flat Mon–Sun note.
  - `Free Delivery Test` — 3 clickable question cards (blurred breakdown modals with CIs & p-values), Week 1 → Week 8 lift collapse chart, and collapsed technical stats.
  - `What Should We Do?` — Clear *Today's Actual Model* → *Estimated Scenario* planner with exact city-specific scaling and side-by-side comparison bar chart.
  - `Q&A` — Centered welcome panel with 2×2 clickable starter cards, deterministic auditable answers, and chat history reset.
- **Analyst Workbench (6 focused tabs):** `Overview`, `Unit Economics` (waterfall, diverging heatmap, hourly profile, promos), `Drill-Down` (city → store → hour with launch-only break-even chart), `Experiment`, `Simulator & Forecast`, and `Ask & Data Quality` — all sharing the same clickable KPI breakdown modals.
