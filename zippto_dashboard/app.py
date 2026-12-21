import json
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
LAUNCH = pd.Timestamp("2026-09-28")
BANDS = ["Night 00-04","Morning 04-12","Afternoon 12-17","Evening 17-21","Late 21-24"]

@st.cache_data
def load():
    c = json.load(open("cost_sheet.json"))
    o = pd.read_csv("orders.csv.gz", parse_dates=["ts"])
    stores = pd.read_csv("stores.csv"); exp = pd.read_csv("experiment_assignment.csv")
    rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    hour = o.ts.dt.hour
    o["hour_band"] = pd.cut(hour, [-1,3,11,16,20,23], labels=BANDS).astype(str)
    o["date"] = o.ts.dt.normalize()
    o["week"] = (o.date - pd.to_timedelta(o.ts.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
    o = o.merge(exp[["customer_id","experiment_group"]], on="customer_id", how="left")
    o["net_rev"] = c["gross_margin_on_goods"]*(o.gmv-o.discount) + o.delivery_fee
    o["rider"] = hour.map(rider); o["pack"] = c["packaging_cost_per_order"]
    o["on_time"] = o.delivered_minutes <= o.promised_minutes
    # Night store cost: every night-enabled store, every night since launch
    night_stores = stores[stores.night_enabled].store_id
    nights = pd.date_range(LAUNCH, o.date.max())
    grid = pd.MultiIndex.from_product([night_stores, nights], names=["store_id","date"]).to_frame(index=False)
    is_night = (o.hour_band == BANDS[0]) & (o.date >= LAUNCH) & o.store_id.isin(night_stores)
    n = o[is_night].groupby(["store_id","date"]).size().rename("n")
    grid = grid.join(n, on=["store_id","date"])
    o = o.join((c["night_store_cost_per_store_per_night_inr"]/n).rename("store_cost"), on=["store_id","date"])
    o.loc[~is_night, "store_cost"] = 0.0
    o["contribution"] = o.net_rev - o.rider - o.pack - o.store_cost
    empty = grid[grid.n.isna()].merge(stores[["store_id","city"]], on="store_id")
    empty["week"] = (empty.date - pd.to_timedelta(empty.date.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
    empty["cost"] = c["night_store_cost_per_store_per_night_inr"]
    return o, empty

o, empty = load()
weeks = sorted(o.week.unique())
st.title("Zippto Night Owl")
s = st.sidebar
cities = s.multiselect("City", sorted(o.city.unique()), help="Empty means all")
bands = s.multiselect("Hour band (IST)", BANDS, help="Empty means all")
lo, hi = s.select_slider("Week starting", weeks, value=(str(LAUNCH.date()), weeks[-1]))
group = s.radio("Experiment group", ["All","free_delivery","control"])

cities = cities or sorted(o.city.unique()); bands = bands or BANDS
f = o[o.city.isin(cities) & o.hour_band.isin(bands) & o.week.between(lo, hi)]
e = empty[empty.city.isin(cities) & empty.week.between(lo, hi)]
if group != "All":
    f = f[f.experiment_group == group]; e = e.iloc[0:0]
    s.caption("Cost of store-nights with no orders cannot be assigned to a group, so it is left out.")
if BANDS[0] not in bands:
    e = e.iloc[0:0]
if f.empty:
    st.warning("No orders match these filters."); st.stop()

def summary(df, key):
    g = df.groupby(key)
    t = g.agg(orders=("order_id","size"), GMV=("gmv","sum"), AOV=("gmv","mean"),
              contribution=("contribution","sum"), on_time=("on_time","mean"))
    per = df.groupby([key,"customer_id"]).size()
    t["repeat_rate"] = (per >= 2).groupby(level=0).mean()
    return t

def with_empty(t, key):
    if key in e and len(e):
        t["contribution"] = t.contribution.sub(e.groupby(key).cost.sum(), fill_value=0)
    t["margin_per_order"] = t.contribution / t.orders
    t["on_time"] *= 100; t["repeat_rate"] *= 100
    return t.drop(columns="contribution")

FMT = {"orders":"{:,.0f}","GMV":"Rs {:,.0f}","AOV":"Rs {:,.2f}","margin_per_order":"Rs {:,.2f}",
       "on_time":"{:.1f}%","repeat_rate":"{:.1f}%"}
def table(t):
    st.dataframe(t.style.format(FMT), width="stretch")

k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV", f"Rs {f.gmv.sum()/1e6:,.2f}M")
k[2].metric("AOV", f"Rs {f.gmv.mean():,.2f}")
k[3].metric("Margin / order", f"Rs {(f.contribution.sum()-e.cost.sum())/len(f):,.2f}")
k[4].metric("Repeat rate", f"{(f.customer_id.value_counts()>=2).mean()*100:.1f}%")
k[5].metric("On-time", f"{f.on_time.mean()*100:.1f}%")

weekly = with_empty(summary(f,"week"), "week")
a, b = st.columns(2)
a.subheader("Orders by week"); a.line_chart(weekly.orders)
b.subheader("Margin per order by week (Rs)"); b.line_chart(weekly.margin_per_order)

st.subheader("Drill down")
by = st.selectbox("Compare by", {"city":"City","hour_band":"Hour band","week":"Week","experiment_group":"Experiment group"})
table(with_empty(summary(f,by), by))
if by in ("hour_band","experiment_group") and len(e):
    st.caption("Rows here exclude the cost of store-nights with no orders.")

city = st.selectbox("City → stores", sorted(f.city.unique()))
cf = f[f.city == city]
e_all = e; e = e[e.city == city]
table(with_empty(summary(cf,"store_id"), "store_id"))
store = st.selectbox("Store → orders", sorted(cf.store_id.unique()))
st.dataframe(cf[cf.store_id == store].sort_values("ts", ascending=False).head(500)[
    ["order_id","ts","customer_id","gmv","discount","delivery_fee","rider","pack","store_cost","contribution","on_time"]],
    width="stretch", hide_index=True)
st.caption("Latest 500 orders. Contribution = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost. Refunds are not deducted.")
