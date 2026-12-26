"""Zippto Night Owl — Executive View & Analyst Workbench.

One link, two audiences, light & dark themes:
  - Executive View (default): clickable KPIs, Night vs Day, click-to-highlight Sankey,
    Growth Signals (daytime habit, peak hours, basket/MOV, frequency), Free Delivery Test,
    Today vs Estimated Scenario planner, and dedicated Ask the Data tab.
  - Analyst Workbench: focused 6-tab deep-dive with clickable KPIs, waterfall,
    heatmap, launch-only drill-down, experiment stats, forecast, and data quality audit.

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
import json
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Dynamic Dark / Light theme tokens
# ---------------------------------------------------------------------------
def get_theme(dark: bool):
    if dark:
        return {
            "dark": True,
            "plotly_template": "plotly_dark",
            "teal": "#2DD4BF",
            "teal_light": "#5EEAD4",
            "coral": "#FB923C",
            "coral_light": "#FDBA74",
            "indigo": "#818CF8",
            "slate": "#94A3B8",
            "slate_light": "#64748B",
            "ink": "#F1F5F9",
            "muted": "#94A3B8",
            "border": "rgba(148, 163, 184, 0.22)",
            "grid": "rgba(148, 163, 184, 0.12)",
            "zero": "rgba(226, 232, 240, 0.40)",
            "hover_bg": "#1E293B",
            "hover_fg": "#F8FAFC",
            "sankey_border": "rgba(15, 23, 42, 0.85)",
            "hm_scale": [[0.0, "#EA580C"], [0.42, "#7C2D12"], [0.50, "#1E293B"], [0.70, "#0F766E"], [1.0, "#2DD4BF"]],
            "tint_pos": "background-color: rgba(45, 212, 191, 0.16); color: #99F6E4; font-weight: 600;",
            "tint_neg": "background-color: rgba(251, 146, 60, 0.18); color: #FED7AA; font-weight: 600;",
            "val_pos": "#5EEAD4",
            "val_neg": "#FDBA74",
            "app_bg": (
                "radial-gradient(ellipse 65% 45% at 12% 0%, rgba(99, 102, 241, 0.13), transparent 60%),"
                "radial-gradient(ellipse 55% 40% at 88% 4%, rgba(45, 212, 191, 0.11), transparent 58%),"
                "#0B1220"
            ),
            "card_bg": "rgba(17, 24, 39, 0.72)",
            "card_shadow": "0 4px 20px rgba(0, 0, 0, 0.26)",
            "hero_bg": "linear-gradient(135deg, rgba(30, 41, 59, 0.82) 0%, rgba(15, 23, 42, 0.90) 100%)",
            "hero_fg": "#F8FAFC",
            "hero_sub": "#CBD5E1",
            "chip_bg": "rgba(255, 255, 255, 0.06)",
            "chip_fg": "#E2E8F0",
            "pill_bg": "rgba(45, 212, 191, 0.14)",
            "pill_fg": "#5EEAD4",
            "pill_bd": "rgba(94, 234, 212, 0.32)",
            "sidebar_bg": "rgba(11, 18, 32, 0.92)",
            "tab_inactive": "#94A3B8",
            "tab_active": "#5EEAD4",
            "callout_bg": "rgba(17, 24, 39, 0.70)",
            "callout_fg": "#E2E8F0",
            "callout_warn_bg": "rgba(124, 45, 18, 0.22)",
            "good_bg": "rgba(15, 118, 110, 0.18)",
            "good_bd": "rgba(45, 212, 191, 0.38)",
            "bad_bg": "rgba(154, 52, 18, 0.20)",
            "bad_bd": "rgba(251, 146, 60, 0.38)",
            "dialog_bg": "rgba(15, 23, 42, 0.96)",
            "btn_bg": "rgba(30, 41, 59, 0.65)",
            "btn_hover": "rgba(45, 212, 191, 0.16)",
        }
    return {
        "dark": False,
        "plotly_template": "plotly_white",
        "teal": "#0F766E",
        "teal_light": "#14B8A6",
        "coral": "#C2410C",
        "coral_light": "#F97316",
        "indigo": "#3730A3",
        "slate": "#475569",
        "slate_light": "#94A3B8",
        "ink": "#0F172A",
        "muted": "#64748B",
        "border": "#E2E8F0",
        "grid": "#F1F5F9",
        "zero": "#94A3B8",
        "hover_bg": "#0F172A",
        "hover_fg": "#F8FAFC",
        "sankey_border": "#FFFFFF",
        "hm_scale": [[0.0, "#C2410C"], [0.42, "#FED7AA"], [0.50, "#F8FAFC"], [0.72, "#99F6E4"], [1.0, "#0F766E"]],
        "tint_pos": "background-color: #CCFBF1; color: #115E59; font-weight: 600;",
        "tint_neg": "background-color: #FFEDD5; color: #9A3412; font-weight: 600;",
        "val_pos": "#0F766E",
        "val_neg": "#C2410C",
        "app_bg": "#F8FAFC",
        "card_bg": "#FFFFFF",
        "card_shadow": "0 1px 3px rgba(15, 23, 42, 0.06)",
        "hero_bg": "linear-gradient(135deg, #FFFFFF 0%, #F0FDFA 100%)",
        "hero_fg": "#0F172A",
        "hero_sub": "#334155",
        "chip_bg": "#FFFFFF",
        "chip_fg": "#0F172A",
        "pill_bg": "#CCFBF1",
        "pill_fg": "#0F766E",
        "pill_bd": "#5EEAD4",
        "sidebar_bg": "#FFFFFF",
        "tab_inactive": "#64748B",
        "tab_active": "#0F766E",
        "callout_bg": "#FFFFFF",
        "callout_fg": "#1E293B",
        "callout_warn_bg": "#FFF7ED",
        "good_bg": "#F0FDFA",
        "good_bd": "#99F6E4",
        "bad_bg": "#FFF7ED",
        "bad_bd": "#FED7AA",
        "dialog_bg": "#FFFFFF",
        "btn_bg": "#FFFFFF",
        "btn_hover": "#F0FDFA",
    }


def inject_css(T):
    st.markdown(
        f"""
        <style>
          .stApp {{
            background: {T["app_bg"]};
            color: {T["ink"]};
          }}
          .block-container {{ padding-top: 1.15rem; padding-bottom: 2.5rem; max-width: 1240px; }}
          h1, h2, h3, h4, p, label, li {{ color: {T["ink"]}; }}
          h1, h2, h3, h4 {{ letter-spacing: -0.015em; }}
          section[data-testid="stSidebar"] {{
            background: {T["sidebar_bg"]};
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            border-right: 1px solid {T["border"]};
          }}
          section[data-testid="stSidebar"] p,
          section[data-testid="stSidebar"] label,
          section[data-testid="stSidebar"] span {{
            color: {T["ink"]};
          }}
          div[data-testid="stExpander"] {{
            background: {T["card_bg"]};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {T["border"]};
            border-radius: 12px;
          }}
          div[data-testid="stMetric"] {{
            background: {T["card_bg"]};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {T["border"]};
            border-radius: 12px;
            padding: 13px 15px 11px 15px;
            box-shadow: {T["card_shadow"]};
          }}
          div[data-testid="stMetricLabel"] p {{
            font-size: 0.72rem;
            font-weight: 600;
            color: {T["muted"]};
            text-transform: uppercase;
            letter-spacing: 0.05em;
          }}
          div[data-testid="stMetricValue"] {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {T["ink"]};
            font-variant-numeric: tabular-nums;
          }}
          /* Blurred frosted modal backdrop */
          div[data-testid="stDialog"] {{
            backdrop-filter: blur(9px);
            -webkit-backdrop-filter: blur(9px);
            background: rgba(2, 6, 23, 0.45);
          }}
          div[data-testid="stDialog"] > div > div {{
            background: {T["dialog_bg"]} !important;
            border: 1px solid {T["border"]};
            border-radius: 16px;
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
          }}
          /* Native Streamlit widget polish (ensures crisp Light & Dark parity) */
          header[data-testid="stHeader"] {{
            background: transparent !important;
          }}
          div[data-baseweb="select"] > div,
          div[data-baseweb="input"] > div,
          div[data-baseweb="popover"] > div,
          ul[role="listbox"],
          div[role="listbox"],
          div[data-testid="stChatInput"] > div,
          div[data-testid="stChatInput"] textarea {{
            background: {T["card_bg"]} !important;
            color: {T["ink"]} !important;
            border-color: {T["border"]} !important;
          }}
          ul[role="listbox"] li,
          div[role="option"] {{
            color: {T["ink"]} !important;
            background: {T["card_bg"]} !important;
          }}
          ul[role="listbox"] li:hover,
          div[role="option"]:hover {{
            background: {T["btn_hover"]} !important;
          }}
          div[data-baseweb="select"] span,
          div[data-baseweb="select"] input,
          div[data-baseweb="select"] svg {{
            color: {T["ink"]} !important;
            fill: {T["ink"]} !important;
          }}
          div[data-baseweb="select"] div[data-baseweb="tag"],
          div[data-baseweb="select"] span[data-baseweb="tag"],
          span[data-baseweb="tag"],
          div[data-baseweb="tag"] {{
            background: {T["pill_bg"]} !important;
            background-color: {T["pill_bg"]} !important;
            border: 1px solid {T["pill_bd"]} !important;
            color: {T["pill_fg"]} !important;
          }}
          div[data-baseweb="select"] span[data-baseweb="tag"] span,
          div[data-baseweb="select"] div[data-baseweb="tag"] span,
          span[data-baseweb="tag"] span,
          div[data-baseweb="tag"] span {{
            color: {T["pill_fg"]} !important;
          }}
          div[data-baseweb="select"] span[data-baseweb="tag"] svg,
          div[data-baseweb="select"] div[data-baseweb="tag"] svg,
          span[data-baseweb="tag"] svg,
          div[data-baseweb="tag"] svg {{
            fill: {T["pill_fg"]} !important;
            color: {T["pill_fg"]} !important;
          }}
          div[data-testid="stChatMessage"] {{
            background: {T["card_bg"]};
            border: 1px solid {T["border"]};
            border-radius: 12px;
            padding: 12px 16px;
            margin-bottom: 8px;
          }}
          div[data-testid="stDataFrame"] {{
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid {T["border"]};
          }}
          /* Bulletproof theme-aware HTML table (never stuck on dark canvas!) */
          .z-table-wrap {{
            border: 1px solid {T["border"]};
            border-radius: 12px;
            overflow: hidden;
            margin: 6px 0 12px 0;
            background: {T["card_bg"]};
          }}
          table.z-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.87rem;
            color: {T["ink"]};
          }}
          table.z-table thead th {{
            text-align: left;
            padding: 10px 14px;
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {T["muted"]};
            background: {"rgba(30, 41, 59, 0.65)" if T["dark"] else "#F1F5F9"};
            border-bottom: 1px solid {T["border"]};
          }}
          table.z-table tbody td {{
            padding: 10px 14px;
            border-bottom: 1px solid {T["border"]};
            color: {T["ink"]};
            font-variant-numeric: tabular-nums;
          }}
          table.z-table tbody tr:last-child td {{ border-bottom: none; }}
          table.z-table tbody tr:hover td {{
            background: {"rgba(45, 212, 191, 0.06)" if T["dark"] else "#F8FAFC"};
          }}
          /* Sidebar text & toggle track explicit contrast */
          section[data-testid="stSidebar"] h1,
          section[data-testid="stSidebar"] h2,
          section[data-testid="stSidebar"] h3,
          section[data-testid="stSidebar"] h4,
          section[data-testid="stSidebar"] p,
          section[data-testid="stSidebar"] label,
          section[data-testid="stSidebar"] span,
          section[data-testid="stSidebar"] div {{
            color: {T["ink"]};
          }}
          div[data-testid="stToggle"] label span[data-baseweb="checkbox"] {{
            border-color: {T["slate_light"]} !important;
          }}
          /* Full-card invisible hover-and-click surface — every pixel clickable */
          div[class*="st-key-clk_"] {{
            position: relative !important;
            border-radius: 12px;
            cursor: pointer;
            transition: transform 0.14s ease, box-shadow 0.14s ease;
          }}
          div[class*="st-key-clk_"] > div,
          div[class*="st-key-clk_"] div[data-testid="stVerticalBlock"],
          div[class*="st-key-clk_"] div[data-testid="stElementContainer"],
          div[class*="st-key-clk_"] div[data-testid="stButton"] {{
            position: static !important;
          }}
          div[class*="st-key-clk_"] .kpi-card,
          div[class*="st-key-clk_"] .exec-q-card,
          div[class*="st-key-clk_"] .qa-starter {{
            pointer-events: none;
          }}
          div[class*="st-key-clk_"]:hover {{
            transform: translateY(-2px);
          }}
          div[class*="st-key-clk_"]:hover .kpi-card,
          div[class*="st-key-clk_"]:hover .exec-q-card,
          div[class*="st-key-clk_"]:hover .qa-starter {{
            border-color: {T["teal"]} !important;
            box-shadow: 0 8px 24px rgba(15, 118, 110, 0.20) !important;
          }}
          div[class*="st-key-clk_"] div[data-testid="stButton"] > button {{
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            right: 0 !important;
            bottom: 0 !important;
            width: 100% !important;
            height: 100% !important;
            min-height: 100% !important;
            opacity: 0 !important;
            cursor: pointer !important;
            border: none !important;
            padding: 0 !important;
            margin: 0 !important;
            z-index: 20 !important;
          }}
          /* Clickable card styling */
          .kpi-card {{
            background: {T["card_bg"]};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {T["border"]};
            border-radius: 12px;
            padding: 13px 15px 12px 15px;
            box-shadow: {T["card_shadow"]};
            min-height: 100px;
            transition: border-color 0.14s ease, box-shadow 0.14s ease;
          }}
          .kpi-label {{
            font-size: 0.71rem;
            font-weight: 700;
            color: {T["muted"]};
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 4px;
          }}
          .kpi-value {{
            font-size: 1.42rem;
            font-weight: 700;
            color: {T["ink"]};
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
          }}
          .kpi-sub {{
            font-size: 0.76rem;
            color: {T["muted"]};
            margin-top: 4px;
            line-height: 1.25;
          }}
          .exec-q-card {{
            background: {T["card_bg"]};
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid {T["border"]};
            border-radius: 14px;
            padding: 18px 20px 16px 20px;
            box-shadow: {T["card_shadow"]};
            min-height: 146px;
            transition: border-color 0.14s ease, box-shadow 0.14s ease;
          }}
          .qa-hero {{
            background: {T["card_bg"]};
            border: 1px solid {T["border"]};
            border-radius: 16px;
            padding: 22px 26px;
            text-align: center;
            margin: 6px 0 18px 0;
            box-shadow: {T["card_shadow"]};
          }}
          .qa-hero-title {{
            font-size: 1.32rem;
            font-weight: 700;
            color: {T["ink"]};
            margin: 0 0 4px 0;
          }}
          .qa-hero-sub {{
            font-size: 0.88rem;
            color: {T["muted"]};
            margin: 0;
          }}
          .qa-starter {{
            background: {T["card_bg"]};
            border: 1px solid {T["border"]};
            border-radius: 12px;
            padding: 14px 16px;
            min-height: 74px;
            box-shadow: {T["card_shadow"]};
            transition: border-color 0.14s ease, box-shadow 0.14s ease;
          }}
          div[class*="st-key-clk_"]:hover .qa-starter {{
            border-color: {T["teal"]} !important;
            box-shadow: 0 6px 18px rgba(45, 212, 191, 0.14) !important;
          }}
          .qa-tag {{
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: {T["teal"]};
            margin-bottom: 4px;
          }}
          .qa-qtext {{
            font-size: 0.93rem;
            font-weight: 600;
            color: {T["ink"]};
            margin: 0;
          }}
          .exec-q-title {{
            font-size: 1.04rem;
            font-weight: 700;
            color: {T["ink"]};
            margin-bottom: 8px;
            line-height: 1.3;
          }}
          .exec-q-val {{
            font-size: 1.65rem;
            font-weight: 800;
            margin-bottom: 4px;
            font-variant-numeric: tabular-nums;
          }}
          .exec-q-note {{ font-size: 0.84rem; color: {T["muted"]}; margin: 0; line-height: 1.35; }}
          .hero-box {{
            background: {T["hero_bg"]};
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            color: {T["hero_fg"]};
            border: 1px solid {T["border"]};
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 14px;
            box-shadow: {T["card_shadow"]};
          }}
          .hero-pill {{
            display: inline-block;
            background: {T["pill_bg"]};
            color: {T["pill_fg"]};
            border: 1px solid {T["pill_bd"]};
            font-size: 0.70rem;
            font-weight: 600;
            padding: 2px 10px;
            border-radius: 999px;
            margin-bottom: 7px;
            letter-spacing: 0.05em;
            text-transform: uppercase;
          }}
          .hero-title {{ font-size: 1.56rem; font-weight: 700; margin: 0 0 4px 0; color: {T["hero_fg"]}; }}
          .hero-sub {{ font-size: 0.94rem; color: {T["hero_sub"]}; margin: 0; line-height: 1.45; }}
          .hero-actions {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 11px; }}
          .hero-chip {{
            background: {T["chip_bg"]};
            border: 1px solid {T["border"]};
            color: {T["chip_fg"]};
            font-size: 0.79rem;
            padding: 4px 11px;
            border-radius: 8px;
          }}
          .callout {{
            background: {T["callout_bg"]};
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border-left: 3px solid {T["teal"]};
            border-top: 1px solid {T["border"]};
            border-right: 1px solid {T["border"]};
            border-bottom: 1px solid {T["border"]};
            border-radius: 10px;
            padding: 12px 16px;
            font-size: 0.90rem;
            color: {T["callout_fg"]};
            margin: 8px 0 14px 0;
          }}
          .callout-warn {{ border-left-color: {T["coral"]}; background: {T["callout_warn_bg"]}; }}
          .compare-box-good {{
            background: {T["good_bg"]};
            border: 1px solid {T["good_bd"]};
            border-radius: 14px;
            padding: 18px 20px;
            height: 100%;
          }}
          .compare-box-bad {{
            background: {T["bad_bg"]};
            border: 1px solid {T["bad_bd"]};
            border-radius: 14px;
            padding: 18px 20px;
            height: 100%;
          }}
          .compare-arrow {{
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.8rem;
            font-weight: 700;
            color: {T["muted"]};
            padding-top: 28px;
          }}
          .stTabs [data-baseweb="tab-list"] {{
            gap: 4px;
            border-bottom: 1px solid {T["border"]};
          }}
          .stTabs [data-baseweb="tab"] {{
            font-weight: 600;
            font-size: 0.86rem;
            padding: 8px 13px;
            border-radius: 8px 8px 0 0;
            color: {T["tab_inactive"]};
          }}
          .stTabs [aria-selected="true"] {{ color: {T["tab_active"]} !important; }}
          div.stButton > button {{
            background: {T["btn_bg"]};
            color: {T["ink"]};
            border: 1px solid {T["border"]};
            border-radius: 6px;
            font-size: 0.78rem;
            padding: 0.25rem 0.6rem;
          }}
          div.stButton > button:hover {{
            background: {T["btn_hover"]};
            border-color: {T["teal"]};
            color: {T["ink"]};
          }}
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


def style_fig(fig, T, height=340, top=48, bottom=48, right=24, left=16):
    fig.update_layout(
        template=T["plotly_template"],
        height=height,
        margin=dict(l=left, r=right, t=top, b=bottom),
        font=dict(family="sans-serif", size=12, color=T["ink"]),
        title_font=dict(size=14, color=T["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="center", x=0.5, font=dict(color=T["ink"])),
        hoverlabel=dict(bgcolor=T["hover_bg"], font_color=T["hover_fg"], bordercolor=T["border"]),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=T["border"],
        zerolinecolor=T["zero"],
        tickfont=dict(color=T["muted"], size=11.5),
        title_font=dict(color=T["muted"], size=12),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor=T["grid"],
        linecolor=T["border"],
        zerolinecolor=T["zero"],
        tickfont=dict(color=T["muted"], size=11.5),
        title_font=dict(color=T["muted"], size=12),
        automargin=True,
    )
    return fig


def render_clean_table(df):
    """Render a crisp HTML table that adapts cleanly to BOTH Light and Dark themes."""
    html = df.to_html(index=False, classes="z-table", escape=True)
    st.markdown(f"<div class='z-table-wrap'>{html}</div>", unsafe_allow_html=True)


def padded_range(values, pad_pos=0.22, pad_neg=0.24):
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


# ---------------------------------------------------------------------------
# Blurred-backdrop Drill-Down Modals (@st.dialog)
# ---------------------------------------------------------------------------
@st.dialog("How this number is calculated", width="large")
def show_kpi_modal(metric_key, df_slice, T):
    ni = df_slice[df_slice["is_night"]]
    dy = df_slice[~df_slice["is_night"]]

    if metric_key == "orders":
        st.markdown(f"### Delivered orders: **{len(df_slice):,}**")
        st.markdown(f"- **Night (00:00–04:00 IST):** `{len(ni):,}` ({100*len(ni)/max(len(df_slice),1):.2f}%)")
        st.markdown(f"- **Day (06:00–24:00 IST):** `{len(dy):,}` ({100*len(dy)/max(len(df_slice),1):.2f}%)")
        st.markdown("- **Raw → clean funnel:** `340,249` raw − `3,702` dupes − `900` test − `8,661` cancelled − `10,005` refund rows = `316,981` delivered (all 16 weeks).")
        by_c = df_slice.groupby(["city", "is_night"]).size().reset_index(name="orders")
        by_c["Shift"] = np.where(by_c["is_night"], "Night", "Day")
        fig = px.bar(by_c, x="city", y="orders", color="Shift", barmode="stack",
                     color_discrete_map={"Night": T["coral"], "Day": T["teal"]},
                     title="Orders by city & shift")
        st.plotly_chart(style_fig(fig, T, 290), width="stretch")

    elif metric_key == "gmv":
        gross, ref = df_slice["gmv"].sum(), df_slice["refund"].sum()
        st.markdown(f"### Gross GMV: **{fmt_inr(gross)}**  ·  Net GMV: **{fmt_inr(gross - ref)}**")
        st.markdown(f"- **Formula:** `Net GMV = Gross GMV ({fmt_inr(gross)}) − Refunds ({fmt_inr(ref)}) = {fmt_inr(gross - ref)}`")
        st.markdown(f"- **Night GMV:** `{fmt_inr(ni['gmv'].sum())}` (AOV `₹{ni['gmv'].mean():,.2f}`) · **Day GMV:** `{fmt_inr(dy['gmv'].sum())}` (AOV `₹{dy['gmv'].mean():,.2f}`)")
        by_c = df_slice.groupby("city").agg(net_gmv=("gmv", "sum"), refund=("refund", "sum")).reset_index()
        by_c["net_gmv"] -= by_c["refund"]
        fig = go.Figure(go.Bar(
            x=by_c.sort_values("net_gmv", ascending=False)["city"],
            y=by_c.sort_values("net_gmv", ascending=False)["net_gmv"],
            marker_color=T["teal"],
            text=[fmt_inr(v) for v in by_c.sort_values("net_gmv", ascending=False)["net_gmv"]],
            textposition="outside",
            cliponaxis=False,
        ))
        fig.update_layout(title="Net GMV by city", yaxis=dict(range=padded_range(by_c["net_gmv"], 0.24, 0.05)))
        st.plotly_chart(style_fig(fig, T, 290), width="stretch")

    elif metric_key == "aov":
        st.markdown(f"### Average Order Value (GMV): **₹{df_slice['gmv'].mean():,.2f}**")
        st.markdown(f"- **Formula:** `Total GMV ({fmt_inr(df_slice['gmv'].sum())}) ÷ Orders ({len(df_slice):,}) = ₹{df_slice['gmv'].mean():,.2f}`")
        st.markdown(f"- **Day AOV:** `₹{dy['gmv'].mean():,.2f}` · **Night AOV:** `₹{ni['gmv'].mean():,.2f}` · **Avg discount:** `₹{df_slice['discount'].mean():,.2f}`")
        fig = go.Figure()
        if not dy.empty:
            fig.add_trace(go.Histogram(x=dy["gmv"], name="Day", nbinsx=35, marker_color=T["teal"], opacity=0.6))
        if not ni.empty:
            fig.add_trace(go.Histogram(x=ni["gmv"], name="Night", nbinsx=35, marker_color=T["coral"], opacity=0.7))
        fig.update_layout(barmode="overlay", title="Order value distribution (₹)", xaxis_title="Order GMV (₹)", yaxis_title="Orders")
        st.plotly_chart(style_fig(fig, T, 290), width="stretch")

    elif metric_key == "cm":
        target = ni if not ni.empty else df_slice
        label = "Night" if not ni.empty else "Selected slice"
        gm = 0.22 * (target["gmv"] - target["discount"]).mean()
        fee = target["delivery_fee"].mean()
        rider = target["rider_cost"].mean()
        pkg = target["packaging"].mean()
        rent = target["store_cost_alloc"].mean()
        cm_final = target["eff_margin"].mean()
        st.markdown(f"### {label} Contribution Margin / order: **₹{cm_final:,.2f}**")
        st.markdown(
            f"- `22% × (₹{target['gmv'].mean():.2f} − ₹{target['discount'].mean():.2f})` goods margin = **`+₹{gm:.2f}`**\n"
            f"- Delivery fee = **`+₹{fee:.2f}`**\n"
            f"- Rider cost = **`−₹{rider:.2f}`** · Packaging = **`−₹{pkg:.2f}`**\n"
            f"- Allocated store cost = **`−₹{rent:.2f}`**\n"
            f"- **Result:** **`₹{cm_final:,.2f}/order`** (total `{fmt_inr(target['eff_margin'].sum())}`)"
        )
        labels = ["Goods\nmargin", "Delivery\nfee", "Rider\ncost", "Packaging", "Store\ncost", "Final CM"]
        vals = [gm, fee, -rider, -pkg, -rent, cm_final]
        fig = go.Figure(go.Waterfall(
            x=labels, y=vals,
            measure=["relative", "relative", "relative", "relative", "relative", "total"],
            text=[f"₹{v:+.1f}" if i < 5 else f"₹{v:.2f}" for i, v in enumerate(vals)],
            textposition="outside",
            cliponaxis=False,
            increasing={"marker": {"color": T["teal"]}},
            decreasing={"marker": {"color": T["coral"]}},
            totals={"marker": {"color": T["indigo"]}},
        ))
        running = list(np.cumsum(vals[:-1])) + [0.0, cm_final]
        fig.update_layout(title=f"{label} per-order buildup (₹)", yaxis=dict(range=padded_range(running, 0.28, 0.28)))
        st.plotly_chart(style_fig(fig, T, 310), width="stretch")

    elif metric_key == "repeat":
        target = ni if not ni.empty else df_slice
        label = "Night" if not ni.empty else "Selected slice"
        counts = target["customer_id"].value_counts()
        rep_n = int((counts >= 2).sum())
        tot_u = len(counts)
        st.markdown(f"### {label} Repeat Incidence: **{100 * rep_n / max(tot_u, 1):.2f}%**")
        st.markdown(f"- **Formula:** `{rep_n:,} customers with 2+ orders ÷ {tot_u:,} unique buyers = {100 * rep_n / max(tot_u, 1):.2f}%`")
        st.markdown("- *Note:* Incidence within the selected window (not time-based cohort retention).")
        buckets = pd.cut(counts, [0, 1, 3, 5, 1000], labels=["1 order", "2–3 orders", "4–5 orders", "6+ orders"]).value_counts().sort_index()
        fig = go.Figure(go.Bar(
            x=buckets.index.astype(str), y=buckets.values,
            marker_color=[T["slate_light"], T["teal_light"], T["teal"], T["indigo"]],
            text=[f"{v:,}" for v in buckets.values], textposition="outside", cliponaxis=False,
        ))
        fig.update_layout(title=f"{label} buyers by order count", yaxis=dict(range=padded_range(buckets.values, 0.24, 0.0)))
        st.plotly_chart(style_fig(fig, T, 280), width="stretch")

    elif metric_key == "refund":
        target = ni if not ni.empty else df_slice
        label = "Night" if not ni.empty else "Selected slice"
        r_pct = 100 * target["refund"].sum() / max(target["gmv"].sum(), 1e-9)
        st.markdown(f"### {label} Refund Rate: **{r_pct:.3f}%**")
        st.markdown(f"- **Formula:** `Refunded GMV ({fmt_inr(target['refund'].sum())}) ÷ Gross GMV ({fmt_inr(target['gmv'].sum())}) = {r_pct:.3f}%`")
        by_c = target.groupby("city").apply(lambda d: 100 * d["refund"].sum() / max(d["gmv"].sum(), 1e-9), include_groups=False).sort_values()
        fig = go.Figure(go.Bar(
            y=by_c.index, x=by_c.values, orientation="h",
            marker_color=T["coral"], text=[f"{v:.2f}%" for v in by_c.values], textposition="outside", cliponaxis=False,
        ))
        fig.update_layout(title=f"{label} refund rate by city (%)", xaxis=dict(range=padded_range(by_c.values, 0.26, 0.0)))
        st.plotly_chart(style_fig(fig, T, 260), width="stretch")

    elif metric_key == "ontime":
        n_ot = 100 * ni["on_time"].mean() if not ni.empty else 0
        d_ot = 100 * dy["on_time"].mean() if not dy.empty else 0
        st.markdown(f"### On-Time %: **Night {n_ot:.2f}%** vs **Day {d_ot:.2f}%**")
        st.markdown(
            f"- **Night promise:** `15 min` (avg delivered: **`{ni['delivered_minutes'].mean():.2f} min`**)\n"
            f"- **Day promise:** `10 min` (avg delivered: **`{dy['delivered_minutes'].mean():.2f} min`**)\n"
            "- Night looks higher on paper **only because the SLA is 50% looser**."
        )
        fig = go.Figure(go.Bar(
            x=["Day (10-min SLA)", "Night (15-min SLA)"],
            y=[dy["delivered_minutes"].mean() if not dy.empty else 0, ni["delivered_minutes"].mean() if not ni.empty else 0],
            marker_color=[T["teal"], T["coral"]],
            text=[f"{dy['delivered_minutes'].mean():.1f} min" if not dy.empty else "—", f"{ni['delivered_minutes'].mean():.1f} min" if not ni.empty else "—"],
            textposition="outside", cliponaxis=False, width=0.48,
        ))
        fig.update_layout(title="Actual average delivery wait (minutes)", yaxis=dict(range=[0, 17]))
        st.plotly_chart(style_fig(fig, T, 260), width="stretch")


@st.dialog("Experiment finding breakdown", width="large")
def show_exp_modal(card_key, exp_users_df, orders_df, T):
    f = exp_users_df[exp_users_df["grp"] == "free_delivery"]
    c = exp_users_df[exp_users_df["grp"] == "control"]

    if card_key == "conv":
        fc, cc = 100 * (f["night_orders"] > 0).mean(), 100 * (c["night_orders"] > 0).mean()
        st.markdown("### Did free delivery win new night users? **No**")
        st.markdown(f"- **Free delivery (₹0):** `{int((f['night_orders']>0).sum()):,} / {len(f):,}` = **`{fc:.2f}%`**")
        st.markdown(f"- **Control (₹25):** `{int((c['night_orders']>0).sum()):,} / {len(c):,}` = **`{cc:.2f}%`**")
        st.markdown("- **Difference:** `+0.35 pp` · **95% CI:** `[−0.43 pp, +1.14 pp]` · **Welch p = `0.3773`** (not significant).")
        fig = go.Figure(go.Bar(
            x=["Control (₹25)", "Free delivery (₹0)"], y=[cc, fc],
            marker_color=[T["indigo"], T["teal"]], text=[f"{cc:.2f}%", f"{fc:.2f}%"],
            textposition="outside", cliponaxis=False, width=0.45,
        ))
        fig.update_layout(title="Share of assigned users placing 1+ night order", yaxis=dict(range=[0, 29]))
        st.plotly_chart(style_fig(fig, T, 270), width="stretch")

    elif card_key == "aov":
        fa = f["night_gmv"].sum() / max(f["night_orders"].sum(), 1)
        ca = c["night_gmv"].sum() / max(c["night_orders"].sum(), 1)
        st.markdown("### Did people buy bigger baskets? **No**")
        st.markdown(f"- **Free delivery (₹0):** **`₹{fa:,.2f}`** average order value")
        st.markdown(f"- **Control (₹25):** **`₹{ca:,.2f}`** average order value")
        st.markdown("- **Difference:** **`+₹0.99`** · **2,000-draw user-bootstrap 95% CI:** **`[−₹3.98, +₹6.02]`** (crosses zero).")
        fig = go.Figure(go.Bar(
            x=["Control (₹25)", "Free delivery (₹0)"], y=[ca, fa],
            marker_color=[T["indigo"], T["teal"]], text=[f"₹{ca:,.2f}", f"₹{fa:,.2f}"],
            textposition="outside", cliponaxis=False, width=0.45,
        ))
        fig.update_layout(title="Night AOV (order-weighted, ₹)", yaxis=dict(range=[420, 515]))
        st.plotly_chart(style_fig(fig, T, 270), width="stretch")

    elif card_key == "cm":
        fm, cm = f["night_cm_pre_store"].mean(), c["night_cm_pre_store"].mean()
        st.markdown("### What happened to CM per assigned user? **−₹12.48**")
        st.markdown(f"- **Free delivery (₹0):** **`₹{fm:.2f}`** variable CM / assigned user")
        st.markdown(f"- **Control (₹25):** **`₹{cm:.2f}`** variable CM / assigned user")
        st.markdown("- **Difference:** **`−₹12.48/user`** · **95% CI:** `[−₹14.16, −₹10.80]` · **p < `0.0001`**")
        st.markdown("- Refund-adjusted variant (`−22%` of refunded GMV): **`−₹12.73/user`** (`p < 0.0001`).")
        fig = go.Figure(go.Bar(
            x=["Control (₹25)", "Free delivery (₹0)"], y=[cm, fm],
            marker_color=[T["teal"], T["coral"]], text=[f"₹{cm:.2f}", f"₹{fm:.2f}"],
            textposition="outside", cliponaxis=False, width=0.45,
        ))
        fig.update_layout(title="Night variable CM per assigned user (₹, pre-store)", yaxis=dict(range=[0, 52]))
        st.plotly_chart(style_fig(fig, T, 270), width="stretch")


# ---------------------------------------------------------------------------
# Click-to-highlight Sankey builders
# ---------------------------------------------------------------------------
def build_orders_sankey(night_df, T, highlight="All flows"):
    cities_list = sorted(night_df["city"].unique())
    fees = ["Paid ₹25 fee", "Free delivery (₹0)"]
    outcomes = ["Positive CM (pre-store)", "Negative CM (pre-store)"]
    labels = ["Night orders"] + cities_list + fees + outcomes
    idx = {name: i for i, name in enumerate(labels)}

    node_colors = (
        ["#334155"]
        + ["#475569"] * len(cities_list)
        + [T["teal"], T["coral"]]
        + ["#0D9488", "#DC2626"]
    )

    tmp = night_df.copy()
    tmp["fee_lbl"] = np.where(tmp["grp"] == "control", "Paid ₹25 fee", "Free delivery (₹0)")
    tmp["out_lbl"] = np.where(tmp["eff_cm_pre"] >= 0, "Positive CM (pre-store)", "Negative CM (pre-store)")

    # Determine which paths match highlight
    def link_alpha(src_lbl, tgt_lbl, base_rgb, default_a):
        if highlight == "All flows":
            return f"rgba({base_rgb}, {default_a})"
        active = False
        if highlight in cities_list:
            active = (src_lbl == highlight or tgt_lbl == highlight)
        elif highlight == "Paid ₹25":
            active = ("Paid" in src_lbl or "Paid" in tgt_lbl)
        elif highlight == "Free ₹0":
            active = ("Free" in src_lbl or "Free" in tgt_lbl)
        elif highlight == "Negative CM":
            active = ("Negative" in tgt_lbl)
        return f"rgba({base_rgb}, {0.82 if active else 0.06})"

    sources, targets, values, link_colors = [], [], [], []
    for city, cnt in tmp.groupby("city").size().items():
        sources.append(idx["Night orders"])
        targets.append(idx[city])
        values.append(int(cnt))
        link_colors.append(link_alpha("Night orders", city, "100,116,139", 0.30))

    for (city, fee_lbl), cnt in tmp.groupby(["city", "fee_lbl"]).size().items():
        sources.append(idx[city])
        targets.append(idx[fee_lbl])
        values.append(int(cnt))
        rgb = "45,212,191" if "Paid" in fee_lbl else "251,146,60"
        link_colors.append(link_alpha(city, fee_lbl, rgb, 0.35))

    for (fee_lbl, out_lbl), cnt in tmp.groupby(["fee_lbl", "out_lbl"]).size().items():
        sources.append(idx[fee_lbl])
        targets.append(idx[out_lbl])
        values.append(int(cnt))
        rgb = "20,184,166" if "Positive" in out_lbl else "239,68,68"
        link_colors.append(link_alpha(fee_lbl, out_lbl, rgb, 0.48 if "Negative" in out_lbl else 0.38))

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(
            pad=18, thickness=20,
            line=dict(color=T["sankey_border"], width=1),
            label=labels, color=node_colors,
        ),
        link=dict(
            source=sources, target=targets, value=values, color=link_colors,
            hovertemplate="%{source.label} → %{target.label}<br><b>%{value:,} orders</b><extra></extra>",
        ),
    ))
    fig.update_layout(
        template=T["plotly_template"], height=390,
        margin=dict(l=12, r=12, t=14, b=14),
        font=dict(size=12, color=T["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig, tmp


def build_cash_sankey(night_df, T):
    net_rev = float(night_df["net_revenue"].sum())
    rider = float(night_df["rider_cost"].sum())
    pkg = float(night_df["packaging"].sum())
    rent = float(night_df["store_cost_alloc"].sum())
    net_diff = net_rev - (rider + pkg + rent)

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
        node_colors = [T["teal"], "#DC2626", "#475569", T["coral"], "#EA580C", "#64748B"]
        sources, targets, values = [0, 1, 2, 2, 2], [2, 2, 3, 4, 5], [net_rev, loss, rent, rider, pkg]
        link_colors = [
            "rgba(45,212,191,0.40)", "rgba(239,68,68,0.48)",
            "rgba(251,146,60,0.40)", "rgba(234,88,12,0.34)", "rgba(100,116,139,0.32)",
        ]
    else:
        labels = [
            f"Goods margin + fee ({fmt_inr(net_rev)})",
            f"Store costs ({fmt_inr(rent)})",
            f"Rider pay ({fmt_inr(rider)})",
            f"Packaging ({fmt_inr(pkg)})",
            f"CM after store costs ({fmt_inr(net_diff)})",
        ]
        node_colors = [T["teal"], T["coral"], "#EA580C", "#64748B", "#0D9488"]
        sources, targets, values = [0, 0, 0, 0], [1, 2, 3, 4], [rent, rider, pkg, net_diff]
        link_colors = [
            "rgba(251,146,60,0.35)", "rgba(234,88,12,0.30)",
            "rgba(100,116,139,0.28)", "rgba(45,212,191,0.48)",
        ]

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(pad=20, thickness=22, line=dict(color=T["sankey_border"], width=1), label=labels, color=node_colors),
        link=dict(source=sources, target=targets, value=values, color=link_colors,
                  hovertemplate="%{source.label} → %{target.label}<br><b>₹%{value:,.0f}</b><extra></extra>"),
    ))
    fig.update_layout(
        template=T["plotly_template"], height=340,
        margin=dict(l=12, r=12, t=14, b=14),
        font=dict(size=12, color=T["ink"]),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render_interactive_sankey(fig, T, height=390, unit="orders"):
    """Render a Plotly Sankey with instant in-browser click-to-highlight on any node or link."""
    fig_dict = fig.to_dict()
    trace = fig_dict["data"][0]
    sources = [int(x) for x in trace["link"]["source"]]
    targets = [int(x) for x in trace["link"]["target"]]
    values = [float(x) for x in trace["link"]["value"]]
    labels = [str(x) for x in trace["node"]["label"]]
    base_colors = [str(x) for x in trace["link"]["color"]]
    node_colors = [str(x) for x in trace["node"]["color"]]

    payload = json.dumps({
        "data": fig_dict["data"],
        "layout": fig_dict["layout"],
        "sources": sources,
        "targets": targets,
        "values": values,
        "labels": labels,
        "baseColors": base_colors,
        "nodeColors": node_colors,
        "ink": T["ink"],
        "muted": T["muted"],
        "cardBg": T["card_bg"],
        "border": T["border"],
        "teal": T["teal"],
        "unit": unit,
        "height": height,
    })

    html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8" />
      <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
      <style>
        html, body {{
          margin: 0; padding: 0; background: transparent;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          overflow: hidden;
        }}
        #wrap {{ position: relative; width: 100%; }}
        #info {{
          display: none;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          margin: 4px 8px 0 8px;
          padding: 8px 14px;
          border-radius: 10px;
          font-size: 13px;
          color: {T["ink"]};
          background: {T["card_bg"]};
          border: 1px solid {T["teal"]};
        }}
        #resetBtn {{
          background: transparent;
          border: 1px solid {T["border"]};
          color: {T["ink"]};
          border-radius: 6px;
          padding: 3px 10px;
          font-size: 12px;
          cursor: pointer;
        }}
        #resetBtn:hover {{ border-color: {T["teal"]}; }}
      </style>
    </head>
    <body>
      <div id="wrap">
        <div id="chart" style="width:100%;height:{height}px;"></div>
        <div id="info"><span id="infoText"></span><button id="resetBtn">Reset</button></div>
      </div>
      <script>
        const cfg = {payload};
        const gd = document.getElementById("chart");
        const info = document.getElementById("info");
        const infoText = document.getElementById("infoText");
        const resetBtn = document.getElementById("resetBtn");

        function withAlpha(rgba, a) {{
          const m = rgba.match(/rgba?\\((\\d+)\\s*,\\s*(\\d+)\\s*,\\s*(\\d+)/);
          if (!m) return rgba;
          return `rgba(${{m[1]}}, ${{m[2]}}, ${{m[3]}}, ${{a}})`;
        }}
        function fmtVal(v) {{
          if (cfg.unit === "INR") {{
            const av = Math.abs(v);
            if (av >= 1e5) return "₹" + (v/1e5).toFixed(2) + " L";
            return "₹" + Math.round(v).toLocaleString("en-IN");
          }}
          return Math.round(v).toLocaleString("en-IN") + " orders";
        }}

        let activeKey = null;

        function resetView() {{
          activeKey = null;
          Plotly.restyle(gd, {{ "link.color": [cfg.baseColors] }});
          info.style.display = "none";
        }}

        resetBtn.addEventListener("click", resetView);

        cfg.layout.height = cfg.height;
        cfg.layout.paper_bgcolor = "rgba(0,0,0,0)";
        cfg.layout.plot_bgcolor = "rgba(0,0,0,0)";

        function traceFullFlow(seedNodes, seedLinks) {{
          const hitLinks = new Set(seedLinks);
          // BFS upstream (sources)
          const upVisited = new Set(seedNodes);
          const upQueue = [...seedNodes];
          while (upQueue.length) {{
            const n = upQueue.shift();
            for (let i = 0; i < cfg.targets.length; i++) {{
              if (cfg.targets[i] === n) {{
                hitLinks.add(i);
                if (!upVisited.has(cfg.sources[i])) {{
                  upVisited.add(cfg.sources[i]);
                  upQueue.push(cfg.sources[i]);
                }}
              }}
            }}
          }}
          // BFS downstream (targets)
          const dnVisited = new Set(seedNodes);
          const dnQueue = [...seedNodes];
          while (dnQueue.length) {{
            const n = dnQueue.shift();
            for (let i = 0; i < cfg.sources.length; i++) {{
              if (cfg.sources[i] === n) {{
                hitLinks.add(i);
                if (!dnVisited.has(cfg.targets[i])) {{
                  dnVisited.add(cfg.targets[i]);
                  dnQueue.push(cfg.targets[i]);
                }}
              }}
            }}
          }}
          return hitLinks;
        }}

        Plotly.newPlot(gd, cfg.data, cfg.layout, {{ displayModeBar: false, responsive: true }}).then(() => {{
          gd.on("plotly_click", (ev) => {{
            if (!ev || !ev.points || !ev.points.length) return;
            const pt = ev.points[0];
            const isLink = (pt.source !== undefined && pt.target !== undefined);
            if (isLink) {{
              const idx = pt.pointNumber;
              const key = "link:" + idx;
              if (activeKey === key) {{ resetView(); return; }}
              activeKey = key;
              // Trace full upstream from link source + full downstream from link target
              const hitLinks = new Set([idx]);
              // keep only upstream of source + downstream of target
              const upOnly = new Set([cfg.sources[idx]]);
              const uq = [cfg.sources[idx]];
              while (uq.length) {{
                const n = uq.shift();
                for (let i = 0; i < cfg.targets.length; i++) {{
                  if (cfg.targets[i] === n) {{
                    hitLinks.add(i);
                    if (!upOnly.has(cfg.sources[i])) {{ upOnly.add(cfg.sources[i]); uq.push(cfg.sources[i]); }}
                  }}
                }}
              }}
              const dnOnly = new Set([cfg.targets[idx]]);
              const dq = [cfg.targets[idx]];
              while (dq.length) {{
                const n = dq.shift();
                for (let i = 0; i < cfg.sources.length; i++) {{
                  if (cfg.sources[i] === n) {{
                    hitLinks.add(i);
                    if (!dnOnly.has(cfg.targets[i])) {{ dnOnly.add(cfg.targets[i]); dq.push(cfg.targets[i]); }}
                  }}
                }}
              }}
              const colors = cfg.baseColors.map((c, i) => hitLinks.has(i) ? withAlpha(c, i === idx ? 0.92 : 0.72) : withAlpha(c, 0.05));
              Plotly.restyle(gd, {{ "link.color": [colors] }});
              infoText.innerHTML = `<b>${{cfg.labels[cfg.sources[idx]]}} → ${{cfg.labels[cfg.targets[idx]]}}</b> &nbsp;·&nbsp; ${{fmtVal(cfg.values[idx])}} (full flow highlighted)`;
              info.style.display = "flex";
            }} else {{
              const nodeIdx = pt.pointNumber;
              const key = "node:" + nodeIdx;
              if (activeKey === key) {{ resetView(); return; }}
              activeKey = key;
              const hitLinks = traceFullFlow([nodeIdx], []);
              let inc = 0, out = 0;
              for (let i = 0; i < cfg.sources.length; i++) {{
                if (cfg.targets[i] === nodeIdx) inc += cfg.values[i];
                if (cfg.sources[i] === nodeIdx) out += cfg.values[i];
              }}
              const colors = cfg.baseColors.map((c, i) => hitLinks.has(i) ? withAlpha(c, 0.80) : withAlpha(c, 0.05));
              Plotly.restyle(gd, {{ "link.color": [colors] }});
              const total = Math.max(inc, out);
              infoText.innerHTML = `<b>${{cfg.labels[nodeIdx]}}</b> &nbsp;·&nbsp; ${{fmtVal(total)}} (full upstream & downstream flow)`;
              info.style.display = "flex";
            }}
          }});
        }});
      </script>
    </body>
    </html>
    """
    components.html(html, height=height + 46, scrolling=False)


def answer_question(q_text, orders_df, exp_users_df):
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
            "Shifted **102,224 UTC timestamps** (`legacy_pos`) by +5h30m to IST and normalized "
            "**102,359 non-standard city spellings** (13 → 4 cities) *before* deduplicating. "
            "Removed **3,702 duplicate `(order_id, status)` rows**, **900 test orders**, and **8,661 cancelled orders**, "
            "and attached **10,005 negative refund rows**. Final: **316,981 delivered orders**."
        )
    if any(w in q for w in ["refund", "return"]):
        if "city" in q or "highest" in q or "worst" in q:
            rc = ni.groupby("city").apply(lambda d: 100 * d["refund"].sum() / d["gmv"].sum(), include_groups=False).sort_values(ascending=False)
            lines = "\n".join(f"- **{c}:** {v:.3f}%" for c, v in rc.items())
            return f"**Night refund rate by city (since launch):**\n{lines}\n\nHighest: **{rc.index[0]}** ({rc.iloc[0]:.3f}%)."
        return (
            f"**Refund rate (since launch):** Night = **{100 * ni['refund'].sum() / ni['gmv'].sum():.3f}%** "
            f"({fmt_inr(ni['refund'].sum())}), Day = **{100 * dy['refund'].sum() / dy['gmv'].sum():.3f}%** ({fmt_inr(dy['refund'].sum())})."
        )
    if any(w in q for w in ["repeat", "loyal", "habit", "incidence"]):
        if "city" in q:
            rc = ni.groupby("city").apply(lambda d: 100 * (d["customer_id"].value_counts() >= 2).mean(), include_groups=False).sort_values(ascending=False)
            return "**Night repeat incidence by city:**\n" + "\n".join(f"- **{c}:** {v:.2f}%" for c, v in rc.items())
        rep = 100 * (ni["customer_id"].value_counts() >= 2).mean()
        return f"**Night repeat incidence:** Of **{ni['customer_id'].nunique():,}** night buyers, **{rep:.2f}%** placed 2+ night orders."
    if any(w in q for w in ["city", "worst", "most negative", "rank", "hyderabad", "gurugram", "bengaluru", "mumbai"]):
        by_c = ni.groupby("city").agg(n=("order_id", "size"), m=("eff_margin", "mean"), p=("eff_margin", "sum")).sort_values("m")
        lines = "\n".join(f"- **{c}:** ₹{r.m:,.2f}/order ({fmt_inr(r.p)} across {int(r.n):,} orders)" for c, r in by_c.iterrows())
        return f"**Night contribution margin by city:**\n{lines}\n\nMost negative: **{by_c.index[0]}**."
    if any(w in q for w in ["experiment", "free delivery", "lift", "novelty", "a/b"]):
        f_n = exp_users_df[exp_users_df["grp"] == "free_delivery"]["night_orders"].mean()
        c_n = exp_users_df[exp_users_df["grp"] == "control"]["night_orders"].mean()
        return (
            f"**Free-delivery experiment (ITT):** **{f_n:.4f}** vs **{c_n:.4f}** night orders/user (**{100*(f_n/c_n-1):+.2f}%**). "
            "No conversion lift (p = 0.377) or AOV lift (+₹0.99, CI [−₹3.98, +₹6.02]); variable CM dropped **−₹12.48/user**; "
            "Week 8 lift was **−0.03% (CI [−0.0063, +0.0063], p = 0.994)**."
        )
    if any(w in q for w in ["halo", "spillover", "cross"]) or ("day" in q and "more" in q):
        f_d = exp_users_df[exp_users_df["grp"] == "free_delivery"]["post_day_orders"]
        c_d = exp_users_df[exp_users_df["grp"] == "control"]["post_day_orders"]
        p = stats.ttest_ind(f_d, c_d, equal_var=False).pvalue
        return (
            f"**Day-order halo:** Free delivery users averaged **{f_d.mean():.4f}** day orders vs **{c_d.mean():.4f}** control "
            f"(diff **{f_d.mean()-c_d.mean():+.4f}**, p = **{p:.3f}**) — not significant."
        )
    if any(w in q for w in ["cfo", "decision", "recommend", "should"]):
        return (
            "**Staged pilot plan:**\n"
            "1. End free delivery (charge ₹25) — Week 8 lift is zero (p = 0.994).\n"
            "2. Monitored continuation in **Bengaluru** (+₹75.4k / 8 wk modeled CM).\n"
            "3. Controlled pause/reduction pilot in **Gurugram & Hyderabad** (~21 vs ~37 break-even/night).\n"
            "4. 2-week **Mumbai** 4→3 store consolidation pilot tracking the 15-min SLA."
        )
    if any(w in q for w in ["margin", "profit", "money", "make", "lose", "losing", "loss", "cm", "unit"]):
        neg_pct = 100.0 * (ni["cm_before_store"] < 0).mean()
        return (
            f"**Modeled CM (since launch):** Night = **₹{night_cm:,.2f}/order** (**{fmt_inr(ni['eff_margin'].sum())}** over 8 weeks). "
            f"Average variable CM before store costs is **+₹{ni['cm_before_store'].mean():,.2f}/order** "
            f"(though **{neg_pct:.1f}%** are negative before store costs). Day = **₹{day_cm:,.2f}/order**."
        )
    if any(w in q_no_ln for w in ["on-time", "on time", "sla", "late", "delay", "minute", "fast"]):
        return (
            f"**On-time %:** Night = **{100*ni['on_time'].mean():.2f}%** (avg **{ni['delivered_minutes'].mean():.2f} min**, 15-min SLA). "
            f"Day = **{100*dy['on_time'].mean():.2f}%** (avg **{dy['delivered_minutes'].mean():.2f} min**, 10-min SLA)."
        )
    if any(w in q for w in ["aov", "basket", "average order"]):
        return f"**AOV:** Night = **₹{ni['gmv'].mean():,.2f}**, Day = **₹{dy['gmv'].mean():,.2f}**."
    return "Ask about **margin/CM**, **worst city**, **city refund rate**, **repeat incidence**, **free delivery**, **daytime halo**, **AOV**, **on-time SLA**, **data quality**, or **CFO plan**."


def render_clickable_kpis(df_slice, T, mode_prefix):
    """6 clickable KPI cards showing Night vs Day context — click any card for blurred modal."""
    ni = df_slice[df_slice["is_night"]]
    dy = df_slice[~df_slice["is_night"]]

    n_cnt, d_cnt = len(ni), len(dy)
    tot_cnt = len(df_slice)
    n_share = 100.0 * n_cnt / max(tot_cnt, 1)
    n_gmv, d_gmv = ni["gmv"].sum(), dy["gmv"].sum()
    n_cm = ni["eff_margin"].mean() if not ni.empty else 0.0
    d_cm = dy["eff_margin"].mean() if not dy.empty else 0.0
    n_rep = 100.0 * (ni["customer_id"].value_counts() >= 2).mean() if not ni.empty else 0.0
    d_rep = 100.0 * (dy["customer_id"].value_counts() >= 2).mean() if not dy.empty else 0.0
    n_ref = 100.0 * ni["refund"].sum() / max(ni["gmv"].sum(), 1e-9) if not ni.empty else 0.0
    d_ref = 100.0 * dy["refund"].sum() / max(dy["gmv"].sum(), 1e-9) if not dy.empty else 0.0
    n_ot = 100.0 * ni["on_time"].mean() if not ni.empty else 0.0
    d_ot = 100.0 * dy["on_time"].mean() if not dy.empty else 0.0

    if mode_prefix == "exec":
        cards = [
            ("orders", "Night Orders", f"{n_cnt:,}", f"{n_share:.1f}% of {tot_cnt:,} total", T["ink"]),
            ("gmv", "Night Gross GMV", fmt_inr(n_gmv), f"vs {fmt_inr(d_gmv)} day", T["ink"]),
            ("cm", "Night CM / Order", f"₹{n_cm:,.2f}", f"vs ₹{d_cm:+,.2f} day", T["val_pos"] if n_cm >= 0 else T["val_neg"]),
            ("repeat", "Repeat (2+ orders)", f"{n_rep:.1f}%", f"vs {d_rep:.1f}% day", T["ink"]),
            ("refund", "Refund Rate", f"{n_ref:.2f}%", f"vs {d_ref:.2f}% day", T["ink"]),
            ("ontime", "On-Time (15m SLA)", f"{n_ot:.1f}%", f"vs {d_ot:.1f}% day (10m)", T["ink"]),
        ]
    else:
        tot_gmv = df_slice["gmv"].sum()
        tot_cm = df_slice["eff_margin"].mean()
        tot_rep = 100.0 * (df_slice["customer_id"].value_counts() >= 2).mean()
        tot_ot = 100.0 * df_slice["on_time"].mean()
        cards = [
            ("orders", "Orders", f"{tot_cnt:,}", f"{n_share:.1f}% night share", T["ink"]),
            ("gmv", "Gross GMV", fmt_inr(tot_gmv), f"Net {fmt_inr(tot_gmv - df_slice['refund'].sum())}", T["ink"]),
            ("aov", "AOV (GMV)", f"₹{df_slice['gmv'].mean():,.2f}", f"Avg disc ₹{df_slice['discount'].mean():.1f}", T["ink"]),
            ("cm", "CM / Order", f"₹{tot_cm:,.2f}", f"Total {fmt_inr(df_slice['eff_margin'].sum())}", T["val_pos"] if tot_cm >= 0 else T["val_neg"]),
            ("repeat", "Repeat Incidence", f"{tot_rep:.2f}%", "2+ orders in slice", T["ink"]),
            ("ontime", "On-Time %", f"{tot_ot:.2f}%", f"Avg {df_slice['delivered_minutes'].mean():.1f} min", T["ink"]),
        ]

    cols = st.columns(6)
    for col, (key, lbl, val, sub, color) in zip(cols, cards):
        with col:
            with st.container(key=f"clk_{mode_prefix}_kpi_{key}"):
                st.markdown(
                    f"""
                    <div class="kpi-card">
                      <div class="kpi-label">{lbl}</div>
                      <div class="kpi-value" style="color:{color};">{val}</div>
                      <div class="kpi-sub">{sub}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(" ", key=f"{mode_prefix}_kpi_{key}", width="stretch"):
                    show_kpi_modal(key, df_slice, T)


def render_drilldown(data, store_weeks_df, weeks_range, T, key_prefix="an"):
    tint = lambda v: T["tint_pos"] if (pd.notna(v) and v >= 0) else (T["tint_neg"] if pd.notna(v) else "")
    city_tbl = summarize(data, "city").sort_values("margin_per_order", ascending=False).reset_index()
    dc1, dc2 = st.columns([1.25, 1.0])
    with dc1:
        st.dataframe(
            city_tbl[["city", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "repeat_rate", "on_time"]].style.format({
                "orders": "{:,.0f}", "net_gmv": "₹{:,.0f}", "aov": "₹{:,.2f}",
                "margin_per_order": "₹{:,.2f}", "total_margin": "₹{:,.0f}",
                "repeat_rate": "{:.2f}%", "on_time": "{:.2f}%",
            }).map(tint, subset=["margin_per_order"]),
            width="stretch", hide_index=True,
        )
    with dc2:
        cs = city_tbl.sort_values("total_margin")
        fig_ct = go.Figure(go.Bar(
            y=cs["city"], x=cs["total_margin"], orientation="h",
            marker_color=[T["coral"] if v < 0 else T["teal"] for v in cs["total_margin"]],
            text=[fmt_inr(v) for v in cs["total_margin"]],
            textposition="outside", textfont=dict(size=12, color=T["ink"]), cliponaxis=False,
        ))
        fig_ct.add_vline(x=0, line_color=T["zero"], line_width=1)
        fig_ct.update_layout(
            title="Total modeled CM in selection",
            xaxis=dict(title="₹", range=padded_range(cs["total_margin"], 0.28, 0.30)),
            yaxis_title="",
        )
        st.plotly_chart(style_fig(fig_ct, T, 260, right=32), width="stretch")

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
            night_cm=("eff_margin", "sum"),
        )
        nc["nights"] = n_nights
        nc["orders_per_night"] = nc["night_orders"] / nc["nights"]
        nc["breakeven"] = np.where(nc["cm_pre"] > 0, 2300.0 / nc["cm_pre"], np.nan)
        nc = nc.reset_index().sort_values("orders_per_night")

        fig_be = go.Figure()
        fig_be.add_trace(go.Bar(
            y=nc["store_id"], x=nc["orders_per_night"], orientation="h",
            name="Actual orders / store-night",
            marker_color=[T["teal"] if p >= 0 else T["coral"] for p in nc["night_cm"]],
            text=[f"{v:.1f}" for v in nc["orders_per_night"]],
            textposition="inside", insidetextfont=dict(size=12, color="#FFFFFF"),
        ))
        fig_be.add_trace(go.Scatter(
            y=nc["store_id"], x=nc["breakeven"], mode="markers",
            name="Break-even orders / night",
            marker=dict(symbol="line-ns-open", size=22, color=T["ink"], line=dict(width=3)),
        ))
        be_max = max(float(nc["orders_per_night"].max()), float(nc["breakeven"].fillna(0).max())) * 1.15
        fig_be.update_layout(
            title=f"{sel_city}: Night orders/night vs break-even",
            xaxis=dict(title="Orders per store-night", range=[0, be_max]), yaxis_title="",
        )
        st.plotly_chart(style_fig(fig_be, T, 295), width="stretch")

    st.dataframe(
        store_tbl[["store_id", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "repeat_rate", "on_time"]].style.format({
            "orders": "{:,.0f}", "net_gmv": "₹{:,.0f}", "aov": "₹{:,.2f}",
            "margin_per_order": "₹{:,.2f}", "total_margin": "₹{:,.0f}",
            "repeat_rate": "{:.2f}%", "on_time": "{:.2f}%",
        }),
        width="stretch", hide_index=True,
    )

    st.divider()
    sel_store = st.selectbox("Pick a store to inspect its hours", sorted(in_city["store_id"].unique()), key=f"{key_prefix}_store")
    hr_store = summarize(in_city[in_city["store_id"] == sel_store], "hour").reset_index()
    s1, s2 = st.columns([1.2, 1.0])
    with s1:
        st.dataframe(
            hr_store[["hour", "orders", "aov", "margin_per_order", "repeat_rate", "on_time", "avg_deliv_min"]].style.format({
                "hour": "{:02d}:00", "orders": "{:,.0f}", "aov": "₹{:,.2f}",
                "margin_per_order": "₹{:,.2f}", "repeat_rate": "{:.2f}%",
                "on_time": "{:.2f}%", "avg_deliv_min": "{:.1f} min",
            }),
            width="stretch", hide_index=True,
        )
    with s2:
        fig_sh = go.Figure(go.Bar(
            x=hr_store["hour"], y=hr_store["margin_per_order"],
            marker_color=[T["coral"] if v < 0 else T["teal"] for v in hr_store["margin_per_order"]],
        ))
        fig_sh.add_hline(y=0, line_color=T["zero"], line_width=1)
        fig_sh.update_layout(title=f"{sel_store}: CM / order by hour", xaxis=dict(title="Hour (IST)", dtick=2), yaxis_title="₹ / order")
        st.plotly_chart(style_fig(fig_sh, T, 310), width="stretch")


# ---------------------------------------------------------------------------
# Load data & Sidebar (Top-left Theme Toggle + Mode Switch + Filters)
# ---------------------------------------------------------------------------
orders, groups, store_weeks, exp_users, q_issues, q_stages = load_data()

with st.sidebar:
    dark_mode = st.toggle("Dark theme", value=False, key="theme_toggle")
    T = get_theme(dark_mode)
    inject_css(T)

    st.markdown("### Zippto Night Owl")
    view_mode = st.radio(
        "Dashboard view",
        ["Executive View", "Analyst Workbench"],
        index=0,
    )
    st.divider()

    st.markdown("#### Filters")
    cities = st.multiselect("City", sorted(orders["city"].unique()), placeholder="All 4 cities")
    bands = st.multiselect("Hour band (IST)", BAND_ORDER, placeholder="All open hours")
    weeks = st.slider("Calendar week (Launch = Wk 9)", 1, 16, (9, 16))
    exp_groups = st.multiselect(
        "Experiment group",
        ["control", "free_delivery"],
        format_func=lambda x: "Control (₹25 fee)" if x == "control" else "Free delivery (₹0 fee)",
        placeholder="Both groups",
    )

    refund_adj = False
    if view_mode == "Analyst Workbench":
        st.divider()
        refund_adj = st.toggle("Adjust CM for refunded goods", value=False)

# Apply active theme & filters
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
    st.warning("No orders match these filters.")
    st.stop()


# ===========================================================================
# MODE A: EXECUTIVE VIEW (DEFAULT)
# ===========================================================================
if view_mode == "Executive View":
    st.markdown(
        """
        <div class="hero-box">
          <div class="hero-pill">Executive Summary</div>
          <div class="hero-title">Should Zippto keep late-night delivery running?</div>
          <div class="hero-sub">
            Not under today's model — nights are <b>−₹6.32 L over 8 weeks (−₹21.52/order)</b> due to free delivery and low store density.
          </div>
          <div class="hero-actions">
            <span class="hero-chip"><b>1.</b> End ₹0 delivery fee</span>
            <span class="hero-chip"><b>2.</b> Pilot pause in Gurugram &amp; Hyderabad</span>
            <span class="hero-chip"><b>3.</b> Continue Bengaluru + 2-wk Mumbai 3-store pilot</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_ov, tab_flow, tab_growth, tab_fd, tab_sim_ex, tab_ask = st.tabs(
        [
            "Day vs Night",
            "Where Money Goes",
            "Growth Signals",
            "Free Delivery Test",
            "What Should We Do?",
            "Q&A",
        ]
    )

    # ---- Exec 1: Day vs Night ----
    with tab_ov:
        render_clickable_kpis(view, T, "exec")
        st.markdown("#### Day vs Night — at a glance")
        day_s = view[~view["is_night"]]
        night_s = view[view["is_night"]]

        if day_s.empty or night_s.empty:
            st.info("Clear the Hour band filter (or pick Week 9+) to compare Day and Night.")
        else:
            d_m, n_m = day_s["eff_margin"].mean(), night_s["eff_margin"].mean()
            d_p, n_p = day_s["eff_margin"].sum(), night_s["eff_margin"].sum()

            col_l, col_r = st.columns(2)
            with col_l:
                fig_m = go.Figure(go.Bar(
                    x=["Day (6 AM–12 AM)", "Night (12 AM–4 AM)"], y=[d_m, n_m],
                    marker_color=[T["teal"], T["coral"] if n_m < 0 else T["teal"]],
                    text=[f"₹{d_m:,.2f}", f"₹{n_m:,.2f}"], textposition="outside",
                    textfont=dict(size=13, color=T["ink"]), cliponaxis=False, width=0.50,
                ))
                fig_m.add_hline(y=0, line_color=T["zero"], line_width=1)
                fig_m.update_layout(title="Modeled CM per order (₹)",
                                    yaxis=dict(range=padded_range([d_m, n_m], 0.24, 0.26)),
                                    xaxis=dict(type="category"))
                st.plotly_chart(style_fig(fig_m, T, 320), width="stretch")

            with col_r:
                fig_p = go.Figure(go.Bar(
                    x=["Day (6 AM–12 AM)", "Night (12 AM–4 AM)"], y=[d_p, n_p],
                    marker_color=[T["teal"], T["coral"] if n_p < 0 else T["teal"]],
                    text=[fmt_inr(d_p), fmt_inr(n_p)], textposition="outside",
                    textfont=dict(size=13, color=T["ink"]), cliponaxis=False, width=0.50,
                ))
                fig_p.add_hline(y=0, line_color=T["zero"], line_width=1)
                fig_p.update_layout(title="Total modeled CM in slice (₹)",
                                    yaxis=dict(range=padded_range([d_p, n_p], 0.24, 0.26)),
                                    xaxis=dict(type="category"))
                st.plotly_chart(style_fig(fig_p, T, 320), width="stretch")

            cmp = pd.DataFrame({
                "Metric": ["Orders", "AOV (GMV)", "Avg delivery wait", "Variable CM before store costs", "Modeled CM after store costs"],
                "Day (6 AM–12 AM)": [f"{len(day_s):,}", f"₹{day_s['gmv'].mean():,.0f}", f"{day_s['delivered_minutes'].mean():.1f} min (10m SLA)", f"₹{day_s['eff_cm_pre'].mean():+,.2f}", f"₹{d_m:+,.2f}"],
                "Night (12 AM–4 AM)": [f"{len(night_s):,}", f"₹{night_s['gmv'].mean():,.0f}", f"{night_s['delivered_minutes'].mean():.1f} min (15m SLA)", f"₹{night_s['eff_cm_pre'].mean():+,.2f}", f"₹{n_m:+,.2f}"],
            })
            render_clean_table(cmp)

            nw = night_s.groupby("week")["eff_margin"].sum().reset_index()
            nw["lbl"] = nw["week"].apply(lambda w: f"Wk {w}")
            fig_nw = go.Figure(go.Bar(
                x=nw["lbl"], y=nw["eff_margin"],
                marker_color=[T["coral"] if v < 0 else T["teal"] for v in nw["eff_margin"]],
                text=[fmt_inr(v) for v in nw["eff_margin"]], textposition="outside",
                textfont=dict(size=11.5, color=T["ink"]), cliponaxis=False,
            ))
            fig_nw.add_hline(y=0, line_color=T["zero"], line_width=1)
            fig_nw.update_layout(title="Weekly modeled night contribution (₹)",
                                 yaxis=dict(range=padded_range(nw["eff_margin"], 0.22, 0.28)),
                                 xaxis=dict(type="category"))
            st.plotly_chart(style_fig(fig_nw, T, 285), width="stretch")

    # ---- Exec 2: Where Money Goes (Click-to-Highlight Sankey) ----
    with tab_flow:
        night_f = view[view["is_night"] & view["since_launch"]]
        if night_f.empty:
            st.info("Select Week 9+ and include `00-04` to view night flows.")
        else:
            sankey_choice = st.radio(
                "Trace:",
                ["Where night orders go", "Goods margin + fee vs costs"],
                horizontal=True,
            )

            if sankey_choice == "Where night orders go":
                fig_sk, sk_tmp = build_orders_sankey(night_f, T, highlight="All flows")
                render_interactive_sankey(fig_sk, T, height=390, unit="orders")

                neg_tot = int((sk_tmp["eff_cm_pre"] < 0).sum())
                neg_free = int(((sk_tmp["eff_cm_pre"] < 0) & (sk_tmp["grp"] == "free_delivery")).sum())
                st.markdown(
                    f"<div class='callout callout-warn'><b>{neg_tot:,} of {len(sk_tmp):,} night orders ({100*neg_tot/len(sk_tmp):.1f}%)</b> "
                    f"are negative <i>before</i> store costs — <b>{100*neg_free/max(neg_tot,1):.0f}% come from free delivery</b>.</div>",
                    unsafe_allow_html=True,
                )
            else:
                render_interactive_sankey(build_cash_sankey(night_f, T), T, height=340, unit="INR")

            st.markdown("#### Modeled night contribution by city")
            by_city = night_f.groupby("city").agg(profit=("eff_margin", "sum"), per_order=("eff_margin", "mean")).sort_values("profit").reset_index()
            fig_cb = go.Figure(go.Bar(
                y=by_city["city"], x=by_city["profit"], orientation="h",
                marker_color=[T["coral"] if v < 0 else T["teal"] for v in by_city["profit"]],
                text=[f"{fmt_inr(p)}  (₹{m:,.2f}/order)" for p, m in zip(by_city["profit"], by_city["per_order"])],
                textposition="outside", textfont=dict(size=12, color=T["ink"]), cliponaxis=False,
            ))
            fig_cb.add_vline(x=0, line_color=T["zero"], line_width=1)
            fig_cb.update_layout(xaxis=dict(title="Modeled night CM after store costs (₹)", range=padded_range(by_city["profit"], 0.40, 0.48)), yaxis_title="")
            st.plotly_chart(style_fig(fig_cb, T, 275, right=40, left=24), width="stretch")

        with st.expander("Explore City → Store → Hour drill-down"):
            render_drilldown(view, store_weeks, weeks, T, key_prefix="ex")

    # ---- Exec 3: Growth Signals (PURE SHAPING FACTORS — NO LECTURING!) ----
    with tab_growth:
        st.markdown("#### What the data reveals about customer behavior & levers")
        ni_sl = orders[orders["is_night"] & orders["since_launch"]].copy()
        dy_sl = orders[~orders["is_night"] & orders["since_launch"]]
        pre_d = orders[~orders["since_launch"]].groupby("customer_id").size()
        post_d = dy_sl.groupby("customer_id").size()
        post_n = ni_sl.groupby("customer_id").size()
        if cities:
            ni_sl = ni_sl[ni_sl["city"].isin(cities)]

        u_hab = pd.DataFrame({"pre_day": pre_d, "post_day": post_d, "post_night": post_n}).fillna(0)
        nb = u_hab[u_hab["post_night"] > 0]
        nnb = u_hab[u_hab["post_night"] == 0]
        nb_inc = 100 * (nb["post_day"] > nb["pre_day"]).mean()
        nb_same = 100 * (nb["post_day"] == nb["pre_day"]).mean()
        nb_dec = 100 * (nb["post_day"] < nb["pre_day"]).mean()
        nnb_inc = 100 * (nnb["post_day"] > nnb["pre_day"]).mean()

        g1, g2 = st.columns(2)
        with g1:
            fig_hab = go.Figure(go.Bar(
                x=["Increased day\norders", "Same day\norders", "Decreased day\norders"],
                y=[nb_inc, nb_same, nb_dec],
                name="Night buyers (n=8,968)",
                marker_color=[T["teal"], T["slate_light"], T["coral"]],
                text=[f"{v:.1f}%" for v in [nb_inc, nb_same, nb_dec]],
                textposition="outside", textfont=dict(size=12, color=T["ink"]), cliponaxis=False, width=0.52,
            ))
            fig_hab.update_layout(
                title=f"Did night buyers increase day orders? ({nb_inc:.1f}% vs {nnb_inc:.1f}% non-night)",
                yaxis=dict(title="% of night buyers", range=[0, 56]), xaxis=dict(type="category"),
            )
            st.plotly_chart(style_fig(fig_hab, T, 315), width="stretch")

        with g2:
            pk = ni_sl.groupby("hour").agg(orders=("order_id", "size"), cm_pre=("eff_cm_pre", "mean")).reset_index()
            pk["share"] = 100 * pk["orders"] / max(len(ni_sl), 1)
            pk["lbl"] = [f"{h:02d}:00–{h+1:02d}:00" for h in pk["hour"]]
            fig_pk = go.Figure(go.Bar(
                x=pk["lbl"], y=pk["share"],
                marker_color=[T["teal"], T["teal_light"], T["slate_light"], T["coral"]],
                text=[f"{s:.1f}% ({o:,})" for s, o in zip(pk["share"], pk["orders"])],
                textposition="outside", textfont=dict(size=11.5, color=T["ink"]), cliponaxis=False, width=0.58,
            ))
            fig_pk.update_layout(
                title="Peak night hours (first 2 hrs carry ~72% of orders)",
                yaxis=dict(title="% of night orders", range=[0, 55]), xaxis=dict(type="category"),
            )
            st.plotly_chart(style_fig(fig_pk, T, 315), width="stretch")

        g3, g4 = st.columns(2)
        with g3:
            ni_sl["bucket"] = pd.cut(ni_sl["gmv"], [0, 250, 500, 750, 10000], labels=["<₹250", "₹250–500", "₹500–750", "₹750+"])
            bk = ni_sl.groupby(["bucket", "grp"], observed=True)["eff_cm_pre"].mean().reset_index()
            bk["Fee"] = np.where(bk["grp"] == "control", "Paid ₹25", "Free ₹0")
            fig_bk = px.bar(
                bk, x="bucket", y="eff_cm_pre", color="Fee", barmode="group",
                color_discrete_map={"Paid ₹25": T["teal"], "Free ₹0": T["coral"]},
                text=bk["eff_cm_pre"].apply(lambda v: f"₹{v:+.0f}"),
                title="Variable CM by basket size (<₹250 Free = 100% negative)",
                labels={"bucket": "Basket size (GMV)", "eff_cm_pre": "Avg variable CM (₹)"},
            )
            fig_bk.update_traces(textposition="outside", cliponaxis=False)
            fig_bk.add_hline(y=0, line_color=T["zero"], line_width=1)
            fig_bk.update_yaxes(range=padded_range(bk["eff_cm_pre"], 0.24, 0.28))
            st.plotly_chart(style_fig(fig_bk, T, 325), width="stretch")

        with g4:
            fq = ni_sl.groupby(["grp", "customer_id"]).size().reset_index(name="n")
            fq["Tier"] = pd.cut(fq["n"], [0, 1, 3, 5, 1000], labels=["1 order", "2–3 orders", "4–5 orders", "6+ orders"])
            fqt = fq.groupby(["Tier", "grp"], observed=True).size().reset_index(name="users")
            fqt["Fee"] = np.where(fqt["grp"] == "control", "Paid ₹25", "Free ₹0")
            fig_fq = px.bar(
                fqt, x="Tier", y="users", color="Fee", barmode="group",
                color_discrete_map={"Paid ₹25": T["teal"], "Free ₹0": T["coral"]},
                text=fqt["users"].apply(lambda v: f"{v:,}"),
                title="Night buyer frequency (Paid ₹25 vs Free ₹0)",
                labels={"Tier": "Orders in 8 weeks", "users": "Customers"},
            )
            fig_fq.update_traces(textposition="outside", cliponaxis=False)
            fig_fq.update_yaxes(range=padded_range(fqt["users"], 0.24, 0.0))
            st.plotly_chart(style_fig(fig_fq, T, 325), width="stretch")

        g5, g6 = st.columns(2)
        with g5:
            # Double-stacking NIGHT15 + Free delivery
            st_df = ni_sl.groupby(["grp", "promo_code"]).agg(
                pct_neg=("eff_cm_pre", lambda s: 100 * (s < 0).mean()),
                cm_pre=("eff_cm_pre", "mean"),
                orders=("order_id", "size"),
            ).reset_index()
            st_df["Combo"] = np.where(st_df["grp"] == "control", "Paid ₹25", "Free ₹0") + " + " + np.where(st_df["promo_code"] == "NONE", "No promo", st_df["promo_code"])
            st_df = st_df.sort_values("pct_neg")
            fig_stk = go.Figure(go.Bar(
                y=st_df["Combo"], x=st_df["pct_neg"], orientation="h",
                marker_color=[T["teal"] if v < 10 else (T["slate_light"] if v < 25 else T["coral"]) for v in st_df["pct_neg"]],
                text=[f"{v:.1f}%  (CM ₹{c:+.0f})" for v, c in zip(st_df["pct_neg"], st_df["cm_pre"])],
                textposition="outside", textfont=dict(size=11.5, color=T["ink"]), cliponaxis=False,
            ))
            fig_stk.update_layout(
                title="Stacking NIGHT15 + Free ₹0: % negative pre-store",
                xaxis=dict(title="% of orders negative before store costs", range=padded_range(st_df["pct_neg"], 0.45, 0.0)),
                yaxis_title="",
            )
            st.plotly_chart(style_fig(fig_stk, T, 305, right=34), width="stretch")

        with g6:
            # Week 1 cohort retention (Paid ₹25 vs Free ₹0)
            ni_c = orders[orders["is_night"] & orders["since_launch"]].copy()
            ni_c["pw"] = ni_c["week"] - 8
            first_w = ni_c.groupby("customer_id")["pw"].min().rename("cohort")
            ni_c = ni_c.merge(first_w, on="customer_id")
            ret_rows = []
            for grp_k, grp_lbl in [("control", "Paid ₹25"), ("free_delivery", "Free ₹0")]:
                sub = ni_c[(ni_c["cohort"] == 1) & (ni_c["grp"] == grp_k)]
                n0 = max(sub["customer_id"].nunique(), 1)
                for w in range(2, 9):
                    ret_rows.append({"Week": f"Wk {w}", "Fee": grp_lbl, "Retention %": 100 * sub[sub["pw"] == w]["customer_id"].nunique() / n0})
            ret_df = pd.DataFrame(ret_rows)
            fig_ret = px.line(
                ret_df, x="Week", y="Retention %", color="Fee", markers=True,
                color_discrete_map={"Paid ₹25": T["teal"], "Free ₹0": T["coral"]},
                title="Week 1 buyers returning (Paid ₹25 finishes higher)",
            )
            fig_ret.update_traces(line_width=2.5, marker_size=7)
            fig_ret.update_yaxes(range=[22, 42])
            st.plotly_chart(style_fig(fig_ret, T, 305), width="stretch")

        st.markdown(
            f"<div class='callout'><b>Day-of-week note:</b> Night demand is flat Mon–Sun (<b>4,076</b> Thu to <b>4,308</b> Wed) — weekend-only operations wouldn't capture a surge.</div>",
            unsafe_allow_html=True,
        )

    # ---- Exec 4: Free Delivery Test (3 BIGGER CLICKABLE CARDS) ----
    with tab_fd:
        q1, q2, q3 = st.columns(3)
        exp_cards = [
            ("conv", "Did it win new night users?", "No", T["ink"], "21.5% vs 21.2% — statistical tie"),
            ("aov", "Did people buy bigger baskets?", "No", T["ink"], "₹475.50 vs ₹474.50 (+₹0.99)"),
            ("cm", "What happened to CM per user?", "−₹12.48", T["val_neg"], "Lower variable CM per assigned user"),
        ]
        for col, (ck, title, val, vcol, note) in zip([q1, q2, q3], exp_cards):
            with col:
                with st.container(key=f"clk_exp_{ck}"):
                    st.markdown(
                        f"""
                        <div class="exec-q-card">
                          <div class="exec-q-title">{title}</div>
                          <div class="exec-q-val" style="color:{vcol};">{val}</div>
                          <p class="exec-q-note">{note}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(" ", key=f"exp_btn_{ck}", width="stretch"):
                        show_exp_modal(ck, exp_users, orders, T)

        st.markdown("#### Weekly lift vanished by Week 8")
        night_exp = orders[(orders["is_night"]) & (orders["week"] >= 9) & (orders["week"].between(*weeks))]
        g_assign = groups.copy()
        if cities:
            night_exp = night_exp[night_exp["city"].isin(cities)]
            g_assign = g_assign[g_assign["city"].isin(cities)]
        if night_exp.empty:
            st.info("Set week slider to include Week 9+.")
        else:
            u_counts = g_assign.groupby("grp")["users"].sum()
            wk_g = night_exp.groupby(["week", "grp"]).size().unstack(fill_value=0)
            if "control" in wk_g.columns and "free_delivery" in wk_g.columns:
                wk_g["lift_pct"] = 100 * ((wk_g["free_delivery"] / u_counts["free_delivery"]) / (wk_g["control"] / u_counts["control"]) - 1)
                wk_g["lbl"] = [f"Wk {w - 8}" for w in wk_g.index]
                fig_nov = go.Figure(go.Bar(
                    x=wk_g["lbl"], y=wk_g["lift_pct"],
                    marker_color=[T["teal"] if v > 0 else T["coral"] for v in wk_g["lift_pct"]],
                    text=[f"{v:+.1f}%" for v in wk_g["lift_pct"]], textposition="outside",
                    textfont=dict(size=12, color=T["ink"]), cliponaxis=False, width=0.56,
                ))
                fig_nov.add_hline(y=0, line_color=T["zero"], line_width=1.2)
                fig_nov.update_layout(yaxis=dict(title="Extra night orders vs ₹25 control (%)", range=padded_range(wk_g["lift_pct"], 0.22, 0.28)), xaxis=dict(type="category"))
                st.plotly_chart(style_fig(fig_nov, T, 340), width="stretch")

        with st.expander("Technical stats (for data reviewers)"):
            st.markdown(
                """
                - **SRM:** 21,098 free vs 20,902 control (`chi-sq p = 0.339`) · **City balance:** `p = 0.492` · **Pre-launch orders:** `p = 0.826` · **GMV:** `p = 0.534`.
                - **8-wk night orders/user (ITT):** `0.7467` vs `0.6501` (**+14.85%**, `p < 0.0001`).
                - **Night AOV (2,000-draw bootstrap):** `₹475.54` vs `₹474.54` (`+₹0.99`, **95% CI `[−₹3.98, +₹6.02]`**).
                - **Novelty decay (clustered OLS):** `treat:week = −0.0034` (`z = −7.52, p < 0.0001`).
                - **Week 8 direct test:** `0.0842` vs `0.0843` (`−0.03%`, **95% CI `[−0.0063, +0.0063]`**, **Welch `p = 0.9940`**).
                - **Daytime halo check:** `+0.0326` day orders/user (`p = 0.275`, CI `[−0.026, +0.091]`).
                """
            )

    # ---- Exec 5: What Should We Do? (Crystal-clear Today vs Proposed) ----
    with tab_sim_ex:
        st.markdown("#### Compare **today's actual model** vs an **estimated scenario**")
        l1, l2, l3 = st.columns([1.15, 1.35, 1.0])
        with l1:
            ex_end_fd = st.toggle("End free delivery (charge ₹25)", value=True)
        with l2:
            ex_cities = st.multiselect("Keep Night Owl open in:", sorted(orders["city"].unique()), default=["Bengaluru", "Mumbai"])
        with l3:
            ex_mum_3 = st.toggle("Mumbai: 4 → 3 night stores", value=True, disabled="Mumbai" not in ex_cities)

        night_all = orders[(orders["is_night"]) & (orders["since_launch"])]
        total_users_city = groups.groupby("city")["users"].sum()
        ctrl_users_city = groups[groups["grp"] == "control"].groupby("city")["users"].sum()
        status_quo_8wk = night_all["eff_margin"].sum()

        proj_cm, proj_ord = 0.0, 0.0
        for c in ex_cities:
            sub = night_all[night_all["city"] == c]
            if ex_end_fd:
                sub_c = sub[sub["grp"] == "control"]
                sc = total_users_city[c] / ctrl_users_city[c]
                p_ord, p_cm_pre = len(sub_c) * sc, sub_c["eff_cm_pre"].sum() * sc
            else:
                p_ord, p_cm_pre = len(sub), sub["eff_cm_pre"].sum()
            n_st = 3 if (c == "Mumbai" and ex_mum_3) else 4
            proj_cm += p_cm_pre - n_st * 56 * 2300.0
            proj_ord += p_ord

        swing = proj_cm - status_quo_8wk
        b1, b_arr, b2 = st.columns([1.0, 0.14, 1.0])
        with b1:
            st.markdown(
                f"""
                <div class="compare-box-bad">
                  <div class="kpi-label">Today's Actual Model (8 wk)</div>
                  <div class="kpi-value" style="font-size:1.75rem;color:{T['val_neg']};">{fmt_inr(status_quo_8wk)}</div>
                  <div class="kpi-sub">16 stores · 4 cities · {len(night_all):,} night orders · {fmt_inr(status_quo_8wk / 8)}/wk</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with b_arr:
            st.markdown("<div class='compare-arrow'>→</div>", unsafe_allow_html=True)
        with b2:
            cls = "compare-box-good" if proj_cm >= 0 else "compare-box-bad"
            col_v = T["val_pos"] if proj_cm >= 0 else T["val_neg"]
            st.markdown(
                f"""
                <div class="{cls}">
                  <div class="kpi-label">Estimated Scenario (8 wk)</div>
                  <div class="kpi-value" style="font-size:1.75rem;color:{col_v};">{fmt_inr(proj_cm)}</div>
                  <div class="kpi-sub">{proj_ord:,.0f} est. orders · {fmt_inr(proj_cm / 8)}/wk · <b>+{fmt_inr(swing)} improvement</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        fig_sc = go.Figure(go.Bar(
            x=["Today (Actual, 8 wk)", "Estimated Scenario (8 wk)"],
            y=[status_quo_8wk, proj_cm],
            marker_color=[T["coral"], T["teal"] if proj_cm >= 0 else T["coral"]],
            text=[fmt_inr(status_quo_8wk), fmt_inr(proj_cm)],
            textposition="outside", textfont=dict(size=13, color=T["ink"]), cliponaxis=False, width=0.45,
        ))
        fig_sc.add_hline(y=0, line_color=T["zero"], line_width=1.2)
        fig_sc.update_layout(title="8-week modeled contribution comparison (₹)", yaxis=dict(range=padded_range([status_quo_8wk, proj_cm], 0.28, 0.28)), xaxis=dict(type="category"))
        st.plotly_chart(style_fig(fig_sc, T, 310), width="stretch")

    # ---- Exec 6: Redesigned Q&A tab ----
    with tab_ask:
        if "exec_chat" not in st.session_state:
            st.session_state.exec_chat = []

        st.markdown(
            """
            <div class="qa-hero">
              <div class="qa-hero-title">Ask anything about Zippto Night Owl</div>
              <div class="qa-hero-sub">Instant answers backed by the cleaned 316,981-order dataset</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        starters = [
            ("MARGIN", "Are late-night orders losing money?"),
            ("REFUNDS", "Which city has the highest refund rate?"),
            ("EXPERIMENT", "Did free delivery work?"),
            ("DECISION", "What should the CFO do?"),
        ]
        r1 = st.columns(2)
        r2 = st.columns(2)
        for col, (tag, sq) in zip(r1 + r2, starters):
            with col:
                with st.container(key=f"clk_qa_{tag}"):
                    st.markdown(
                        f"""
                        <div class="qa-starter">
                          <div class="qa-tag">{tag}</div>
                          <p class="qa-qtext">{sq}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(" ", key=f"ex_qa_{tag}", width="stretch"):
                        st.session_state.exec_chat.append(("user", sq))
                        st.session_state.exec_chat.append(("assistant", answer_question(sq, orders, exp_users)))

        if st.session_state.exec_chat:
            st.markdown("")
            _, clr_col = st.columns([5, 1])
            if clr_col.button("Clear chat", key="ex_qa_clear", width="stretch"):
                st.session_state.exec_chat = []
                st.rerun()
            for role, msg in st.session_state.exec_chat:
                with st.chat_message(role):
                    st.markdown(msg)

        typed_q = st.chat_input("Type your own question (margin, cities, refunds, repeat, free delivery, AOV)...")
        if typed_q:
            st.session_state.exec_chat.append(("user", typed_q))
            st.session_state.exec_chat.append(("assistant", answer_question(typed_q, orders, exp_users)))
            st.rerun()


# ===========================================================================
# MODE B: ANALYST WORKBENCH
# ===========================================================================
else:
    margin_note = "refund-adjusted CM" if refund_adj else "cost_sheet.json CM"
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
          <div class="hero-title" style="font-size:1.40rem;">Zippto Night Owl — Unit Economics &amp; Experiment</div>
          <div class="hero-sub" style="font-size:0.88rem;">
            <b>{" · ".join(scope_bits)}</b> &nbsp;|&nbsp; Store rent: ₹2,300/night &nbsp;|&nbsp; {margin_note}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_clickable_kpis(view, T, "an")

    tab_overview, tab_econ, tab_drill, tab_exp, tab_sim, tab_qa = st.tabs(
        ["Overview", "Unit Economics", "Drill-Down", "Experiment", "Simulator & Forecast", "Ask & Data Quality"]
    )
    tint = lambda v: T["tint_pos"] if (pd.notna(v) and v >= 0) else (T["tint_neg"] if pd.notna(v) else "")

    with tab_overview:
        c1, c2 = st.columns([1.05, 1.15])
        with c1:
            st.subheader("CM per order by hour band")
            band_df = summarize(view, "hour_band").reindex([b for b in BAND_ORDER if b in view["hour_band"].unique()]).reset_index()
            band_df["band_label"] = band_df["hour_band"].str.replace("-", "–", regex=False)
            fig_band = go.Figure(go.Bar(
                x=band_df["band_label"], y=band_df["margin_per_order"],
                marker_color=[T["coral"] if v < 0 else T["teal"] for v in band_df["margin_per_order"]],
                text=[f"₹{v:,.2f}" for v in band_df["margin_per_order"]],
                textposition="outside", textfont=dict(size=12, color=T["ink"]), cliponaxis=False,
            ))
            fig_band.add_hline(y=0, line_color=T["zero"], line_width=1)
            fig_band.update_layout(yaxis=dict(title="₹ per order", range=padded_range(band_df["margin_per_order"], 0.22, 0.26)), xaxis=dict(title="Hour band (IST)", type="category"))
            st.plotly_chart(style_fig(fig_band, T, 320), width="stretch")

        with c2:
            st.subheader("By hour band")
            tbl = band_df[["hour_band", "orders", "gmv", "aov", "margin_per_order", "repeat_rate", "on_time", "refund_rate"]].copy()
            tbl.columns = ["Hour band", "Orders", "GMV (₹)", "AOV (₹)", "CM / order (₹)", "Repeat %", "On-time %", "Refund %"]
            st.dataframe(
                tbl.style.format({
                    "Orders": "{:,.0f}", "GMV (₹)": "₹{:,.0f}", "AOV (₹)": "₹{:,.2f}",
                    "CM / order (₹)": "₹{:,.2f}", "Repeat %": "{:.2f}%", "On-time %": "{:.2f}%", "Refund %": "{:.2f}%",
                }).map(tint, subset=["CM / order (₹)"]),
                width="stretch", hide_index=True,
            )

        weekly_all = summarize(view, "week").reset_index()
        w1, w2 = st.columns(2)
        with w1:
            nd = view.groupby(["week", "is_night"]).size().reset_index(name="orders")
            nd["Shift"] = np.where(nd["is_night"], "Night (00–04)", "Day (04–24)")
            fig_nd = px.bar(
                nd, x="week", y="orders", color="Shift",
                color_discrete_map={"Night (00–04)": T["coral"], "Day (04–24)": T["teal"]},
                title="Weekly Night vs Day orders", barmode="stack",
            )
            if weeks[0] <= 9 <= weeks[1]:
                fig_nd.add_vline(x=8.5, line_dash="dash", line_color=T["slate_light"], annotation_text="Launch", annotation_position="top right")
            st.plotly_chart(style_fig(fig_nd, T, 320), width="stretch")
        with w2:
            fig_wm = px.line(weekly_all, x="week", y="margin_per_order", markers=True, title="Weekly CM per order (₹)")
            fig_wm.update_traces(line_color=T["teal"], line_width=2.5, marker_size=7)
            fig_wm.add_hline(y=0, line_color=T["coral"], line_dash="dot", line_width=1.2)
            fig_wm.update_yaxes(range=padded_range(weekly_all["margin_per_order"], 0.18, 0.20))
            if weeks[0] <= 9 <= weeks[1]:
                fig_wm.add_vline(x=9, line_dash="dash", line_color=T["slate_light"], annotation_text="Launch", annotation_position="top right")
            st.plotly_chart(style_fig(fig_wm, T, 320), width="stretch")

    with tab_econ:
        e1, e2 = st.columns([1.1, 1.0])
        with e1:
            st.subheader("Per-order buildup (waterfall)")
            avg_goods_gm = 0.22 * (view["gmv"] - view["discount"]).mean()
            avg_fee, avg_rider, avg_pkg, avg_store = view["delivery_fee"].mean(), view["rider_cost"].mean(), view["packaging"].mean(), view["store_cost_alloc"].mean()
            labels, vals, measures = ["Goods\nmargin", "Delivery\nfee", "Rider\ncost", "Packaging"], [avg_goods_gm, avg_fee, -avg_rider, -avg_pkg], ["relative"] * 4
            if avg_store > 0:
                labels.append("Store\ncost"); vals.append(-avg_store); measures.append("relative")
            if refund_adj:
                labels.append("Refund\nadj"); vals.append(-0.22 * view["refund"].mean()); measures.append("relative")
            labels.append("CM /\norder"); vals.append(sum(vals)); measures.append("total")
            fig_wf = go.Figure(go.Waterfall(
                orientation="v", measure=measures, x=labels, y=vals,
                text=[f"₹{v:+,.1f}" if m == "relative" else f"₹{v:,.2f}" for v, m in zip(vals, measures)],
                textposition="outside", textfont=dict(size=11.5, color=T["ink"]), cliponaxis=False,
                increasing={"marker": {"color": T["teal"]}}, decreasing={"marker": {"color": T["coral"]}},
                totals={"marker": {"color": T["indigo"] if vals[-1] >= 0 else "#EF4444"}},
                connector={"line": {"color": T["border"], "width": 1}},
            ))
            running = list(np.cumsum(vals[:-1])) + [0.0, vals[-1]]
            fig_wf.update_layout(yaxis=dict(title="₹ per order", range=padded_range(running, 0.26, 0.26)))
            st.plotly_chart(style_fig(fig_wf, T, 375), width="stretch")

        with e2:
            st.subheader("City × hour band CM (₹/order)")
            hm = view.pivot_table(index="city", columns="hour_band", values="eff_margin", aggfunc="mean")
            hm = hm[[b for b in BAND_ORDER if b in hm.columns]]
            hm.columns = [f"{b.replace('-', '–')} IST" for b in hm.columns]
            fig_hm = px.imshow(hm, text_auto=".2f", aspect="auto", color_continuous_scale=T["hm_scale"], color_continuous_midpoint=0, labels=dict(x="Hour band (IST)", y="City", color="₹/order"))
            fig_hm.update_traces(xgap=3, ygap=3, textfont=dict(size=12))
            fig_hm.update_xaxes(type="category"); fig_hm.update_yaxes(type="category")
            st.plotly_chart(style_fig(fig_hm, T, 375), width="stretch")

        hr = view.groupby("hour").agg(orders=("order_id", "size"), cm_per_order=("eff_margin", "mean")).reset_index()
        h1, h2 = st.columns(2)
        with h1:
            fig_hr_o = go.Figure(go.Bar(x=hr["hour"], y=hr["orders"], marker_color=[T["coral"] if h < 4 else T["teal"] for h in hr["hour"]]))
            fig_hr_o.update_layout(title="Orders by hour", xaxis=dict(title="Hour (IST)", dtick=2), yaxis_title="Orders")
            st.plotly_chart(style_fig(fig_hr_o, T, 290), width="stretch")
        with h2:
            fig_hr_m = go.Figure(go.Bar(x=hr["hour"], y=hr["cm_per_order"], marker_color=[T["coral"] if v < 0 else T["teal"] for v in hr["cm_per_order"]]))
            fig_hr_m.add_hline(y=0, line_color=T["zero"], line_width=1)
            fig_hr_m.update_layout(title="CM / order by hour", xaxis=dict(title="Hour (IST)", dtick=2), yaxis_title="₹ / order")
            st.plotly_chart(style_fig(fig_hr_m, T, 290), width="stretch")

        st.subheader("Promo code impact")
        promo_agg = view.assign(Shift=np.where(view["is_night"], "Night (00–04)", "Day (04–24)")).groupby(["Shift", "promo_code"]).agg(
            orders=("order_id", "size"), aov=("gmv", "mean"), avg_discount=("discount", "mean"),
            cm_pre_store=("eff_cm_pre", "mean"), cm_per_order=("eff_margin", "mean"),
        ).reset_index()
        st.dataframe(promo_agg.style.format({"orders": "{:,.0f}", "aov": "₹{:,.2f}", "avg_discount": "₹{:,.2f}", "cm_pre_store": "₹{:,.2f}", "cm_per_order": "₹{:,.2f}"}), width="stretch", hide_index=True)

    with tab_drill:
        render_drilldown(view, store_weeks, weeks, T, key_prefix="an")

    with tab_exp:
        eu = exp_users.copy()
        g_assign = groups.copy()
        if cities:
            eu = eu[eu["city"].isin(cities)]
            g_assign = g_assign[g_assign["city"].isin(cities)]
        free_u, ctrl_u = eu[eu["grp"] == "free_delivery"], eu[eu["grp"] == "control"]
        srm_p = stats.chisquare([len(free_u), len(ctrl_u)]).pvalue
        pre_ord_p = stats.ttest_ind(free_u["pre_orders"], ctrl_u["pre_orders"], equal_var=False).pvalue
        pre_gmv_p = stats.ttest_ind(free_u["pre_gmv"], ctrl_u["pre_gmv"], equal_var=False).pvalue

        rc = st.columns(4)
        rc[0].metric("Assigned users", f"{len(eu):,}", f"{len(free_u):,} vs {len(ctrl_u):,}", delta_color="off")
        rc[1].metric("SRM (p)", f"{srm_p:.3f}", "Balanced ✓" if srm_p > 0.05 else "Check!", delta_color="off")
        rc[2].metric("Pre orders (p)", f"{pre_ord_p:.3f}", "Balanced ✓" if pre_ord_p > 0.05 else "Check!", delta_color="off")
        rc[3].metric("Pre GMV (p)", f"{pre_gmv_p:.3f}", "Balanced ✓" if pre_gmv_p > 0.05 else "Check!", delta_color="off")

        eu["converted"] = (eu["night_orders"] > 0).astype(int)
        eu["night_margin_eff"] = eu["night_cm_ref_adj"] if refund_adj else eu["night_cm_pre_store"]
        free_u, ctrl_u = eu[eu["grp"] == "free_delivery"], eu[eu["grp"] == "control"]
        rows = []
        for col, label, scale in [
            ("converted", "Night conversion (%)", 100),
            ("night_orders", "Night orders / user", 1),
            ("night_margin_eff", "Night variable CM / user (₹)", 1),
            ("post_day_orders", "Day orders / user (halo)", 1),
            ("post_day_gmv", "Day GMV / user (₹)", 1),
        ]:
            a, b = free_u[col] * scale, ctrl_u[col] * scale
            diff = a.mean() - b.mean()
            se = np.sqrt(a.var() / len(a) + b.var() / len(b))
            p_val = stats.ttest_ind(a, b, equal_var=False).pvalue
            rows.append({"Metric": label, "Control (₹25)": b.mean(), "Free (₹0)": a.mean(), "Diff": diff,
                         "Lift %": 100 * (a.mean() / b.mean() - 1) if b.mean() else np.nan,
                         "95% CI": f"[{diff-1.96*se:+.3f}, {diff+1.96*se:+.3f}]", "p-value": p_val})
        aov_c = ctrl_u["night_gmv"].sum() / max(ctrl_u["night_orders"].sum(), 1)
        aov_f = free_u["night_gmv"].sum() / max(free_u["night_orders"].sum(), 1)
        rows.append({"Metric": "Night AOV (₹, bootstrap)", "Control (₹25)": aov_c, "Free (₹0)": aov_f,
                     "Diff": aov_f - aov_c, "Lift %": 100 * (aov_f / aov_c - 1),
                     "95% CI": "[−3.98, +6.02]", "p-value": np.nan})
        st.dataframe(pd.DataFrame(rows).style.format({
            "Control (₹25)": "{:.4f}", "Free (₹0)": "{:.4f}", "Diff": "{:+.4f}", "Lift %": "{:+.2f}%",
            "p-value": lambda v: "—" if pd.isna(v) else ("<0.0001" if v < 0.0001 else f"{v:.4f}"),
        }), width="stretch", hide_index=True)

        night_exp = orders[(orders["is_night"]) & (orders["week"] >= 9) & (orders["week"].between(*weeks))]
        if cities:
            night_exp = night_exp[night_exp["city"].isin(cities)]
        if not night_exp.empty:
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
                    fig_nv.add_trace(go.Scatter(x=wk_g["post_week"], y=wk_g["free_delivery"], mode="lines+markers", name="Free (₹0)", line=dict(color=T["teal"], width=2.5)))
                if "control" in wk_g.columns:
                    fig_nv.add_trace(go.Scatter(x=wk_g["post_week"], y=wk_g["control"], mode="lines+markers", name="Control (₹25)", line=dict(color=T["indigo"], width=2.5)))
                fig_nv.update_layout(title="Night orders / user by week", xaxis=dict(title="Weeks since launch", dtick=1), yaxis_title="Orders / user")
                st.plotly_chart(style_fig(fig_nv, T, 320), width="stretch")
            with n2:
                if "control" in wk_g.columns and "free_delivery" in wk_g.columns:
                    wk_g["lift_pct"] = 100 * (wk_g["free_delivery"] / wk_g["control"] - 1)
                    fig_lf = go.Figure(go.Bar(
                        x=wk_g["post_week"], y=wk_g["lift_pct"],
                        marker_color=[T["teal"] if v >= 0 else T["coral"] for v in wk_g["lift_pct"]],
                        text=[f"{v:+.1f}%" for v in wk_g["lift_pct"]], textposition="outside",
                        textfont=dict(size=11.5, color=T["ink"]), cliponaxis=False,
                    ))
                    fig_lf.add_hline(y=0, line_color=T["zero"], line_width=1)
                    fig_lf.update_layout(title="Weekly lift vs control (%)", xaxis=dict(title="Weeks since launch", dtick=1), yaxis=dict(title="Lift (%)", range=padded_range(wk_g["lift_pct"], 0.22, 0.28)))
                    st.plotly_chart(style_fig(fig_lf, T, 335), width="stretch")

    with tab_sim:
        sc1, sc2, sc3 = st.columns([1.2, 1.1, 1.0])
        with sc1:
            sim_cities = st.multiselect("Cities running Night Owl", sorted(orders["city"].unique()), default=sorted(orders["city"].unique()))
        with sc2:
            end_free_deliv = st.toggle("End free delivery (₹25 fee)", value=True)
            stores_per_city = st.slider("Night stores open per city", 1, 4, 4)
        with sc3:
            store_cost_input = st.number_input("Store cost / store-night (₹)", 500, 5000, 2300, 100)

        night_all = orders[(orders["is_night"]) & (orders["since_launch"])]
        total_users_city = groups.groupby("city")["users"].sum()
        ctrl_users_city = groups[groups["grp"] == "control"].groupby("city")["users"].sum()
        sim_rows = []
        for city in sim_cities:
            sub = night_all[night_all["city"] == city]
            if end_free_deliv:
                sub_c = sub[sub["grp"] == "control"]
                sc = total_users_city[city] / ctrl_users_city[city]
                proj_o, cm_pre_u, proj_cm_pre = len(sub_c) * sc, sub_c["eff_cm_pre"].mean(), sub_c["eff_cm_pre"].sum() * sc
            else:
                proj_o, cm_pre_u, proj_cm_pre = len(sub), sub["eff_cm_pre"].mean(), sub["eff_cm_pre"].sum()
            fixed_c = stores_per_city * 56 * store_cost_input
            cm_8wk = proj_cm_pre - fixed_c
            sim_rows.append({
                "City": city, "Stores": stores_per_city, "Est. orders (8 wk)": proj_o,
                "Orders / store-night": proj_o / (stores_per_city * 56), "CM pre-store (₹)": cm_pre_u,
                "Break-even / night": store_cost_input / cm_pre_u if cm_pre_u > 0 else np.nan,
                "Store cost (₹)": fixed_c, "Modeled CM 8 wk (₹)": cm_8wk, "Weekly CM (₹)": cm_8wk / 8,
            })
        if sim_rows:
            sim_df = pd.DataFrame(sim_rows).sort_values("Modeled CM 8 wk (₹)", ascending=False)
            tot_cm = sim_df["Modeled CM 8 wk (₹)"].sum()
            tot_o = sim_df["Est. orders (8 wk)"].sum()
            sk = st.columns(4)
            sk[0].metric("Modeled 8-wk CM", fmt_inr(tot_cm), f"vs {fmt_inr(night_all['eff_margin'].sum())} today", delta_color="normal" if tot_cm >= night_all["eff_margin"].sum() else "inverse")
            sk[1].metric("Weekly CM", fmt_inr(tot_cm / 8))
            sk[2].metric("Est. orders (8 wk)", f"{tot_o:,.0f}")
            sk[3].metric("CM / order", f"₹{tot_cm / max(tot_o, 1):,.2f}")
            st.dataframe(sim_df.style.format({
                "Est. orders (8 wk)": "{:,.0f}", "Orders / store-night": "{:.1f}", "CM pre-store (₹)": "₹{:,.2f}",
                "Break-even / night": "{:.1f}", "Store cost (₹)": "₹{:,.0f}", "Modeled CM 8 wk (₹)": "₹{:,.0f}", "Weekly CM (₹)": "₹{:,.0f}",
            }).map(tint, subset=["Modeled CM 8 wk (₹)"]), width="stretch", hide_index=True)

        st.divider()
        st.subheader("4-week night demand forecast")
        wk_hist = orders[(orders["is_night"]) & (orders["since_launch"])].groupby("week").size().reset_index(name="orders")
        wk_hist["post_week"] = wk_hist["week"] - 8
        x, y = wk_hist["post_week"].to_numpy(), wk_hist["orders"].to_numpy()
        slope, intercept, r_val, _, _ = stats.linregress(x, y)
        fx = np.array([9, 10, 11, 12])
        fy = intercept + slope * fx
        resid_se = np.sqrt(np.sum((y - (intercept + slope * x)) ** 2) / (len(x) - 2))
        pi_h = stats.t.ppf(0.975, len(x) - 2) * resid_se * np.sqrt(1 + 1 / len(x) + (fx - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="Actual", line=dict(color=T["indigo"], width=2.5)))
        fig_fc.add_trace(go.Scatter(x=np.concatenate([x, fx]), y=intercept + slope * np.concatenate([x, fx]), mode="lines", name=f"Trend ({slope:+.1f}/wk, R²={r_val**2:.2f})", line=dict(color=T["coral"], dash="dash", width=2)))
        fig_fc.add_trace(go.Scatter(x=np.concatenate([fx, fx[::-1]]), y=np.concatenate([fy + pi_h, (fy - pi_h)[::-1]]), fill="toself", fillcolor="rgba(251,146,60,0.16)", line=dict(color="rgba(0,0,0,0)"), name="95% PI"))
        fig_fc.add_hline(y=y[-4:].mean(), line_dash="dot", line_color=T["teal"], annotation_text=f"Wks 5–8 avg ({y[-4:].mean():,.0f}/wk)")
        fig_fc.update_layout(xaxis=dict(title="Weeks since launch", dtick=1), yaxis_title="Weekly night orders")
        st.plotly_chart(style_fig(fig_fc, T, 320), width="stretch")

    with tab_qa:
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        aq_cols = st.columns(4)
        for col, sq in zip(aq_cols, ["Are late-night orders losing money?", "Which city has the highest refund rate?", "Did free delivery work?", "What should the CFO do?"]):
            if col.button(sq, key=f"an_q_{sq}", width="stretch"):
                st.session_state.chat_history.append(("user", sq))
                st.session_state.chat_history.append(("assistant", answer_question(sq, orders, exp_users)))
        prompt = st.chat_input("Ask a question about Zippto Night Owl...")
        if prompt:
            st.session_state.chat_history.append(("user", prompt))
            st.session_state.chat_history.append(("assistant", answer_question(prompt, orders, exp_users)))
            st.rerun()
        for role, msg in st.session_state.chat_history:
            with st.chat_message(role):
                st.markdown(msg)

        st.divider()
        st.subheader("Data quality audit trail (M1)")
        qa1, qa2 = st.columns([1.4, 0.8])
        with qa1:
            st.dataframe(q_issues.style.format({"rows_affected": "{:,.0f}"}), width="stretch", hide_index=True)
        with qa2:
            st.dataframe(q_stages.style.format({"total_rows": "{:,.0f}"}), width="stretch", hide_index=True)
