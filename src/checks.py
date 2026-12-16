import ipaddress
import pandas as pd

def is_valid_lat(lat):
    return -90 <= lat <= 90

def is_valid_lon(lon):
    return -180 <= lon <= 180

def is_valid_ip(ip):
    try:
        ipaddress.IPv4Address(ip)
        return True
    except ValueError:
        return False

def flag_invalid(df):
    """Return one row per data-quality problem found."""
    issues = []
    for _, r in df.iterrows():
        if not is_valid_lat(r["lat"]):
            issues.append((r["id"], "latitude out of range", r["lat"]))
        if not is_valid_lon(r["lon"]):
            issues.append((r["id"], "longitude out of range", r["lon"]))
        if not is_valid_ip(r["ip"]):
            issues.append((r["id"], "invalid IPv4 address", r["ip"]))
        if r["amount_vnd"] <= 0:
            issues.append((r["id"], "non-positive amount", r["amount_vnd"]))
    return pd.DataFrame(issues, columns=["id", "problem", "value"])

def has_valid_location(row):
    """True only when both coordinates are possible on Earth."""
    return is_valid_lat(row["lat"]) and is_valid_lon(row["lon"])

if __name__ == "__main__":
    tx = pd.read_csv("data/transactions.csv", parse_dates=["time_gmt7"])
    print(flag_invalid(tx))