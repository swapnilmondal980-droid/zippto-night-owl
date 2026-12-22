import json
from pathlib import Path

import pandas as pd
import streamlit as st


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Zippto Night Owl",
    layout="wide"
)


# ============================================================
# PATHS
# ============================================================

# Always resolve files relative to app.py.
# This is required for Streamlit Cloud.
BASE_DIR = Path(__file__).resolve().parent


# ============================================================
# CONSTANTS
# ============================================================

LAUNCH = pd.Timestamp("2026-09-28")

BANDS = [
    "Night 00-04",
    "Morning 04-12",
    "Afternoon 12-17",
    "Evening 17-21",
    "Late 21-24",
]


# ============================================================
# LOAD + PREPARE DATA
# ============================================================

@st.cache_data
def load():

    # --------------------------------------------------------
    # Load source files
    # --------------------------------------------------------

    with open(
        BASE_DIR / "cost_sheet.json",
        "r",
        encoding="utf-8"
    ) as f:
        c = json.load(f)

    o = pd.read_csv(
        BASE_DIR / "orders.csv.gz",
        parse_dates=["ts"]
    )

    stores = pd.read_csv(
        BASE_DIR / "stores.csv"
    )

    exp = pd.read_csv(
        BASE_DIR / "experiment_assignment.csv"
    )

    rider = (
        pd.read_csv(BASE_DIR / "cost_rider_by_hour.csv")
        .set_index("hour")["rider_cost_per_order"]
    )

    # --------------------------------------------------------
    # Time fields
    # --------------------------------------------------------

    hour = o["ts"].dt.hour

    o["hour_band"] = pd.cut(
        hour,
        [-1, 3, 11, 16, 20, 23],
        labels=BANDS
    ).astype(str)

    o["date"] = o["ts"].dt.normalize()

    o["week"] = (
        o["date"]
        - pd.to_timedelta(o["ts"].dt.weekday, unit="D")
    ).dt.strftime("%Y-%m-%d")

    # --------------------------------------------------------
    # Experiment assignment
    # --------------------------------------------------------

    o = o.merge(
        exp[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left"
    )

    # --------------------------------------------------------
    # Revenue / cost calculations
    # --------------------------------------------------------

    o["net_rev"] = (
        c["gross_margin_on_goods"] * (o["gmv"] - o["discount"])
        + o["delivery_fee"]
    )

    o["rider"] = hour.map(rider)

    o["pack"] = c["packaging_cost_per_order"]

    o["on_time"] = (
        o["delivered_minutes"] <= o["promised_minutes"]
    )

    # --------------------------------------------------------
    # Night store economics
    #
    # Every night-enabled store incurs the fixed night-store
    # cost for every night from launch through the last order.
    # --------------------------------------------------------

    night_stores = (
        stores.loc[stores["night_enabled"], "store_id"]
        .dropna()
        .unique()
    )

    nights = pd.date_range(
        LAUNCH,
        o["date"].max(),
        freq="D"
    )

    grid = (
        pd.MultiIndex.from_product(
            [night_stores, nights],
            names=["store_id", "date"]
        )
        .to_frame(index=False)
    )

    # Actual night orders by store-night
    is_night = (
        (o["hour_band"] == BANDS[0])
        & (o["date"] >= LAUNCH)
        & (o["store_id"].isin(night_stores))
    )

    n = (
        o.loc[is_night]
        .groupby(["store_id", "date"])
        .size()
        .rename("n")
    )

    # Attach order count to every possible store-night
    grid = grid.join(
        n,
        on=["store_id", "date"]
    )

    # Empty store-nights
    empty = (
        grid[grid["n"].isna()]
        .merge(
            stores[["store_id", "city"]],
            on="store_id",
            how="left"
        )
    )

    empty["week"] = (
        empty["date"]
        - pd.to_timedelta(
            empty["date"].dt.weekday,
            unit="D"
        )
    ).dt.strftime("%Y-%m-%d")

    empty["cost"] = c[
        "night_store_cost_per_store_per_night_inr"
    ]

    # --------------------------------------------------------
    # Allocate night store cost across orders
    # --------------------------------------------------------

    active_store_night_cost = (
        c["night_store_cost_per_store_per_night_inr"] / n
    ).rename("store_cost")

    o = o.join(
        active_store_night_cost,
        on=["store_id", "date"]
    )

    o["store_cost"] = o["store_cost"].fillna(0.0)

    # Only night orders from launch onward should carry
    # night store cost.
    o.loc[~is_night, "store_cost"] = 0.0

    # --------------------------------------------------------
    # Contribution
    # --------------------------------------------------------

    o["contribution"] = (
        o["net_rev"]
        - o["rider"]
        - o["pack"]
        - o["store_cost"]
    )

    return o, empty


# ============================================================
# LOAD DATA
# ============================================================

o, empty = load()


# ============================================================
# SIDEBAR FILTERS
# ============================================================

st.title("Zippto Night Owl")

s = st.sidebar

# Only show post-launch weeks
weeks = sorted(
    o.loc[
        o["date"] >= LAUNCH,
        "week"
    ].dropna().unique()
)

launch_week = LAUNCH.strftime("%Y-%m-%d")

cities = s.multiselect(
    "City",
    sorted(o["city"].dropna().unique()),
    help="Leave empty to include all cities."
)

bands = s.multiselect(
    "Hour band (IST)",
    BANDS,
    help="Leave empty to include all hour bands."
)

lo, hi = s.select_slider(
    "Week starting",
    options=weeks,
    value=(launch_week, weeks[-1])
)

group = s.radio(
    "Experiment group",
    ["All", "free_delivery", "control"]
)


# ============================================================
# NORMALIZE FILTERS
# ============================================================

cities = (
    cities
    if cities
    else sorted(o["city"].dropna().unique())
)

bands = bands if bands else BANDS


# ============================================================
# APPLY FILTERS
# ============================================================

f = o[
    o["city"].isin(cities)
    & o["hour_band"].isin(bands)
    & o["week"].between(lo, hi)
].copy()

e = empty[
    empty["city"].isin(cities)
    & empty["week"].between(lo, hi)
].copy()


# ------------------------------------------------------------
# Experiment-group filter
# ------------------------------------------------------------

if group != "All":

    f = f[
        f["experiment_group"] == group
    ].copy()

    # Store-night costs with no orders cannot be assigned
    # to an experiment group.
    e = e.iloc[0:0].copy()

    s.caption(
        "Cost of store-nights with no orders cannot be "
        "assigned to an experiment group, so it is excluded "
        "when a specific group is selected."
    )


# ------------------------------------------------------------
# If Night is not selected, there are no store-night costs
# to include.
# ------------------------------------------------------------

if BANDS[0] not in bands:
    e = e.iloc[0:0].copy()


# ============================================================
# EMPTY FILTER CHECK
# ============================================================

if f.empty:

    st.warning(
        "No orders match these filters."
    )

    st.stop()


# ============================================================
# SUMMARY FUNCTIONS
# ============================================================

def summary(df, key):

    g = df.groupby(key)

    t = g.agg(
        orders=("order_id", "size"),
        GMV=("gmv", "sum"),
        AOV=("gmv", "mean"),
        contribution=("contribution", "sum"),
        on_time=("on_time", "mean")
    )

    # Repeat rate:
    # Among customers with >=1 order in this selected slice,
    # percentage with >=2 orders in that same slice.
    per = (
        df.groupby([key, "customer_id"])
        .size()
    )

    t["repeat_rate"] = (
        (per >= 2)
        .groupby(level=0)
        .mean()
    )

    return t


def with_empty(t, key):

    t = t.copy()

    # Allocate fixed store-night cost for store-nights
    # that had zero orders.
    if key in e.columns and len(e):

        empty_cost = (
            e.groupby(key)["cost"]
            .sum()
        )

        t["contribution"] = (
            t["contribution"]
            .sub(empty_cost, fill_value=0)
        )

    t["margin_per_order"] = (
        t["contribution"] / t["orders"]
    )

    t["on_time"] = (
        t["on_time"] * 100
    )

    t["repeat_rate"] = (
        t["repeat_rate"] * 100
    )

    return t.drop(
        columns=["contribution"]
    )


# ============================================================
# FORMATTING
# ============================================================

FMT = {
    "orders": "{:,.0f}",
    "GMV": "Rs {:,.0f}",
    "AOV": "Rs {:,.2f}",
    "margin_per_order": "Rs {:,.2f}",
    "on_time": "{:.1f}%",
    "repeat_rate": "{:.1f}%"
}


def table(t):

    st.dataframe(
        t.style.format(FMT),
        width="stretch"
    )


# ============================================================
# TOP KPI CARDS
# ============================================================

# Empty store-night costs are subtracted here only once,
# because active store-night costs are already allocated
# inside f["contribution"].
selected_empty_cost = (
    e["cost"].sum()
    if len(e)
    else 0.0
)

total_contribution = (
    f["contribution"].sum()
    - selected_empty_cost
)

margin_per_order = (
    total_contribution / len(f)
)


# ============================================================
# KPI ROW
# ============================================================

k = st.columns(6)

k[0].metric(
    "Orders",
    f"{len(f):,}"
)

k[1].metric(
    "Gross GMV",
    f"Rs {f['gmv'].sum() / 1e6:,.2f}M"
)

k[2].metric(
    "Gross AOV",
    f"Rs {f['gmv'].mean():,.2f}"
)

k[3].metric(
    "Contribution / order",
    f"Rs {margin_per_order:,.2f}"
)

k[4].metric(
    "Repeat rate",
    f"{(f['customer_id'].value_counts() >= 2).mean() * 100:.1f}%"
)

k[5].metric(
    "On-time",
    f"{f['on_time'].mean() * 100:.1f}%"
)


# ============================================================
# WEEKLY VIEW
# ============================================================

weekly = with_empty(
    summary(f, "week"),
    "week"
)

a, b = st.columns(2)

with a:

    st.subheader(
        "Orders by week"
    )

    st.line_chart(
        weekly["orders"]
    )

with b:

    st.subheader(
    "Contribution per order by week (Rs)"
    )

    st.line_chart(
        weekly["margin_per_order"]
    )


# ============================================================
# DRILL DOWN
# ============================================================

st.subheader(
    "Drill down"
)

by = st.selectbox(
    "Compare by",
    {
        "city": "City",
        "hour_band": "Hour band",
        "week": "Week",
        "experiment_group": "Experiment group"
    }
)

drill = with_empty(
    summary(f, by),
    by
)

table(drill)

if by in (
    "hour_band",
    "experiment_group"
) and len(e):

    st.caption(
        "Rows here exclude the cost of store-nights "
        "with no orders."
    )


# ============================================================
# CITY → STORE DRILLDOWN
# ============================================================

st.subheader(
    "City → Store"
)

available_cities = sorted(
    cf_city for cf_city in f["city"].dropna().unique()
)

if not available_cities:

    st.warning(
        "No cities available for the selected filters."
    )

    st.stop()

city = st.selectbox(
    "City → stores",
    available_cities
)

cf = f[
    f["city"] == city
].copy()

e_city = e[
    e["city"] == city
].copy()


# ------------------------------------------------------------
# Store summary
# ------------------------------------------------------------

store_summary = summary(
    cf,
    "store_id"
)

# Use city-specific empty store-night costs
old_e = e

e = e_city

store_summary = with_empty(
    store_summary,
    "store_id"
)

e = old_e

table(
    store_summary
)


# ============================================================
# STORE → ORDERS DRILLDOWN
# ============================================================

available_stores = sorted(
    cf["store_id"].dropna().unique()
)

if available_stores:

    store = st.selectbox(
        "Store → orders",
        available_stores
    )

    store_orders = (
        cf[
            cf["store_id"] == store
        ]
        .sort_values(
            "ts",
            ascending=False
        )
        .head(500)
    )

    st.dataframe(
        store_orders[
            [
                "order_id",
                "ts",
                "customer_id",
                "gmv",
                "discount",
                "delivery_fee",
                "rider",
                "pack",
                "store_cost",
                "contribution",
                "on_time"
            ]
        ],
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Latest 500 orders. Contribution = "
        "22% × (GMV − discount) + delivery fee − rider "
        "− packaging − allocated night store cost. "
        "Refunds are not deducted."
    )
