# Zippto Night Owl — Analysis Report & CFO Memo

**Author:** Vidhi  
**Date:** December 2026  
**Scope:** 16 weeks (3 Aug – 22 Nov 2026) · 340,249 raw order rows · 316,981 cleaned delivered orders · 4 cities · 16 night-enabled stores · 42,000 experiment users

---

## 1-Page CFO Memo (M6)

**To:** CFO & Head of Growth, Zippto  
**From:** Vidhi (Data Analyst)  
**Subject:** Night Owl decision — end free delivery immediately, pause Gurugram & Hyderabad, keep Bengaluru (and consolidate Mumbai)

### Decision
Do **not** shut down Night Owl everywhere, and do **not** keep funding free delivery. Take three targeted steps next week:
1. **End the ₹25 night free-delivery waiver immediately** across all cities.
2. **Pause 00:00–04:00 IST operations in Gurugram and Hyderabad** until demand roughly doubles.
3. **Keep Bengaluru running** (all 4 night stores) at the standard ₹25 fee, and **consolidate Mumbai from 4 night stores to 3** to push it solidly past break-even.

### Why (3 pieces of evidence)
1. **Night orders are cash-positive *on average* before fixed store rent, though small free-delivery baskets still bleed.** Variable margin averages **+₹48.71/order** (**+₹61.99** at the ₹25 fee; **+₹37.26** on free delivery), while **3,992 of 29,343 night orders (13.6% — 89% of them free delivery)** lose money even before rent. The headline **−₹6.32 lakh loss over 8 weeks (−₹21.52/order; −₹24.36 refund-adjusted)** comes mainly from spreading **₹2,300/store-night** fixed rent across too few orders — 15 of 16 night stores sit below break-even (only `SBEN01` barely profits at +₹80/week).
2. **The free-delivery experiment failed the profitability and persistence tests.** Over 8 weeks it raised night orders/user by **+14.85%** (`0.7467` vs `0.6501`, `p < 0.0001`), but **did not move conversion** (`21.53%` vs `21.18%`, `p = 0.377`) or **AOV** (`+₹0.99`, 95% CI `[−₹3.98, +₹6.02]`), and **cut night margin by −₹12.48 per assigned user** (`p < 0.0001`). Worse, the lift was **pure novelty**: it fell from **+36.6% in Week 1** to **−0.03% in Week 8** (`treat:week = −0.0034`, `z = −7.52`, `p < 0.0001`).
3. **Pricing + city focus flips the P&L positive.** Charging everyone ₹25 cuts store break-even from ~62 to **~37 orders/store-night**. Under control-group order rates, **Bengaluru swings to +₹72,585 over 8 weeks (+₹9,073/wk, +₹7.64/order)** and **Mumbai narrows from −₹84,422 to −₹9,080 (−₹1,135/wk)** — just 0.6 orders/store-night shy of break-even before consolidating a store. By contrast, **Gurugram (−₹2.22 L)** and **Hyderabad (−₹2.09 L)** stay deeply underwater even at full price (~21.5 orders/store-night vs 37.1 needed).

| Scenario (8 weeks post-launch) | Stores | Orders | Net Profit (8 wk) | Weekly Profit |
|---|---:|---:|---:|---:|
| Status quo (4 cities, 50% free delivery) | 16 | 29,343 | **−₹6,31,514** | −₹78,939/wk |
| End free delivery (all 4 cities pay ₹25) | 16 | ~27,305 | **−₹3,68,266** | −₹46,033/wk |
| **End free delivery + Bengaluru & Mumbai only** | **8** | **~17,678** | **+₹63,505** | **+₹7,938/wk** |
| Same + consolidate Mumbai to 3 night stores | 7 | ~17,678 | **+₹1,92,305** | **+₹24,038/wk*** |

*\*Assumes Mumbai's existing night demand transfers cleanly to 3 open stores without SLA breach.*

### Risks & what to watch
- **Consolidation SLA risk (Mumbai):** Moving 4 stores' demand to 3 could push night delivery past the 15-minute promise (currently 80.3% on-time at 12.5 min avg) and raise refunds (currently 2.72% at night vs 1.81% day). Pilot 3 stores for 2 weeks before making it permanent.
- **Hidden long-term habit / churn risk:** We only have 8 weeks of data. Removing free delivery could frustrate heavy repeat users (85.7% night repeat rate), and we haven't ruled out a tiny daytime halo (`+0.033` day orders/user, `p = 0.275`, 95% CI `[−0.026, +0.091]`).
- **Fixed cost & demand assumptions:** The counterfactual assumes control-group order rates scale cleanly to the free-delivery cohort and that pausing stores actually saves the full ₹2,300/store-night (no multi-month leases or guaranteed rider minimums).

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

**Duplicate composition:** Of the 3,702 duplicate `(order_id, status)` groups, **1,547** were cross-system UTC/IST pairs (`app` + `legacy_pos`), **1,133** were exact duplicates, and the remaining **1,022** differed only by city spelling.

**Integrity checks after cleaning (all 0):** unmapped cities, orphan customers/stores/riders, orphan refunds, non-positive GMV on delivered orders, null `delivered_minutes`, and empty store-nights (all 896 = 16 stores × 56 nights had at least one order, though our SQL still uses a full date spine).

---

## M2 · Unit Economics

Formula from `data/cost_sheet.json` and `data/cost_rider_by_hour.csv`:
- `Net revenue = 22% × (GMV − discount) + delivery_fee`
- `Variable CM (before store cost) = Net revenue − rider_cost − ₹7 packaging`
- `Contribution margin = Variable CM − ₹2,300/store-night` (applied to all 16 night-enabled stores across all 56 nights since launch = **₹20,60,800**)

### Day vs Night P&L per order (since launch)

| Metric | Night (00–04 IST) | Day (04–24 IST) |
|---|---:|---:|
| Orders | 29,343 | 144,383 |
| Average GMV (AOV) | ₹475.08 | ₹575.30 |
| Average discount | ₹10.84 | ₹11.73 |
| 22% goods margin | ₹102.13 | ₹123.99 |
| Average delivery fee | ₹11.58 | ₹15.00 |
| **Net revenue / order** | **₹113.71** | **₹138.99** |
| Rider cost / order | −₹58.00 | −₹34.81 |
| Packaging / order | −₹7.00 | −₹7.00 |
| **Variable CM (pre-store)** | **+₹48.71** | **+₹97.17** |
| Fixed night store cost / order | −₹70.23 | ₹0.00 |
| **Contribution margin / order** | **−₹21.52** | **+₹97.17** |
| Refund-adjusted CM / order (−22% of refund) | −₹24.36 | +₹94.88 |

### Contribution margin per order (₹) by city & hour band

| City | 00–04 (Night) | 04–12 | 12–18 | 18–24 |
|---|---:|---:|---:|---:|
| Bengaluru | **−₹1.77** | ₹97.70 | ₹98.93 | ₹95.16 |
| Mumbai | **−₹9.41** | ₹97.62 | ₹97.93 | ₹96.31 |
| Gurugram | **−₹50.65** | ₹98.12 | ₹98.86 | ₹96.42 |
| Hyderabad | **−₹52.14** | ₹96.94 | ₹97.84 | ₹96.68 |

### Other operational drivers worth noting
- **Operating hours:** Zero orders between `04:00` and `06:00` IST — stores are closed for those 2 hours.
- **SLA illusion:** Night on-time % (**80.31%**) looks higher than day (**66.58%**) only because night orders carry a **15-minute promise** (avg **12.51 min**) versus **10 minutes** in the day (avg **9.12 min**).
- **Promo drag:** `NIGHT15` (used on 5,317 night orders) cuts variable CM from **₹51.21** down to **₹37.41**.
- **Experiment split on margin:** Control night orders earn **+₹61.99** pre-store (~37.1 orders/store-night to break even); free-delivery orders earn **+₹37.26** (~61.7 orders/store-night to break even).

---

## M3 · The 12 Business Questions (Answer Table)

Every query is reproduced verbatim in [`sql/02_questions.sql`](sql/02_questions.sql).

| # | Question | Answer | SQL Query Reference |
|---:|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** | `sql/02_questions.sql` `-- Q1` |
| 2 | Net GMV (GMV − refunds) by city since launch, ranked | **1. Bengaluru:** ₹3,21,23,771.74 · **2. Mumbai:** ₹2,91,64,027.49 · **3. Gurugram:** ₹1,70,17,372.66 · **4. Hyderabad:** ₹1,68,15,852.52 | `sql/02_questions.sql` `-- Q2` |
| 3 | Night share of orders since launch (%) | **16.89%** (`29,343 / 173,726`) | `sql/02_questions.sql` `-- Q3` |
| 4 | Average order value (GMV) since launch | **Night:** ₹475.08 · **Day:** ₹575.30 | `sql/02_questions.sql` `-- Q4` |
| 5 | On-time % since launch | **Night:** 80.31% (15-min SLA) · **Day:** 66.58% (10-min SLA) | `sql/02_questions.sql` `-- Q5` |
| 6 | Contribution margin per order since launch | **Night:** **−₹21.52** *(refund-adj: −₹24.36)* · **Day:** **₹97.17** *(refund-adj: ₹94.88)* | `sql/02_questions.sql` `-- Q6` |
| 7 | City with most negative CM per night order | **Hyderabad (−₹52.14/order)** *(Gurugram close behind at −₹50.65)* | `sql/02_questions.sql` `-- Q7` |
| 8 | Night repeat rate (2+ night orders since launch) | **85.72%** (`7,687 / 8,968` night customers) | `sql/02_questions.sql` `-- Q8` |
| 9 | Refund rate (refunded GMV % of GMV) since launch | **Night:** 2.719% · **Day:** 1.810% | `sql/02_questions.sql` `-- Q9` |
| 10 | Duplicate order rows removed | **3,702** | `sql/02_questions.sql` `-- Q10` |
| 11 | Raw rows stamped in UTC | **102,224** | `sql/02_questions.sql` `-- Q11` |
| 12 | Night orders/assigned user (free delivery vs control) & % lift | **Control:** `0.6501` (13,589 / 20,902) · **Free delivery:** `0.7467` (15,754 / 21,098) · **Lift: +14.85%** | `sql/02_questions.sql` `-- Q12` |

---

## M4 · Experiment Readout (Intention to Treat)

All 42,000 assigned users are included (even those who never ordered).

**Randomization & balance checks:**
- Sample ratio mismatch (SRM): `21,098` free delivery vs `20,902` control (`chi-sq p = 0.339`) — pass.
- City balance across groups: `chi-sq p = 0.492` — pass.
- Pre-launch orders/user: `p = 0.826` · Pre-launch GMV/user: `p = 0.534` — pass.
- Treatment fidelity: 100% of control night orders paid ₹25; 100% of free-delivery night orders paid ₹0.

**8-week treatment effects (free delivery minus control):**

| Metric | Control | Free delivery | Diff | 95% CI | p-value |
|---|---:|---:|---:|---|---:|
| Night conversion | 21.18% | 21.53% | +0.35 pp | `[−0.43 pp, +1.14 pp]` | 0.3773 |
| Night orders / user | 0.6501 | 0.7467 | +0.0966 | `[+0.0670, +0.1262]` | <0.0001 |
| Night AOV (2,000-draw user bootstrap) | ₹474.54 | ₹475.54 | +₹0.99 | `[−₹3.98, +₹6.02]` | n.s. |
| Night margin / user (pre-store) | ₹40.30 | ₹27.82 | −₹12.48 | `[−₹14.16, −₹10.80]` | <0.0001 |
| Night margin / user (refund-adj) | ₹38.44 | ₹25.71 | −₹12.73 | `[−₹14.35, −₹11.12]` | <0.0001 |
| Day orders / user (halo check) | 3.4213 | 3.4539 | +0.0326 | `[−0.0260, +0.0912]` | 0.2752 |
| All orders / user | 4.0714 | 4.2006 | +0.1292 | `[+0.0635, +0.1949]` | 0.0001 |
| All margin / user (pre-store) | ₹371.84 | ₹364.37 | −₹7.47 | `[−₹13.77, −₹1.16]` | 0.0204 |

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

Customer-clustered OLS (`n ~ treat * post_week`): interaction `treat:post_week = −0.0034` orders/user/week (`z = −7.523, p < 0.0001`). The lift decays smoothly to zero by Week 8.

---

## M7 · AI Judgment Log

**Where AI helped:**
- Drafting repetitive DuckDB SQL scaffolding (window dedup, date-spine joins for `store_nights`, experiment balance queries) and Plotly chart boilerplate in `app.py`.
- Speeding up the cluster-bootstrap AOV code and customer-clustered OLS novelty regression.

**How I verified it:**
- Reconciled `app_data/orders.parquet` back to DuckDB SQL on every export via hard assertions (exact row count `316,981` and night margin difference = `₹0.000000`).
- Audited every raw anomaly directly: distinct city spellings (13), duplicate compositions (cross-system UTC/IST vs city vs exact), foreign keys across `customers`, `stores`, and `riders`, and zero-order store-nights.
- Checked both `cost_sheet.json` margin and a stricter refund-adjusted margin (`−22% × refund`) so the conclusion wouldn't flip under a tougher accounting choice.

**Where AI was wrong (and how I caught it):**
1. **Week bucketing via rounding instead of floor division:** An early draft used `CAST(days / 7 AS INTEGER)` in DuckDB, which rounds `.5+` *up* and shifts orders into the next week (silently distorting the weekly novelty curve). Switching to integer floor division (`// 7`) fixed every boundary day.
2. **Per-day store-cost allocation vs empty nights:** Initially the dashboard export divided `₹2,300` by orders *per day*, with an assertion hoping no store-night was empty. If any future week had a zero-order night, that day's rent would vanish. Changing `export_data.py` to allocate `₹2,300 × 7` across each store-week guarantees all 7 nights are always charged.
3. **Naive SLA & "free delivery worked" reading:** Reading the headline KPIs at face value makes nights look *more* reliable (80.3% vs 66.6% on-time) and free delivery look like a win (+14.9% lift). Digging one layer deeper caught the 15-min vs 10-min SLA difference and the Week-8 novelty collapse (−0.03%).

---

## Bonus Analyses

1. **Do night users order more during the day?**
   - **Causal (experiment):** Free night delivery users placed `+0.0326` more day orders/user (`p = 0.275`, CI spans zero) — **not significant**.
   - **Observational (pre vs post DiD):** Night users went from `3.454` → `3.439` day orders (`Δ = −0.015`), while non-night users went from `3.399` → `3.437` (`Δ = +0.038`; diff `−0.053`, `p = 0.089`). No evidence of a daytime halo yet.
2. **4-week night demand forecast (current pricing):**
   - Weeks 5–8 steady-state average: **3,570 orders/week**.
   - Linear trend (`−51.6 orders/week, R² = 0.705, p = 0.0091`): **3,436 → 3,384 → 3,332 → 3,281 orders/week** for post-launch weeks 9–12 (calendar weeks 17–20).
3. **"Ask the data" chat:** Built directly into the dashboard's last tab using deterministic, verified queries over the cleaned dataset — works in incognito with zero API keys or logins.
