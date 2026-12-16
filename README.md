# GeoTech Account Takeover: Case Study

Intern case study: investigating suspicious transactions for three customers, designing a detection signal, and designing an AI investigation agent.

The answers are in **[WRITEUP.md](WRITEUP.md)**.

## Setup

Requires Python 3.9+.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python main.py                         # all Part 1 and Part 2 checks
python main.py path/to/new_data.csv    # same checks on a different file
python -m pytest                       # unit tests
```

Each part can also run on its own:

```bash
python -m src.checks                        # data-quality problems
python -m src.geo                           # distance and implied speed
python -m src.run_sql src/shared_devices.sql   # devices shared across customers
python -m src.signals                       # Part 2 signal
```

SQL runs on SQLite, which comes with Python, so no database setup is needed.

## Project structure

```
data/
  customers.csv          customer profiles from the brief
  transactions.csv       21 transactions from the brief (times in GMT+7)
src/
  checks.py              flags impossible values (latitude, longitude, IP, amount)
  geo.py                 distance and implied speed from previous transaction
  shared_devices.sql     devices used by more than one customer
  shared_ips.sql         IPs used by more than one customer
  run_sql.py             loads the CSV into SQLite and runs a query
  signals.py             Part 2 signal: device already seen on another customer
tests/
  test_checks.py         unit tests for checks, distance/speed and the signal
main.py                  runs everything and prints the results
WRITEUP.md               answers to Parts 1–3
```
