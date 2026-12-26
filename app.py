"""Zippto Night Owl — Executive View & Analyst Workbench.

One link, two audiences:
  - Executive View (default): calm, plain-English story + Sankey flow charts
  - Analyst Workbench: full 6-tab deep-dive, waterfall, heatmap, stats & audit

Run locally:
    streamlit run app.py
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats
import streamlit as st

# ---------------------------------------------------------------------------
# Page setup & cohesive executive styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = {
    "teal": "#2DD4BF",
    "teal_light": "#5EEAD4",
    "teal_soft": "rgba(45, 212, 191, 0.16)",
    "coral": "#FB923C",
    "coral_light": "#FDBA74",
    "coral_soft": "rgba(251, 146, 60, 0.16)",
    "indigo": "#818CF8",
    "slate": "#94A3B8",
    "slate_light": "#64748B",
    "ink": "#F1F5F9",
    "border": "rgba(148, 163, 184, 0.22)",
    "grid": "rgba(148, 163, 184, 0.12)",
    "zero": "rgba(226, 232, 240, 0.38)",
    "bg": "#0B1220",
}

st.markdown(
    """
    <style>
      .stApp {
        background:
          radial-gradient(ellipse 65% 45% at 12% 0%, rgba(99, 102, 241, 0.13), transparent 60%),
          radial-gradient(ellipse 55% 40% at 88% 4%, rgba(45, 212, 191, 0.11), transparent 58%),
          #0B1220;
        color: #F1F5F9;
      }
      .block-container { padding-top: 1.25rem; padding-bottom: 2.5rem; max-width: 1240px; }
      h1, h2, h3, h4 { color: #F8FAFC; letter-spacing: -0.015em; }
      div[data-testid="stExpander"] {
        background: rgba(15, 23, 42, 0.62);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
      }
      div[data-testid="stMetric"] {
        background: rgba(17, 24, 39, 0.68);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        padding: 13px 15px 11px 15px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.24);
      }
      div[data-testid="stMetricLabel"] p {
        font-size: 0.74rem;
        font-weight: 600;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
      }
      div[data-testid="stMetricValue"] {
        font-size: 1.5rem;
        font-weight: 700;
        color: #F8FAFC;
        font-variant-numeric: tabular-nums;
      }
      div[data-testid="stMetricDelta"] { font-size: 0.76rem; }
      .hero-box {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.76) 0%, rgba(15, 23, 42, 0.84) 100%);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        color: #F8FAFC;
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 16px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.30);
      }
      .hero-pill {
        display: inline-block;
        background: rgba(45, 212, 191, 0.14);
        color: #5EEAD4;
        border: 1px solid rgba(94, 234, 212, 0.32);
        font-size: 0.70rem;
        font-weight: 600;
        padding: 2px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
        letter-spacing: 0.05em;
        text-transform: uppercase;
      }
      .hero-title { font-size: 1.62rem; font-weight: 700; margin: 0 0 6px 0; letter-spacing: -0.02em; color: #F8FAFC; }
      .hero-sub { font-size: 0.94rem; color: #CBD5E1; margin: 0; line-height: 1.48; }
      .hero-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 12px;
      }
      .hero-chip {
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(148, 163, 184, 0.22);
        color: #E2E8F0;
        font-size: 0.80rem;
        padding: 5px 11px;
        border-radius: 8px;
      }
      .exec-card {
        background: rgba(17, 24, 39, 0.68);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.22);
        height: 100%;
      }
      .exec-card-label {
        font-size: 0.73rem;
        font-weight: 700;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 4px;
      }
      .exec-card-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 4px;
        font-variant-numeric: tabular-nums;
      }
      .exec-card-note { font-size: 0.86rem; color: #CBD5E1; margin: 0; }
      .callout {
        background: rgba(17, 24, 39, 0.66);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border-left: 3px solid #2DD4BF;
        border-top: 1px solid rgba(148, 163, 184, 0.16);
        border-right: 1px solid rgba(148, 163, 184, 0.16);
        border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 10px;
        padding: 12px 16px;
        font-size: 0.9rem;
        color: #E2E8F0;
        margin: 8px 0 14px 0;
      }
      .callout-warn {
        border-left-color: #FB923C;
        background: rgba(124, 45, 18, 0.22);
      }
      .compare-box-good {
        background: rgba(15, 118, 110, 0.18);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(45, 212, 191, 0.35);
        border-radius: 14px;
        padding: 16px 20px;
      }
      .compare-box-bad {
        background: rgba(154, 52, 18, 0.20);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(251, 146, 60, 0.35);
        border-radius: 14px;
        padding: 16px 20px;
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        border-bottom: 1px solid rgba(148, 163, 184, 0.18);
      }
      .stTabs [data-baseweb="tab"] {
        font-weight: 600;
        font-size: 0.87rem;
        padding: 8px 14px;
        border-radius: 8px 8px 0 0;
        color: #94A3B8;
      }
      .stTabs [aria-selected="true"] {
        color: #5EEAD4 !important;
      }
      section[data-testid="stSidebar"] {
        background: rgba(11, 18, 32, 0.88);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border-right: 1px solid rgba(148, 163, 184, 0.16);
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Data loading & shared helpers
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).parent / "app_data"
BAND_ORDER = ["00-04", "04-12", "12-18", "18-24"]


@st.cache_data(show_spinner=False)
def load_data():
    orders = pd.read_parquet(DATA_DIR / "orders.parquet")
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    groups = pd.read_csv(DATA_DIR / "groups.csv")
    store_weeks = pd.read_csv(DATA_DIR / "store_weeks.csv")
    exp_users = pd.read_parquet(DATA_DIR / "experiment_users.parquet")
    q_issues = pd.read_csv(DATA_DIR / "quality_issues.csv")
    q_stages = pd.read_csv(DATA_DIR / "quality_stages.csv")
    return orders, groups, store_weeks, exp_users, q_issues, q_stages


def style_fig(fig, height=340, top=48, bottom=48, right=24, left=16):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        margin=dict(l=left, r=right, t=top, b=bottom),
        font=dict(family="sans-serif", size=12, color=PALETTE["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="center", x=0.5),
        hoverlabel=dict(bgcolor="#1E293B", font_color="#F8FAFC", bordercolor="rgba(148,163,184,0.3)"),
    )
    fig.update_xaxes(showgrid=False, linecolor=PALETTE["border"], zerolinecolor=PALETTE["zero"], automargin=True)
    fig.update_yaxes(gridcolor=PALETTE["grid"], linecolor=PALETTE["border"], zerolinecolor=PALETTE["zero"], automargin=True)
    return fig


def tint_signed(val):
    """Dark-theme-safe subtle cell tint for profit/loss columns."""
    if pd.isna(val):
        return ""
    if val >= 0:
        return "background-color: rgba(45, 212, 191, 0.16); color: #99F6E4; font-weight: 600;"
    return "background-color: rgba(251, 146, 60, 0.18); color: #FED7AA; font-weight: 600;"


def padded_range(values, pad_pos=0.22, pad_neg=0.24):
    """Return an explicit axis range with headroom so outside bar labels never clip."""
    arr = [float(v) for v in values if v is not None and np.isfinite(v)]
    if not arr:
        return None
    lo, hi = min(arr + [0.0]), max(arr + [0.0])
    span = max(hi - lo, 1.0)
    return [lo - (pad_neg * span if lo < 0 else 0.0), hi + (pad_pos * span if hi > 0 else 0.0)]


def fmt_inr(val, decimals=0):
    sign = "−" if val < 0 else ""
    abs_v = abs(val)
    if abs_v >= 1e7:
        return f"{sign}₹{abs_v / 1e7:.2f} cr"
    if abs_v >= 1e5:
        return f"{sign}₹{abs_v / 1e5:.2f} L"
    return f"{sign}₹{abs_v:,.{decimals}f}"


def summarize(data, by, margin_col="eff_margin"):
    g = data.groupby(by, observed=True).agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        refund=("refund", "sum"),
        aov=("gmv", "mean"),
        margin_per_order=(margin_col, "mean"),
        total_margin=(margin_col, "sum"),
        on_time=("on_time", "mean"),
        avg_deliv_min=("delivered_minutes", "mean"),
    )
    per_cust = data.groupby([by, "customer_id"], observed=True).size()
    g["repeat_rate"] = (per_cust >= 2).groupby(level=0).mean() * 100
    g["on_time"] *= 100
    g["net_gmv"] = g["gmv"] - g["refund"]
    g["refund_rate"] = np.where(g["gmv"] > 0, 100 * g["refund"] / g["gmv"], 0.0)
    return g.round(2)


def build_orders_sankey(night_df):
    """Option A Sankey: Night Orders -> City -> Fee Tier -> Profitable vs Losing pre-rent."""
    cities_list = sorted(night_df["city"].unique())
    fees = ["Paid ₹25 fee", "Free delivery (₹0)"]
    outcomes = ["Positive variable CM (pre-store)", "Negative variable CM (pre-store)"]
    labels = ["Night orders"] + cities_list + fees + outcomes
    idx = {name: i for i, name in enumerate(labels)}

    node_colors = (
        ["#0F172A"]
        + ["#334155"] * len(cities_list)
        + [PALETTE["teal"], PALETTE["coral"]]
        + ["#0D9488", "#DC2626"]
    )

    tmp = night_df.copy()
    tmp["fee_lbl"] = np.where(tmp["grp"] == "control", "Paid ₹25 fee", "Free delivery (₹0)")
    tmp["out_lbl"] = np.where(tmp["eff_cm_pre"] >= 0, "Positive variable CM (pre-store)", "Negative variable CM (pre-store)")

    sources, targets, values, link_colors = [], [], [], []

    # Layer 1: Total -> City
    for city, cnt in tmp.groupby("city").size().items():
        sources.append(idx["Night orders"])
        targets.append(idx[city])
        values.append(int(cnt))
        link_colors.append("rgba(51, 65, 85, 0.22)")

    # Layer 2: City -> Fee tier
    for (city, fee_lbl), cnt in tmp.groupby(["city", "fee_lbl"]).size().items():
        sources.append(idx[city])
        targets.append(idx[fee_lbl])
        values.append(int(cnt))
        link_colors.append("rgba(15, 118, 110, 0.28)" if "Paid" in fee_lbl else "rgba(194, 65, 12, 0.28)")

    # Layer 3: Fee tier -> Outcome (pre-rent)
    for (fee_lbl, out_lbl), cnt in tmp.groupby(["fee_lbl", "out_lbl"]).size().items():
        sources.append(idx[fee_lbl])
        targets.append(idx[out_lbl])
        values.append(int(cnt))
        link_colors.append("rgba(13, 148, 136, 0.40)" if "Positive" in out_lbl else "rgba(220, 38, 38, 0.55)")

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            node=dict(
                pad=18,
                thickness=20,
                line=dict(color="rgba(15, 23, 42, 0.85)", width=1),
                label=labels,
                color=node_colors,
            ),
            link=dict(
                source=sources,
                target=targets,
                value=values,
                color=link_colors,
                hovertemplate="%{source.label} → %{target.label}<br><b>%{value:,} orders</b><extra></extra>",
            ),
        )
    )
    fig.update_layout(
        template="plotly_dark",
        height=390,
        margin=dict(l=12, r=12, t=18, b=18),
        font=dict(size=12, color=PALETTE["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig, tmp


def build_cash_sankey(night_df):
    """Option B Sankey: Night Revenue + Shortfall -> Rider Pay, Store Rent, Packaging (or Profit)."""
    net_rev = float(night_df["net_revenue"].sum())
    rider = float(night_df["rider_cost"].sum())
    pkg = float(night_df["packaging"].sum())
    rent = float(night_df["store_cost_alloc"].sum())
    total_cost = rider + pkg + rent
    net_diff = net_rev - total_cost

    if net_diff < 0:
        loss = -net_diff
        labels = [
            f"Goods margin + fee ({fmt_inr(net_rev)})",
            f"Contribution shortfall ({fmt_inr(loss)})",
            "Night cost pool",
            f"Store costs ({fmt_inr(rent)})",
            f"Rider pay ({fmt_inr(rider)})",
            f"Packaging ({fmt_inr(pkg)})",
        ]
        node_colors = [PALETTE["teal"], "#DC2626", "#334155", PALETTE["coral"], "#EA580C", "#64748B"]
        sources = [0, 1, 2, 2, 2]
        targets = [2, 2, 3, 4, 5]
        values = [net_rev, loss, rent, rider, pkg]
        link_colors = [
            "rgba(15, 118, 110, 0.38)",
            "rgba(220, 38, 38, 0.45)",
            "rgba(194, 65, 12, 0.38)",
            "rgba(234, 88, 12, 0.32)",
            "rgba(100, 116, 139, 0.30)",
        ]
    else:
        labels = [
            f"Goods margin + fee ({fmt_inr(net_rev)})",
            f"Store costs ({fmt_inr(rent)})",
            f"Rider pay ({fmt_inr(rider)})",
            f"Packaging ({fmt_inr(pkg)})",
            f"Contribution after store costs ({fmt_inr(net_diff)})",
        ]
        node_colors = [PALETTE["teal"], PALETTE["coral"], "#EA580C", "#64748B", "#0D9488"]
        sources = [0, 0, 0, 0]
        targets = [1, 2, 3, 4]
        values = [rent, rider, pkg, net_diff]
        link_colors = [
            "rgba(194, 65, 12, 0.32)",
            "rgba(234, 88, 12, 0.28)",
            "rgba(100, 116, 139, 0.25)",
            "rgba(13, 148, 136, 0.45)",
        ]

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            node=dict(
                pad=20,
                thickness=22,
                line=dict(color="rgba(15, 23, 42, 0.85)", width=1),
                label=labels,
                color=node_colors,
            ),
            link=dict(
                source=sources,
                target=targets,
                value=values,
                color=link_colors,
                hovertemplate="%{source.label} → %{target.label}<br><b>₹%{value:,.0f}</b><extra></extra>",
            ),
        )
    )
    fig.update_layout(
        template="plotly_dark",
        height=340,
        margin=dict(l=12, r=12, t=18, b=18),
        font=dict(size=12, color=PALETTE["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def answer_question(q_text, orders_df, exp_users_df):
    """Deterministic Q&A grounded in the full cleaned post-launch dataset."""
    q = q_text.lower().strip()
    q_no_ln = re.sub(r"late[\s-]+night", "night", q)
    sl = orders_df[orders_df["since_launch"]]
    ni = sl[sl["is_night"]]
    dy = sl[~sl["is_night"]]
    night_cm = ni["eff_margin"].sum() / len(ni)
    day_cm = dy["eff_margin"].sum() / len(dy)

    if any(w in q for w in ["duplicate", "clean", "utc", "test", "quality", "mess", "raw"]):
        return (
            "**Data cleaning summary:** Started with **340,249 raw rows** in `orders.csv`. "
            "Shifted **102,224 UTC timestamps** (`legacy_pos`, ending in `Z`) by +5h30m to IST and normalized "
            "**102,359 non-standard city spellings** (13 variants → 4 cities) *before* deduplicating. "
            "Removed **3,702 duplicate `(order_id, status)` rows**, **900 test orders** (post-dedup), and "
            "**8,661 cancelled orders**, and attached **10,005 negative refund rows** to their parent orders. "
            "Final cleaned dataset: **316,981 delivered orders** across 16 weeks."
        )
    # Specific metric intents checked BEFORE generic 'city' intent
    if any(w in q for w in ["refund", "return"]):
        if "city" in q or "highest" in q or "worst" in q:
            rc = ni.groupby("city").apply(lambda d: 100 * d["refund"].sum() / d["gmv"].sum(), include_groups=False).sort_values(ascending=False)
            lines = "\n".join(f"- **{c}:** {v:.3f}%" for c, v in rc.items())
            return f"**Night refund rate by city (since launch):**\n{lines}\n\nHighest night refund rate: **{rc.index[0]}** ({rc.iloc[0]:.3f}%)."
        return (
            f"**Refund rate (refunded GMV / gross GMV, since launch):** "
            f"Night = **{100 * ni['refund'].sum() / ni['gmv'].sum():.3f}%** ({fmt_inr(ni['refund'].sum())}), "
            f"Day = **{100 * dy['refund'].sum() / dy['gmv'].sum():.3f}%** ({fmt_inr(dy['refund'].sum())})."
        )
    if any(w in q for w in ["repeat", "loyal", "habit", "incidence"]):
        if "city" in q:
            rc = ni.groupby("city").apply(lambda d: 100 * (d["customer_id"].value_counts() >= 2).mean(), include_groups=False).sort_values(ascending=False)
            lines = "\n".join(f"- **{c}:** {v:.2f}%" for c, v in rc.items())
            return f"**Night repeat incidence by city (2+ night orders since launch):**\n{lines}"
        rep = 100 * (ni["customer_id"].value_counts() >= 2).mean()
        return f"**Night repeat incidence:** Of **{ni['customer_id'].nunique():,}** night buyers since launch, **{rep:.2f}%** placed 2 or more night orders (not a time-based retention cohort)."
    if any(w in q for w in ["city", "worst", "most negative", "rank", "hyderabad", "gurugram", "bengaluru", "mumbai"]):
        by_c = ni.groupby("city").agg(n=("order_id", "size"), m=("eff_margin", "mean"), p=("eff_margin", "sum")).sort_values("m")
        lines = "\n".join(f"- **{c}:** ₹{r.m:,.2f}/order ({fmt_inr(r.p)} modeled CM across {int(r.n):,} orders)" for c, r in by_c.iterrows())
        return f"**Night contribution margin by city (since launch):**\n{lines}\n\nMost negative per night order: **{by_c.index[0]}**."
    if any(w in q for w in ["experiment", "free delivery", "lift", "novelty", "a/b"]):
        f_n = exp_users_df[exp_users_df["grp"] == "free_delivery"]["night_orders"].mean()
        c_n = exp_users_df[exp_users_df["grp"] == "control"]["night_orders"].mean()
        lift = 100 * (f_n / c_n - 1)
        return (
            f"**Free-delivery experiment (ITT):** Free delivery averaged **{f_n:.4f}** night orders/user vs **{c_n:.4f}** control "
            f"(**{lift:+.2f}%** lift). Conversion didn't move (21.53% vs 21.18%, p = 0.377) nor AOV (+₹0.99, 95% CI [−₹3.98, +₹6.02]). "
            "Night variable CM fell by **−₹12.48/user**, and lift decayed from **+36.6% (Week 1)** to **−0.03% (Week 8, 95% CI [−0.0063, +0.0063], p = 0.994)**."
        )
    if any(w in q for w in ["halo", "spillover", "cross"]) or ("day" in q and "more" in q):
        f_d = exp_users_df[exp_users_df["grp"] == "free_delivery"]["post_day_orders"]
        c_d = exp_users_df[exp_users_df["grp"] == "control"]["post_day_orders"]
        p = stats.ttest_ind(f_d, c_d, equal_var=False).pvalue
        return (
            f"**Day-order halo check:** Free night delivery users placed **{f_d.mean():.4f}** day orders vs **{c_d.mean():.4f}** in control "
            f"(diff **{f_d.mean() - c_d.mean():+.4f}**, Welch p = **{p:.3f}**). Not statistically significant — "
            "Growth's daytime spillover is not supported by the data yet."
        )
    if any(w in q for w in ["cfo", "decision", "recommend", "should"]):
        return (
            "**Recommended pilot plan for the CFO:**\n"
            "1. **End free delivery immediately** (charge ₹25) — Week 8 lift is −0.03% (p = 0.994).\n"
            "2. **Run a controlled pause/reduction pilot in Gurugram & Hyderabad** (~21 orders/store-night vs ~37 break-even).\n"
            "3. **Keep Bengaluru running** (monitored continuation; +₹75.4k / 8 wk modeled CM at ₹25 fee) and **pilot consolidating Mumbai to 3 night stores for 2 weeks** while tracking the 15-min SLA."
        )
    if any(w in q for w in ["margin", "profit", "money", "make", "lose", "losing", "loss", "cm", "unit"]):
        neg_pct = 100.0 * (ni["cm_before_store"] < 0).mean()
        return (
            f"**Modeled contribution margin (since launch):** Yes — **late-night orders have negative contribution after store costs**: "
            f"**₹{night_cm:,.2f}/order** (**{fmt_inr(ni['eff_margin'].sum())}** over 8 weeks). "
            f"On average, variable CM before store costs is **+₹{ni['cm_before_store'].mean():,.2f}/order** "
            f"(though **{neg_pct:.1f}%** of night orders have negative CM even before store costs). "
            f"Day = **₹{day_cm:,.2f}/order**."
        )
    if any(w in q_no_ln for w in ["on-time", "on time", "sla", "late", "delay", "minute", "fast"]):
        return (
            f"**On-time % (since launch):** Night = **{100 * ni['on_time'].mean():.2f}%** "
            f"(avg **{ni['delivered_minutes'].mean():.2f} min** vs **15 min** promise). "
            f"Day = **{100 * dy['on_time'].mean():.2f}%** (avg **{dy['delivered_minutes'].mean():.2f} min** vs **10 min** promise). "
            "Night only looks better on paper because its promise is 50% looser."
        )
    if any(w in q for w in ["aov", "basket", "average order"]):
        return f"**AOV (since launch):** Night = **₹{ni['gmv'].mean():,.2f}**, Day = **₹{dy['gmv'].mean():,.2f}** (about ₹100 smaller baskets at night)."
    return (
        "Try asking about **margin/profit**, **worst city**, **free delivery / novelty**, "
        "**repeat rate**, **AOV**, **on-time %**, **refund rate**, **data cleaning**, or the **CFO decision**."
    )


def render_drilldown(data, store_weeks_df, weeks_range, key_prefix="an"):
    """Reusable City -> Store -> Hour drill-down (shared cleanly between both views)."""
    city_tbl = summarize(data, "city").sort_values("margin_per_order", ascending=False).reset_index()
    dc1, dc2 = st.columns([1.25, 1.0])
    with dc1:
        st.dataframe(
            city_tbl[["city", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "repeat_rate", "on_time"]].style.format({
                "orders": "{:,.0f}",
                "net_gmv": "₹{:,.0f}",
                "aov": "₹{:,.2f}",
                "margin_per_order": "₹{:,.2f}",
                "total_margin": "₹{:,.0f}",
                "repeat_rate": "{:.2f}%",
                "on_time": "{:.2f}%",
            }).map(tint_signed, subset=["margin_per_order"]),
            width="stretch",
            hide_index=True,
        )
    with dc2:
        cs = city_tbl.sort_values("total_margin")
        fig_ct = go.Figure(
            go.Bar(
                y=cs["city"], x=cs["total_margin"], orientation="h",
                marker_color=[PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in cs["total_margin"]],
                text=[fmt_inr(v) for v in cs["total_margin"]],
                textposition="outside",
                textfont=dict(size=12, color=PALETTE["ink"]),
                cliponaxis=False,
            )
        )
        fig_ct.add_vline(x=0, line_color=PALETTE["ink"], line_width=1)
        fig_ct.update_layout(
            title="Total margin in selection",
            xaxis=dict(title="₹", range=padded_range(cs["total_margin"], pad_pos=0.28, pad_neg=0.30)),
            yaxis_title="",
        )
        st.plotly_chart(style_fig(fig_ct, 260, right=32), width="stretch")

    st.divider()
    sel_city = st.selectbox("Pick a city to inspect its stores", sorted(data["city"].unique()), key=f"{key_prefix}_city")
    in_city = data[data["city"] == sel_city]
    store_tbl = summarize(in_city, "store_id").reset_index()

    night_city = in_city[in_city["is_night"] & in_city["since_launch"]]
    if not night_city.empty:
        n_nights = store_weeks_df[
            (store_weeks_df["city"] == sel_city) & (store_weeks_df["week"].between(*weeks_range))
        ].groupby("store_id")["nights"].sum()
        nc = night_city.groupby("store_id").agg(
            night_orders=("order_id", "size"),
            cm_pre=("eff_cm_pre", "mean"),
            night_profit=("eff_margin", "sum"),
        )
        nc["nights"] = n_nights
        nc["orders_per_night"] = nc["night_orders"] / nc["nights"]
        nc["breakeven"] = np.where(nc["cm_pre"] > 0, 2300.0 / nc["cm_pre"], np.nan)
        nc = nc.reset_index().sort_values("orders_per_night")

        fig_be = go.Figure()
        fig_be.add_trace(
            go.Bar(
                y=nc["store_id"], x=nc["orders_per_night"], orientation="h",
                name="Actual orders / store-night",
                marker_color=[PALETTE["teal"] if p >= 0 else PALETTE["coral"] for p in nc["night_profit"]],
                text=[f"{v:.1f}" for v in nc["orders_per_night"]],
                textposition="inside",
                insidetextfont=dict(size=12, color="#FFFFFF"),
            )
        )
        fig_be.add_trace(
            go.Scatter(
                y=nc["store_id"], x=nc["breakeven"], mode="markers",
                name="Break-even orders / night",
                marker=dict(symbol="line-ns-open", size=22, color=PALETTE["ink"], line=dict(width=3)),
            )
        )
        be_max = max(float(nc["orders_per_night"].max()), float(nc["breakeven"].fillna(0).max())) * 1.15
        fig_be.update_layout(
            title=f"{sel_city}: Night orders/night vs break-even",
            xaxis=dict(title="Orders per store-night", range=[0, be_max]),
            yaxis_title="",
        )
        st.plotly_chart(style_fig(fig_be, 295), width="stretch")

    st.dataframe(
        store_tbl[["store_id", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "repeat_rate", "on_time"]].style.format({
            "orders": "{:,.0f}",
            "net_gmv": "₹{:,.0f}",
            "aov": "₹{:,.2f}",
            "margin_per_order": "₹{:,.2f}",
            "total_margin": "₹{:,.0f}",
            "repeat_rate": "{:.2f}%",
            "on_time": "{:.2f}%",
        }),
        width="stretch",
        hide_index=True,
    )

    st.divider()
    sel_store = st.selectbox("Pick a store to inspect its hours", sorted(in_city["store_id"].unique()), key=f"{key_prefix}_store")
    in_store = in_city[in_city["store_id"] == sel_store]
    hr_store = summarize(in_store, "hour").reset_index()

    s1, s2 = st.columns([1.2, 1.0])
    with s1:
        st.dataframe(
            hr_store[["hour", "orders", "aov", "margin_per_order", "repeat_rate", "on_time", "avg_deliv_min"]].style.format({
                "hour": "{:02d}:00",
                "orders": "{:,.0f}",
                "aov": "₹{:,.2f}",
                "margin_per_order": "₹{:,.2f}",
                "repeat_rate": "{:.2f}%",
                "on_time": "{:.2f}%",
                "avg_deliv_min": "{:.1f} min",
            }),
            width="stretch",
            hide_index=True,
        )
    with s2:
        fig_sh = go.Figure(
            go.Bar(
                x=hr_store["hour"], y=hr_store["margin_per_order"],
                marker_color=[PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in hr_store["margin_per_order"]],
            )
        )
        fig_sh.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
        fig_sh.update_layout(title=f"{sel_store}: Margin / order by hour", xaxis_title="Hour (IST)", yaxis_title="₹ / order", xaxis=dict(dtick=2))
        st.plotly_chart(style_fig(fig_sh, 310), width="stretch")


# ---------------------------------------------------------------------------
# Load data & Sidebar (Mode Switch + Filters)
# ---------------------------------------------------------------------------
orders, groups, store_weeks, exp_users, q_issues, q_stages = load_data()

with st.sidebar:
    st.markdown("### Zippto Night Owl")
    view_mode = st.radio(
        "Dashboard view",
        ["Executive View", "Analyst Workbench"],
        index=0,
        help="Executive View gives a quick plain-English story. Analyst Workbench opens all charts, stats, and data quality audits.",
    )
    st.divider()

    st.markdown("#### Filters")
    st.caption("Applies to KPIs, comparisons & drill-down. Other sections state their scope.")

    all_cities = sorted(orders["city"].unique())
    cities = st.multiselect("City", all_cities, placeholder="All 4 cities")

    bands = st.multiselect(
        "Hour band (IST)",
        BAND_ORDER,
        placeholder="All open hours (00–04, 06–24)",
        help="00–04 IST is Night Owl. Zippto is closed 04:00–06:00.",
    )

    weeks = st.slider(
        "Calendar week (Launch = Wk 9)",
        min_value=1,
        max_value=16,
        value=(9, 16),
    )

    exp_groups = st.multiselect(
        "Experiment group",
        ["control", "free_delivery"],
        format_func=lambda x: "Control (₹25 fee)" if x == "control" else "Free delivery (₹0 fee)",
        placeholder="Both groups",
    )

    refund_adj = False
    if view_mode == "Analyst Workbench":
        st.divider()
        refund_adj = st.toggle(
            "Adjust margin for refunded goods",
            value=False,
            help="Base rule follows cost_sheet.json directly. Turning this on also deducts 22% of refunded GMV.",
        )

    st.divider()
    st.caption("Cleaned delivered orders only (316,981 across 16 weeks). Full methodology is in `REPORT.md`.")

# Compute active margin column & filtered slice
orders = orders.copy()
orders["eff_margin"] = orders["margin"] - (0.22 * orders["refund"] if refund_adj else 0.0)
orders["eff_cm_pre"] = orders["cm_before_store"] - (0.22 * orders["refund"] if refund_adj else 0.0)

view = orders[orders["week"].between(*weeks)]
if cities:
    view = view[view["city"].isin(cities)]
if bands:
    view = view[view["hour_band"].isin(bands)]
if exp_groups:
    view = view[view["grp"].isin(exp_groups)]

if view.empty:
    st.warning("No orders match these filters. Try widening the week range or clearing a filter.")
    st.stop()


# ---------------------------------------------------------------------------
# Reusable top 6 KPI row
# ---------------------------------------------------------------------------
def render_night_kpis(df_slice):
    """Night Owl-specific opening KPI row for Executive View."""
    n_df = df_slice[df_slice["is_night"]]
    total_all = len(df_slice)
    if n_df.empty:
        st.info("No late-night orders (00:00–04:00 IST) in the selected filters. Select Week 9+ and include `00-04`.")
        return
    n_orders = len(n_df)
    n_share = 100.0 * n_orders / max(total_all, 1)
    n_cm = n_df["eff_margin"].mean()
    n_tot_cm = n_df["eff_margin"].sum()
    n_rep = 100.0 * (n_df["customer_id"].value_counts() >= 2).mean()
    n_ref = 100.0 * n_df["refund"].sum() / max(n_df["gmv"].sum(), 1e-9)
    n_ot = 100.0 * n_df["on_time"].mean()

    k = st.columns(6)
    k[0].metric("Night orders", f"{n_orders:,}", "00:00–04:00 IST", delta_color="off")
    k[1].metric("Night order share", f"{n_share:.2f}%", f"of {total_all:,} orders", delta_color="off")
    k[2].metric(
        "Night CM / order",
        f"₹{n_cm:,.2f}",
        f"Total {fmt_inr(n_tot_cm)}",
        delta_color="normal" if n_cm >= 0 else "inverse",
    )
    k[3].metric("Repeat incidence", f"{n_rep:.2f}%", "2+ night orders", delta_color="off")
    k[4].metric("Night refund rate", f"{n_ref:.2f}%", "Refunded GMV %", delta_color="off")
    k[5].metric("Night on-time", f"{n_ot:.2f}%", "15-min SLA", delta_color="off")


def render_kpis(df_slice):
    total_orders = len(df_slice)
    night_share = 100.0 * df_slice["is_night"].mean()
    total_gmv = df_slice["gmv"].sum()
    net_gmv = (df_slice["gmv"] - df_slice["refund"]).sum()
    aov = df_slice["gmv"].mean()
    avg_margin = df_slice["eff_margin"].mean()
    total_margin = df_slice["eff_margin"].sum()
    repeat_rate = 100.0 * (df_slice["customer_id"].value_counts() >= 2).mean()
    on_time_rate = 100.0 * df_slice["on_time"].mean()
    avg_deliv = df_slice["delivered_minutes"].mean()

    k = st.columns(6)
    k[0].metric("Orders", f"{total_orders:,}", f"{night_share:.1f}% night share", delta_color="off")
    k[1].metric("Gross GMV", fmt_inr(total_gmv), f"Net {fmt_inr(net_gmv)}", delta_color="off")
    k[2].metric("AOV (GMV)", f"₹{aov:,.2f}", f"Avg disc ₹{df_slice['discount'].mean():.1f}", delta_color="off")
    k[3].metric(
        "CM / order",
        f"₹{avg_margin:,.2f}",
        f"Total {fmt_inr(total_margin)}",
        delta_color="normal" if avg_margin >= 0 else "inverse",
    )
    k[4].metric("Repeat incidence", f"{repeat_rate:.2f}%", "2+ orders in slice", delta_color="off")
    k[5].metric("On-time %", f"{on_time_rate:.2f}%", f"Avg {avg_deliv:.1f} min", delta_color="off")


# ===========================================================================
# MODE A: EXECUTIVE VIEW (DEFAULT — CALM, STORY-FIRST)
# ===========================================================================
if view_mode == "Executive View":
    st.markdown(
        """
        <div class="hero-box">
          <div class="hero-pill">Executive Summary · Switch to Analyst Workbench in sidebar for deep-dive</div>
          <div class="hero-title">Should Zippto keep late-night delivery running?</div>
          <div class="hero-sub">
            <b>Not under the current model.</b> Modeled late-night contribution (12 AM–4 AM) is <b>−₹6.32 lakh over 8 weeks (−₹21.52/order)</b>
            after store costs. Demand exists — the shortfall comes from free delivery and low order density across 16 stores.
          </div>
          <div class="hero-actions">
            <span class="hero-chip"><b>1.</b> End ₹0 night delivery fee</span>
            <span class="hero-chip"><b>2.</b> Pilot pause/reduction in Gurugram &amp; Hyderabad</span>
            <span class="hero-chip"><b>3.</b> Continue Bengaluru + 2-wk Mumbai 3-store pilot</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_ans, tab_flow, tab_fd, tab_act = st.tabs(
        [
            "1. Day vs Night",
            "2. Where Money Goes",
            "3. Free Delivery Test",
            "4. What Should We Do?",
        ]
    )

    # ---- Exec Tab 1: Day vs Night ----
    with tab_ans:
        render_night_kpis(view)
        st.caption(
            "Night Owl headline KPIs (filtered by sidebar). On-time is measured against a **15-min promise at night** vs **10-min in the day**. "
            "Repeat incidence = % of night buyers with 2+ night orders (not time-based cohort retention). "
            "Contribution figures follow `cost_sheet.json`, not full net profit."
        )

        st.markdown("#### Day vs Night — at a glance")
        day_s = view[~view["is_night"]]
        night_s = view[view["is_night"]]

        if day_s.empty or night_s.empty:
            st.info("Clear the Hour band filter (or pick Week 9+) to compare Day and Night side by side.")
        else:
            d_m, n_m = day_s["eff_margin"].mean(), night_s["eff_margin"].mean()
            d_p, n_p = day_s["eff_margin"].sum(), night_s["eff_margin"].sum()

            col_l, col_r = st.columns(2)
            with col_l:
                fig_dvn_m = go.Figure(
                    go.Bar(
                        x=["Day (6 AM–12 AM)", "Night (12 AM–4 AM)"],
                        y=[d_m, n_m],
                        marker_color=[PALETTE["teal"], PALETTE["coral"] if n_m < 0 else PALETTE["teal"]],
                        text=[f"₹{d_m:,.2f}", f"₹{n_m:,.2f}"],
                        textposition="outside",
                        textfont=dict(size=13, color=PALETTE["ink"]),
                        cliponaxis=False,
                        width=0.50,
                    )
                )
                fig_dvn_m.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
                fig_dvn_m.update_layout(
                    title="Modeled contribution per order (₹)",
                    yaxis=dict(title="₹ per order", range=padded_range([d_m, n_m], pad_pos=0.22, pad_neg=0.24)),
                    xaxis=dict(type="category"),
                )
                st.plotly_chart(style_fig(fig_dvn_m, 330), width="stretch")

            with col_r:
                fig_dvn_p = go.Figure(
                    go.Bar(
                        x=["Day (6 AM–12 AM)", "Night (12 AM–4 AM)"],
                        y=[d_p, n_p],
                        marker_color=[PALETTE["teal"], PALETTE["coral"] if n_p < 0 else PALETTE["teal"]],
                        text=[fmt_inr(d_p), fmt_inr(n_p)],
                        textposition="outside",
                        textfont=dict(size=13, color=PALETTE["ink"]),
                        cliponaxis=False,
                        width=0.50,
                    )
                )
                fig_dvn_p.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
                fig_dvn_p.update_layout(
                    title="Total modeled contribution in slice (₹)",
                    yaxis=dict(title="Total ₹", range=padded_range([d_p, n_p], pad_pos=0.22, pad_neg=0.24)),
                    xaxis=dict(type="category"),
                )
                st.plotly_chart(style_fig(fig_dvn_p, 330), width="stretch")

            # Clean 5-row summary table for non-data readers
            cmp = pd.DataFrame({
                "Metric": [
                    "Orders",
                    "Average basket (AOV)",
                    "Delivery wait (avg)",
                    "Variable CM before store costs",
                    "Modeled CM after store costs / order",
                ],
                "Day (6 AM–12 AM)": [
                    f"{len(day_s):,}",
                    f"₹{day_s['gmv'].mean():,.0f}",
                    f"{day_s['delivered_minutes'].mean():.1f} min (10-min promise)",
                    f"₹{day_s['eff_cm_pre'].mean():+,.2f}",
                    f"₹{d_m:+,.2f}",
                ],
                "Night (12 AM–4 AM)": [
                    f"{len(night_s):,}",
                    f"₹{night_s['gmv'].mean():,.0f}",
                    f"{night_s['delivered_minutes'].mean():.1f} min (15-min promise)",
                    f"₹{night_s['eff_cm_pre'].mean():+,.2f}",
                    f"₹{n_m:+,.2f}",
                ],
            })
            st.dataframe(cmp, width="stretch", hide_index=True)

            # Simple weekly night profit trend
            nw = night_s.groupby("week")["eff_margin"].sum().reset_index()
            nw["label"] = nw["week"].apply(lambda w: f"Wk {w}")
            fig_nw = go.Figure(
                go.Bar(
                    x=nw["label"],
                    y=nw["eff_margin"],
                    marker_color=[PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in nw["eff_margin"]],
                    text=[fmt_inr(v) for v in nw["eff_margin"]],
                    textposition="outside",
                    textfont=dict(size=11.5, color=PALETTE["ink"]),
                    cliponaxis=False,
                )
            )
            fig_nw.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
            fig_nw.update_layout(
                title="Weekly modeled night contribution (₹)",
                yaxis=dict(title="₹ per week", range=padded_range(nw["eff_margin"], pad_pos=0.22, pad_neg=0.28)),
                xaxis=dict(type="category"),
            )
            st.plotly_chart(style_fig(fig_nw, 290), width="stretch")

    # ---- Exec Tab 2: Where Money Goes (Sankey + City bars + collapsed drill-down) ----
    with tab_flow:
        night_f = view[view["is_night"] & view["since_launch"]]
        if night_f.empty:
            st.info("No late-night orders in the current filter. Set weeks to 9–16 and include `00-04` to view this page.")
        else:
            sankey_choice = st.radio(
                "Choose what to trace:",
                ["Where night orders go (free delivery vs paid)", "Where night goods margin + fee go (vs costs)"],
                horizontal=True,
            )

            if sankey_choice.startswith("Where night orders"):
                fig_sk, sk_tmp = build_orders_sankey(night_f)
                neg_total = int((sk_tmp["eff_cm_pre"] < 0).sum())
                neg_free = int(((sk_tmp["eff_cm_pre"] < 0) & (sk_tmp["grp"] == "free_delivery")).sum())
                share_free = (100.0 * neg_free / neg_total) if neg_total else 0.0
                st.plotly_chart(fig_sk, width="stretch")
                st.markdown(
                    f"""
                    <div class="callout callout-warn">
                      <b>Key insight:</b> Out of <b>{len(sk_tmp):,}</b> night orders, <b>{neg_total:,} ({100*neg_total/len(sk_tmp):.1f}%)</b>
                      have <i>negative variable contribution before store costs</i> — and <b>{share_free:.0f}% come from free-delivery orders</b>.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                fig_cash = build_cash_sankey(night_f)
                st.plotly_chart(fig_cash, width="stretch")
                st.caption("Store costs and rider pay exceed goods margin (22% of GMV − discount) plus delivery fees in the selected slice.")

            st.markdown("#### Modeled night contribution by city")
            by_city = night_f.groupby("city").agg(
                orders=("order_id", "size"),
                profit=("eff_margin", "sum"),
                per_order=("eff_margin", "mean"),
            ).sort_values("profit").reset_index()

            fig_cb = go.Figure(
                go.Bar(
                    y=by_city["city"],
                    x=by_city["profit"],
                    orientation="h",
                    marker_color=[PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in by_city["profit"]],
                    text=[f"{fmt_inr(p)}  (₹{m:,.2f}/order)" for p, m in zip(by_city["profit"], by_city["per_order"])],
                    textposition="outside",
                    textfont=dict(size=12, color=PALETTE["ink"]),
                    cliponaxis=False,
                )
            )
            fig_cb.add_vline(x=0, line_color=PALETTE["ink"], line_width=1)
            fig_cb.update_layout(
                xaxis=dict(title="Modeled night contribution after store costs (₹)", range=padded_range(by_city["profit"], pad_pos=0.40, pad_neg=0.48)),
                yaxis_title="",
            )
            st.plotly_chart(style_fig(fig_cb, 275, right=40, left=24), width="stretch")

        with st.expander("Explore City → Store → Hour drill-down (follows sidebar filters)"):
            render_drilldown(view, store_weeks, weeks, key_prefix="ex")

    # ---- Exec Tab 3: Free Delivery Test ----
    with tab_fd:
        st.caption(
            "Full 8-week launch test comparing 21,098 users offered free night delivery (₹0) vs 20,902 users paying ₹25. "
            "Weekly chart follows your **City** and **Week** filters."
        )

        c1, c2, c3 = st.columns(3)
        c1.markdown(
            """
            <div class="exec-card">
              <div class="exec-card-label">Did it win new night users?</div>
              <div class="exec-card-value" style="color:#E2E8F0;">No</div>
              <p class="exec-card-note">21.5% tried night delivery vs 21.2% paying ₹25 — a statistical tie.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c2.markdown(
            """
            <div class="exec-card">
              <div class="exec-card-label">Did people buy bigger baskets?</div>
              <div class="exec-card-value" style="color:#E2E8F0;">No</div>
              <p class="exec-card-note">₹475.50 avg order vs ₹474.50 — just ₹1 difference.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c3.markdown(
            """
            <div class="exec-card">
              <div class="exec-card-label">What happened to CM per user?</div>
              <div class="exec-card-value" style="color:#FDBA74;">−₹12.48</div>
              <p class="exec-card-note">Subsidizing the ₹25 fee reduced variable contribution per assigned user.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### The temporary spike disappeared completely by Week 8")
        night_exp = orders[(orders["is_night"]) & (orders["week"] >= 9) & (orders["week"].between(*weeks))]
        g_assign = groups.copy()
        if cities:
            night_exp = night_exp[night_exp["city"].isin(cities)]
            g_assign = g_assign[g_assign["city"].isin(cities)]

        if night_exp.empty:
            st.info("Set the week slider to include Week 9 or later to see the weekly novelty chart.")
        else:
            u_counts = g_assign.groupby("grp")["users"].sum()
            wk_g = night_exp.groupby(["week", "grp"]).size().unstack(fill_value=0)
            if "control" in wk_g.columns and "free_delivery" in wk_g.columns:
                wk_g["lift_pct"] = 100 * ((wk_g["free_delivery"] / u_counts["free_delivery"]) / (wk_g["control"] / u_counts["control"]) - 1)
                wk_g["lbl"] = [f"Wk {w - 8}" for w in wk_g.index]
                fig_nov = go.Figure(
                    go.Bar(
                        x=wk_g["lbl"],
                        y=wk_g["lift_pct"],
                        marker_color=[PALETTE["teal"] if v > 0 else PALETTE["coral"] for v in wk_g["lift_pct"]],
                        text=[f"{v:+.1f}%" for v in wk_g["lift_pct"]],
                        textposition="outside",
                        textfont=dict(size=12, color=PALETTE["ink"]),
                        cliponaxis=False,
                        width=0.58,
                    )
                )
                fig_nov.add_hline(y=0, line_color=PALETTE["ink"], line_width=1.2)
                fig_nov.update_layout(
                    yaxis=dict(title="Extra night orders vs ₹25 control (%)", range=padded_range(wk_g["lift_pct"], pad_pos=0.22, pad_neg=0.26)),
                    xaxis=dict(type="category"),
                )
                st.plotly_chart(style_fig(fig_nov, 345), width="stretch")

        with st.expander("Technical stats (for data reviewers)"):
            st.markdown(
                """
                - **Sample ratio mismatch (SRM):** 21,098 free vs 20,902 control (`chi-sq p = 0.339`) — balanced.
                - **City balance:** `chi-sq p = 0.492` · **Pre-launch orders:** `p = 0.826` · **Pre-launch GMV:** `p = 0.534`.
                - **8-week night orders/user (ITT):** `0.7467` vs `0.6501` (**+14.85%**, `p < 0.0001`).
                - **Night AOV (2,000-draw user bootstrap):** `₹475.54` vs `₹474.54` (`+₹0.99`, **95% CI `[−₹3.98, +₹6.02]`**).
                - **Novelty decay (customer-clustered OLS):** `treat:week = −0.0034` orders/user/week (`z = −7.52, p < 0.0001`).
                - **Week 8 direct test:** `0.0842` vs `0.0843` (`−0.03%`, **95% CI `[−0.0063, +0.0063]`**, **Welch `p = 0.9940`**).
                - **Daytime halo check:** `+0.0326` day orders/user (`p = 0.275`, 95% CI `[−0.026, +0.091]`) — not significant.
                """
            )

    # ---- Exec Tab 4: What Should We Do? (Simple Simulator + Quick Ask) ----
    with tab_act:
        st.caption("Simple 8-week projection using full post-launch data (independent of sidebar filters). Matches `sql/04_unit_economics.sql`.")

        l1, l2, l3 = st.columns([1.15, 1.35, 1.0])
        with l1:
            ex_end_fd = st.toggle("End free delivery (charge ₹25)", value=True)
        with l2:
            ex_cities = st.multiselect(
                "Keep Night Owl open in:",
                sorted(orders["city"].unique()),
                default=["Bengaluru", "Mumbai"],
            )
        with l3:
            ex_mum_3 = st.toggle(
                "Consolidate Mumbai to 3 stores",
                value=True,
                disabled="Mumbai" not in ex_cities,
                help="Saves 1 store-night × 56 nights × ₹2,300 = ₹1,28,800 (assumes demand shifts without SLA breach).",
            )

        night_all = orders[(orders["is_night"]) & (orders["since_launch"])]
        total_users_city = groups.groupby("city")["users"].sum()
        ctrl_users_city = groups[groups["grp"] == "control"].groupby("city")["users"].sum()
        status_quo_8wk = night_all["eff_margin"].sum()

        proj_profit = 0.0
        proj_orders = 0.0
        for c in ex_cities:
            sub = night_all[night_all["city"] == c]
            if ex_end_fd:
                sub_c = sub[sub["grp"] == "control"]
                city_scale = total_users_city[c] / ctrl_users_city[c]
                p_ord = len(sub_c) * city_scale
                p_cm_pre = sub_c["eff_cm_pre"].sum() * city_scale
            else:
                p_ord = len(sub)
                p_cm_pre = sub["eff_cm_pre"].sum()
            n_stores = 3 if (c == "Mumbai" and ex_mum_3) else 4
            proj_profit += p_cm_pre - n_stores * 56 * 2300.0
            proj_orders += p_ord

        b1, b2 = st.columns(2)
        with b1:
            st.markdown(
                f"""
                <div class="compare-box-bad">
                  <div class="exec-card-label">Today (Status Quo · 8 weeks)</div>
                  <div class="exec-card-value" style="color:#FDBA74;">{fmt_inr(status_quo_8wk)}</div>
                  <p class="exec-card-note">16 stores across 4 cities · {len(night_all):,} night orders · {fmt_inr(status_quo_8wk / 8)}/week</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with b2:
            box_cls = "compare-box-good" if proj_profit >= 0 else "compare-box-bad"
            val_col = "#5EEAD4" if proj_profit >= 0 else "#FDBA74"
            swing = proj_profit - status_quo_8wk
            st.markdown(
                f"""
                <div class="{box_cls}">
                  <div class="exec-card-label">With Your Plan (8 weeks)</div>
                  <div class="exec-card-value" style="color:{val_col};">{fmt_inr(proj_profit)}</div>
                  <p class="exec-card-note">
                    {proj_orders:,.0f} projected orders · {fmt_inr(proj_profit / 8)}/week · <b>{fmt_inr(swing)} improvement</b>
                  </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("#### Quick questions")
        if "exec_chat" not in st.session_state:
            st.session_state.exec_chat = []

        q_cols = st.columns(4)
        starter_qs = [
            "Are late-night orders losing money?",
            "Which city is worst?",
            "Did free delivery work?",
            "What should the CFO do?",
        ]
        for col, sq in zip(q_cols, starter_qs):
            if col.button(sq, width="stretch"):
                st.session_state.exec_chat.append(("user", sq))
                st.session_state.exec_chat.append(("assistant", answer_question(sq, orders, exp_users)))

        typed_q = st.chat_input("Or ask your own question about Zippto Night Owl...")
        if typed_q:
            st.session_state.exec_chat.append(("user", typed_q))
            st.session_state.exec_chat.append(("assistant", answer_question(typed_q, orders, exp_users)))

        for role, msg in st.session_state.exec_chat[-6:]:
            with st.chat_message(role):
                st.markdown(msg)


# ===========================================================================
# MODE B: ANALYST WORKBENCH (FULL 6-TAB DEEP DIVE)
# ===========================================================================
else:
    margin_note = "refund-adjusted margin" if refund_adj else "cost_sheet.json margin"
    scope_bits = [
        f"Weeks {weeks[0]}–{weeks[1]}",
        ", ".join(cities) if cities else "All 4 cities",
        ", ".join(bands) if bands else "All open hours",
        ", ".join(exp_groups) if exp_groups else "Both groups",
    ]
    st.markdown(
        f"""
        <div class="hero-box" style="padding:16px 22px; margin-bottom:14px;">
          <div class="hero-pill">Analyst Workbench</div>
          <div class="hero-title" style="font-size:1.42rem;">Zippto Night Owl — Unit Economics &amp; Experiment</div>
          <div class="hero-sub" style="font-size:0.88rem;">
            <b>{" · ".join(scope_bits)}</b> &nbsp;|&nbsp;
            Store rent: ₹2,300/night &nbsp;|&nbsp;
            {margin_note}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_kpis(view)
    st.caption(
        "On-time uses each order's SLA promise: **15 min at night** vs **10 min in the day**. "
        "Margin includes 22% goods margin after discount, delivery fee, rider cost, ₹7 packaging, and fixed night store rent."
    )

    tab_overview, tab_econ, tab_drill, tab_exp, tab_sim, tab_qa = st.tabs(
        [
            "Overview",
            "Unit Economics",
            "Drill-Down",
            "Experiment",
            "Simulator & Forecast",
            "Ask & Data Quality",
        ]
    )

    # TAB 1 — OVERVIEW
    with tab_overview:
        st.markdown(
            """
            <div class="callout">
              <b>Executive read (full 8-week launch baseline):</b> Night orders are <b>cash-positive on average before store rent (+₹48.71/order)</b>,
              though <b>13.6% (3,992 orders — 89% on free delivery)</b> lose money even before rent. Overall, Night Owl loses
              <b>₹6.32 L over 8 weeks (−₹21.52/order)</b> after fixed rent (₹2,300/store-night). Ending free delivery flips
              <b>Bengaluru positive</b> and brings <b>Mumbai close to break-even</b>; Gurugram and Hyderabad stay deeply underwater.
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns([1.05, 1.15])
        with c1:
            st.subheader("Margin per order by hour band")
            band_df = summarize(view, "hour_band").reindex([b for b in BAND_ORDER if b in view["hour_band"].unique()]).reset_index()
            band_df["band_label"] = band_df["hour_band"].str.replace("-", "–", regex=False)
            colors = [PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in band_df["margin_per_order"]]
            fig_band = go.Figure(
                go.Bar(
                    x=band_df["band_label"],
                    y=band_df["margin_per_order"],
                    marker_color=colors,
                    text=[f"₹{v:,.2f}" for v in band_df["margin_per_order"]],
                    textposition="outside",
                    textfont=dict(size=12, color=PALETTE["ink"]),
                    cliponaxis=False,
                    hovertemplate="<b>%{x} IST</b><br>Margin/order: ₹%{y:,.2f}<br>Orders: %{customdata:,}<extra></extra>",
                    customdata=band_df["orders"],
                )
            )
            fig_band.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
            fig_band.update_layout(
                yaxis=dict(title="₹ per order", range=padded_range(band_df["margin_per_order"], pad_pos=0.22, pad_neg=0.26)),
                xaxis=dict(title="Hour band (IST)", type="category"),
            )
            st.plotly_chart(style_fig(fig_band, 320), width="stretch")

        with c2:
            st.subheader("By hour band — full breakdown")
            tbl = band_df[["hour_band", "orders", "gmv", "aov", "margin_per_order", "repeat_rate", "on_time", "refund_rate"]].copy()
            tbl.columns = ["Hour band", "Orders", "GMV (₹)", "AOV (₹)", "Margin / order (₹)", "Repeat %", "On-time %", "Refund %"]
            st.dataframe(
                tbl.style.format({
                    "Orders": "{:,.0f}",
                    "GMV (₹)": "₹{:,.0f}",
                    "AOV (₹)": "₹{:,.2f}",
                    "Margin / order (₹)": "₹{:,.2f}",
                    "Repeat %": "{:.2f}%",
                    "On-time %": "{:.2f}%",
                    "Refund %": "{:.2f}%",
                }).map(tint_signed, subset=["Margin / order (₹)"]),
                width="stretch",
                hide_index=True,
            )

        st.subheader("Weekly trend")
        weekly_all = summarize(view, "week").reset_index()
        w1, w2 = st.columns(2)
        with w1:
            nd = view.groupby(["week", "is_night"]).size().reset_index(name="orders")
            nd["Shift"] = np.where(nd["is_night"], "Night (00–04)", "Day (04–24)")
            fig_nd = px.bar(
                nd, x="week", y="orders", color="Shift",
                color_discrete_map={"Night (00–04)": PALETTE["coral"], "Day (04–24)": PALETTE["teal"]},
                labels={"week": "Calendar week", "orders": "Orders"},
                title="Weekly Night vs Day orders",
                barmode="stack",
            )
            if weeks[0] <= 9 <= weeks[1]:
                fig_nd.add_vline(x=9 - 0.5, line_dash="dash", line_color=PALETTE["slate_light"],
                                 annotation_text="Launch", annotation_position="top right")
            st.plotly_chart(style_fig(fig_nd, 320), width="stretch")

        with w2:
            fig_wm = px.line(
                weekly_all, x="week", y="margin_per_order", markers=True,
                labels={"week": "Calendar week", "margin_per_order": "Margin / order (₹)"},
                title="Weekly margin per order (₹)",
            )
            fig_wm.update_traces(line_color=PALETTE["teal"], line_width=2.5, marker_size=7)
            fig_wm.add_hline(y=0, line_color=PALETTE["coral"], line_dash="dot", line_width=1.2)
            fig_wm.update_yaxes(range=padded_range(weekly_all["margin_per_order"], pad_pos=0.18, pad_neg=0.20))
            if weeks[0] <= 9 <= weeks[1]:
                fig_wm.add_vline(x=9, line_dash="dash", line_color=PALETTE["slate_light"],
                                 annotation_text="Launch", annotation_position="top right")
            st.plotly_chart(style_fig(fig_wm, 320), width="stretch")

    # TAB 2 — UNIT ECONOMICS
    with tab_econ:
        e1, e2 = st.columns([1.1, 1.0])
        with e1:
            st.subheader("Per-order revenue → margin bridge")
            avg_goods_gm = 0.22 * (view["gmv"] - view["discount"]).mean()
            avg_fee = view["delivery_fee"].mean()
            avg_rider = view["rider_cost"].mean()
            avg_pkg = view["packaging"].mean()
            avg_store = view["store_cost_alloc"].mean()
            avg_ref_adj = 0.22 * view["refund"].mean() if refund_adj else 0.0

            labels = ["22% goods\nmargin", "Delivery\nfee", "Rider\ncost", "Packaging"]
            vals = [avg_goods_gm, avg_fee, -avg_rider, -avg_pkg]
            measures = ["relative", "relative", "relative", "relative"]
            if avg_store > 0:
                labels.append("Night store\nrent")
                vals.append(-avg_store)
                measures.append("relative")
            if refund_adj:
                labels.append("Refund goods\nmargin")
                vals.append(-avg_ref_adj)
                measures.append("relative")
            labels.append("Contribution\nmargin")
            vals.append(sum(vals))
            measures.append("total")

            fig_wf = go.Figure(
                go.Waterfall(
                    orientation="v",
                    measure=measures,
                    x=labels,
                    y=vals,
                    text=[f"₹{v:+,.1f}" if m == "relative" else f"₹{v:,.2f}" for v, m in zip(vals, measures)],
                    textposition="outside",
                    textfont=dict(size=11.5, color=PALETTE["ink"]),
                    cliponaxis=False,
                    increasing={"marker": {"color": PALETTE["teal"]}},
                    decreasing={"marker": {"color": PALETTE["coral"]}},
                    totals={"marker": {"color": PALETTE["indigo"] if vals[-1] >= 0 else "#991B1B"}},
                    connector={"line": {"color": "rgba(148, 163, 184, 0.4)", "width": 1}},
                )
            )
            running = np.cumsum(vals[:-1])
            wf_bounds = list(running) + [0.0, vals[-1]]
            fig_wf.update_layout(yaxis=dict(title="₹ per order", range=padded_range(wf_bounds, pad_pos=0.26, pad_neg=0.26)))
            st.plotly_chart(style_fig(fig_wf, 375), width="stretch")
            st.caption(
                f"Average GMV ₹{view['gmv'].mean():,.2f} minus average discount ₹{view['discount'].mean():,.2f} "
                f"= ₹{(view['gmv'] - view['discount']).mean():,.2f} × 22% = ₹{avg_goods_gm:,.2f}."
            )

        with e2:
            st.subheader("City × hour band margin heatmap (₹/order)")
            hm = view.pivot_table(index="city", columns="hour_band", values="eff_margin", aggfunc="mean")
            hm = hm[[b for b in BAND_ORDER if b in hm.columns]]
            hm.columns = [f"{b.replace('-', '–')} IST" for b in hm.columns]
            fig_hm = px.imshow(
                hm,
                text_auto=".2f",
                aspect="auto",
                color_continuous_scale=[[0.0, "#EA580C"], [0.42, "#7C2D12"], [0.50, "#1E293B"], [0.70, "#0F766E"], [1.0, "#2DD4BF"]],
                color_continuous_midpoint=0,
                labels=dict(x="Hour band (IST)", y="City", color="₹/order"),
            )
            fig_hm.update_traces(xgap=3, ygap=3, textfont=dict(size=12))
            fig_hm.update_xaxes(type="category")
            fig_hm.update_yaxes(type="category")
            st.plotly_chart(style_fig(fig_hm, 375), width="stretch")

        st.subheader("Hour-by-hour economics (04:00–06:00 closed)")
        hr = view.groupby("hour").agg(
            orders=("order_id", "size"),
            cm_per_order=("eff_margin", "mean"),
        ).reset_index()
        h1, h2 = st.columns(2)
        with h1:
            fig_hr_o = go.Figure(
                go.Bar(
                    x=hr["hour"], y=hr["orders"],
                    marker_color=[PALETTE["coral"] if h < 4 else PALETTE["teal"] for h in hr["hour"]],
                    hovertemplate="Hour %{x}:00 IST<br>Orders: %{y:,}<extra></extra>",
                )
            )
            fig_hr_o.update_layout(title="Orders by hour of day", xaxis_title="Hour (IST)", yaxis_title="Orders", xaxis=dict(dtick=2))
            st.plotly_chart(style_fig(fig_hr_o, 290), width="stretch")
        with h2:
            fig_hr_m = go.Figure(
                go.Bar(
                    x=hr["hour"], y=hr["cm_per_order"],
                    marker_color=[PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in hr["cm_per_order"]],
                    hovertemplate="Hour %{x}:00 IST<br>Margin/order: ₹%{y:,.2f}<extra></extra>",
                )
            )
            fig_hr_m.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
            fig_hr_m.update_layout(title="Margin per order by hour", xaxis_title="Hour (IST)", yaxis_title="₹ / order", xaxis=dict(dtick=2))
            st.plotly_chart(style_fig(fig_hr_m, 290), width="stretch")

        st.subheader("Promo code impact on variable margin")
        promo_agg = view.assign(Shift=np.where(view["is_night"], "Night (00–04)", "Day (04–24)")).groupby(
            ["Shift", "promo_code"]
        ).agg(
            orders=("order_id", "size"),
            aov=("gmv", "mean"),
            avg_discount=("discount", "mean"),
            cm_pre_store=("eff_cm_pre", "mean"),
            margin_per_order=("eff_margin", "mean"),
        ).reset_index()
        st.dataframe(
            promo_agg.style.format({
                "orders": "{:,.0f}",
                "aov": "₹{:,.2f}",
                "avg_discount": "₹{:,.2f}",
                "cm_pre_store": "₹{:,.2f}",
                "margin_per_order": "₹{:,.2f}",
            }),
            width="stretch",
            hide_index=True,
        )

    # TAB 3 — DRILL-DOWN
    with tab_drill:
        st.subheader("Drill down: City → Store → Hour")
        render_drilldown(view, store_weeks, weeks, key_prefix="an")

    # TAB 4 — EXPERIMENT READOUT
    with tab_exp:
        st.caption(
            "Intention-to-treat (ITT) readout across all **assigned** users, including zero-order users. "
            "Randomization checks and the 8-week table follow the **City** filter only; the weekly novelty charts follow **City** and **Week**."
        )

        eu = exp_users.copy()
        g_assign = groups.copy()
        if cities:
            eu = eu[eu["city"].isin(cities)]
            g_assign = g_assign[g_assign["city"].isin(cities)]

        free_u = eu[eu["grp"] == "free_delivery"]
        ctrl_u = eu[eu["grp"] == "control"]

        srm_p = stats.chisquare([len(free_u), len(ctrl_u)]).pvalue
        pre_ord_p = stats.ttest_ind(free_u["pre_orders"], ctrl_u["pre_orders"], equal_var=False).pvalue
        pre_gmv_p = stats.ttest_ind(free_u["pre_gmv"], ctrl_u["pre_gmv"], equal_var=False).pvalue

        rc = st.columns(4)
        rc[0].metric("Assigned users", f"{len(eu):,}", f"{len(free_u):,} free vs {len(ctrl_u):,} ctrl", delta_color="off")
        rc[1].metric("SRM check (p)", f"{srm_p:.3f}", "Balanced ✓" if srm_p > 0.05 else "Check split!", delta_color="off")
        rc[2].metric("Pre-launch orders (p)", f"{pre_ord_p:.3f}", "No bias ✓" if pre_ord_p > 0.05 else "Imbalanced", delta_color="off")
        rc[3].metric("Pre-launch GMV (p)", f"{pre_gmv_p:.3f}", "No bias ✓" if pre_gmv_p > 0.05 else "Imbalanced", delta_color="off")

        st.markdown(
            """
            <div class="callout callout-warn">
              <b>Novelty warning:</b> The headline <b>+14.85%</b> lift averages over an early spike that
              <b>decayed to −0.03% by Week 8</b> (95% CI <b>[−0.0063, +0.0063], Welch p = 0.9940</b>;
              interaction slope −0.0034/week, z = −7.52, p &lt; 0.0001).
              Night variable CM fell <b>−₹12.48 per assigned user</b> (p &lt; 0.0001) with zero AOV lift.
            </div>
            """,
            unsafe_allow_html=True,
        )

        eu["converted"] = (eu["night_orders"] > 0).astype(int)
        eu["night_margin_eff"] = eu["night_cm_ref_adj"] if refund_adj else eu["night_cm_pre_store"]
        free_u = eu[eu["grp"] == "free_delivery"]
        ctrl_u = eu[eu["grp"] == "control"]

        metric_specs = [
            ("converted", "Night conversion (% of users)", 100),
            ("night_orders", "Night orders / user", 1),
            ("night_margin_eff", "Night margin / user (pre-store, ₹)", 1),
            ("post_day_orders", "Day orders / user (halo check)", 1),
            ("post_day_gmv", "Day GMV / user (halo check, ₹)", 1),
        ]
        rows = []
        for col, label, scale in metric_specs:
            a, b = free_u[col] * scale, ctrl_u[col] * scale
            diff = a.mean() - b.mean()
            se = np.sqrt(a.var() / len(a) + b.var() / len(b))
            p_val = stats.ttest_ind(a, b, equal_var=False).pvalue
            lift = 100 * (a.mean() / b.mean() - 1) if b.mean() != 0 else np.nan
            rows.append({
                "Metric": label,
                "Control (₹25)": b.mean(),
                "Free delivery (₹0)": a.mean(),
                "Diff (Free − Ctrl)": diff,
                "Lift %": lift,
                "95% CI": f"[{diff - 1.96 * se:+.3f}, {diff + 1.96 * se:+.3f}]",
                "p-value": p_val,
            })
        aov_ctrl = ctrl_u["night_gmv"].sum() / max(ctrl_u["night_orders"].sum(), 1)
        aov_free = free_u["night_gmv"].sum() / max(free_u["night_orders"].sum(), 1)
        rows.append({
            "Metric": "Night AOV (₹, order-weighted)",
            "Control (₹25)": aov_ctrl,
            "Free delivery (₹0)": aov_free,
            "Diff (Free − Ctrl)": aov_free - aov_ctrl,
            "Lift %": 100 * (aov_free / aov_ctrl - 1),
            "95% CI": "[−3.98, +6.02]",
            "p-value": np.nan,
        })

        st.subheader("Treatment effects (8 weeks since launch)")
        st.dataframe(
            pd.DataFrame(rows).style.format({
                "Control (₹25)": "{:.4f}",
                "Free delivery (₹0)": "{:.4f}",
                "Diff (Free − Ctrl)": "{:+.4f}",
                "Lift %": "{:+.2f}%",
                "p-value": lambda v: "—" if pd.isna(v) else ("<0.0001" if v < 0.0001 else f"{v:.4f}"),
            }),
            width="stretch",
            hide_index=True,
        )

        night_exp = orders[(orders["is_night"]) & (orders["week"] >= 9) & (orders["week"].between(*weeks))]
        if cities:
            night_exp = night_exp[night_exp["city"].isin(cities)]
        if night_exp.empty:
            st.info("Set the week slider to include Week 9 or later to view the weekly novelty curve.")
        else:
            u_counts = g_assign.groupby("grp")["users"].sum()
            wk_g = night_exp.groupby(["week", "grp"]).size().unstack(fill_value=0)
            for col in ["control", "free_delivery"]:
                if col in wk_g.columns:
                    wk_g[col] = wk_g[col] / u_counts[col]
            wk_g = wk_g.reset_index()
            wk_g["post_week"] = wk_g["week"] - 8

            n1, n2 = st.columns(2)
            with n1:
                fig_nv = go.Figure()
                if "free_delivery" in wk_g.columns:
                    fig_nv.add_trace(go.Scatter(
                        x=wk_g["post_week"], y=wk_g["free_delivery"], mode="lines+markers",
                        name="Free delivery (₹0)", line=dict(color=PALETTE["teal"], width=2.5), marker=dict(size=7),
                    ))
                if "control" in wk_g.columns:
                    fig_nv.add_trace(go.Scatter(
                        x=wk_g["post_week"], y=wk_g["control"], mode="lines+markers",
                        name="Control (₹25)", line=dict(color=PALETTE["indigo"], width=2.5), marker=dict(size=7),
                    ))
                fig_nv.update_layout(title="Night orders per assigned user, by week", xaxis=dict(title="Weeks since launch", dtick=1), yaxis_title="Orders / user")
                st.plotly_chart(style_fig(fig_nv, 320), width="stretch")

            with n2:
                if "control" in wk_g.columns and "free_delivery" in wk_g.columns:
                    wk_g["lift_pct"] = 100 * (wk_g["free_delivery"] / wk_g["control"] - 1)
                    fig_lf = go.Figure(
                        go.Bar(
                            x=wk_g["post_week"], y=wk_g["lift_pct"],
                            marker_color=[PALETTE["teal"] if v >= 0 else PALETTE["coral"] for v in wk_g["lift_pct"]],
                            text=[f"{v:+.1f}%" for v in wk_g["lift_pct"]],
                            textposition="outside",
                            textfont=dict(size=11.5, color=PALETTE["ink"]),
                            cliponaxis=False,
                        )
                    )
                    fig_lf.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
                    fig_lf.update_layout(
                        title="Weekly lift vs control (%)",
                        xaxis=dict(title="Weeks since launch", dtick=1),
                        yaxis=dict(title="Lift (%)", range=padded_range(wk_g["lift_pct"], pad_pos=0.22, pad_neg=0.28)),
                    )
                    st.plotly_chart(style_fig(fig_lf, 335), width="stretch")

    # TAB 5 — WHAT-IF & FORECAST
    with tab_sim:
        st.subheader("CFO decision simulator (8-week Night Owl projection)")
        st.caption(
            "Uses the full post-launch dataset (weeks 9–16) and the levers below — independent of sidebar filters. "
            "Uses exact city-specific assignment ratios (`total_users_c / control_users_c`), matching `sql/04_unit_economics.sql`."
        )

        sc1, sc2, sc3 = st.columns([1.2, 1.1, 1.0])
        with sc1:
            sim_cities = st.multiselect(
                "Cities running Night Owl",
                sorted(orders["city"].unique()),
                default=sorted(orders["city"].unique()),
            )
        with sc2:
            end_free_deliv = st.toggle("End free delivery (charge everyone ₹25)", value=True)
            stores_per_city = st.slider("Night stores open per city", min_value=1, max_value=4, value=4)
        with sc3:
            store_cost_input = st.number_input("Store cost / store-night (₹)", min_value=500, max_value=5000, value=2300, step=100)

        night_all = orders[(orders["is_night"]) & (orders["since_launch"])]
        total_users_city = groups.groupby("city")["users"].sum()
        ctrl_users_city = groups[groups["grp"] == "control"].groupby("city")["users"].sum()

        sim_rows = []
        for city in sim_cities:
            sub = night_all[night_all["city"] == city]
            if end_free_deliv:
                sub_ctrl = sub[sub["grp"] == "control"]
                city_scale = total_users_city[city] / ctrl_users_city[city]
                proj_orders = len(sub_ctrl) * city_scale
                cm_pre_unit = sub_ctrl["eff_cm_pre"].mean()
                proj_cm_pre = sub_ctrl["eff_cm_pre"].sum() * city_scale
            else:
                proj_orders = len(sub)
                cm_pre_unit = sub["eff_cm_pre"].mean()
                proj_cm_pre = sub["eff_cm_pre"].sum()
            fixed_cost = stores_per_city * 56 * store_cost_input
            profit_8wk = proj_cm_pre - fixed_cost
            sim_rows.append({
                "City": city,
                "Stores": stores_per_city,
                "Projected orders (8 wk)": proj_orders,
                "Orders / store-night": proj_orders / (stores_per_city * 56),
                "CM pre-store (₹)": cm_pre_unit,
                "Break-even / night": store_cost_input / cm_pre_unit if cm_pre_unit > 0 else np.nan,
                "Fixed store cost (₹)": fixed_cost,
                "Net CM after store (₹)": profit_8wk,
                "Weekly CM (₹)": profit_8wk / 8.0,
                "CM / order (₹)": profit_8wk / proj_orders if proj_orders > 0 else 0,
            })

        if not sim_rows:
            st.info("Select at least one city to simulate.")
        else:
            sim_df = pd.DataFrame(sim_rows).sort_values("Net CM after store (₹)", ascending=False)
            tot_profit_8wk = sim_df["Net CM after store (₹)"].sum()
            tot_profit_wk = tot_profit_8wk / 8.0
            tot_orders_sim = sim_df["Projected orders (8 wk)"].sum()
            baseline_8wk = night_all["eff_margin"].sum()

            sk = st.columns(4)
            sk[0].metric("Modeled 8-wk CM", fmt_inr(tot_profit_8wk), f"vs {fmt_inr(baseline_8wk)} status quo", delta_color="normal" if tot_profit_8wk >= baseline_8wk else "inverse")
            sk[1].metric("Modeled weekly CM", fmt_inr(tot_profit_wk))
            sk[2].metric("Projected 8-wk orders", f"{tot_orders_sim:,.0f}")
            sk[3].metric("Projected CM / order", f"₹{tot_profit_8wk / max(tot_orders_sim, 1):,.2f}")

            st.dataframe(
                sim_df.style.format({
                    "Projected orders (8 wk)": "{:,.0f}",
                    "Orders / store-night": "{:.1f}",
                    "CM pre-store (₹)": "₹{:,.2f}",
                    "Break-even / night": "{:.1f}",
                    "Fixed store cost (₹)": "₹{:,.0f}",
                    "Net CM after store (₹)": "₹{:,.0f}",
                    "Weekly CM (₹)": "₹{:,.0f}",
                    "CM / order (₹)": "₹{:,.2f}",
                }).map(tint_signed, subset=["Net CM after store (₹)"]),
                width="stretch",
                hide_index=True,
            )

        st.divider()
        st.subheader("Bonus: 4-week night demand forecast (current pricing)")
        wk_hist = orders[(orders["is_night"]) & (orders["since_launch"])].groupby("week").size().reset_index(name="orders")
        wk_hist["post_week"] = wk_hist["week"] - 8
        x = wk_hist["post_week"].to_numpy()
        y = wk_hist["orders"].to_numpy()
        slope, intercept, r_val, _, _ = stats.linregress(x, y)
        fx = np.array([9, 10, 11, 12])
        fy = intercept + slope * fx
        resid_se = np.sqrt(np.sum((y - (intercept + slope * x)) ** 2) / (len(x) - 2))
        pi_h = stats.t.ppf(0.975, len(x) - 2) * resid_se * np.sqrt(1 + 1 / len(x) + (fx - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))
        steady = y[-4:].mean()

        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(
            x=x, y=y, mode="lines+markers", name="Actual night orders",
            line=dict(color=PALETTE["indigo"], width=2.5), marker=dict(size=7),
        ))
        fig_fc.add_trace(go.Scatter(
            x=np.concatenate([x, fx]), y=intercept + slope * np.concatenate([x, fx]),
            mode="lines", name=f"Linear trend ({slope:+.1f}/wk, R²={r_val**2:.2f})",
            line=dict(color=PALETTE["coral"], dash="dash", width=2),
        ))
        fig_fc.add_trace(go.Scatter(
            x=np.concatenate([fx, fx[::-1]]),
            y=np.concatenate([fy + pi_h, (fy - pi_h)[::-1]]),
            fill="toself", fillcolor="rgba(194, 65, 12, 0.14)", line=dict(color="rgba(255,255,255,0)"),
            name="95% prediction interval",
        ))
        fig_fc.add_hline(y=steady, line_dash="dot", line_color=PALETTE["teal"], annotation_text=f"Weeks 5–8 avg ({steady:,.0f}/wk)")
        fig_fc.update_layout(xaxis_title="Weeks since launch (9–12 = forecast)", yaxis_title="Weekly night orders", xaxis=dict(dtick=1))
        st.plotly_chart(style_fig(fig_fc, 320), width="stretch")

    # TAB 6 — ASK THE DATA + DATA QUALITY
    with tab_qa:
        st.subheader("Ask the data (deterministic Q&A — no API key needed)")
        st.caption(
            "Deterministic, auditable Q&A over the full cleaned post-launch dataset (weeks 9–16, all 4 cities). "
            "Supported topics: margin/CM, worst city, city refund rate, city repeat incidence, free delivery/novelty, AOV, on-time SLA, data quality, and CFO pilot plan."
        )

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = [
                ("assistant", "Ask me anything about the Zippto Night Owl dataset — or tap a quick question below."),
            ]

        aq_cols = st.columns(4)
        for col, sq in zip(aq_cols, [
            "Are late-night orders losing money?",
            "Which city is worst?",
            "Did free delivery work?",
            "What should the CFO do?",
        ]):
            if col.button(sq, key=f"an_q_{sq}", width="stretch"):
                st.session_state.chat_history.append(("user", sq))
                st.session_state.chat_history.append(("assistant", answer_question(sq, orders, exp_users)))

        for role, msg in st.session_state.chat_history:
            with st.chat_message(role):
                st.markdown(msg)

        prompt = st.chat_input("Ask a question about Zippto Night Owl...")
        if prompt:
            st.session_state.chat_history.append(("user", prompt))
            st.session_state.chat_history.append(("assistant", answer_question(prompt, orders, exp_users)))
            st.rerun()

        st.divider()
        st.subheader("Data quality audit trail (M1)")
        qa1, qa2 = st.columns([1.4, 0.8])
        with qa1:
            st.dataframe(q_issues.style.format({"rows_affected": "{:,.0f}"}), width="stretch", hide_index=True)
        with qa2:
            st.dataframe(q_stages.style.format({"total_rows": "{:,.0f}"}), width="stretch", hide_index=True)
