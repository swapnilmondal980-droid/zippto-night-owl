"""Build the compact files the dashboard reads. Usage: python prepare.py <data_dir>"""
import sys, json, shutil, pandas as pd
d = sys.argv[1]
o = pd.read_csv(f"{d}/delivered_orders_clean.csv")
city = "city.1" if "city.1" in o else "city"          # second city column is the cleaned one
ts = pd.to_datetime(o.created_at_ist.str[:19])
assert o.order_id.is_unique and (o.status == "DELIVERED").all() and not o.is_test.any()
out = o[["order_id","customer_id","store_id","gmv","discount","delivery_fee","promised_minutes","delivered_minutes"]].copy()
out["city"], out["ts"] = o[city], ts
out.to_csv("orders.csv.gz", index=False)
for f in ["stores.csv","experiment_assignment.csv","cost_rider_by_hour.csv","cost_sheet.json"]:
    shutil.copy(f"{d}/{f}", f)
