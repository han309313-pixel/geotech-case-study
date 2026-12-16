"""Load the CSV into an in-memory SQLite database and run a .sql file on it.

"""
import sqlite3
import sys

import pandas as pd


def run_query(sql_path, csv_path="data/transactions.csv"):
    conn = sqlite3.connect(":memory:")
    pd.read_csv(csv_path).to_sql("transactions", conn, index=False)
    with open(sql_path) as f:
        query = f.read()
    result = pd.read_sql_query(query, conn)
    conn.close()
    return result


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "src/shared_devices.sql"
    print(run_query(path).to_string(index=False))