from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    df = pd.read_parquet(Path(__file__).parent / "app_data" / "orders.parquet")
    df["hour_band"] = pd.cut(df.hour, [0, 4, 12, 18, 24], right=False,
                             labels=["00-04", "04-12", "12-18", "18-24"]).astype(str)
    return df


df = load()

# ---------- Filters ----------
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df.city.unique()), placeholder="All cities")
bands = st.sidebar.multiselect("Hour band (IST)", ["00-04", "04-12", "12-18", "18-24"], placeholder="All hours")
weeks = st.sidebar.slider("Week (night launch = week 9)", 1, 16, (9, 16))
groups = st.sidebar.multiselect("Experiment group", ["control", "free_delivery"], placeholder="Both groups")

view = df[df.week.between(*weeks)]
if cities:
    view = view[view.city.isin(cities)]
if bands:
    view = view[view.hour_band.isin(bands)]
if groups:
    view = view[view.grp.isin(groups)]


def summary(data, by):
    """The six dashboard measures for each value of `by`."""
    t = data.groupby(by).agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                             margin_per_order=("margin", "mean"), on_time=("on_time", "mean"))
    per_customer = data.groupby([by, "customer_id"]).size()
    t["repeat_rate"] = (per_customer >= 2).groupby(level=0).mean()
    t["on_time"] *= 100
    t["repeat_rate"] *= 100
    return t.round(2)


st.title("Zippto Night Owl: do late-night orders make money?")
st.caption("Cleaned, delivered orders. Margin includes rider, packaging and night store cost.")

if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------- Headline numbers ----------
k = st.columns(6)
k[0].metric("Orders", f"{len(view):,}")
k[1].metric("GMV", f"₹{view.gmv.sum() / 1e7:.2f} cr")
k[2].metric("AOV", f"₹{view.gmv.mean():.2f}")
k[3].metric("Margin / order", f"₹{view.margin.mean():.2f}")
k[4].metric("Repeat rate", f"{(view.customer_id.value_counts() >= 2).mean():.2%}")
k[5].metric("On time", f"{view.on_time.mean():.2%}")
st.caption("Repeat rate = share of customers in this selection with 2 or more orders. "
           "Night orders are promised in 15 minutes, day orders in 10.")

st.subheader("By hour band")
st.dataframe(summary(view, "hour_band"))

st.subheader("Weekly trend")
weekly = summary(view, "week")
left, right = st.columns(2)
left.markdown("**Orders**")
left.line_chart(weekly.orders)
right.markdown("**Margin per order (₹)**")
right.line_chart(weekly.margin_per_order)

st.subheader("Experiment: orders per assigned user, by week (follows the filters)")
users = pd.read_csv(Path(__file__).parent / "app_data" / "groups.csv").set_index("grp").users
per_user = view.groupby(["week", "grp"]).size().unstack() / users
st.line_chart(per_user)

# ---------- Drill-down ----------
st.subheader("Drill down: city → store → hour")
st.dataframe(summary(view, "city"))
city = st.selectbox("Pick a city to see its stores", sorted(view.city.unique()))
in_city = view[view.city == city]
st.dataframe(summary(in_city, "store_id"))
store = st.selectbox("Pick a store to see its hours", sorted(in_city.store_id.unique()))
st.dataframe(summary(in_city[in_city.store_id == store], "hour"))
