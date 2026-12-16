import pandas as pd
from src.checks import is_valid_lat, is_valid_ip, is_valid_lon, flag_invalid
from src.geo import add_travel, haversine_km
from src.signals import device_seen_on_other_customer


# ---------- data-quality checks ----------

def test_latitude():
    assert not is_valid_lat(-92.25)
    assert is_valid_lat(10.77)

def test_ip():
    assert not is_valid_ip("156.33.341.9")
    assert is_valid_ip("118.69.35.205")

def test_longitude():
    assert not is_valid_lon(181)
    assert is_valid_lon(-77.04)

def test_flag_invalid_finds_known_errors():
    tx = pd.read_csv("data/transactions.csv", parse_dates=["time_gmt7"])
    issues = flag_invalid(tx)
    assert set(issues["id"]) == {7, 9}

# ---------- distance and speed ----------

def test_haversine_one_degree_at_equator():
    # One degree of longitude at the equator is about 111.2 km.
    assert abs(haversine_km(0, 0, 0, 1) - 111.2) < 0.5


def test_haversine_same_point_is_zero():
    assert haversine_km(10.77, 106.70, 10.77, 106.70) == 0


def test_impossible_travel_is_flagged_and_invalid_rows_skipped():
    tx = pd.DataFrame({
        "id": [1, 2, 3],
        "customer": ["X", "X", "X"],
        "time_gmt7": pd.to_datetime(["2020-01-01 00:00", "2020-01-01 00:30",
                                     "2020-01-01 01:00"]),
        "lat": [10.77, -95.0, 21.03],          # row 2 has an impossible latitude
        "lon": [106.70, 0.0, 105.85],
    })
    out = add_travel(tx).set_index("id")
    assert pd.isna(out.loc[2, "speed_kmh"])   # invalid row gets no distance
    assert out.loc[3, "prev_id"] == 1          # compared with the last valid row
    # HCMC -> Hanoi is about 1,140 km; doing it in 1 hour is impossible.
    assert out.loc[3, "impossible_travel"]


# ---------- Part 2 signal ----------

def test_device_signal_uses_only_the_past():
    tx = pd.read_csv("data/transactions.csv", parse_dates=["time_gmt7"])
    flags = device_seen_on_other_customer(tx)
    flagged = set(tx.loc[flags, "id"])
    # Lan's DC transactions use a device first seen on Thao's account (#2).
    assert {17, 18, 19, 20} <= flagged
    # Thao's #2 is the device's first use, so it must NOT be flagged.
    assert 2 not in flagged
