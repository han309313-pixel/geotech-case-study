"""Part 2: a new detection signal that neither Rule A nor Rule B catches.

Signal: the device was already used on ANOTHER customer's account before
this transaction. One phone or browser paying with several people's cards is
a classic sign of a fraudster working through stolen card details.

The check only looks at the past (transactions before this one), so it could
run in real time and does not leak future information.
"""
import pandas as pd


def device_seen_on_other_customer(df):
    """Return a boolean Series: True if this transaction's device had already
    been used by a different customer at an earlier time."""
    df = df.sort_values("time_gmt7")
    seen = {}  # device_id -> set of customers seen so far
    flags = {}
    for idx, row in df.iterrows():
        earlier_customers = seen.get(row["device_id"], set())
        flags[idx] = len(earlier_customers - {row["customer"]}) > 0
        seen.setdefault(row["device_id"], set()).add(row["customer"])
    return pd.Series(flags).reindex(df.index).sort_index()


if __name__ == "__main__":
    tx = pd.read_csv("data/transactions.csv", parse_dates=["time_gmt7"])
    tx["device_shared_flag"] = device_seen_on_other_customer(tx)
    print(tx[tx["device_shared_flag"]][["id", "customer", "time_gmt7", "amount_vnd",
                                        "vendor", "device_id"]].to_string(index=False))