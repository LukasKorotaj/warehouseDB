# SQL Seeder

Generates a self-contained `data.sql` file that populates every table in the
WarehouseDB schema.  No MySQL connector is needed at run time — just pipe the
output file into the database.

## What it does

| Step | What gets generated |
|------|--------------------|
| People & Orgs | INSERTs from `generator/data/{people,organizations}.csv`. |
| OrganizationContacts | 1–3 random people linked to each organization. |
| Workers | 12 random people as warehouse workers with aliases and contract dates. |
| EmergencyContacts | 1–2 emergency contacts per worker (relationship: Partner / Parent / Sibling / Friend). |
| WorkerClock | Clock-in/out records for the last 14 days (weekdays, ~75 % attendance, 5–10 h shifts). |
| Products | 1000 randomly sampled products from `scraper/data/electrokit_products.csv` with generated warehouse locations (`A04-CD` style). |
| StockDelivery | ~5 % of products get a stock delivery order with random status. |
| Requests | 450 requests (30 % from orgs, 70 % from individuals) spread over 7 working days. ~10 % unassigned. |
| RequestItems | 1–20 random products per request, qty 1–25. |
| RequestStatusHistory | Normal flow `debited → queue → assigned → handled`, 5–120 min between steps. ~3 % get a one-off `waiting` blip (edge case). ~8 % of recent requests are still in progress. Timestamps are strictly increasing. |
| Targets | `IndividualTarget` / `OrganizationTarget` with addresses from `addresses.csv`. |

## Running

From the project root (where `pyproject.toml` lives):

```sh
# Generate data.sql:
uv run python seeder/seed_db.py

# Reproducible run:
uv run python seeder/seed_db.py --seed 42

# Custom output path:
uv run python seeder/seed_db.py -o /tmp/seed.sql
```

Then load it into MySQL (make sure the container is running first):

```sh
docker compose up -d
docker compose exec -T warehouseDB mysql -uadmin -pWageMinion2004 < data.sql
```

The script is **not idempotent** — the generated SQL file assumes an empty
database.  Run `--seed 42` to get the same file every time.

## Dependencies

Python standard library only. No additional packages needed.

## Tuning

Edit the constants at the top of `seed_db.py` to change how much data is
generated:

```python
NUM_WORKERS = 12
NUM_REQUESTS = 450
NUM_PRODUCTS = 1000
ORG_REQUEST_RATIO = 0.30
MAX_ITEMS_PER_REQUEST = 20
UNASSIGNED_REQUEST_RATIO = 0.10
UNHANDLED_REQUEST_RATIO = 0.08
REQUEST_WINDOW_DAYS = 7
CLOCK_WINDOW_DAYS = 14
```

Or pass `--seed 42` for a fully reproducible run (same workers picked, same
requests, same clock records — everything deterministic given the same CSV
inputs and seed).
