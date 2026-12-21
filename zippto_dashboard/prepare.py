"""
Build the compact files used by the Zippto Night Owl dashboard.

Usage from the project root:

    python zippto_dashboard/prepare.py cleaned

This creates/updates:

    zippto_dashboard/orders.csv.gz
    zippto_dashboard/stores.csv
    zippto_dashboard/experiment_assignment.csv
    zippto_dashboard/cost_rider_by_hour.csv
    zippto_dashboard/cost_sheet.json
"""

import sys
import json
import shutil
from pathlib import Path

import pandas as pd


# ============================================================
# PATHS
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent


# ============================================================
# ARGUMENT CHECK
# ============================================================

if len(sys.argv) != 2:
    raise SystemExit(
        "Usage: python zippto_dashboard/prepare.py <data_dir>\n"
        "Example: python zippto_dashboard/prepare.py cleaned"
    )


DATA_DIR = Path(sys.argv[1])

# Allow both:
#   cleaned
# and
#   C:/Users/.../cleaned
if not DATA_DIR.is_absolute():
    DATA_DIR = PROJECT_DIR / DATA_DIR

if not DATA_DIR.exists():
    raise FileNotFoundError(
        f"Data directory not found: {DATA_DIR}"
    )


# ============================================================
# INPUT FILES
# ============================================================

orders_file = DATA_DIR / "delivered_orders_clean.csv"
stores_file = DATA_DIR / "stores_clean.csv"
experiment_file = DATA_DIR / "experiment_assignment_clean.csv"
rider_file = DATA_DIR / "cost_rider_by_hour_clean.csv"
cost_file = DATA_DIR / "cost_sheet_clean.json"


required = [
    orders_file,
    stores_file,
    experiment_file,
    rider_file,
    cost_file,
]

missing = [
    str(path)
    for path in required
    if not path.exists()
]

if missing:
    raise FileNotFoundError(
        "Missing required input files:\n"
        + "\n".join(missing)
    )


# ============================================================
# LOAD ORDERS
# ============================================================

o = pd.read_csv(orders_file)


# ============================================================
# VALIDATION
# ============================================================

required_order_columns = [
    "order_id",
    "customer_id",
    "store_id",
    "city",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "created_at_ist",
    "status",
    "is_test",
]

missing_order_columns = [
    col
    for col in required_order_columns
    if col not in o.columns
]

if missing_order_columns:
    raise ValueError(
        "Missing columns in delivered_orders_clean.csv:\n"
        + "\n".join(missing_order_columns)
    )


assert o["order_id"].is_unique, (
    "order_id is not unique in delivered_orders_clean.csv"
)

assert (o["status"] == "DELIVERED").all(), (
    "delivered_orders_clean.csv contains non-DELIVERED rows"
)

assert not o["is_test"].fillna(False).any(), (
    "delivered_orders_clean.csv contains test orders"
)


# ============================================================
# TIMESTAMP
# ============================================================

ts = pd.to_datetime(
    o["created_at_ist"],
    errors="coerce"
)

if ts.isna().any():
    bad = int(ts.isna().sum())
    raise ValueError(
        f"{bad} rows have invalid created_at_ist timestamps."
    )


# ============================================================
# BUILD COMPACT ORDER FILE
# ============================================================

out = o[
    [
        "order_id",
        "customer_id",
        "store_id",
        "gmv",
        "discount",
        "delivery_fee",
        "promised_minutes",
        "delivered_minutes",
    ]
].copy()

out["city"] = o["city"]
out["ts"] = ts


# ============================================================
# OUTPUT DIRECTORY
# ============================================================

SCRIPT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# WRITE COMPACT ORDER DATA
# ============================================================

orders_out = SCRIPT_DIR / "orders.csv.gz"

out.to_csv(
    orders_out,
    index=False,
    compression="gzip"
)


# ============================================================
# COPY DASHBOARD SUPPORT FILES
# ============================================================

copy_map = {
    stores_file: SCRIPT_DIR / "stores.csv",
    experiment_file: SCRIPT_DIR / "experiment_assignment.csv",
    rider_file: SCRIPT_DIR / "cost_rider_by_hour.csv",
    cost_file: SCRIPT_DIR / "cost_sheet.json",
}

for source, destination in copy_map.items():
    shutil.copy2(
        source,
        destination
    )


# ============================================================
# VALIDATE GENERATED FILES
# ============================================================

with open(
    SCRIPT_DIR / "cost_sheet.json",
    "r",
    encoding="utf-8"
) as f:
    json.load(f)


check_orders = pd.read_csv(
    orders_out,
    parse_dates=["ts"]
)

assert check_orders["order_id"].is_unique
assert len(check_orders) == len(out)


# ============================================================
# SUMMARY
# ============================================================

print()
print("Dashboard files prepared successfully.")
print()
print(f"Source data:       {DATA_DIR}")
print(f"Dashboard folder:  {SCRIPT_DIR}")
print()
print(f"Orders:            {len(out):,}")
print(f"Orders file:       {orders_out}")
print(f"Stores:            {SCRIPT_DIR / 'stores.csv'}")
print(f"Experiment:        {SCRIPT_DIR / 'experiment_assignment.csv'}")
print(f"Rider costs:       {SCRIPT_DIR / 'cost_rider_by_hour.csv'}")
print(f"Cost sheet:        {SCRIPT_DIR / 'cost_sheet.json'}")
print()
