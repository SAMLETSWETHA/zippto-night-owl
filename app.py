import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")

@st.cache_data
def load():
    f = pd.read_parquet("data/fact.parquet")
    sn = pd.read_parquet("data/store_nights.parquet")
    f["hour_band"] = pd.cut(f.hr, [0, 4, 8, 12, 16, 20, 24], right=False,
                            labels=["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]).astype(str)
    return f, sn

f, sn = load()
RED, GREEN, AMBER = "#FF6B6B", "#3DDC97", "#F2B84B"

def show(fig, title, height=340):
    fig.update_layout(title=title, height=height, margin=dict(l=10, r=10, t=50, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    st.plotly_chart(fig)

def signed_bar(x, y, title):
    """Green bar = makes money, red bar = loses money."""
    show(go.Figure(go.Bar(x=list(x), y=list(y), marker_color=[GREEN if v >= 0 else RED for v in y],
                          text=[f"₹{v:.0f}" for v in y], textposition="outside")), title)

st.title("🌙 Zippto Night Owl")
night = f[f.since_launch & f.is_night]
day = f[f.since_launch & ~f.is_night]
st.error(f"#### Night orders lose ₹{-night.margin.mean():.2f} each. Day orders earn ₹{day.margin.mean():.2f}.\n"
         f"Since launch, nights have lost ₹{-night.margin.sum()/1e5:.1f} lakh. "
         "End free delivery, keep Bengaluru and Mumbai, and test fewer night stores in Gurugram and Hyderabad.")
st.caption("Headline covers the whole launch period. Everything below follows the filters. All times IST.")
s = st.sidebar
s.header("Filters")
cities = s.multiselect("City", sorted(f.city.unique()), sorted(f.city.unique()))
bands = s.multiselect("Hour band", sorted(f.hour_band.unique()), sorted(f.hour_band.unique()))
weeks = s.slider("Week (launch = week 9)", 1, 16, (9, 16))
groups = s.multiselect("Experiment group", ["control", "free_delivery"], ["control", "free_delivery"])

d = f[f.city.isin(cities) & f.hour_band.isin(bands) & f.week.between(*weeks) & f.experiment_group.isin(groups)]
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

def summary(x, by):
    g = x.groupby(by)
    out = g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    per_customer = x.groupby([by, "customer_id"]).size()
    out["repeat_rate_pct"] = per_customer.ge(2).groupby(level=0).mean() * 100
    out["on_time_pct"] *= 100
    return out.round(2).reset_index()

repeat = d.customer_id.value_counts().ge(2).mean() * 100
cards = [("Orders", f"{len(d):,}"), ("GMV", f"₹{d.gmv.sum()/1e7:.2f} cr"), ("Average order", f"₹{d.gmv.mean():.0f}"),
         ("Margin per order", f"₹{d.margin.mean():.2f}"), ("Repeat rate", f"{repeat:.1f}%"), ("On-time", f"{d.on_time.mean()*100:.1f}%")]
for col, (label, value) in zip(st.columns(3) + st.columns(3), cards):
    col.metric(label, value, border=True)

t0, t1, t2, t3, t4 = st.tabs(["Night vs Day", "Overview", "Drill-down", "Experiment", "Forecast"])
with t0:
    st.caption("Whole launch period. Sidebar filters do not apply here.")
    def facts(x):
        return [f"₹{x.gmv.mean():.0f}", f"₹{x.margin.mean():.2f}", f"{x.on_time.mean()*100:.1f}%",
                f"{x.refund.sum()/x.gmv.sum()*100:.2f}%"]
    names = ["Average order value", "Margin per order", "On-time delivery", "Refund rate"]
    for col, title, data in zip(st.columns(2), ["🌙 Night (00:00 to 04:00)", "☀️ Day (all other hours)"], [night, day]):
        with col.container(border=True):
            st.subheader(title)
            for name, value in zip(names, facts(data)):
                st.metric(name, value)

    st.subheader("What to do in each city")
    margins = night.groupby("city").margin.mean().sort_values(ascending=False)
    signed_bar(margins.index, margins.values, "Night margin per order, current (₹)")
    plan = {"Bengaluru": "Keep nights and charge the ₹25 fee", "Mumbai": "Keep nights and charge the ₹25 fee",
            "Gurugram": "Test 2 night stores instead of 4; close if it does not break even",
            "Hyderabad": "Test 2 night stores instead of 4; close if it does not break even"}
    st.dataframe(pd.DataFrame({"City": margins.index, "Night margin per order (₹)": margins.round(2).values,
                               "Action": [plan[c] for c in margins.index]}), hide_index=True)

with t1:
    hourly = d.groupby("hr").margin.mean()
    signed_bar(hourly.index, hourly.values, "Margin per order by hour of day (₹)")
    a, b = st.columns(2)
    with a:
        by_city = d.groupby("city").margin.mean().sort_values()
        signed_bar(by_city.index, by_city.values, "Margin per order by city (₹)")
    with b:
        parts = d[["net_revenue", "rider_cost", "packaging_cost", "store_cost", "margin"]].mean()
        show(go.Figure(go.Waterfall(x=["Net revenue", "Rider", "Packaging", "Night store", "Margin"],
             measure=["absolute", "relative", "relative", "relative", "total"],
             y=[parts.net_revenue, -parts.rider_cost, -parts.packaging_cost, -parts.store_cost, 0],
             decreasing=dict(marker=dict(color=RED)), increasing=dict(marker=dict(color=GREEN)),
             totals=dict(marker=dict(color=AMBER)))), "Where the money goes, per order (₹)")
    weekly = d.groupby("week").size()
    show(px.line(x=weekly.index, y=weekly.values, markers=True, labels={"x": "Week", "y": "Orders"},
                 color_discrete_sequence=[AMBER]), "Orders per week")
    st.dataframe(summary(d, "hour_band"), hide_index=True)
    st.dataframe(summary(d, "city"), hide_index=True)

with t2:
    st.write("Pick a city, then a store, to go from totals to individual days.")
    city = st.selectbox("City", sorted(d.city.unique()))
    c = d[d.city == city]
    st.dataframe(summary(c, "store_id"), hide_index=True)
    store = st.selectbox("Store", sorted(c.store_id.unique()))
    x = c[c.store_id == store]
    st.dataframe(summary(x, "order_date"), hide_index=True)
    day = st.selectbox("Date", sorted(x.order_date.unique()))
    st.dataframe(x[x.order_date == day][["order_id", "created_ist", "gmv", "discount",
                 "delivery_fee", "store_cost", "margin", "on_time", "experiment_group"]], hide_index=True)

with t3:
    st.caption("Full experiment since launch. Sidebar filters do not apply here.")
    nov = pd.read_csv("results/novelty.csv")
    st.warning("Free delivery raised night orders per user by 14.9%, but the lift faded to zero by week 16.")
    show(px.line(nov, x="week", y="lift_pct", markers=True, labels={"week": "Week", "lift_pct": "Lift (%)"},
                 color_discrete_sequence=[AMBER]), "Lift from free delivery, week by week")
    st.subheader("Results with 95% confidence intervals")
    st.dataframe(pd.read_csv("results/experiment.csv").round(4), hide_index=True)
    st.subheader("Randomisation check before launch")
    st.dataframe(pd.read_csv("results/balance.csv").round(4), hide_index=True)

with t4:
    st.write("Night orders per week. Weeks 17-20 are a straight-line trend forecast; treat as rough.")
    hist = (f[f.since_launch & f.is_night].groupby(["week", "city"]).size().unstack())
    fc = pd.read_csv("results/forecast.csv")
    st.line_chart(pd.concat([hist, fc.pivot(index="week", columns="city", values="forecast")]))
    st.dataframe(fc, hide_index=True)
