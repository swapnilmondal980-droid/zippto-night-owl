"""
Build the compact files used by the Zippto Night Owl dashboard.

Run from the project root:

    python zippto_dashboard/prepare.py cleaned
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
# ARGUMENT
# ============================================================

if len(sys.argv) != 2:
    raise SystemExit(
        "Usage: python zippto_dashboard/prepare.py <data_dir>"
    )

DATA_DIR = Path(sys.argv[1])

if not DATA_DIR.is_absolute():
    DATA_DIR = PROJECT_DIR / DATA_DIR

if not DATA_DIR.exists():
    raise FileNotFoundError(
        f"Data directory does not exist: {DATA_DIR}"
    )


# ============================================================
# INPUT FILES
# ============================================================

orders_file = DATA_DIR / "delivered_orders_clean.csv"
stores_file = DATA_DIR / "stores_clean.csv"
experiment_file = DATA_DIR / "experiment_assignment_clean.csv"
rider_file = DATA_DIR / "cost_rider_by_hour_clean.csv"
cost_file = DATA_DIR / "cost_sheet_clean.json"

required_files = [
    orders_file,
    stores_file,
    experiment_file,
    rider_file,
    cost_file,
]

missing = [
    str(f)
    for f in required_files
    if not f.exists()
]

if missing:
    raise FileNotFoundError(
        "These required files are missing:\n\n"
        + "\n".join(missing)
    )


# ============================================================
# LOAD CLEANED ORDERS
# ============================================================

o = pd.read_csv(orders_file)


# ============================================================
# VALIDATE REQUIRED COLUMNS
# ============================================================

required_columns = [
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

missing_columns = [
    c
    for c in required_columns
    if c not in o.columns
]

if missing_columns:
    raise ValueError(
        "Missing columns in delivered_orders_clean.csv:\n\n"
        + "\n".join(missing_columns)
    )


# ============================================================
# VALIDATE DATA
# ============================================================

if not o["order_id"].is_unique:
    raise ValueError(
        "order_id is not unique."
    )

if not (o["status"] == "DELIVERED").all():
    raise ValueError(
        "delivered_orders_clean.csv contains non-DELIVERED rows."
    )

if o["is_test"].fillna(False).any():
    raise ValueError(
        "delivered_orders_clean.csv contains test orders."
    )


# ============================================================
# PARSE TIMESTAMP
# ============================================================

ts = pd.to_datetime(
    o["created_at_ist"],
    errors="coerce"
)

if ts.isna().any():
    raise ValueError(
        f"{ts.isna().sum()} rows have invalid created_at_ist values."
    )


# ============================================================
# BUILD COMPACT ORDERS FILE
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
# WRITE ORDERS
# ============================================================

orders_out = SCRIPT_DIR / "orders.csv.gz"

out.to_csv(
    orders_out,
    index=False,
    compression="gzip"
)


# ============================================================
# COPY SUPPORT FILES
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
# VALIDATE COST SHEET
# ============================================================

with open(
    SCRIPT_DIR / "cost_sheet.json",
    "r",
    encoding="utf-8"
) as f:
    json.load(f)


# ============================================================
# FINAL CHECK
# ============================================================

check = pd.read_csv(
    orders_out,
    parse_dates=["ts"]
)

if not check["order_id"].is_unique:
    raise ValueError(
        "Generated orders.csv.gz contains duplicate order IDs."
    )

if len(check) != len(out):
    raise ValueError(
        "Generated orders.csv.gz has an unexpected row count."
    )


print()
print("==============================================")
print("Dashboard files prepared successfully")
print("==============================================")
print()
print(f"Source:       {DATA_DIR}")
print(f"Dashboard:    {SCRIPT_DIR}")
print()
print(f"Orders:       {len(out):,}")
print(f"Orders file:  {orders_out}")
print(f"Stores:       {SCRIPT_DIR / 'stores.csv'}")
print(f"Experiment:   {SCRIPT_DIR / 'experiment_assignment.csv'}")
print(f"Rider costs:  {SCRIPT_DIR / 'cost_rider_by_hour.csv'}")
print(f"Cost sheet:   {SCRIPT_DIR / 'cost_sheet.json'}")
print()