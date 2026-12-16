"""Run every Part 1 and Part 2 check in one go.

Usage:  python main.py                     (uses data/transactions.csv)
        
"""
import sys
import pandas as pd

from src.checks import flag_invalid
from src.geo import add_travel
from src.run_sql import run_query
from src.signals import device_seen_on_other_customer


def main(csv_path="data/transactions.csv"):
    tx = pd.read_csv(csv_path, parse_dates=["time_gmt7"])
    pd.set_option("display.width", 200)

    print("\n=== 1. Data-quality problems ===")
    print(flag_invalid(tx).to_string(index=False))

    print("\n=== 2. Distance and implied speed from previous transaction ===")
    travel = add_travel(tx)
    cols = ["id", "customer", "time_gmt7", "vendor", "prev_id",
            "km_from_prev", "hours_from_prev", "speed_kmh", "impossible_travel"]
    print(travel[cols].to_string(index=False))

    print("\n=== 3. Devices used by more than one customer (SQL) ===")
    print(run_query("src/shared_devices.sql", csv_path).to_string(index=False))

    print("\n=== 4. IPs used by more than one customer (SQL) ===")
    print(run_query("src/shared_ips.sql", csv_path).to_string(index=False))

    print("\n=== 5. Part 2 signal: device already seen on another customer ===")
    tx["device_shared_flag"] = device_seen_on_other_customer(tx)
    print(tx[tx["device_shared_flag"]][["id", "customer", "time_gmt7",
                                        "amount_vnd", "vendor", "device_id"]]
          .to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/transactions.csv")