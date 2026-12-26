# Zippto Night Owl — Analysis Report & CFO Memo

**Author:** Vidhi  
**Date:** December 2026  
**Scope:** 16 weeks (3 Aug – 22 Nov 2026) · 340,249 raw order rows · 316,981 cleaned delivered orders · 4 cities · 16 night-enabled stores · 42,000 experiment users  
**Accounting note:** Figures below report **modeled contribution margin (CM)** from the supplied cost sheet (`22% × (GMV − discount) + delivery fee − rider cost − ₹7 packaging − ₹2,300/store-night`). This is **not** full net profit or audited cash flow (excludes corporate overhead, customer acquisition cost, tech, and real-estate lease commitments).

---

## 1-Page CFO Memo (M6)

> A standalone styled 1-page PDF version is included at [`Zippto_Night_Owl_CFO_Memo.pdf`](Zippto_Night_Owl_CFO_Memo.pdf).

**To:** CFO & Head of Growth, Zippto  
**From:** Vidhi (Data Analyst)  
**Subject:** Night Owl decision — end blanket free delivery, pilot pause/reduction in Gurugram & Hyderabad, monitor Bengaluru, and pilot Mumbai store consolidation

### Decision
Do **not** shut down Night Owl everywhere — demand is real (**29,343 night orders, 16.89% share, 85.72% repeat incidence among night buyers**). This is an *unproven operating model*, not a failed product. Run four staged actions instead of irreversible shutdowns:
1. **End the ₹25 night free-delivery subsidy immediately** across all cities.
2. **Keep Bengaluru live as a monitored continuation** (4 night stores at ₹25 fee).
3. **Run a controlled pause/reduction pilot in Gurugram and Hyderabad** until demand approaches ~1.7× current density.
4. **Run a 2-week Mumbai consolidation pilot (4 → 3 night stores)** while tracking the 15-minute SLA, delivery distance, and refund rate before making it permanent.

### Why (3 pieces of evidence)
1. **Low density and fee waivers — not weak demand — drive the shortfall.** Variable CM before store costs averages **+₹48.71/order** (**+₹61.99** paying ₹25; **+₹37.26** free delivery), though **3,992 of 29,343 night orders (13.6% — 89% free delivery)** have negative variable CM even before store costs. After fixed night store costs (**₹2,300/store-night**, **₹20.61 L** total), modeled contribution is **−₹6.32 L over 8 weeks (−₹21.52/order; −₹24.36 refund-adjusted)**, with **15 of 16 stores** below break-even (only `SBEN01` is slightly positive at `+₹80/wk`).
2. **The free-delivery experiment failed the contribution and persistence tests.** Over 8 weeks it raised night orders/user by **+14.85%** (`0.7467` vs `0.6501`, `p < 0.0001`), but **did not significantly move conversion** (`21.53%` vs `21.18%`, `p = 0.377`) or **AOV** (`+₹0.99`, 95% CI `[−₹3.98, +₹6.02]`), and **lowered night variable CM by −₹12.48 per assigned user** (`p < 0.0001`). Lift decayed from **+36.6% in Week 1** to **−0.03% in Week 8** (**95% CI `[−0.0063, +0.0063]`, Welch `p = 0.9940`**; cluster-OLS `treat:week = −0.0034`, `z = −7.52, p < 0.0001`).
3. **Full pricing + city focus flips modeled contribution positive.** Restoring ₹25 lowers store break-even from ~62 to **~37 orders/store-night**. Using **exact city-specific assignment ratios** (`total_users_c / control_users_c`), **Bengaluru swings to +₹75,430 (+₹9,429/wk, 42.6 vs 37.2 break-even)** and **Mumbai narrows to −₹6,086 (−₹761/wk, 36.7 vs 37.1 break-even)**. **Hyderabad (−₹2,10,871, 21.5/night)** and **Gurugram (−₹2,26,502, 21.1/night)** stay deeply negative even at full price.

| Scenario (8 weeks, city-specific scaling) | Stores | Modeled Orders | Modeled CM after Store Costs | Weekly CM |
|---|---:|---:|---:|---:|
| Status quo (4 cities, 50% free delivery) | 16 | 29,343 | **−₹6,31,514** | −₹78,939/wk |
| End free delivery (all 4 cities pay ₹25) | 16 | 27,308 | **−₹3,68,028** | −₹46,004/wk |
| **End free delivery + Bengaluru & Mumbai** | **8** | **17,772** | **+₹69,344** | **+₹8,668/wk** |
| Same + Mumbai 3-store pilot | 7 | 17,772 | **+₹1,98,144** | **+₹24,768/wk*** |

*\*Assumes Mumbai demand transfers from 4 stores to 3 without breaching the 15-min SLA or increasing refunds.*

### Key assumptions & risks
- **Store consolidation SLA risk (Mumbai):** Moving 4 stores' orders to 3 could lengthen delivery distance past the 15-min SLA (currently 80.31% on-time at 12.5 min avg) and raise refunds (2.72% night vs 1.81% day).
- **Demand transfer & repeat-buyer friction:** Restoring ₹25 could trim repeat frequency (`85.72%` repeat incidence among night buyers), and pausing Gurugram/Hyderabad could lose future density. A daytime halo (`+0.0326` day orders/user, `p = 0.275`) is not yet proven.
- **Model boundary:** Counterfactual assumes control-group order rates apply to the whole city cohort and that pausing stores avoids the full ₹2,300/store-night cost (no locked leases or guaranteed rider minimums).

---

## M1 · Data Quality Audit

All cleaning lives in [`sql/01_clean.sql`](sql/01_clean.sql) and is verified by [`sql/03_quality.sql`](sql/03_quality.sql). Order matters: **UTC-to-IST conversion and city normalization happen *before* deduplication**, so duplicate records written by both `app` (IST) and `legacy_pos` (UTC) collapse into one row.

| Issue | Rows affected | Fix applied |
|---|---:|---|
| UTC timestamps (`legacy_pos`, ending in `Z`) | **102,224** | Shift `+330 minutes` (`+5h30m`) to IST |
| Non-standard city spellings (13 variants) | **102,359** | Map to `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` |
| Duplicate `(order_id, status)` rows | **3,702** | Keep 1 row after normalizing time & city (`app` preferred over `legacy_pos`) |
| Test orders (`is_test = true`, post-dedup) | **900** | Drop (917 raw test rows; 17 were duplicates) |
| Refunds as negative-GMV rows (`-R` suffix) | **10,005** | Strip `-R` suffix and attach refunded GMV to parent order |
| Cancelled orders (`status = 'CANCELLED'`) | **8,661** | Exclude from delivered order metrics |

**Pipeline row-count funnel:** `340,249 raw` → `336,547 after dedup` → `335,647 after dropping test` → **`316,981 delivered orders`**.

**Duplicate composition:** Of the 3,702 duplicate `(order_id, status)` groups, **1,547** were cross-system UTC/IST pairs (`app` + `legacy_pos`), **1,133** were exact duplicates, and **1,022** differed only by city spelling.

**Integrity checks after cleaning (all 0):** unmapped cities, orphan customers/stores/riders, orphan refunds, non-positive GMV on delivered orders, null `delivered_minutes`, and empty store-nights (all 896 = 16 stores × 56 nights had at least one order). *Note: SQL uses a full date spine so zero-order store-nights are always charged; in `export_data.py`, `store_weeks.csv` stores the full cost spine separately as a safeguard.*

---

## M2 · Unit Economics (Modeled Contribution Margin)

Formula from `data/cost_sheet.json` and `data/cost_rider_by_hour.csv`:
- `Goods margin + delivery fee = 22% × (GMV − discount) + delivery_fee` *(modeled revenue basis in cost sheet)*
- `Variable CM (before store costs) = (Goods margin + delivery fee) − rider_cost − ₹7 packaging`
- `CM after store costs = Variable CM − ₹2,300/store-night` (applied to all 16 night-enabled stores × 56 nights = **₹20,60,800**)

### Day vs Night per-order buildup (since launch)

| Metric | Night (00–04 IST) | Day (04–24 IST) |
|---|---:|---:|
| Orders | 29,343 | 144,383 |
| Average GMV (AOV) | ₹475.08 | ₹575.30 |
| Average discount | ₹10.84 | ₹11.73 |
| 22% goods margin | ₹102.13 | ₹123.99 |
| Average delivery fee | ₹11.58 | ₹15.00 |
| **Goods margin + delivery fee** | **₹113.71** | **₹138.99** |
| Rider cost / order | −₹58.00 | −₹34.81 |
| Packaging / order | −₹7.00 | −₹7.00 |
| **Variable CM (pre-store)** | **+₹48.71** | **+₹97.17** |
| Fixed night store cost / order | −₹70.23 | ₹0.00 |
| **Modeled CM after store costs** | **−₹21.52** | **+₹97.17** |
| Refund-adjusted CM (−22% of refund) | −₹24.36 | +₹94.88 |

### Modeled CM per order (₹) by city & hour band

| City | 00–04 (Night) | 04–12 | 12–18 | 18–24 |
|---|---:|---:|---:|---:|
| Bengaluru | **−₹1.77** | ₹97.70 | ₹98.93 | ₹95.16 |
| Mumbai | **−₹9.41** | ₹97.62 | ₹97.93 | ₹96.31 |
| Gurugram | **−₹50.65** | ₹98.12 | ₹98.86 | ₹96.42 |
| Hyderabad | **−₹52.14** | ₹96.94 | ₹97.84 | ₹96.68 |

### City-specific counterfactual (`sql/04_unit_economics.sql` — ₹25 fee to all)

| City | City Scale (`all / ctrl`) | Proj. Orders (8 wk) | Orders / Store-Night | Break-Even / Night | Modeled CM (8 wk) | Weekly CM |
|---|---:|---:|---:|---:|---:|---:|
| Bengaluru | 2.0191 | 9,552 | 42.6 | 37.2 | **+₹75,430** | +₹9,429/wk |
| Mumbai | 2.0213 | 8,220 | 36.7 | 37.1 | **−₹6,086** | −₹761/wk |
| Hyderabad | 1.9989 | 4,809 | 21.5 | 36.3 | **−₹2,10,871** | −₹26,359/wk |
| Gurugram | 1.9818 | 4,727 | 21.1 | 37.7 | **−₹2,26,502** | −₹28,313/wk |

### Additional operational observations
- **Operating hours:** Zero orders between `04:00` and `06:00` IST.
- **SLA comparison:** Night on-time (**80.31%**) exceeds day (**66.58%**) only because night orders carry a **15-minute promise** (avg **12.51 min**) versus **10 minutes** in the day (avg **9.12 min**).
- **Promo drag:** `NIGHT15` (5,317 night orders) lowers variable CM from **₹51.21** to **₹37.41**.
- **Pre-store negative baskets:** **3,992 night orders (13.6%)** have negative variable CM even before store costs (`3,545` free delivery + `447` control).

---

## M3 · The 12 Business Questions (Answer Table)

Every query is reproduced verbatim in [`sql/02_questions.sql`](sql/02_questions.sql).

| # | Question | Answer | SQL Query |
|---:|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** | `-- Q1` |
| 2 | Net GMV (GMV − refunds) by city since launch, ranked | **1. Bengaluru:** ₹3,21,23,771.74 · **2. Mumbai:** ₹2,91,64,027.49 · **3. Gurugram:** ₹1,70,17,372.66 · **4. Hyderabad:** ₹1,68,15,852.52 | `-- Q2` |
| 3 | Night share of orders since launch (%) | **16.89%** (`29,343 / 173,726`) | `-- Q3` |
| 4 | Average order value (GMV) since launch | **Night:** ₹475.08 · **Day:** ₹575.30 | `-- Q4` |
| 5 | On-time % since launch | **Night:** 80.31% (15-min SLA) · **Day:** 66.58% (10-min SLA) | `-- Q5` |
| 6 | Contribution margin per order since launch | **Night:** **−₹21.52** *(refund-adj: −₹24.36)* · **Day:** **₹97.17** *(refund-adj: ₹94.88)* | `-- Q6` |
| 7 | City with most negative CM per night order | **Hyderabad (−₹52.14/order)** *(Gurugram −₹50.65)* | `-- Q7` |
| 8 | Night repeat incidence (2+ night orders since launch) | **85.72%** (`7,687 / 8,968` night buyers) | `-- Q8` |
| 9 | Refund rate (refunded GMV % of GMV) since launch | **Night:** 2.719% · **Day:** 1.810% | `-- Q9` |
| 10 | Duplicate order rows removed | **3,702** | `-- Q10` |
| 11 | Raw rows stamped in UTC | **102,224** | `-- Q11` |
| 12 | Night orders/assigned user (free delivery vs control) & % lift | **Control:** `0.6501` (13,589 / 20,902) · **Free delivery:** `0.7467` (15,754 / 21,098) · **Lift: +14.85%** | `-- Q12` |

---

## M4 · Experiment Readout (Intention to Treat)

All 42,000 assigned users are retained (including zero-order users).

**Randomization & balance checks:**
- SRM: `21,098` free delivery vs `20,902` control (`chi-sq p = 0.339`) — pass.
- City balance: `chi-sq p = 0.492` · Pre-launch orders: `p = 0.826` · Pre-launch GMV: `p = 0.534` — pass.
- Fidelity: 100% of control night orders paid ₹25; 100% of free-delivery night orders paid ₹0.

**8-week treatment effects (free delivery minus control):**

| Metric | Control | Free delivery | Diff | 95% CI | p-value |
|---|---:|---:|---:|---|---:|
| Night conversion | 21.18% | 21.53% | +0.35 pp | `[−0.43 pp, +1.14 pp]` | 0.3773 |
| Night orders / user | 0.6501 | 0.7467 | +0.0966 | `[+0.0670, +0.1262]` | <0.0001 |
| Night AOV (2,000-draw user bootstrap, `ORDER BY customer_id`) | ₹474.54 | ₹475.54 | +₹0.99 | `[−₹3.98, +₹6.02]` | n.s. |
| Night variable CM / user (pre-store) | ₹40.30 | ₹27.82 | −₹12.48 | `[−₹14.16, −₹10.80]` | <0.0001 |
| Night variable CM / user (refund-adj) | ₹38.44 | ₹25.71 | −₹12.73 | `[−₹14.35, −₹11.12]` | <0.0001 |
| Day orders / user (halo check) | 3.4213 | 3.4539 | +0.0326 | `[−0.0260, +0.0912]` | 0.2752 |
| All orders / user | 4.0714 | 4.2006 | +0.1292 | `[+0.0635, +0.1949]` | 0.0001 |
| All variable CM / user (pre-store) | ₹371.84 | ₹364.37 | −₹7.47 | `[−₹13.77, −₹1.16]` | 0.0204 |
| **Week 8 direct test (night orders / user)** | **0.0843** | **0.0842** | **−0.0000** | **`[−0.0063, +0.0063]`** | **0.9940** |

**Novelty effect (weekly night orders per assigned user):**

| Post-launch week | Control | Free delivery | Lift % |
|---:|---:|---:|---:|
| 1 | 0.0794 | 0.1084 | **+36.6%** |
| 2 | 0.0789 | 0.1003 | +27.2% |
| 3 | 0.0851 | 0.0954 | +12.0% |
| 4 | 0.0790 | 0.0904 | +14.4% |
| 5 | 0.0801 | 0.0883 | +10.2% |
| 6 | 0.0815 | 0.0917 | +12.5% |
| 7 | 0.0819 | 0.0880 | +7.5% |
| 8 | 0.0843 | 0.0842 | **−0.03%** |

Customer-clustered OLS (`n ~ treat * post_week`): `treat:post_week = −0.0034` orders/user/week (`z = −7.523, p < 0.0001`). Combined with the direct Week 8 test (`95% CI [−0.0063, +0.0063], p = 0.9940`), the initial lift fully dissipated by Week 8.

---

## M7 · AI Judgment Log

I designed the analysis, defined the cleaning/business rules, verified every number, and shaped the CFO recommendation — using AI heavily to speed up the UI, visualization, and statistical boilerplate.

**Where AI helped:**
- **Major help — UI, charts & statistical code:** Building and refining Plotly charts, Streamlit CSS (Light/Dark theming, clickable modal overlays, tag contrast, spacing), the interactive click-to-highlight Sankey JS, and the bootstrap / clustered OLS boilerplate.
- **Supporting help — SQL polish:** Tidying DuckDB SQL syntax (window dedup, date-spine joins, and grouping queries) after I set the cleaning rules and definitions.

**How I verified it:**
- Tested every SQL query directly against the raw CSVs and checked intermediate counts (`340,249` raw → `316,981` delivered).
- Reconciled `app_data/orders.parquet` back to DuckDB with hard parity assertions (`316,981` rows, `₹0.000000` night CM diff).
- Audited raw anomalies manually (13 city spellings, UTC/IST duplicate composition, foreign keys, zero-order store-nights) and checked both `cost_sheet.json` CM and refund-adjusted CM (`−22% × refund`).

**Where AI was wrong (and how I caught it):**
1. **Week bucketing via rounding instead of floor division:** An AI-suggested SQL snippet used `CAST(days / 7 AS INTEGER)` in DuckDB, which rounds `.5+` up and shifts orders into the next week. Checking day boundaries exposed the shift, so I switched to integer floor division (`// 7`).
2. **Chart/axis auto-parsing bug:** When I used a quick Plotly snippet for the hour-band bar chart and heatmap, strings like `"00-04"` and `"04-12"` were parsed as years (`1998–2006`), collapsing the cells. Setting categorical axes and en-dash labels fixed it immediately.
3. **Per-day store-cost allocation & city scaling:** A suggested allocation divided `₹2,300` by orders *per day* (which would drop fixed rent on any zero-order night) and used a single global control-rate ratio instead of city-specific ratios. I replaced both with a full date-spine / weekly allocation and exact city-level scaling.
4. **Overstated narrative wording:** Draft phrasing called modeled CM `"cash-positive"` / `"net profit"` (ignoring the `13.6%` of night orders negative even before store costs) and stopped at the trend slope without a direct Week 8 test. I tightened the terminology and added the Week 8 Welch test (`p = 0.9940`).

---

## Bonus Analyses & Additional Growth Signals

1. **Do night users order more during the day?**
   - **Causal (experiment):** `+0.0326` day orders/user (`p = 0.275`, CI `[−0.0260, +0.0912]`) — not significant.
   - **Observational (pre vs post DiD):** Night buyers moved `3.454` → `3.439` (`Δ = −0.015`) vs non-night `3.399` → `3.437` (`Δ = +0.038`; diff `−0.053`, `p = 0.089`). Of `8,968` night buyers, **3,523 (39.3%)** increased day orders vs **42.6%** of non-night active buyers. No daytime spillover evidenced yet.
2. **Additional levers surfaced in the dashboard (`Growth Signals` tab):**
   - **Peak night hours:** `00:00–02:00` carries **71.8%** of all night orders (`00–01`: `12,281` / `41.9%`, `01–02`: `8,796` / `30.0%`), while `03:00–04:00` carries only **10.1%** (`2,963`).
   - **Basket-size floor (MOV lever):** On free delivery, **100.0% of `<₹250` baskets (`1,829 / 1,829`)** lose money before store costs (`−₹21.24/order`) and `21.1%` of `₹250–₹500` baskets are negative. Above **`₹500`**, **0.0%** of orders in either group lose money before store costs.
   - **Double-stacking `NIGHT15` + Free ₹0:** **33.3%** of stacked orders (`2,837` orders; `+₹25.15` avg pre-store CM) lose money before store costs — versus only **2.8%** on `Paid ₹25 + No promo` (`+₹64.34` avg CM).
   - **Week 1 cohort retention:** Among Week 9 first-time night buyers, `Free ₹0` retained higher initially (`36.2%` vs `31.2%` in Wk 2) — then **finished *lower* than `Paid ₹25` by Week 8 (`30.5%` vs `33.5%`)**.
   - **Day-of-week stability:** Night demand is remarkably flat Mon–Sun (`4,076` Thu to `4,308` Wed), so weekend-only operations would not capture a surge.
3. **4-week night demand forecast (current pricing):**
   - Weeks 5–8 steady-state average: **3,570 orders/week**.
   - Linear trend (`−51.6 orders/week, R² = 0.705, p = 0.0091`): **3,436 → 3,384 → 3,332 → 3,281** orders/week for post-launch weeks 9–12.
4. **Interactive dual-mode dashboard & Q&A:** Executive View (Light/Dark toggle, full-card clickable KPI & experiment modals, BFS full-flow clickable Sankey diagrams, redesigned 2×2 starter-card `Q&A` tab) plus Analyst Workbench — zero API keys, safe fallback on unsupported questions.
