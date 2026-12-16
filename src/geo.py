"""Distance and implied speed between each customer's consecutive transactions.

All times in the data are Vietnam time (GMT+7), wherever the purchase happened,
so subtracting two times gives the real elapsed time. No time-zone conversion
is needed for speed.
"""
import math

import pandas as pd

from src.checks import has_valid_location

EARTH_RADIUS_KM = 6371.0
# A commercial jet cruises at about 900 km/h. Anything faster is not possible
# for one person, so we treat it as "impossible travel".
MAX_PLAUSIBLE_SPEED_KMH = 1000


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two points on Earth."""
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def add_travel(df):
    """Add distance, hours and implied speed from the customer's previous transaction.

    Rows with impossible coordinates are kept but get no distance, and the next
    row is compared with the last row that had a valid location.
    """
    df = df.sort_values(["customer", "time_gmt7"]).copy()
    df["prev_id"] = pd.NA
    df["km_from_prev"] = float("nan")
    df["hours_from_prev"] = float("nan")
    df["speed_kmh"] = float("nan")

    for _, group in df.groupby("customer"):
        last = None  # last row with a valid location
        for idx, row in group.iterrows():
            if not has_valid_location(row):
                continue
            if last is not None:
                km = haversine_km(last["lat"], last["lon"], row["lat"], row["lon"])
                hours = (row["time_gmt7"] - last["time_gmt7"]).total_seconds() / 3600
                df.at[idx, "prev_id"] = last["id"]
                df.at[idx, "km_from_prev"] = round(km, 1)
                df.at[idx, "hours_from_prev"] = round(hours, 2)
                if hours > 0:
                    df.at[idx, "speed_kmh"] = round(km / hours, 1)
            last = row

    df["impossible_travel"] = df["speed_kmh"] > MAX_PLAUSIBLE_SPEED_KMH
    return df


if __name__ == "__main__":
    tx = pd.read_csv("data/transactions.csv", parse_dates=["time_gmt7"])
    cols = ["id", "customer", "time_gmt7", "vendor", "prev_id",
            "km_from_prev", "hours_from_prev", "speed_kmh", "impossible_travel"]
    print(add_travel(tx)[cols].to_string(index=False))