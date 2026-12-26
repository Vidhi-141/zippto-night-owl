"""Zippto Night Owl — Executive Analytics Dashboard.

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
# Page setup & minimal executive styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = {
    "teal": "#0F766E",
    "teal_soft": "#CCFBF1",
    "coral": "#C2410C",
    "coral_soft": "#FFEDD5",
    "indigo": "#3730A3",
    "slate": "#475569",
    "slate_light": "#94A3B8",
    "ink": "#0F172A",
    "border": "#E2E8F0",
    "bg": "#F8FAFC",
}

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; max-width: 1320px; }
      div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 16px 12px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      div[data-testid="stMetricLabel"] p {
        font-size: 0.78rem;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
      div[data-testid="stMetricValue"] {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        font-variant-numeric: tabular-nums;
      }
      div[data-testid="stMetricDelta"] { font-size: 0.78rem; }
      .hero-box {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 16px;
      }
      .hero-title { font-size: 1.55rem; font-weight: 700; margin: 0 0 4px 0; letter-spacing: -0.015em; }
      .hero-sub { font-size: 0.92rem; color: #CBD5E1; margin: 0; }
      .hero-pill {
        display: inline-block;
        background: rgba(20, 184, 166, 0.18);
        color: #5EEAD4;
        border: 1px solid rgba(94, 234, 212, 0.35);
        font-size: 0.72rem;
        font-weight: 600;
        padding: 2px 9px;
        border-radius: 999px;
        margin-bottom: 8px;
        letter-spacing: 0.04em;
        text-transform: uppercase;
      }
      .callout {
        background: #FFFFFF;
        border-left: 4px solid #0F766E;
        border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0;
        border-bottom: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 12px 16px;
        font-size: 0.9rem;
        color: #1E293B;
        margin: 8px 0 14px 0;
      }
      .callout-warn { border-left-color: #C2410C; background: #FFF7ED; }
      .stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #E2E8F0; }
      .stTabs [data-baseweb="tab"] {
        font-weight: 600;
        font-size: 0.88rem;
        padding: 8px 14px;
        border-radius: 8px 8px 0 0;
      }
      section[data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #E2E8F0;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Data loading (cached)
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).parent / "app_data"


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


def style_fig(fig, height=340):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=16, r=16, t=48, b=44),
        font=dict(family="sans-serif", size=12, color=PALETTE["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="center", x=0.5),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#F8FAFC"),
    )
    fig.update_xaxes(showgrid=False, linecolor=PALETTE["border"])
    fig.update_yaxes(gridcolor="#F1F5F9", linecolor=PALETTE["border"], zerolinecolor="#CBD5E1")
    return fig


def fmt_inr(val, decimals=0):
    sign = "-" if val < 0 else ""
    abs_v = abs(val)
    if abs_v >= 1e7:
        return f"{sign}₹{abs_v / 1e7:.2f} cr"
    if abs_v >= 1e5:
        return f"{sign}₹{abs_v / 1e5:.2f} L"
    return f"{sign}₹{abs_v:,.{decimals}f}"


def summarize(data, by, margin_col="eff_margin"):
    """Compute the six dashboard metrics grouped by `by`."""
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


orders, groups, store_weeks, exp_users, q_issues, q_stages = load_data()

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🌙 Filters")
    st.caption("Filters apply to KPIs, Overview, Unit Economics & Drill-Down. Other tabs state their scope.")

    all_cities = sorted(orders["city"].unique())
    cities = st.multiselect("City", all_cities, placeholder="All 4 cities")

    band_order = ["00-04", "04-12", "12-18", "18-24"]
    bands = st.multiselect(
        "Hour band (IST)",
        band_order,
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

    st.divider()
    refund_adj = st.toggle(
        "Adjust margin for refunded goods",
        value=False,
        help=(
            "Base rule follows cost_sheet.json directly. "
            "Turning this on also deducts 22% of refunded GMV."
        ),
    )
    st.caption(
        "Cleaned, delivered orders only (316,981 total across 16 weeks). "
        "Night = 00:00–04:00 IST. Launch = 28 Sep 2026."
    )

# Apply filters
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

# ---------------------------------------------------------------------------
# Hero Header
# ---------------------------------------------------------------------------
margin_note = "refund-adjusted margin" if refund_adj else "cost_sheet.json margin"
scope_bits = [
    f"Weeks {weeks[0]}–{weeks[1]}",
    ", ".join(cities) if cities else "All 4 cities",
    ", ".join(bands) if bands else "All open hours",
    ", ".join(exp_groups) if exp_groups else "Both groups",
]
st.markdown(
    f"""
    <div class="hero-box">
      <div class="hero-pill">Zippto Night Owl · Live Analytics</div>
      <div class="hero-title">Are late-night orders making or losing money?</div>
      <div class="hero-sub">
        Showing <b>{" · ".join(scope_bits)}</b> &nbsp;|&nbsp;
        Fixed night store cost: ₹2,300/store-night &nbsp;|&nbsp;
        Mode: {margin_note}
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if view.empty:
    st.warning("No orders match these filters. Try widening the week range or clearing a filter.")
    st.stop()

# ---------------------------------------------------------------------------
# Top 6 KPI cards
# ---------------------------------------------------------------------------
total_orders = len(view)
night_share = 100.0 * view["is_night"].mean()
total_gmv = view["gmv"].sum()
net_gmv = (view["gmv"] - view["refund"]).sum()
aov = view["gmv"].mean()
avg_margin = view["eff_margin"].mean()
total_margin = view["eff_margin"].sum()
repeat_rate = 100.0 * (view["customer_id"].value_counts() >= 2).mean()
on_time_rate = 100.0 * view["on_time"].mean()
avg_deliv = view["delivered_minutes"].mean()

k = st.columns(6)
k[0].metric("Orders", f"{total_orders:,}", f"{night_share:.1f}% night share", delta_color="off")
k[1].metric("Gross GMV", fmt_inr(total_gmv), f"Net {fmt_inr(net_gmv)}", delta_color="off")
k[2].metric("AOV (GMV)", f"₹{aov:,.2f}", f"Avg disc ₹{view['discount'].mean():.1f}", delta_color="off")
k[3].metric(
    "Margin / order",
    f"₹{avg_margin:,.2f}",
    f"Total {fmt_inr(total_margin)}",
    delta_color="normal" if avg_margin >= 0 else "inverse",
)
k[4].metric("Repeat rate", f"{repeat_rate:.2f}%", "2+ orders in slice", delta_color="off")
k[5].metric("On-time %", f"{on_time_rate:.2f}%", f"Avg {avg_deliv:.1f} min", delta_color="off")

st.caption(
    "On-time uses each order's SLA promise: **15 min at night** vs **10 min in the day**. "
    "Margin includes 22% goods margin after discount, delivery fee, rider cost, ₹7 packaging, and fixed night store rent."
)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_econ, tab_drill, tab_exp, tab_sim, tab_qa = st.tabs(
    [
        "📊 Overview",
        "💰 Unit Economics",
        "🔍 City → Store Drill-Down",
        "🧪 Experiment Readout",
        "🎛️ What-If & Forecast",
        "💬 Ask the Data & Quality",
    ]
)

# ===========================================================================
# TAB 1 — OVERVIEW
# ===========================================================================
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
        band_df = summarize(view, "hour_band").reindex([b for b in band_order if b in view["hour_band"].unique()]).reset_index()
        band_df["band_label"] = band_df["hour_band"].str.replace("-", "–", regex=False)
        colors = [PALETTE["coral"] if v < 0 else PALETTE["teal"] for v in band_df["margin_per_order"]]
        fig_band = go.Figure(
            go.Bar(
                x=band_df["band_label"],
                y=band_df["margin_per_order"],
                marker_color=colors,
                text=[f"₹{v:,.2f}" for v in band_df["margin_per_order"]],
                textposition="outside",
                hovertemplate="<b>%{x} IST</b><br>Margin/order: ₹%{y:,.2f}<br>Orders: %{customdata:,}<extra></extra>",
                customdata=band_df["orders"],
            )
        )
        fig_band.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
        fig_band.update_layout(yaxis_title="₹ per order", xaxis_title="Hour band (IST)", xaxis=dict(type="category"))
        st.plotly_chart(style_fig(fig_band, 310), width="stretch")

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
            }).background_gradient(subset=["Margin / order (₹)"], cmap="RdYlGn", vmin=-55, vmax=105),
            width="stretch",
            hide_index=True,
        )

    st.subheader("Weekly trend")
    weekly_all = summarize(view, "week").reset_index()
    w1, w2 = st.columns(2)
    with w1:
        fig_wo = px.line(
            weekly_all, x="week", y="orders", markers=True,
            labels={"week": "Calendar week", "orders": "Orders"},
            title="Weekly order volume",
        )
        fig_wo.update_traces(line_color=PALETTE["indigo"], line_width=2.5, marker_size=7)
        if weeks[0] <= 9 <= weeks[1]:
            fig_wo.add_vline(x=9, line_dash="dash", line_color=PALETTE["slate_light"],
                             annotation_text="Night launch", annotation_position="top left")
        st.plotly_chart(style_fig(fig_wo, 300), width="stretch")

    with w2:
        fig_wm = px.line(
            weekly_all, x="week", y="margin_per_order", markers=True,
            labels={"week": "Calendar week", "margin_per_order": "Margin / order (₹)"},
            title="Weekly margin per order (₹)",
        )
        fig_wm.update_traces(line_color=PALETTE["teal"], line_width=2.5, marker_size=7)
        fig_wm.add_hline(y=0, line_color=PALETTE["coral"], line_dash="dot", line_width=1.2)
        if weeks[0] <= 9 <= weeks[1]:
            fig_wm.add_vline(x=9, line_dash="dash", line_color=PALETTE["slate_light"],
                             annotation_text="Night launch", annotation_position="top left")
        st.plotly_chart(style_fig(fig_wm, 300), width="stretch")

    # Night vs Day split chart
    st.subheader("Weekly Night vs Day orders")
    nd = view.groupby(["week", "is_night"]).size().reset_index(name="orders")
    nd["Shift"] = np.where(nd["is_night"], "Night (00–04)", "Day (04–24)")
    fig_nd = px.bar(
        nd, x="week", y="orders", color="Shift",
        color_discrete_map={"Night (00–04)": PALETTE["coral"], "Day (04–24)": PALETTE["teal"]},
        labels={"week": "Calendar week", "orders": "Orders"},
        barmode="stack",
    )
    st.plotly_chart(style_fig(fig_nd, 280), width="stretch")

# ===========================================================================
# TAB 2 — UNIT ECONOMICS
# ===========================================================================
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
                text=[f"₹{v:+,.2f}" if m == "relative" else f"₹{v:,.2f}" for v, m in zip(vals, measures)],
                textposition="outside",
                increasing={"marker": {"color": PALETTE["teal"]}},
                decreasing={"marker": {"color": PALETTE["coral"]}},
                totals={"marker": {"color": PALETTE["indigo"] if vals[-1] >= 0 else "#991B1B"}},
                connector={"line": {"color": "#CBD5E1", "width": 1}},
            )
        )
        fig_wf.update_layout(yaxis_title="₹ per order")
        st.plotly_chart(style_fig(fig_wf, 360), width="stretch")
        st.caption(
            f"Average GMV ₹{view['gmv'].mean():,.2f} minus average discount ₹{view['discount'].mean():,.2f} "
            f"= ₹{(view['gmv'] - view['discount']).mean():,.2f} × 22% = ₹{avg_goods_gm:,.2f}."
        )

    with e2:
        st.subheader("City × hour band margin heatmap (₹/order)")
        hm = view.pivot_table(index="city", columns="hour_band", values="eff_margin", aggfunc="mean")
        hm = hm[[b for b in band_order if b in hm.columns]]
        hm.columns = [f"{b.replace('-', '–')} IST" for b in hm.columns]
        fig_hm = px.imshow(
            hm,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0,
            labels=dict(x="Hour band (IST)", y="City", color="₹/order"),
        )
        fig_hm.update_xaxes(type="category")
        fig_hm.update_yaxes(type="category")
        st.plotly_chart(style_fig(fig_hm, 360), width="stretch")

    st.subheader("Hour-by-hour economics (04:00–06:00 closed)")
    hr = view.groupby("hour").agg(
        orders=("order_id", "size"),
        cm_per_order=("eff_margin", "mean"),
        rider_cost=("rider_cost", "mean"),
        on_time=("on_time", "mean"),
        avg_deliv=("delivered_minutes", "mean"),
    ).reset_index()
    hr["on_time"] *= 100

    h1, h2 = st.columns(2)
    with h1:
        fig_hr_o = go.Figure(
            go.Bar(
                x=hr["hour"], y=hr["orders"],
                marker_color=[PALETTE["coral"] if h < 4 else PALETTE["teal"] for h in hr["hour"]],
                hovertemplate="Hour %{x}:00 IST<br>Orders: %{y:,}<extra></extra>",
            )
        )
        fig_hr_o.update_layout(title="Orders by hour of day", xaxis_title="Hour (IST)", yaxis_title="Orders", xaxis=dict(dtick=1))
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
        fig_hr_m.update_layout(title="Margin per order by hour", xaxis_title="Hour (IST)", yaxis_title="₹ / order", xaxis=dict(dtick=1))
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

# ===========================================================================
# TAB 3 — CITY → STORE → HOUR DRILL-DOWN
# ===========================================================================
with tab_drill:
    st.subheader("Level 1: Cities")
    city_tbl = summarize(view, "city").sort_values("margin_per_order", ascending=False).reset_index()
    dc1, dc2 = st.columns([1.2, 1.0])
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
            }).background_gradient(subset=["margin_per_order"], cmap="RdYlGn", vmin=-55, vmax=105),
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
            )
        )
        fig_ct.add_vline(x=0, line_color=PALETTE["ink"], line_width=1)
        fig_ct.update_layout(title="Total contribution margin in selection", xaxis_title="₹", yaxis_title="")
        st.plotly_chart(style_fig(fig_ct, 250), width="stretch")

    st.divider()
    sel_city = st.selectbox("Level 2 — Pick a city to inspect its stores", sorted(view["city"].unique()))
    in_city = view[view["city"] == sel_city]
    store_tbl = summarize(in_city, "store_id").reset_index()

    # Add break-even orders/night for night orders in selected city/weeks
    night_city = in_city[in_city["is_night"]]
    if not night_city.empty:
        n_nights = store_weeks[
            (store_weeks["city"] == sel_city) & (store_weeks["week"].between(*weeks))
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
            )
        )
        fig_be.add_trace(
            go.Scatter(
                y=nc["store_id"], x=nc["breakeven"], mode="markers",
                name="Break-even orders / night",
                marker=dict(symbol="line-ns-open", size=22, color=PALETTE["ink"], line=dict(width=3)),
            )
        )
        fig_be.update_layout(
            title=f"{sel_city}: Night orders/night vs break-even",
            xaxis_title="Orders per store-night",
            yaxis_title="",
        )
        st.plotly_chart(style_fig(fig_be, 285), width="stretch")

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
    sel_store = st.selectbox("Level 3 — Pick a store to inspect its hours", sorted(in_city["store_id"].unique()))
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
        fig_sh.update_layout(title=f"{sel_store}: Margin / order by hour", xaxis_title="Hour (IST)", yaxis_title="₹ / order", xaxis=dict(dtick=1))
        st.plotly_chart(style_fig(fig_sh, 310), width="stretch")

# ===========================================================================
# TAB 4 — EXPERIMENT READOUT
# ===========================================================================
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

    # Randomization check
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
          <b>Novelty warning:</b> The headline <b>+14.9%</b> lift in night orders/user averages over a launch spike that
          <b>decayed to −0.03% by Week 8 post-launch</b> (interaction slope −0.0034/week, z = −7.52, p &lt; 0.0001).
          Meanwhile, free delivery cut night contribution margin by <b>−₹12.48 per assigned user</b> (p &lt; 0.0001) with zero AOV lift.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Full ITT metrics table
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
    # Add Night AOV (cluster-naive displayed with note; notebook runs 2,000-draw user bootstrap)
    aov_ctrl = ctrl_u["night_gmv"].sum() / max(ctrl_u["night_orders"].sum(), 1)
    aov_free = free_u["night_gmv"].sum() / max(free_u["night_orders"].sum(), 1)
    rows.append({
        "Metric": "Night AOV (₹, order-weighted)",
        "Control (₹25)": aov_ctrl,
        "Free delivery (₹0)": aov_free,
        "Diff (Free − Ctrl)": aov_free - aov_ctrl,
        "Lift %": 100 * (aov_free / aov_ctrl - 1),
        "95% CI": "Bootstrap in notebook",
        "p-value": np.nan,
    })

    res_df = pd.DataFrame(rows)
    st.subheader("Treatment effects (8 weeks since launch)")
    st.dataframe(
        res_df.style.format({
            "Control (₹25)": "{:.4f}",
            "Free delivery (₹0)": "{:.4f}",
            "Diff (Free − Ctrl)": "{:+.4f}",
            "Lift %": "{:+.2f}%",
            "p-value": lambda v: "—" if pd.isna(v) else ("<0.0001" if v < 0.0001 else f"{v:.4f}"),
        }),
        width="stretch",
        hide_index=True,
    )

    # Weekly novelty chart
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
            fig_nv.update_layout(title="Night orders per assigned user, by week", xaxis_title="Weeks since launch", yaxis_title="Orders / user")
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
                    )
                )
                fig_lf.add_hline(y=0, line_color=PALETTE["ink"], line_width=1)
                fig_lf.update_layout(title="Weekly lift vs control (%)", xaxis_title="Weeks since launch", yaxis_title="Lift (%)")
                st.plotly_chart(style_fig(fig_lf, 320), width="stretch")

# ===========================================================================
# TAB 5 — WHAT-IF SIMULATOR & 4-WEEK FORECAST
# ===========================================================================
with tab_sim:
    st.subheader("CFO decision simulator (8-week Night Owl projection)")
    st.caption(
        "Uses the full post-launch dataset (weeks 9–16) and the levers below — independent of sidebar filters. "
        "Matches `sql/04_unit_economics.sql` global control-rate scaling."
    )

    sc1, sc2, sc3 = st.columns([1.2, 1.1, 1.0])
    with sc1:
        sim_cities = st.multiselect(
            "Cities running Night Owl",
            sorted(orders["city"].unique()),
            default=sorted(orders["city"].unique()),
        )
    with sc2:
        end_free_deliv = st.toggle(
            "End free delivery (charge everyone ₹25)",
            value=True,
            help="Uses each city's actual control-group order rate and margin per order.",
        )
        stores_per_city = st.slider("Night stores open per city", min_value=1, max_value=4, value=4)
    with sc3:
        store_cost_input = st.number_input("Store cost / store-night (₹)", min_value=500, max_value=5000, value=2300, step=100)

    night_all = orders[(orders["is_night"]) & (orders["since_launch"])]
    global_scale = groups["users"].sum() / groups[groups["grp"] == "control"]["users"].sum()

    sim_rows = []
    for city in sim_cities:
        sub = night_all[night_all["city"] == city]
        if end_free_deliv:
            sub_ctrl = sub[sub["grp"] == "control"]
            scale = global_scale
            proj_orders = len(sub_ctrl) * scale
            cm_pre_unit = sub_ctrl["eff_cm_pre"].mean()
            proj_cm_pre = sub_ctrl["eff_cm_pre"].sum() * scale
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
            "Net profit 8 wk (₹)": profit_8wk,
            "Weekly profit (₹)": profit_8wk / 8.0,
            "CM / order (₹)": profit_8wk / proj_orders if proj_orders > 0 else 0,
        })

    if not sim_rows:
        st.info("Select at least one city to simulate.")
    else:
        sim_df = pd.DataFrame(sim_rows).sort_values("Net profit 8 wk (₹)", ascending=False)
        tot_profit_8wk = sim_df["Net profit 8 wk (₹)"].sum()
        tot_profit_wk = tot_profit_8wk / 8.0
        tot_orders_sim = sim_df["Projected orders (8 wk)"].sum()
        baseline_8wk = night_all["eff_margin"].sum()

        sk = st.columns(4)
        sk[0].metric("Projected 8-wk profit", fmt_inr(tot_profit_8wk), f"vs {fmt_inr(baseline_8wk)} status quo", delta_color="normal" if tot_profit_8wk >= baseline_8wk else "inverse")
        sk[1].metric("Projected weekly profit", fmt_inr(tot_profit_wk))
        sk[2].metric("Projected 8-wk orders", f"{tot_orders_sim:,.0f}")
        sk[3].metric("Projected CM / order", f"₹{tot_profit_8wk / max(tot_orders_sim, 1):,.2f}")

        st.dataframe(
            sim_df.style.format({
                "Projected orders (8 wk)": "{:,.0f}",
                "Orders / store-night": "{:.1f}",
                "CM pre-store (₹)": "₹{:,.2f}",
                "Break-even / night": "{:.1f}",
                "Fixed store cost (₹)": "₹{:,.0f}",
                "Net profit 8 wk (₹)": "₹{:,.0f}",
                "Weekly profit (₹)": "₹{:,.0f}",
                "CM / order (₹)": "₹{:,.2f}",
            }).background_gradient(subset=["Net profit 8 wk (₹)"], cmap="RdYlGn", vmin=-270000, vmax=120000),
            width="stretch",
            hide_index=True,
        )

    st.divider()
    st.subheader("Bonus: 4-week night demand forecast (current pricing)")
    wk_hist = orders[(orders["is_night"]) & (orders["since_launch"])].groupby("week").size().reset_index(name="orders")
    wk_hist["post_week"] = wk_hist["week"] - 8
    x = wk_hist["post_week"].to_numpy()
    y = wk_hist["orders"].to_numpy()
    slope, intercept, r_val, p_val, _ = stats.linregress(x, y)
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

# ===========================================================================
# TAB 6 — ASK THE DATA + DATA QUALITY
# ===========================================================================
with tab_qa:
    st.subheader("Ask the data (deterministic Q&A — no API key needed)")
    st.caption(
        "Answers always query the full cleaned post-launch dataset (weeks 9–16, all 4 cities), independent of sidebar filters. "
        "Try: *are late-night orders losing money?*, *which city loses the most?*, *did free delivery work?*, "
        "*how many duplicates were removed?*, *what is the night repeat rate?*, or *what should the CFO do?*"
    )

    def answer_question(q_text):
        q = q_text.lower().strip()
        # Strip 'late-night' / 'late night' before SLA checks so profitability questions don't match 'late'
        q_no_ln = re.sub(r"late[\s-]+night", "night", q)
        sl = orders[orders["since_launch"]]
        ni = sl[sl["is_night"]]
        dy = sl[~sl["is_night"]]
        night_cm = ni["eff_margin"].sum() / len(ni)
        day_cm = dy["eff_margin"].sum() / len(dy)

        if any(w in q for w in ["duplicate", "clean", "utc", "test", "quality", "mess", "raw"]):
            return (
                "**Data cleaning summary:** Started with **340,249 raw rows** in `orders.csv`. "
                "Shifted **102,224 UTC timestamps** (`legacy_pos`, ending in `Z`) by +5h30m to IST and normalized **102,359 non-standard city spellings** (13 variants → 4 cities) *before* deduplicating. "
                "Removed **3,702 duplicate `(order_id, status)` rows**, **900 test orders** (post-dedup), and **8,661 cancelled orders**, and attached **10,005 negative refund rows** to their parent orders. "
                "Final cleaned dataset: **316,981 delivered orders** across 16 weeks."
            )
        if any(w in q for w in ["city", "worst", "most negative", "rank", "hyderabad", "gurugram", "bengaluru", "mumbai"]):
            by_c = ni.groupby("city").agg(n=("order_id", "size"), m=("eff_margin", "mean"), p=("eff_margin", "sum")).sort_values("m")
            lines = "\n".join(f"- **{c}:** ₹{r.m:,.2f}/order ({fmt_inr(r.p)} total across {int(r.n):,} orders)" for c, r in by_c.iterrows())
            return f"**Night contribution margin by city (since launch):**\n{lines}\n\nWorst city per night order is **{by_c.index[0]}**."
        if any(w in q for w in ["repeat", "loyal", "habit"]):
            rep = 100 * (ni["customer_id"].value_counts() >= 2).mean()
            return f"**Night repeat rate:** Of **{ni['customer_id'].nunique():,}** customers who placed a night order since launch, **{rep:.2f}%** placed 2 or more."
        if any(w in q for w in ["refund", "return"]):
            return (
                f"**Refund rate (refunded GMV / gross GMV, since launch):** "
                f"Night = **{100 * ni['refund'].sum() / ni['gmv'].sum():.3f}%** ({fmt_inr(ni['refund'].sum())}), "
                f"Day = **{100 * dy['refund'].sum() / dy['gmv'].sum():.3f}%** ({fmt_inr(dy['refund'].sum())})."
            )
        if any(w in q for w in ["experiment", "free delivery", "lift", "novelty", "a/b"]):
            f_n = exp_users[exp_users["grp"] == "free_delivery"]["night_orders"].mean()
            c_n = exp_users[exp_users["grp"] == "control"]["night_orders"].mean()
            lift = 100 * (f_n / c_n - 1)
            return (
                f"**Free-delivery experiment (ITT):** Free delivery averaged **{f_n:.4f}** night orders/user vs **{c_n:.4f}** control "
                f"(**{lift:+.2f}%** lift). However, it didn't move conversion (21.53% vs 21.18%, p = 0.377) or AOV (+₹0.99), "
                "cut night margin by **−₹12.48/user**, and the lift decayed from **+36.6% in Week 1** to **−0.03% in Week 8**."
            )
        if any(w in q for w in ["halo", "spillover", "cross"]) or ("day" in q and "more" in q):
            f_d = exp_users[exp_users["grp"] == "free_delivery"]["post_day_orders"]
            c_d = exp_users[exp_users["grp"] == "control"]["post_day_orders"]
            p = stats.ttest_ind(f_d, c_d, equal_var=False).pvalue
            return (
                f"**Day-order halo check:** Free night delivery users placed **{f_d.mean():.4f}** day orders vs **{c_d.mean():.4f}** in control "
                f"(diff **{f_d.mean() - c_d.mean():+.4f}**, Welch p = **{p:.3f}**). Not statistically significant — "
                "Growth's daytime habit spillover is not supported by the data yet."
            )
        if any(w in q for w in ["cfo", "decision", "recommend", "should"]):
            return (
                "**Recommended decision for the CFO:**\n"
                "1. **End free delivery immediately** (charge everyone ₹25) — the Week 8 lift is 0%.\n"
                "2. **Pause Night Owl in Gurugram & Hyderabad** — even at full price they stay ~₹26–28k/wk underwater per city.\n"
                "3. **Keep Bengaluru running** (+₹72.6k / 8 wk projected at ₹25 fee) and **consolidate Mumbai to 3 night stores** to cross break-even."
            )
        if any(w in q for w in ["margin", "profit", "money", "make", "lose", "losing", "loss", "cm", "unit"]):
            neg_pct = 100.0 * (ni["cm_before_store"] < 0).mean()
            return (
                f"**Margin per order (since launch):** Yes — **late-night orders are losing money overall**: "
                f"**₹{night_cm:,.2f}/order** (**{fmt_inr(ni['eff_margin'].sum())}** over 8 weeks). "
                f"On average, variable CM before store rent is **+₹{ni['cm_before_store'].mean():,.2f}/order** "
                f"(though **{neg_pct:.1f}%** of night orders lose money even before rent). "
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
            "I can answer questions about **unit economics/margin**, **city losses**, **AOV**, **on-time %**, "
            "**refund rate**, **repeat rate**, **data quality/duplicates**, **free-delivery experiment & novelty**, "
            "**day-order halo**, and the **CFO recommendation**. Try rephrasing with one of those keywords!"
        )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            ("assistant", "Ask me anything about the Zippto Night Owl dataset — e.g., *'Did free delivery work?'* or *'Which city loses the most?'*"),
        ]

    for role, msg in st.session_state.chat_history:
        with st.chat_message(role):
            st.markdown(msg)

    prompt = st.chat_input("Ask a question about Zippto Night Owl...")
    if prompt:
        st.session_state.chat_history.append(("user", prompt))
        reply = answer_question(prompt)
        st.session_state.chat_history.append(("assistant", reply))
        st.rerun()

    st.divider()
    st.subheader("Data quality audit trail (M1)")
    qa1, qa2 = st.columns([1.4, 0.8])
    with qa1:
        st.dataframe(
            q_issues.style.format({"rows_affected": "{:,.0f}"}),
            width="stretch",
            hide_index=True,
        )
    with qa2:
        st.dataframe(
            q_stages.style.format({"total_rows": "{:,.0f}"}),
            width="stretch",
            hide_index=True,
        )
